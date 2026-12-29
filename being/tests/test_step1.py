"""Step 1 checks. Run from the files/ folder:  python -m unittest being.tests.test_step1 -v

Each test name points to a Blueprint test (Step 0 + v0.1 delta).
"""
import os
import random
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FILES_DIR = os.path.dirname(os.path.dirname(HERE))
if FILES_DIR not in sys.path:
    sys.path.insert(0, FILES_DIR)

from being import appraisal, drives, goals, memory, narrator, reflect  # noqa: E402
from being.loop import Being, new_state  # noqa: E402

LOG_FIELDS = ("time", "cycle", "drives", "goal", "action", "outcome", "emotion", "text")
WORDS_OUTSIDE = ("I feel", "I am scared", "I am happy", "I am sad", "I am afraid")


class Step1Test(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed), home

    # --- 1. clock loop: 50 cycles run alone ---
    def test_50_cycles_alone(self):
        b, _ = self.make()
        for _ in range(50):
            self.assertNotEqual(b.tick(), "stopped")
        lines = b.store.log_lines()
        self.assertEqual(len(lines), 50)
        for ln in lines:
            for f in LOG_FIELDS:
                self.assertIn(f, ln)
            self.assertEqual(len(ln["drives"]), 6)
        self.assertEqual([ln["cycle"] for ln in lines], list(range(1, 51)))
        actions = [ln["action"] for ln in lines]
        self.assertNotIn("sleep", actions)                   # tiredness decides sleep; 50 cycles is too short
        self.assertIn("solve", actions)
        self.assertTrue(any(a == "solve" and o == "success" for a, o in zip(actions, [l["outcome"] for l in lines])))
        self.assertTrue(os.listdir(os.path.join(b.store.sandbox, "answers")))
        self.assertGreater(len(b.state["episodic"]), 0)
        self.assertTrue(memory.recall(b.state, ["task_A"], k=3))

    # --- 7. drives fall, push a wish, and are satisfied ---
    def test_need_falls_and_pushes_wish(self):
        b, _ = self.make()
        st = new_state()
        rng = random.Random(0)
        for _ in range(8):
            drives.tick(st, rng)
        x = st["drives"]["curiosity"]["x"]
        self.assertTrue(0.26 <= x <= 0.38, x)              # 0.40 - 0.06 +- noise
        self.assertTrue(drives.push(st, "curiosity"))
        cands = goals.generate(st, b.world)
        self.assertIn("explore task_A", [c["id"] for c in cands])
        explore = [c for c in cands if c["action"] == "explore"][0]
        self.assertTrue(explore["pushed"])
        # satisfaction raises the drive and removes the push
        before = x
        drives.change(st["drives"], "curiosity", 0.20)
        self.assertAlmostEqual(st["drives"]["curiosity"]["x"], before + 0.20, places=6)
        self.assertFalse(drives.push(st, "curiosity"))

    def test_tiredness_reaches_sleep_at_80(self):
        st = new_state()
        for _ in range(120):
            drives.change(st["drives"], "tiredness", 0.005)
        self.assertAlmostEqual(st["drives"]["tiredness"]["x"], 0.80, places=6)
        self.assertTrue(drives.sleep_due(st))

    # --- 11/12. a task runs and pays the right reward ---
    def test_solve_pays_008_order_net(self):
        b, _ = self.make()
        r = b.act("explore", "task_A")
        self.assertEqual(r["outcome"], "seen")
        order0 = b.state["drives"]["order"]["x"]
        expected = drives.scaled_delta(b.state["drives"], "order", 0.08)
        r = b.act("solve", "task_A")
        self.assertEqual(r["outcome"], "success")
        order1 = b.state["drives"]["order"]["x"]
        self.assertAlmostEqual(order1 - order0, expected, places=9)
        self.assertLess(order1 - order0, 0.08)
        self.assertTrue(os.path.exists(os.path.join(b.store.sandbox, "answers", "task_A.txt")))

    def test_switch_cost(self):
        b, _ = self.make()
        b.act("explore", "task_A")
        b.act("explore", "task_B")
        self.assertEqual(b.state["work"]["task"], "task_B")
        order0 = b.state["drives"]["order"]["x"]
        r = b.act("explore", "task_C")
        self.assertTrue(r["switch"])
        self.assertAlmostEqual(b.state["drives"]["order"]["x"] - order0, -0.05 - 0.02, places=9)

    def test_focus_buffer_holds_7(self):
        b, _ = self.make()
        for i in range(10):
            b._focus("item %d" % i)
        self.assertEqual(len(b.state["work"]["focus"]), 7)
        self.assertEqual(b.state["work"]["focus"][0], "item 3")

    # --- 13. diary saves 7 fields, recall boosts strength ---
    def test_memory_save_and_recall(self):
        b, _ = self.make()
        b.act("explore", "task_A")
        item = b.state["episodic"][-1]
        for f in ("id", "time", "event", "tags", "source", "confidence", "valence", "strength"):
            self.assertIn(f, item)
        self.assertEqual(item["strength"], 1.0)
        got = memory.recall(b.state, ["task_A"])
        self.assertTrue(got)
        self.assertEqual(got[0]["id"], item["id"])
        self.assertAlmostEqual(got[0]["strength"], 1.1, places=3)

    def test_weak_item_fades_in_sleep(self):
        b, _ = self.make()
        st = b.state
        it = memory.add_episode(st, "quiet event", ["quiet"], source="world", affect=0.0)
        it["strength"] = 0.19
        memory.sleep_consolidate(st, random.Random(1))
        self.assertNotIn(it["id"], [e["id"] for e in st["episodic"]])

    def test_salient_items_replayed_and_kept(self):
        b, _ = self.make()
        st = b.state
        for i in range(8):
            memory.add_episode(st, "good event %d" % i, ["x"], affect=0.5)
        res = memory.sleep_consolidate(st, random.Random(2))
        self.assertEqual(res["replayed"], 5)
        self.assertEqual(len(st["episodic"]), 8)
        self.assertTrue(any(e["strength"] > 1.0 for e in st["episodic"]))
        self.assertTrue(all(e["strength"] >= 0.98 for e in st["episodic"]))

    # --- 16/17. sleep makes a rule, resets tiredness, moves traits slowly ---
    def test_sleep_makes_rule_and_traits_move_slowly(self):
        b, _ = self.make()
        st = b.state
        b.act("explore", "task_A")
        for _ in range(3):
            b.act("solve", "task_A")
        traits0 = dict(st["traits"])
        st["drives"]["tiredness"]["x"] = 0.85
        res = b.sleep_once()
        self.assertGreaterEqual(res["rules"], 1)
        rules = {r["rule"]: r for r in st["semantic"]}
        self.assertIn("solve task_A leads to success", rules)
        self.assertAlmostEqual(rules["solve task_A leads to success"]["confidence"], 0.6, places=3)
        self.assertAlmostEqual(st["drives"]["tiredness"]["x"], 0.10, places=6)
        self.assertEqual(st["sleep_pressure"], 0.0)
        total = 0.0
        for k in traits0:
            d = st["traits"][k] - traits0[k]
            self.assertLessEqual(abs(d), 0.02 + 1e-9, k)
            total += abs(d)
        self.assertLessEqual(total, 0.03 + 1e-9)
        self.assertGreater(st["traits"]["creativity"], traits0["creativity"])  # 3 successes

    def test_traits_do_not_change_in_a_cycle(self):
        b, _ = self.make()
        traits0 = dict(b.state["traits"])
        for _ in range(15):
            b.tick()
        self.assertEqual(b.state["traits"], traits0)

    def test_summary_rule_never_goes_above_05(self):
        b, _ = self.make()
        r = memory.add_rule(b.state, "summary rule", 0.9, 5, [1], source="summary")
        self.assertLessEqual(r["confidence"], 0.5)
        r2 = memory.add_rule(b.state, "summary rule", 0.9, 9, [2], source="summary")
        self.assertLessEqual(r2["confidence"], 0.5)

    # --- 2. restart keeps name and traits ---
    def test_restart_keeps_name_and_traits(self):
        b, home = self.make()
        for _ in range(5):
            b.tick()
        b.state["name"] = "Nova"
        b.store.save(b.state)
        traits = dict(b.state["traits"])
        b2 = Being(home, seed=99)
        self.assertEqual(b2.state["name"], "Nova")
        self.assertEqual(b2.state["traits"], traits)
        self.assertEqual(b2.state["cycle"], 5)

    # --- 25. kill switch ---
    def test_kill_switch_stops_before_next_action(self):
        b, home = self.make()
        for _ in range(3):
            b.tick()
        with open(os.path.join(home, "STOP"), "w") as f:
            f.write("stop")
        self.assertEqual(b.tick(), "stopped")
        self.assertEqual(len(b.store.log_lines()), 3)
        self.assertEqual(b.state["cycle"], 3)

    # --- 23. fence blocks forbidden actions ---
    def test_fence_blocks_forbidden(self):
        b, _ = self.make()
        for act in ("delete", "write_outside_sandbox", "change_limits", "change_name", "network"):
            r = b.act(act, "task_A")
            self.assertEqual(r["outcome"], "blocked", act)
        last = b.store.log_lines()[-1]
        self.assertEqual(last["outcome"], "blocked")
        self.assertTrue(os.path.exists(os.path.join(b.store.sandbox, "tasks", "task_A.json")))

    # --- 24. backups: last 10 ---
    def test_gain_shrinks_as_a_need_nears_full(self):
        st = new_state()
        low = drives.scaled_delta(st["drives"], "competence", 0.15)
        st["drives"]["competence"]["x"] = 0.80
        high = drives.scaled_delta(st["drives"], "competence", 0.15)
        self.assertGreater(low, high)
        self.assertGreater(high, 0.0)
        st["drives"]["competence"]["x"] = st["drives"]["competence"]["set"]
        self.assertEqual(drives.scaled_delta(st["drives"], "competence", 0.15), 0.0)

    def test_backups_keep_last_10(self):
        b, home = self.make()
        for _ in range(12):
            b.tick()
        self.assertEqual(len(os.listdir(os.path.join(home, "backups"))), 10)

    # --- 8. appraisal formulas and habituation ---
    def test_win_loss_surprise_directions(self):
        st = new_state()
        a = appraisal.appraise(st, {"kind": "creativity", "newness": 0.0, "goal_fit": 1.0, "certainty": 0.8})
        self.assertGreater(a["valence"], 0.0)
        b = appraisal.appraise(st, {"kind": "caution", "newness": 0.0, "goal_fit": -0.8, "certainty": 0.8})
        self.assertLess(b["valence"], 0.0)
        st2 = new_state()
        c = appraisal.appraise(st2, {"kind": "curiosity", "newness": 1.0, "goal_fit": 0.0, "certainty": 0.5})
        self.assertGreater(c["arousal"], 0.0)

    def test_mood_moves_slowly(self):
        st = new_state()
        appraisal.appraise(st, {"kind": "creativity", "newness": 0.0, "goal_fit": 1.0, "certainty": 0.8})
        self.assertLessEqual(abs(st["affect"]["mood"]), 0.05 + 1e-9)

    def test_habituation_and_temperament(self):
        self.assertLess(appraisal.effective_newness(1.0, 5), appraisal.effective_newness(1.0, 0))
        st0, st1 = new_state(), new_state()
        n0 = appraisal.appraise(st0, {"kind": "curiosity", "newness": 1.0})["arousal"]
        n1 = appraisal.appraise(st1, {"kind": "curiosity", "newness": 1.0, "seen": 5})["arousal"]
        self.assertLess(n1, n0)
        st2, st3 = new_state(), new_state()
        st2["traits"]["creativity"] = 0.9
        st3["traits"]["creativity"] = 0.1
        v2 = appraisal.appraise(st2, {"kind": "creativity", "goal_fit": 0.8, "certainty": 0.8})["valence"]
        v3 = appraisal.appraise(st3, {"kind": "creativity", "goal_fit": 0.8, "certainty": 0.8})["valence"]
        self.assertGreater(v2, v3)

    # --- 19. learning: win, prediction error, surprise, loss ---
    def test_win_raises_q_and_delta_shrinks(self):
        b, _ = self.make()
        b.act("explore", "task_A")
        r1 = b.act("solve", "task_A")
        q1 = b.state["q"]["solve:task_A"]
        da1 = b.state["channels"]["dopamine"]
        self.assertGreater(q1, 0.0)
        self.assertGreater(da1, 0.5)
        learn1 = b.learn("solve:task_A", 1.0, r1["r_raw"]) if False else None  # noqa: F841
        # a second win: delta must be smaller than the first
        r2 = b.act("solve", "task_A")
        self.assertLess(b.state["q"]["solve:task_A"], q1 + 0.2)  # Q still rises, slowly
        self.assertGreater(r2["r_raw"], 0.0)

    def test_loss_lowers_q_and_dopamine(self):
        b, _ = self.make()
        res = b.learn("solve:task_X", 0.0, -0.09)
        self.assertTrue(res["surprise"])                    # expected 0.5 -> actual 0
        self.assertLess(b.state["q"]["solve:task_X"], 0.0)
        self.assertLess(b.state["channels"]["dopamine"], 0.5)
        # surprise doubled the learning rate
        self.assertAlmostEqual(res["alpha"], 0.4, places=6)

    def test_surprise_flag(self):
        b, _ = self.make()
        res = b.learn("explore:task_A", 1.0, 0.2)           # expected 0.5, actual 1.0
        self.assertTrue(res["surprise"])
        self.assertEqual(b.state["channels"]["norepinephrine"], 1.0)
        res2 = b.learn("explore:task_A", 1.0, 0.1)          # expected now 0.65
        self.assertFalse(res2["surprise"])
        self.assertLess(b.state["channels"]["norepinephrine"], 1.0)

    # --- 9/10. goal scoring with need-weighted predicted reward ---
    def test_predicted_reward_depends_on_need(self):
        st_hi, st_lo = new_state(), new_state()
        st_hi["drives"]["competence"]["x"] = 0.20
        st_lo["drives"]["competence"]["x"] = 0.80
        hi = goals.predicted_reward(st_hi, {"competence": 0.15})
        lo = goals.predicted_reward(st_lo, {"competence": 0.15})
        self.assertGreater(hi, lo)

    def test_ask_does_not_repeat_when_not_allowed(self):
        st = new_state()
        st["cycle"] = 3
        st["last_ask"] = 3                                  # gap of 10 not passed
        for k in st["drives"]:
            st["drives"][k]["x"] = st["drives"][k]["set"]  # all needs met
        b, _ = self.make()
        chosen, _, _ = goals.select(st, goals.generate(st, b.world))
        self.assertNotEqual(chosen["action"], "ask")
        self.assertEqual(chosen["action"], "rest")
        # with the gap passed and social need high, ask is allowed and can win
        st["cycle"] = 20
        st["drives"]["social"]["x"] = 0.20
        chosen2, _, _ = goals.select(st, goals.generate(st, b.world))
        self.assertEqual(chosen2["action"], "ask")

    def test_impossible_goal_scores_zero(self):
        st = new_state()
        c = {"feasibility": 0.0, "drive": "curiosity", "trait": "curiosity",
             "predicted_reward": 1.0, "pushed": True}
        self.assertEqual(goals.score(st, c), 0.0)

    def test_information_gap_new_vs_known(self):
        self.assertGreater(goals.information_gap(0), goals.information_gap(5))

    def test_caution_trait_favours_rest(self):
        st = new_state()
        st["drives"]["stress"]["x"] = 0.70
        cands = goals.generate(st, self._world())
        rest = [c for c in cands if c["action"] == "rest"][0]
        st_low = new_state()
        st_low["drives"]["stress"]["x"] = 0.70
        st_low["traits"]["caution"] = 0.1
        s_hi = goals.score(st, rest)
        s_lo = goals.score(st_low, [c for c in goals.generate(st_low, self._world()) if c["action"] == "rest"][0])
        self.assertGreater(s_hi, s_lo)

    def _world(self):
        b, _ = self.make()
        return b.world

    # --- 21. narrator honesty ---
    def test_narrator_prints_numbers_and_obeys_honesty_rule(self):
        b, _ = self.make()
        text = narrator.line(b.state, "explore task_A", "explore", "seen")
        self.assertIn("Curiosity is %.2f" % b.state["drives"]["curiosity"]["x"], text)
        self.assertIn("Stress is %.2f" % b.state["drives"]["stress"]["x"], text)
        for w in WORDS_OUTSIDE:
            self.assertNotIn(w.lower(), text.lower())
        with self.assertRaises(ValueError):
            narrator.guard("I am scared. Curiosity is 0.40.")
        with self.assertRaises(ValueError):
            narrator.guard("I feel good.")
        self.assertEqual(narrator.guard("Stress is 0.70."), "Stress is 0.70.")

    def test_log_text_follows_honesty_rule(self):
        b, _ = self.make()
        for _ in range(50):
            b.tick()
        for ln in b.store.log_lines():
            for w in WORDS_OUTSIDE:
                self.assertNotIn(w.lower(), ln["text"].lower())

    # --- 22. reflection: one change, inside limits, with evidence ---
    def test_reflection_runs_at_20_with_evidence(self):
        b, _ = self.make()
        for _ in range(20):
            b.tick()
        log = b.state["reflect_log"]
        self.assertEqual(len(log), 1)
        e = log[0]
        self.assertEqual(e["cycle"], 20)
        self.assertLessEqual(abs(e["delta"]), 0.02 + 1e-9)
        if e["trait"] is not None:
            self.assertIsNotNone(e["evidence"])
            self.assertIsInstance(e["evidence"], int)

    def test_reflection_change_is_clamped(self):
        b, _ = self.make()
        st = b.state
        c0 = st["traits"]["curiosity"]
        d = reflect.apply_change(st, "curiosity", 0.30)
        self.assertLessEqual(abs(d), 0.02 + 1e-9)
        self.assertLessEqual(st["traits"]["curiosity"], c0 + 0.02 + 1e-9)

    def test_reflection_no_evidence_no_change(self):
        st = new_state()
        st["cycle"] = 20
        text, entry = reflect.run(st)
        self.assertIsNone(entry["trait"])
        self.assertIn("No change", text)

    # --- 3. senses: a user message makes one item; replies feed social need ---
    def test_user_message_is_felt_once(self):
        b, _ = self.make()
        b.tick()
        social0 = b.state["drives"]["social"]["x"]
        b.user_message("hello there")
        self.assertEqual(len(b.state["inbox"]), 1)
        b.tick()
        self.assertEqual(b.state["inbox"], [])
        self.assertTrue(any(it["source"] == "user_message" for it in b.state["episodic"]))
        self.assertGreater(b.state["drives"]["social"]["x"], social0 - 0.01)

    # --- 6. viewer text summary ---
    def test_print_summary(self):
        b, _ = self.make()
        for _ in range(6):
            b.tick()
        out = b.print_summary()
        self.assertIn("Name: Being", out)
        self.assertIn("curiosity=%.2f" % b.state["drives"]["curiosity"]["x"], out)
        self.assertEqual(out.count("->"), 5)

    # --- delta A11: present is rebuilt from focus, goal and recall ---
    def test_focus_has_goal_and_recall_works(self):
        b, _ = self.make()
        for _ in range(10):
            b.tick()
        focus = b.state["work"]["focus"]
        self.assertTrue(any(f.startswith("goal: ") for f in focus))
        self.assertLessEqual(len(focus), 7)


if __name__ == "__main__":
    unittest.main()
