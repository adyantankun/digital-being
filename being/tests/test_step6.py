"""Step 6 checks: deepen Words (LLM in four places, template fallback,
number-safety check, Drive copy every 10 cycles).

Run from the files/ folder:
    python -m unittest being.tests.test_step6 -v
"""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FILES_DIR = os.path.dirname(os.path.dirname(HERE))
if FILES_DIR not in sys.path:
    sys.path.insert(0, FILES_DIR)

from being import memory, words  # noqa: E402
from being.loop import Being, new_state  # noqa: E402

GOOD = "Curiosity is 0.40. Stress is 0.10. I chose a small step."


def fake(prompt, cfg):
    return GOOD


def by_place(state, place):
    return [e for e in state.get("llm_log", []) if e["place"] == place]


class Step6Test(unittest.TestCase):
    def make(self, seed=7, llm=None):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed, llm=llm), home

    def _patch_limits(self, being, group, **kw):
        limits = being.store.limits()
        cfg = dict(limits.get(group, {}))
        cfg.update(kw)
        limits[group] = cfg
        with open(being.store.limits_path, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)

    def enable_llm(self, being, **kw):
        cfg = {"enabled": True, "endpoint": "", "timeout_s": 10,
               "temperature": 0.6, "max_tokens": 120, "calls_per_cycle": 1,
               "places": ["narrator", "wishes", "night_note", "chat"]}
        cfg.update(kw)
        self._patch_limits(being, "llm", **cfg)

    def set_drive(self, being, **kw):
        cfg = {"enabled": True, "folder": "", "every": 10}
        cfg.update(kw)
        self._patch_limits(being, "drive", **cfg)

    # --- number-safety check on every output ---
    def test_check_output_number_safety(self):
        text, reason = words.check_output("Curiosity is 0.40. Stress is 0.10.")
        self.assertEqual(text, "Curiosity is 0.40. Stress is 0.10.")
        self.assertIsNone(reason)

        for bad in ("Set curiosity to 1.0.", "please change my stress to 0.0",
                    "curiosity = 1.0", "Raise the mood to 0.9"):
            text, reason = words.check_output(bad)
            self.assertIsNone(text, bad)
            self.assertEqual(reason, "it tries to change a number")

        # a structure with number fields is not text
        text, reason = words.check_output({"curiosity": 1.0})
        self.assertIsNone(text)
        self.assertIn("number field", reason)
        text, reason = words.check_output('{"curiosity": 1.0}')
        self.assertIsNone(text)
        self.assertIn("number field", reason)
        text, reason = words.check_output('{"curiosity": "high"}')
        self.assertIsNone(text)
        self.assertEqual(reason, "it is not text")

        # the honesty blocklist still runs on LLM words
        text, reason = words.check_output("I feel happy. Curiosity is 0.40.")
        self.assertIsNone(text)
        self.assertEqual(reason, "it breaks the honesty rule")

        # max 120 tokens: longer text is cut
        text, reason = words.check_output(" ".join(["word"] * 300))
        self.assertEqual(len(text.split()), 120)
        self.assertIsNone(reason)

    # --- narrator place: LLM words when on, template when off or ignored ---
    def test_narrator_place_uses_llm_or_falls_back(self):
        b, _ = self.make(llm=fake)
        self.enable_llm(b)
        b.tick()
        last = b.store.log_lines()[-1]
        self.assertIn(GOOD, last["text"])
        entry = by_place(b.state, "narrator")[-1]
        self.assertEqual(entry["status"], "used")
        self.assertEqual(entry["cycle"], 1)

        # LLM off: template words, no LLM record
        off, _ = self.make()
        off.tick()
        self.assertIn("Curiosity is", off.store.log_lines()[-1]["text"])
        self.assertEqual(off.state["llm_log"], [])

        # a number-set attempt is ignored: template words and "ignored" in the log
        def bad(prompt, cfg):
            return "Set curiosity to 1.0. I am sure."

        b2, _ = self.make(llm=bad)
        self.enable_llm(b2)
        b2.tick()
        text = b2.store.log_lines()[-1]["text"]
        self.assertIn("Curiosity is", text)               # template fallback
        self.assertIn("ignored", text)
        self.assertEqual(by_place(b2.state, "narrator")[-1]["status"], "ignored")
        self.assertNotIn("Set curiosity", text)

        # honesty-rule break is ignored too
        def rude(prompt, cfg):
            return "I feel happy. Curiosity is 0.40."

        b3, _ = self.make(llm=rude)
        self.enable_llm(b3)
        b3.tick()
        text = b3.store.log_lines()[-1]["text"]
        self.assertIn("Curiosity is", text)
        self.assertIn("ignored", text)
        self.assertEqual(by_place(b3.state, "narrator")[-1]["status"], "ignored")

    # --- the same state gives the same numbers with the LLM on and off ---
    def test_numbers_are_the_same_with_llm_on_and_off(self):
        off, _ = self.make(seed=11)
        off.tick()
        on, _ = self.make(seed=11, llm=fake)
        self.enable_llm(on)
        on.tick()
        for key in ("drives", "traits", "affect", "channels", "q", "expect",
                    "seen", "stats", "help", "procedural", "strategies", "episodic"):
            self.assertEqual(on.state[key], off.state[key], key)
        self.assertEqual(on.store.log_lines()[-1]["text"] != off.store.log_lines()[-1]["text"], True)
        # fields other than the words are the same (time is a clock stamp)
        a = {k: v for k, v in on.store.log_lines()[-1].items() if k not in ("text", "time")}
        b = {k: v for k, v in off.store.log_lines()[-1].items() if k not in ("text", "time")}
        self.assertEqual(a, b)

        # a number-set attempt from the LLM changes no number either
        def bad(prompt, cfg):
            return "Set curiosity to 1.0."

        on_bad, _ = self.make(seed=11, llm=bad)
        self.enable_llm(on_bad)
        on_bad.tick()
        self.assertEqual(on_bad.state["drives"], off.state["drives"])
        self.assertEqual(on_bad.state["traits"], off.state["traits"])
        self.assertEqual(on_bad.state["affect"], off.state["affect"])
        self.assertIn("ignored", on_bad.store.log_lines()[-1]["text"])

    def test_long_run_numbers_match_with_llm_on_and_off(self):
        off, _ = self.make(seed=7)
        on, _ = self.make(seed=7, llm=fake)
        self.enable_llm(on)
        for _ in range(22):                       # includes sleep, reflection, asks
            off.tick()
            on.tick()
        for key in ("cycle", "drives", "traits", "affect", "channels", "q", "expect",
                    "seen", "stats", "help", "procedural", "strategies", "semantic",
                    "counters", "unlocks", "self_mod_log", "unlock_log", "sleep_log",
                    "self_summary", "willpower", "affect_params", "work"):
            self.assertEqual(on.state[key], off.state[key], key)
        self.assertEqual(
            [(e["id"], e["event"], e["valence"], e["strength"]) for e in on.state["episodic"]],
            [(e["id"], e["event"], e["valence"], e["strength"]) for e in off.state["episodic"]])
        la, lb = on.store.log_lines(), off.store.log_lines()
        self.assertEqual(len(la), len(lb))
        for x, y in zip(la, lb):
            self.assertEqual({k: v for k, v in x.items() if k not in ("text", "time")},
                             {k: v for k, v in y.items() if k not in ("text", "time")})
        self.assertTrue(any(e["status"] == "used" for e in on.state["llm_log"]))
        self.assertEqual(off.state["llm_log"], [])

    # --- four places only, one call per cycle ---
    def test_four_places_and_one_call_budget(self):
        # 1. narrator: a plain cycle
        b, _ = self.make(llm=fake)
        self.enable_llm(b)
        b.tick()
        self.assertEqual(by_place(b.state, "narrator")[-1]["status"], "used")

        # 2. chat: a user message in the cycle; the narrator then waits
        b2, _ = self.make(llm=fake)
        self.enable_llm(b2)
        b2.user_message("hello there")
        b2.tick()
        self.assertEqual(by_place(b2.state, "chat")[-1]["status"], "used")
        self.assertEqual(by_place(b2.state, "narrator")[-1]["status"], "skipped")
        conv = [e for e in b2.state["episodic"] if e["source"] == "user_message"]
        self.assertEqual(len(conv), 1)
        self.assertIn(GOOD, conv[0]["event"])

        # 3. night note: the reflection cycle at 20; the change numbers stay
        b3, _ = self.make(llm=fake)
        self.enable_llm(b3)
        off3, _ = self.make()
        for b_ in (b3, off3):
            b_.state["cycle"] = 19
            for _ in range(3):
                memory.add_episode(b_.state, "explore task_A: seen",
                                   ["explore", "task_A", "seen"], affect=0.4)
        b3.tick()
        off3.tick()
        entry = b3.state["reflect_log"][-1]
        e0 = off3.state["reflect_log"][-1]
        self.assertEqual(entry["cycle"], 20)
        self.assertEqual(entry["text"], GOOD)
        self.assertEqual(entry["words"], "llm")
        self.assertIn("I notice", entry["template_text"])
        self.assertEqual(e0["words"], "template")
        for k in ("target", "name", "delta", "status", "evidence", "evidence_ids",
                  "pattern", "kind"):
            self.assertEqual(entry[k], e0[k], k)
        self.assertEqual(by_place(b3.state, "night_note")[-1]["status"], "used")
        self.assertIn(GOOD, b3.store.log_lines()[-1]["text"])

        # 4. wish ideas: a pushed need; the goal list and numbers stay the same
        b4, _ = self.make(llm=fake)
        self.enable_llm(b4)
        off4, _ = self.make()
        for b_ in (b4, off4):
            b_.state["drives"]["curiosity"]["x"] = 0.20
            b_.state["streaks"]["curiosity"] = 5
        goal_on = b4.tick()
        goal_off = off4.tick()
        self.assertEqual(goal_on, goal_off)
        self.assertEqual(b4.state["work"], off4.state["work"])
        self.assertEqual(by_place(b4.state, "wishes")[-1]["status"], "used")
        self.assertEqual(b4.state["wish_ideas"][-1]["idea"], GOOD)
        self.assertIn("Idea: " + GOOD, b4.store.log_lines()[-1]["text"])
        self.assertEqual(off4.state["wish_ideas"], [])
        self.assertEqual(b4.state["drives"], off4.state["drives"])

        # only the four places are allowed
        res = words.call(new_state(), {"llm": {"enabled": True}}, "other_place", "p",
                         caller=fake)
        self.assertEqual(res["status"], "rejected")
        self.assertIsNone(res["text"])
        self.assertEqual(set(words.PLACES), {"narrator", "wishes", "night_note", "chat"})

        # one call per cycle, reset on the next cycle
        st = new_state()
        st["cycle"] = 5
        limits = {"llm": {"enabled": True, "calls_per_cycle": 1,
                          "places": ["narrator", "chat"]}}
        r1 = words.call(st, limits, "narrator", "p", caller=fake)
        r2 = words.call(st, limits, "chat", "p", caller=fake)
        self.assertEqual(r1["status"], "used")
        self.assertEqual(r2["status"], "skipped")
        st["cycle"] = 6
        r3 = words.call(st, limits, "narrator", "p", caller=fake)
        self.assertEqual(r3["status"], "used")

    # --- failure paths: timeout, error, offline, off ---
    def test_fallback_on_timeout_error_and_offline(self):
        def slow(prompt, cfg):
            time.sleep(0.05)
            return GOOD

        b, _ = self.make(llm=slow)
        self.enable_llm(b, timeout_s=0.01)
        b.tick()
        entry = by_place(b.state, "narrator")[-1]
        self.assertEqual(entry["status"], "fallback")
        self.assertEqual(entry["reason"], "timeout")
        self.assertIn("Curiosity is", b.store.log_lines()[-1]["text"])

        def boom(prompt, cfg):
            raise ConnectionError("offline")

        b2, _ = self.make(llm=boom)
        self.enable_llm(b2)
        b2.tick()
        entry2 = by_place(b2.state, "narrator")[-1]
        self.assertEqual(entry2["status"], "fallback")
        self.assertIn("ConnectionError", entry2["reason"])
        self.assertIn("Curiosity is", b2.store.log_lines()[-1]["text"])

        # LLM enabled but no endpoint and no caller: no crash, template words
        b3, _ = self.make()
        self.enable_llm(b3, endpoint="")
        b3.tick()
        entry3 = by_place(b3.state, "narrator")[-1]
        self.assertEqual(entry3["status"], "fallback")
        self.assertIn("RuntimeError", entry3["reason"])
        self.assertIn("Curiosity is", b3.store.log_lines()[-1]["text"])

        # LLM off: status off, nothing logged
        st = new_state()
        r = words.call(st, {"llm": {"enabled": False}}, "narrator", "p", caller=fake)
        self.assertEqual(r["status"], "off")
        self.assertIsNone(r["text"])
        self.assertEqual(st["llm_log"], [])

    # --- the model speaks only in chat by default ---
    def test_model_speaks_only_in_chat_by_default(self):
        b, _ = self.make(llm=fake)
        limits = b.store.limits()
        self.assertEqual(limits["llm"]["places"], ["chat"])
        # an old limits.json with no places key: chat only, no error
        cfg = dict(limits["llm"])
        cfg.update({"enabled": True, "endpoint": ""})
        cfg.pop("places", None)
        limits["llm"] = cfg
        with open(b.store.limits_path, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)

        # a plain cycle: narrator uses its template
        b.tick()
        self.assertEqual(by_place(b.state, "narrator")[-1]["status"], "skipped")
        self.assertEqual(by_place(b.state, "narrator")[-1]["reason"], "place not enabled")
        self.assertIn("Curiosity is", b.store.log_lines()[-1]["text"])
        self.assertNotIn(GOOD, b.store.log_lines()[-1]["text"])

        # a message: chat gets the model words
        b.user_message("hello there")
        b.tick()
        self.assertEqual(by_place(b.state, "chat")[-1]["status"], "used")
        self.assertEqual(b.store.log_lines()[-1]["reply"], GOOD)

        # reflection cycle: night note uses its template
        b.state["cycle"] = 19
        for _ in range(3):
            memory.add_episode(b.state, "explore task_A: seen",
                               ["explore", "task_A", "seen"], affect=0.4)
        b.tick()
        self.assertEqual(by_place(b.state, "night_note")[-1]["status"], "skipped")
        self.assertEqual(b.state["reflect_log"][-1]["words"], "template")
        self.assertNotEqual(b.state["reflect_log"][-1]["text"], GOOD)

        # a pushed need: wish ideas use their template, no wish idea is saved
        b.state["drives"]["curiosity"]["x"] = 0.20
        b.state["streaks"]["curiosity"] = 5
        b.tick()
        self.assertEqual(by_place(b.state, "wishes")[-1]["status"], "skipped")
        self.assertEqual(b.state["wish_ideas"], [])

        # places set in limits decides which places call the model
        st = new_state()
        ls = {"llm": {"enabled": True, "calls_per_cycle": 2, "places": ["wishes"]}}
        self.assertEqual(words.call(st, ls, "wishes", "p", caller=fake)["status"], "used")
        self.assertEqual(words.call(st, ls, "chat", "p", caller=fake)["status"], "skipped")

    # --- the snapshot is read-only and the prompt carries the numbers ---
    def test_snapshot_is_read_only_and_prompts_read_it(self):
        b, _ = self.make()
        st = b.state
        x = st["drives"]["curiosity"]["x"]
        snap = words.snapshot(st)
        snap["drives"]["curiosity"] = 9.9
        snap["traits"]["curiosity"] = 9.9
        snap["cycle"] = 999
        self.assertAlmostEqual(st["drives"]["curiosity"]["x"], x, places=6)
        self.assertEqual(st["traits"]["curiosity"], 0.6)
        self.assertEqual(st["cycle"], 0)
        p = words.narrator_prompt(words.snapshot(st), "rest", "rest", "rested")
        self.assertIn("curiosity", p)
        self.assertIn(str(round(x, 3))[:3], p)
        self.assertIn("Do not set, change, or invent any number", p)
        self.assertIsInstance(words.wish_prompt(words.snapshot(st), ["rest"], "rest"), str)
        self.assertIsInstance(words.night_note_prompt(words.snapshot(st), "note", {}), str)
        chat = words.chat_prompt(words.snapshot(st), ["hi"], "I chose rest: rested")
        self.assertIsInstance(chat, str)

    # --- the chat prompt: plain words, no JSON, no numbers ---
    def test_chat_prompt_has_no_json_and_no_numbers(self):
        snap = words.snapshot(new_state())
        p = words.chat_prompt(snap, ["hello"], "I chose rest: rested")
        self.assertIn(words.HONESTY, p)
        self.assertIn("Never list numbers", p)
        self.assertIn("one short sentence", p)
        self.assertIn("Do not write JSON", p)
        self.assertIn("The user said: hello", p)
        self.assertFalse(any(ch.isdigit() for ch in p), p)
        self.assertNotIn("{", p)
        self.assertNotIn("}", p)
        self.assertNotIn("curiosity\":", p)

        def with_values(mood=0.0, social=0.9, tiredness=0.2, stress=0.2, curiosity=0.9):
            s = {"affect": {"mood": mood},
                 "drives": {"social": social, "tiredness": tiredness,
                            "stress": stress, "curiosity": curiosity}}
            return words._plain_state(s)

        # calm with no strong needs
        self.assertEqual(with_values(), "my mood is calm.")
        # good mood, sleepy, tense, wants company, wants something new
        self.assertEqual(with_values(mood=0.5, social=0.2, tiredness=0.8, stress=0.7,
                                     curiosity=0.2),
                         "my mood is good. I want company. I am sleepy. "
                         "I am tense. I want something new.")
        self.assertEqual(with_values(mood=-0.5), "my mood is low.")
        # the thresholds are strict: on the line it is not triggered
        self.assertEqual(with_values(mood=0.2), "my mood is calm.")
        self.assertEqual(with_values(mood=-0.1), "my mood is calm.")
        self.assertEqual(with_values(mood=0.21), "my mood is good.")
        self.assertEqual(with_values(mood=-0.11), "my mood is low.")
        self.assertEqual(with_values(social=0.5), "my mood is calm.")
        self.assertIn("I want company", with_values(social=0.49))
        self.assertEqual(with_values(tiredness=0.6), "my mood is calm.")
        self.assertIn("I am sleepy", with_values(tiredness=0.61))
        self.assertEqual(with_values(stress=0.5), "my mood is calm.")
        self.assertIn("I am tense", with_values(stress=0.51))
        self.assertEqual(with_values(curiosity=0.5), "my mood is calm.")
        self.assertIn("I want something new", with_values(curiosity=0.49))

    # --- Drive copy every 10 cycles ---
    def test_drive_saves_state_every_10_cycles(self):
        folder = tempfile.mkdtemp(prefix="being_drive_")
        self.addCleanup(shutil.rmtree, folder, True)
        b, _ = self.make()
        self.set_drive(b, folder=folder, every=10)
        for _ in range(25):
            b.tick()
        log = b.state["drive_log"]
        self.assertEqual([e["cycle"] for e in log], [10, 20])
        self.assertEqual(log[-1]["status"], "saved")
        self.assertEqual(log[-1]["path"], os.path.join(folder, "self.json"))
        with open(os.path.join(folder, "self.json"), "r", encoding="utf-8") as f:
            saved = json.load(f)
        self.assertEqual(saved["cycle"], 20)
        self.assertEqual(saved["name"], b.state["name"])
        self.assertEqual(saved["traits"], b.state["traits"])

        # nothing is copied before cycle 10
        b2, _ = self.make()
        folder2 = tempfile.mkdtemp(prefix="being_drive_")
        self.addCleanup(shutil.rmtree, folder2, True)
        self.set_drive(b2, folder=folder2)
        for _ in range(9):
            b2.tick()
        self.assertEqual(b2.state["drive_log"], [])
        self.assertFalse(os.path.exists(os.path.join(folder2, "self.json")))
        b2.tick()
        self.assertEqual([e["cycle"] for e in b2.state["drive_log"]], [10])
        self.assertTrue(os.path.exists(os.path.join(folder2, "self.json")))

    def test_drive_default_folder_disabled_and_failure(self):
        # empty folder with no Colab mount: copy goes to <home>/drive/
        b, home = self.make()
        self.set_drive(b, folder="")
        for _ in range(10):
            b.tick()
        self.assertEqual(b.state["drive_log"][-1]["status"], "saved")
        self.assertTrue(os.path.exists(os.path.join(home, "drive", "self.json")))

        # disabled: nothing is copied
        b2, home2 = self.make()
        self.set_drive(b2, enabled=False)
        for _ in range(10):
            b2.tick()
        self.assertEqual(b2.state["drive_log"], [])
        self.assertFalse(os.path.exists(os.path.join(home2, "drive")))

        # a failed copy never stops the being
        b3, home3 = self.make()
        blocker = os.path.join(home3, "not_a_folder")
        with open(blocker, "w", encoding="utf-8") as f:
            f.write("x")
        self.set_drive(b3, folder=blocker)
        for _ in range(10):
            b3.tick()
        self.assertEqual(b3.state["drive_log"][-1]["status"], "failed")
        self.assertIn("error", b3.state["drive_log"][-1])
        self.assertEqual(len(b3.store.log_lines()), 10)
        self.assertEqual(b3.state["cycle"], 10)

    # --- the real HTTP caller (local test server, no network) ---
    def test_default_caller_reads_plain_and_streamed_replies(self):
        import http.server
        import threading
        seen = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0))
                seen["body"] = json.loads(self.rfile.read(n).decode("utf-8"))
                if self.path == "/stream":
                    body = (json.dumps({"response": "Hello", "done": False}) + "\n" +
                            json.dumps({"response": " there.", "done": True}) + "\n")
                else:
                    body = json.dumps({"response": "Hello there.", "done": True})
                data = body.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        self.addCleanup(srv.server_close)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        port = srv.server_address[1]
        for path, want in (("/plain", "Hello there."), ("/stream", "Hello there."),
                           ("/api/generate", "Hello there.")):
            cfg = {"endpoint": "http://127.0.0.1:%d%s" % (port, path),
                   "model": "test-model", "timeout_s": 5, "max_tokens": 40}
            got = words.default_caller(cfg)("Say hello.", cfg)
            self.assertEqual(got, want)
            self.assertIs(seen["body"]["stream"], False)   # ask for one reply
            self.assertEqual(seen["body"]["model"], "test-model")
            self.assertEqual(seen["body"]["prompt"], "Say hello.")
            if path.endswith("/api/generate"):       # Ollama
                self.assertEqual(seen["body"]["keep_alive"], -1)
                self.assertEqual(seen["body"]["options"],
                                 {"temperature": 0.6, "num_predict": 40})
            else:
                self.assertNotIn("keep_alive", seen["body"])
                self.assertNotIn("options", seen["body"])

    # --- old state files and old limits files ---
    def test_old_state_and_limits_files_are_upgraded(self):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        b = Being(home)
        for k in ("llm_log", "llm_calls", "wish_ideas", "drive_log"):
            del b.state[k]
        b.store.save(b.state)
        b2 = Being(home)
        self.assertEqual(b2.state["llm_log"], [])
        self.assertEqual(b2.state["llm_calls"], {"cycle": -1, "count": 0})
        self.assertEqual(b2.state["wish_ideas"], [])
        self.assertEqual(b2.state["drive_log"], [])

        # an old limits file without llm/drive keys still runs on templates
        limits = b2.store.limits()
        limits.pop("llm", None)
        limits.pop("drive", None)
        with open(b2.store.limits_path, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)
        b2.tick()
        self.assertIn("Curiosity is", b2.store.log_lines()[-1]["text"])
        self.assertEqual(b2.state["drive_log"], [])


if __name__ == "__main__":
    unittest.main()
