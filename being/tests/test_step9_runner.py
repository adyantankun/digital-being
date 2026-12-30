"""Step 9 checks: the always-on runner (hours), saved state along the way, the
stop flag, the bounded logs, and the Colab notebook.

Run from the files/ folder:
    python -m unittest being.tests.test_step9_runner -v
"""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
FILES_DIR = os.path.dirname(os.path.dirname(HERE))
if FILES_DIR not in sys.path:
    sys.path.insert(0, FILES_DIR)

from being import memory, runner  # noqa: E402
from being.loop import Being  # noqa: E402

ACTIONS = ["explore", "solve", "rest", "ask", "sleep", "label", "reappraise"]


class RunnerTest(unittest.TestCase):
    def setUp(self):
        # These tests check the runner, not the wall-clock pace; the pace has its own test.
        p = mock.patch.object(runner, "pace_seconds", return_value=0.0)
        p.start()
        self.addCleanup(p.stop)

    def make_home(self):
        home = tempfile.mkdtemp(prefix="being_runner_")
        self.addCleanup(shutil.rmtree, home, True)
        return home

    def write_min_limits(self, home, stop=False):
        with open(os.path.join(home, "limits.json"), "w", encoding="utf-8") as f:
            json.dump({"allowed_actions": ACTIONS, "stop": stop}, f)

    def read_jsonl(self, path):
        with open(path, "r", encoding="utf-8") as f:
            return [json.loads(l) for l in f if l.strip()]

    # --- the stop flag ---
    def test_stop_flag_on_at_start_runs_nothing(self):
        home = self.make_home()
        self.assertFalse(runner.stop_flag(home))
        path = runner.request_stop(home)
        self.assertTrue(os.path.exists(path))
        self.assertTrue(runner.stop_flag(home))
        s = runner.run(home, cycles=50, seed=7)
        self.assertEqual(s["stop_reason"], "stop flag")
        self.assertEqual(s["cycles"], 0)
        self.assertEqual(s["cycle"], 0)
        self.assertFalse(os.path.exists(os.path.join(home, "self.json")))
        self.assertFalse(os.path.exists(os.path.join(home, "consciousness.log")))
        self.assertEqual(runner.status(home)["sessions"], 1)
        # turn the flag off: the next run goes on
        self.assertTrue(runner.clear_stop(home))
        self.assertFalse(runner.stop_flag(home))
        self.assertFalse(runner.clear_stop(home))
        s2 = runner.run(home, cycles=10, seed=7)
        self.assertEqual((s2["cycles"], s2["cycle"], s2["stop_reason"]), (10, 10, "cycles done"))
        self.assertEqual(len(Being(home).store.log_lines()), 10)

    def test_stop_flag_mid_run_stops_after_current_cycle(self):
        home = self.make_home()
        seen = []

        def progress(entry):
            seen.append(entry)
            if "stop_reason" not in entry and entry["cycle"] >= 10:
                runner.request_stop(home)

        s = runner.run(home, cycles=100, seed=7, checkpoint_every=5, progress=progress)
        self.assertEqual(s["stop_reason"], "stop flag")
        self.assertEqual(s["cycles"], 10)
        self.assertEqual(s["cycle"], 10)
        self.assertEqual(len(Being(home).store.log_lines()), 10)
        self.assertEqual(Being(home).state["cycle"], 10)
        # progress saw checkpoints 5 and 10, then the final summary (which carries stop_reason)
        self.assertEqual(["stop_reason" in e for e in seen], [False, False, True])
        self.assertEqual(seen[-1]["stop_reason"], "stop flag")

    def test_limits_stop_switch_also_stops(self):
        home = self.make_home()
        self.write_min_limits(home, stop=True)
        self.assertTrue(runner.stop_flag(home))
        s = runner.run(home, cycles=30, seed=7)
        self.assertEqual((s["stop_reason"], s["cycles"], s["cycle"]), ("stop flag", 0, 0))
        self.assertFalse(os.path.exists(os.path.join(home, "self.json")))

        # the limits switch turned on in the middle of a run stops it too
        home2 = self.make_home()
        Being(home2)                       # writes limits.json from the template

        def progress(entry):
            if "stop_reason" not in entry:
                path = os.path.join(home2, "limits.json")
                with open(path, "r", encoding="utf-8") as f:
                    limits = json.load(f)
                limits["stop"] = True
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(limits, f)

        s2 = runner.run(home2, cycles=100, seed=7, checkpoint_every=4, progress=progress)
        self.assertEqual((s2["stop_reason"], s2["cycle"]), ("stop flag", 4))
        # clear_stop turns the limits switch off and leaves every other limit alone
        with open(os.path.join(home2, "limits.json"), "r", encoding="utf-8") as f:
            before = json.load(f)
        self.assertTrue(runner.clear_stop(home2))
        self.assertFalse(runner.stop_flag(home2))
        with open(os.path.join(home2, "limits.json"), "r", encoding="utf-8") as f:
            after = json.load(f)
        self.assertFalse(after["stop"])
        self.assertEqual(before["allowed_actions"], after["allowed_actions"])
        self.assertEqual(before["habits"], after["habits"])

    # --- saved along the way, resume, checkpoints ---
    def test_resume_continues_from_the_saved_state(self):
        home = self.make_home()
        s1 = runner.run(home, cycles=40, seed=7)
        self.assertEqual((s1["cycles"], s1["cycle"], s1["stop_reason"]), (40, 40, "cycles done"))
        self.assertEqual(s1["start_cycle"], 0)
        s2 = runner.run(home, cycles=25, seed=7)
        self.assertEqual((s2["cycles"], s2["cycle"], s2["start_cycle"]), (25, 65, 40))
        self.assertEqual(sum(1 for _ in Being(home).store.log_lines()), 65)
        self.assertEqual(Being(home).state["cycle"], 65)
        sessions = self.read_jsonl(os.path.join(home, runner.SESSION_LOG))
        self.assertEqual([x["cycle"] for x in sessions], [40, 65])
        self.assertEqual([x["start_cycle"] for x in sessions], [0, 40])
        self.assertEqual([x["cycles"] for x in sessions], [40, 25])
        # a stopped run can be renewed: clear the flag, run again, life goes on
        runner.request_stop(home)
        self.assertEqual(runner.run(home, cycles=5, seed=7)["cycles"], 0)
        self.assertTrue(runner.clear_stop(home))
        s3 = runner.run(home, cycles=5, seed=7)
        self.assertEqual((s3["cycle"], s3["start_cycle"]), (70, 65))
        self.assertEqual(len(self.read_jsonl(os.path.join(home, runner.SESSION_LOG))), 4)

    def test_checkpoints_and_status(self):
        home = self.make_home()
        s = runner.run(home, cycles=30, seed=7, checkpoint_every=10)
        cps = self.read_jsonl(os.path.join(home, runner.CHECKPOINT_LOG))
        self.assertEqual([c["cycle"] for c in cps], [10, 20, 30])
        self.assertEqual([c["session_cycles"] for c in cps], [10, 20, 30])
        self.assertEqual(s["checkpoints"], 3)
        for c in cps:
            self.assertGreater(c["state_bytes"], 0)
            self.assertGreater(c["cycles_per_second"], 0)
        # the state file on disk is always the last saved state (saved every cycle)
        self.assertEqual(Being(home).state["cycle"], 30)
        self.assertFalse(runner.stop_flag(home))
        st = runner.status(home)
        self.assertEqual(st["cycle"], 30)
        self.assertEqual(st["sessions"], 1)
        self.assertEqual(st["checkpoints"], 3)
        self.assertEqual(st["last_session"]["stop_reason"], "cycles done")
        self.assertGreater(st["memories"], 0)
        self.assertGreater(st["state_bytes"], 0)
        text = runner.format_status(st)
        self.assertIn("cycle 30", text)
        self.assertIn("stop flag: off", text)
        self.assertIn("sessions 1, checkpoints 3", text)
        self.assertIn("cycles done", text)
        self.assertIn("language model: off (template words)", text)
        # status of a home that never ran says so, and makes no files
        empty = self.make_home()
        st0 = runner.status(empty)
        self.assertIsNone(st0["cycle"])
        self.assertIn("no saved state yet", runner.format_status(st0))
        self.assertIn("language model: off", runner.format_status(st0))
        self.assertEqual(os.listdir(empty), [])

    def test_status_shows_the_language_model_state(self):
        home = self.make_home()
        runner.run(home, cycles=1, seed=7)
        st = runner.status(home)
        self.assertFalse(st["llm"]["enabled"])
        self.assertIn("language model: off (template words)", runner.format_status(st))
        # turn the model on with no endpoint: the failed call falls back to template
        lpath = os.path.join(home, "limits.json")
        with open(lpath, "r", encoding="utf-8") as f:
            limits = json.load(f)
        limits["llm"].update({"enabled": True, "endpoint": "", "model": "llama3.2:3b",
                              "places": ["narrator", "chat"]})
        with open(lpath, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)
        runner.run(home, cycles=1, seed=7)
        st = runner.status(home)
        self.assertTrue(st["llm"]["enabled"])
        self.assertEqual(st["llm"]["model"], "llama3.2:3b")
        self.assertEqual(st["llm"]["calls"].get("fallback"), 1)
        text = runner.format_status(st)
        self.assertIn("language model: on (llama3.2:3b)", text)
        self.assertIn("fallback 1", text)

    def test_time_limit(self):
        home = self.make_home()
        t0 = time.time()
        s = runner.run(home, hours=0.0001, seed=7, checkpoint_every=1000)   # 0.36 s
        elapsed = time.time() - t0
        self.assertEqual(s["stop_reason"], "time up")
        self.assertGreater(s["cycles"], 0)
        self.assertLess(s["cycles"], 1000)
        self.assertGreaterEqual(elapsed, 0.36)
        self.assertGreaterEqual(s["seconds"], 0.36)
        self.assertEqual(s["cycle"], s["cycles"])
        self.assertEqual(len(Being(home).store.log_lines()), s["cycles"])
        self.assertFalse(os.path.exists(os.path.join(home, runner.CHECKPOINT_LOG)))
        # cycles wins when both limits are given
        home2 = self.make_home()
        s2 = runner.run(home2, cycles=5, hours=1.0, seed=7)
        self.assertEqual((s2["stop_reason"], s2["cycles"], s2["cycle"]), ("cycles done", 5, 5))

    # --- background run (the Colab shape) ---
    def test_background_start_wait_and_request_stop(self):
        home = self.make_home()
        t = runner.start(home, cycles=None, hours=None, seed=7,
                         checkpoint_every=5, progress=None)
        self.addCleanup(lambda: (runner.request_stop(home), t.join(20)))
        self.assertIs(runner.start(home, progress=None), t)      # one runner per home
        self.assertTrue(runner.is_running(home))
        deadline = time.time() + 30
        while time.time() < deadline and (runner.status(home)["cycle"] or 0) < 30:
            time.sleep(0.02)
        self.assertGreaterEqual(runner.status(home)["cycle"], 30)
        self.assertTrue(runner.request_stop(home))
        t.join(20)
        self.assertFalse(t.is_alive())
        self.assertNotIn("error", t.result)
        s = t.result["summary"]
        self.assertEqual(s["stop_reason"], "stop flag")
        self.assertGreaterEqual(s["cycles"], 30)
        self.assertEqual(s["cycle"], Being(home).state["cycle"])
        self.assertEqual(Being(home).state["cycle"], s["cycle"])
        self.assertFalse(runner.is_running(home))
        # the runner is alive again after the flag is cleared
        self.assertTrue(runner.clear_stop(home))
        t2 = runner.start(home, cycles=3, progress=None)
        self.addCleanup(lambda: t2.join(20))
        t2.join(20)
        self.assertEqual(t2.result["summary"]["start_cycle"], s["cycle"])
        self.assertEqual(t2.result["summary"]["cycle"], s["cycle"] + 3)

    # --- logs stay bounded (state file stays small over hours) ---
    def test_reflect_log_keeps_last_100_rows(self):
        home = self.make_home()
        b = Being(home, seed=7)
        st = b.state
        for i in range(105):
            st["cycle"] = i
            b.reflect()
            self.assertLessEqual(len(st["reflect_log"]), 100)
        self.assertEqual(len(st["reflect_log"]), 100)
        self.assertEqual([e["cycle"] for e in st["reflect_log"]], list(range(5, 105)))

    def test_self_mod_log_keeps_last_100_rows(self):
        home = self.make_home()
        b = Being(home, seed=7)
        st = b.state
        for i in range(105):
            st["cycle"] = i
            st["proposals"] = [{"target": "trait", "name": "creativity", "delta": 0.01,
                                "evidence": i, "status": "pending"}]
            used, done = memory.apply_proposals(st, {"blocked_self_mods": []})
            self.assertEqual(len(done), 1)
            self.assertLessEqual(len(st["self_mod_log"]), 100)
        self.assertEqual(len(st["self_mod_log"]), 100)
        self.assertEqual([m["cycle"] for m in st["self_mod_log"]], list(range(5, 105)))
        self.assertTrue(any(m["status"] == "applied" for m in st["self_mod_log"]))

    def test_long_run_state_stays_small(self):
        home = self.make_home()
        s = runner.run(home, cycles=250, seed=7, checkpoint_every=100)
        st = Being(home).state
        self.assertEqual(s["cycle"], 250)
        self.assertGreater(st["sleeps"], 0)
        self.assertLessEqual(len(st["reflect_log"]), 100)
        self.assertLessEqual(len(st["self_mod_log"]), 100)
        self.assertLessEqual(len(st["episodic"]), 500)
        self.assertLess(s["state_bytes"], 200000)

    # --- the Colab notebook: valid, code cells compile ---
    def test_colab_notebook_cells_compile(self):
        path = os.path.join(FILES_DIR, "Digital_Being_Colab.ipynb")
        self.assertTrue(os.path.exists(path))
        with open(path, "r", encoding="utf-8") as f:
            nb = json.load(f)
        self.assertEqual(nb["nbformat"], 4)
        code = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
        self.assertGreaterEqual(len(code), 4)
        for src in code:
            # a saved Colab run can hold shell lines like "!ollama ps"
            py = "\n".join("" if line.lstrip().startswith("!") else line
                          for line in src.splitlines())
            compile(py, "Digital_Being_Colab.ipynb", "exec")
        joined = "\n".join(code)
        self.assertIn("https://github.com/adyantankun/digital-being.git", joined)
        self.assertIn("runner.start", joined)
        self.assertIn("runner.request_stop", joined)
        self.assertIn("runner.status", joined)
        # the optional language-model cell installs Ollama and writes the
        # endpoint, model and enabled flag into his home limits.json
        self.assertIn("ollama", joined)
        self.assertIn("http://127.0.0.1:11434/api/generate", joined)
        self.assertIn('llm.update({"enabled": True', joined)
        # the model is loaded before the start cell and kept loaded
        self.assertIn('"keep_alive": -1', joined)
        # every runner call in the talk/status/stop cells must use the Drive home
        for src in code[2:]:
            for line in src.splitlines():
                if "runner." in line and "from being import" not in line:
                    self.assertIn("HOME", line, line)


if __name__ == "__main__":
    unittest.main()
