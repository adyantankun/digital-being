"""Step 4 checks: deepen Memory and Self (self-summary built only from records,
richer reflection, sleep consolidation).

Run from the files/ folder:
    python -m unittest being.tests.test_step4 -v
"""
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FILES_DIR = os.path.dirname(os.path.dirname(HERE))
if FILES_DIR not in sys.path:
    sys.path.insert(0, FILES_DIR)

from being import memory, narrator, reflect  # noqa: E402
from being.loop import Being, new_state  # noqa: E402


class Step4Test(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed), home

    # --- self-summary: 3 sentences, records only, source tag and evidence ---
    def test_self_summary_three_sentences_from_records(self):
        b, _ = self.make()
        st = b.state
        b.act("explore", "task_A")
        for _ in range(3):
            b.act("solve", "task_A")
        b.user_message("hello")
        b.tick()
        st["cycle"] = 20
        b.reflect()
        b.sleep_once()

        summary = st["self_summary"]
        self.assertEqual(len(summary), 3)
        for s in summary:
            self.assertEqual(s["source"], "summary")
            self.assertAlmostEqual(s["confidence"], 0.5, places=6)
            self.assertTrue(s["text"])
            self.assertIsInstance(s["evidence"], list)

        ids = {e["id"] for e in st["episodic"]}
        self.assertTrue(summary[0]["evidence"])
        self.assertTrue(set(summary[0]["evidence"]) <= ids)
        self.assertIn("My diary has", summary[0]["text"])
        self.assertIn("own_action", summary[0]["text"])
        self.assertIn("user_message", summary[0]["text"])

        rule = [r for r in st["semantic"] if r["rule"] == "solve task_A leads to success"][0]
        self.assertIn(rule["rule"], summary[1]["text"])
        self.assertTrue(set(summary[1]["evidence"]) <= set(rule["source_events"]))

        mod = [m for m in st["self_mod_log"] if m["status"] == "applied"][-1]
        self.assertEqual(summary[2]["evidence"], [mod["evidence"]])
        self.assertIn(mod["evidence"], ids)
        self.assertIn("self-changes", summary[2]["text"])
        self.assertIn("%s %s" % (mod["target"], mod["name"]), summary[2]["text"])

        # reading the records does not edit them; the summary is stable
        n_eps, n_rules, n_mods = len(st["episodic"]), len(st["semantic"]), len(st["self_mod_log"])
        self.assertEqual(memory.self_summary(st), summary)
        self.assertEqual(len(st["episodic"]), n_eps)
        self.assertEqual(len(st["semantic"]), n_rules)
        self.assertEqual(len(st["self_mod_log"]), n_mods)

        text = narrator.self_summary_line(st)
        self.assertIn("source summary", text)
        self.assertIn("confidence 0.50", text)
        self.assertIn("My diary has", text)
        with self.assertRaises(ValueError):
            narrator.guard("I feel good. My self-summary is ready.")

    def test_self_summary_on_empty_records(self):
        st = new_state()
        summary = memory.self_summary(st)
        self.assertEqual(len(summary), 3)
        self.assertIn("no events yet", summary[0]["text"])
        self.assertIn("no rules yet", summary[1]["text"])
        self.assertIn("no self-change yet", summary[2]["text"])
        for s in summary:
            self.assertEqual(s["evidence"], [])
            self.assertEqual(s["source"], "summary")

    # --- a summary never becomes a fact and never overwrites a known rule ---
    def test_summary_never_promotes_detail_to_fact(self):
        st = new_state()
        memory.add_episode(st, "explore task_A: seen", ["explore", "task_A", "seen"], affect=0.4)
        memory.self_summary(st)
        self.assertEqual(st["semantic"], [])                 # a summary adds no rule

        r = memory.add_rule(st, "solve task_A leads to success", 0.9, 3, [1],
                            source="summary")
        self.assertEqual(r["source"], "summary")
        self.assertLessEqual(r["confidence"], 0.5)           # capped at 0.5
        self.assertIn("confidence 0.50", memory.self_summary(st)[1]["text"])

        own = memory.add_rule(st, "solve task_A leads to success", 0.6, 3, [1, 2, 3],
                              source="statistics")
        self.assertEqual(own["source"], "statistics")
        again = memory.add_rule(st, "solve task_A leads to success", 0.9, 9, [4],
                                source="summary")
        self.assertEqual(again["source"], "statistics")      # source stays
        self.assertAlmostEqual(again["confidence"], 0.6, places=3)   # not raised, not lowered

    def test_summary_survives_restart_and_old_state_upgrade(self):
        b, home = self.make()
        for _ in range(3):
            b.tick()
        b.sleep_once()
        saved = b.state["self_summary"]
        self.assertEqual(len(saved), 3)
        b.store.save(b.state)
        b2 = Being(home, seed=99)
        self.assertEqual(b2.state["self_summary"], saved)
        self.assertEqual(b2.state["self_summary"][0]["source"], "summary")

        home2 = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home2, True)
        b3 = Being(home2)
        del b3.state["self_summary"]
        del b3.state["sleep_log"]
        b3.store.save(b3.state)
        b4 = Being(home2)
        self.assertEqual(b4.state["self_summary"], [])
        self.assertEqual(b4.state["sleep_log"], [])

    # --- richer reflection: source-weighted mean, pattern and evidence ids ---
    def test_reflection_weights_mean_by_source_and_reads_pattern(self):
        st = new_state()
        st["cycle"] = 20
        st["drives"]["curiosity"]["x"] = 0.60
        st["drives"]["social"]["x"] = 0.60
        for i in range(4):
            memory.add_episode(st, "user said: hard %d" % i, ["user", "social"],
                               source="user_message", confidence=0.7, affect=-0.4)
        for i in range(2):
            memory.add_episode(st, "explore task_A: seen", ["explore", "task_A", "seen"],
                               source="own_action", confidence=1.0, affect=0.5)
        recent = st["episodic"]
        unweighted = sum(m["valence"] for m in recent) / float(len(recent))
        self.assertLess(unweighted, -0.05)                    # a plain mean is a bad day

        text, entry = reflect.run(st)
        expect = (4 * 0.7 * -0.4 + 2 * 1.0 * 0.5) / (4 * 0.7 + 2 * 1.0)
        self.assertAlmostEqual(entry["pattern"]["mean"], round(expect, 4), places=4)
        self.assertGreater(entry["pattern"]["mean"], -0.05)  # weak sources move it less
        self.assertLess(entry["pattern"]["mean"], 0.05)
        self.assertEqual(entry["status"], "none")            # mixed day, nothing unmet
        self.assertEqual(entry["pattern"]["good"], 2)
        self.assertEqual(entry["pattern"]["bad"], 4)
        self.assertEqual(entry["pattern"]["mixed"], 0)
        self.assertEqual(entry["pattern"]["top_action"], "explore")
        self.assertEqual(entry["pattern"]["sources"], {"user_message": 4, "own_action": 2})
        self.assertEqual(entry["pattern"]["rules"], 0)
        self.assertEqual(entry["evidence_ids"], [m["id"] for m in recent[-5:]])
        self.assertEqual(entry["evidence"], recent[-1]["id"])
        self.assertIn("I notice the days are mixed", text)
        self.assertIn("2 good, 4 bad", text)
        self.assertIn("I chose explore most often", text)
        self.assertIn("0 notebook rules", text)
        self.assertIn("No change", text)

    def test_reflection_uses_rules_and_queues_one_request(self):
        st = new_state()
        st["cycle"] = 20
        for i in range(4):
            memory.add_episode(st, "solve task_A: failure", ["solve", "task_A", "failure"],
                               affect=-0.4)
        memory.add_rule(st, "solve task_A leads to success", 0.6, 3, [1, 2, 3])
        text, entry = reflect.run(st)
        self.assertEqual(entry["status"], "pending")
        self.assertEqual(entry["target"], "param")
        self.assertEqual(entry["name"], "stress_sensitivity")
        self.assertEqual(entry["pattern"]["rules"], 1)
        self.assertEqual(entry["pattern"]["top_action"], "solve")
        self.assertEqual(entry["pattern"]["bad"], 4)
        self.assertIn("1 notebook rules", text)
        self.assertIn("next sleep", text)
        self.assertEqual(len(st["proposals"]), 1)            # at most one request
        self.assertLessEqual(abs(entry["delta"]), 0.02 + 1e-9)
        ids = {m["id"] for m in st["episodic"]}
        self.assertTrue(set(entry["evidence_ids"]) <= ids)
        self.assertEqual(entry["evidence_ids"][-1], entry["evidence"])

    # --- sleep consolidation: rule, replay, fade, sleep log, summary refresh ---
    def test_sleep_consolidation_rule_fade_replay_summary(self):
        b, _ = self.make()
        st = b.state
        b.act("explore", "task_A")
        for _ in range(3):
            b.act("solve", "task_A")
        for i in range(6):
            memory.add_episode(st, "salient %d" % i, ["world", "note"],
                               source="world", affect=0.5)
        weak = memory.add_episode(st, "quiet event", ["quiet"], source="world", affect=0.0)
        weak["strength"] = 0.19

        res = b.sleep_once()
        self.assertGreaterEqual(res["rules"], 1)
        rule = [r for r in st["semantic"] if r["rule"] == "solve task_A leads to success"][0]
        self.assertEqual(rule["source"], "statistics")
        self.assertGreaterEqual(rule["confidence"], 0.6)

        kept_ids = [e["id"] for e in st["episodic"]]
        self.assertNotIn(weak["id"], kept_ids)               # weak memory faded and dropped
        self.assertEqual(res["replayed"], 5)
        self.assertEqual(len(res["replayed_ids"]), 5)
        self.assertTrue(set(res["replayed_ids"]) <= set(kept_ids))
        self.assertTrue(any(e["strength"] > 1.0 for e in st["episodic"]))

        log = st["sleep_log"][-1]
        self.assertEqual(log["sleep"], 1)
        self.assertEqual(log["cycle"], st["cycle"])
        self.assertEqual(log["rules"], res["rules"])
        self.assertEqual(log["replayed"], 5)
        self.assertEqual(log["dropped"], 1)
        self.assertEqual(log["kept"], len(st["episodic"]))

        # sleep refreshes the summary so it names the new rule
        self.assertEqual(res["summary_lines"], 3)
        self.assertEqual(st["self_summary"], memory.self_summary(st))
        self.assertIn("solve task_A leads to success", st["self_summary"][1]["text"])
        self.assertIn("My diary has %d events" % len(st["episodic"]),
                      st["self_summary"][0]["text"])

    def test_sleep_summary_sees_new_self_change(self):
        b, _ = self.make()
        st = b.state
        ep = memory.add_episode(st, "explore task_A: seen", ["explore", "task_A", "seen"],
                                affect=0.4)
        reflect.request(st, "trait", "creativity", 0.01, ep["id"])
        memory.refresh_summary(st)
        self.assertIn("no self-change yet", st["self_summary"][2]["text"])

        b.sleep_once()
        self.assertEqual(st["self_mod_log"][-1]["status"], "applied")
        line = st["self_summary"][2]
        self.assertIn("self-changes", line["text"])
        self.assertIn("trait creativity", line["text"])
        self.assertEqual(line["evidence"], [ep["id"]])
        self.assertIn(ep["id"], [e["id"] for e in st["episodic"]])


if __name__ == "__main__":
    unittest.main()
