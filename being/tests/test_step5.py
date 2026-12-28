"""Step 5 checks: deepen the Social (user model, asking only when unsure,
fading help, short conversations saved as one diary line).

Run from the files/ folder:
    python -m unittest being.tests.test_step5 -v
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

from being import goals, memory, mind, narrator, social  # noqa: E402
from being.loop import Being, new_state  # noqa: E402


class Step5Test(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed), home

    def _stats(self, state, task_ids, tries, success):
        recent = ([1.0 if i < success else 0.0 for i in range(min(tries, 12))])
        for t in task_ids:
            state["stats"][t] = {"tries": tries, "success": success, "recent": recent}
            state["seen"][t] = 30          # known tasks: explore does not win by novelty
        return state

    # --- user model: a guess about the user, tested across two tasks ---
    def test_user_model_guess_tested_across_tasks(self):
        st = new_state()
        b = social.note_user_tip(st, "task_A")
        for k in ("claim", "confidence", "task", "source"):
            self.assertIn(k, b)
        self.assertEqual(b["claim"], social.CLAIM_HELP)
        self.assertEqual(b["task"], "task_A")
        self.assertEqual(b["source"], "user_message")
        self.assertAlmostEqual(b["confidence"], 0.5, places=6)

        # correct in 1 task: +0.1, max 0.6 -> still a guess (below 0.7)
        self.assertIsNotNone(social.test_belief(st, "task_A", True))
        self.assertAlmostEqual(b["confidence"], 0.6, places=6)
        self.assertLess(b["confidence"], 0.7)
        self.assertEqual(b["tested"], ["task_A"])

        # the same task again does not raise it
        social.note_user_tip(st, "task_A")
        social.test_belief(st, "task_A", True)
        self.assertAlmostEqual(b["confidence"], 0.6, places=6)

        # correct in a second, different task: +0.1, max 0.7
        social.note_user_tip(st, "task_B")
        social.test_belief(st, "task_B", True)
        self.assertAlmostEqual(b["confidence"], 0.7, places=6)
        self.assertEqual(b["tested"], ["task_A", "task_B"])

        # a wrong guess gets lower, not higher
        social.note_user_tip(st, "task_C")
        social.test_belief(st, "task_C", False)
        self.assertAlmostEqual(b["confidence"], 0.6, places=6)
        self.assertEqual(b["wrong"], 1)
        # a belief never becomes a fact: no notebook rule is written
        self.assertEqual(st["semantic"], [])
        self.assertEqual(len(st["user_model"]), 1)

        # it survives a restart
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        b1 = Being(home)
        social.note_user_tip(b1.state, "task_A")
        social.test_belief(b1.state, "task_A", True)
        b1.store.save(b1.state)
        b2 = Being(home)
        self.assertEqual(b2.state["user_model"][0]["confidence"], 0.6)
        self.assertEqual(b2.state["user_model"][0]["task"], "task_A")

    def test_user_tip_from_a_message_is_tested_by_a_solve(self):
        b, _ = self.make()
        b.user_message("please look at task A")
        b._senses()
        belief = social.find_belief(b.state)
        self.assertIsNotNone(belief)
        self.assertEqual(belief["task"], "task_A")
        self.assertAlmostEqual(belief["confidence"], 0.5, places=6)

        r = b.act("solve", "task_A")
        self.assertEqual(r["outcome"], "success")
        self.assertAlmostEqual(belief["confidence"], 0.6, places=6)

        # a message without a task name makes no guess
        b2, _ = self.make()
        b2.user_message("hello there")
        b2._senses()
        self.assertIsNone(social.find_belief(b2.state))

        # a reply with no task name counts for the task the being asked about
        b3, _ = self.make()
        b3.state["work"]["ask_task"] = "task_B"
        b3.user_message("try again")
        b3._senses()
        self.assertEqual(social.find_belief(b3.state)["pending"], "task_B")
        self.assertIsNone(b3.state["work"]["ask_task"])

    # --- social referencing: ask only when unsure ---
    def test_asks_when_unsure_and_not_when_sure(self):
        b, _ = self.make()
        ids = b.world.task_ids()

        st = self._stats(new_state(), ids, tries=3, success=0)   # uncertainty 1.0
        st["cycle"] = 20
        st["last_ask"] = -10
        st["drives"]["social"]["x"] = 0.20
        self.assertAlmostEqual(social.uncertainty(st, "task_A"), 1.0, places=6)
        cands = goals.generate(st, b.world)
        ask = [c for c in cands if c["action"] == "ask"][0]
        self.assertEqual(ask["feasibility"], 0.8)
        self.assertEqual(ask["about"], "task_A")
        chosen, _, _ = goals.select(st, cands)
        self.assertEqual(chosen["action"], "ask")
        self.assertEqual(chosen["about"], "task_A")

        # sure: 7 wins in 9 tries -> uncertainty 0.3 -> acts alone
        st2 = self._stats(new_state(), ids, tries=9, success=7)
        st2["cycle"] = 20
        st2["last_ask"] = -10
        st2["drives"]["social"]["x"] = 0.20
        self.assertAlmostEqual(social.uncertainty(st2, "task_A"), 0.3, places=6)
        cands2 = goals.generate(st2, b.world)
        ask2 = [c for c in cands2 if c["action"] == "ask"][0]
        self.assertEqual(ask2["feasibility"], 0.0)
        self.assertIsNone(ask2["about"])
        chosen2, _, _ = goals.select(st2, cands2)
        self.assertNotEqual(chosen2["action"], "ask")

        # one ask per 10 cycles, even when unsure
        st3 = self._stats(new_state(), ids, tries=3, success=0)
        st3["cycle"] = 20
        st3["last_ask"] = 15
        st3["drives"]["social"]["x"] = 0.20
        ask3 = [c for c in goals.generate(st3, b.world) if c["action"] == "ask"][0]
        self.assertEqual(ask3["feasibility"], 0.0)

    def test_habit_rule_or_faded_help_stops_the_question(self):
        b, _ = self.make()
        ids = b.world.task_ids()

        def unsure_only(covered):
            st = self._stats(new_state(), ids, tries=9, success=7)
            st["stats"][covered] = {"tries": 3, "success": 0, "recent": [0.0] * 3}
            st["cycle"] = 20
            st["last_ask"] = -10
            st["drives"]["social"]["x"] = 0.20
            return st

        # a habit covers task_A: no question about it
        st = unsure_only("task_A")
        for _ in range(3):
            mind.learn_habit(st, "solve", "task_A", True)
        self.assertIsNotNone(mind.best_habit(st, "task_A"))
        ask = [c for c in goals.generate(st, b.world) if c["action"] == "ask"][0]
        self.assertEqual(ask["feasibility"], 0.0)

        # a notebook rule covers task_A: no question about it
        st2 = unsure_only("task_A")
        memory.add_rule(st2, "solve task_A leads to success", 0.6, 3, [1, 2, 3])
        ask2 = [c for c in goals.generate(st2, b.world) if c["action"] == "ask"][0]
        self.assertEqual(ask2["feasibility"], 0.0)

        # help is faded for task_A: no question about it
        st3 = unsure_only("task_A")
        h = social.help_state(st3, "task_A")
        h["offered"] = False
        ask3 = [c for c in goals.generate(st3, b.world) if c["action"] == "ask"][0]
        self.assertEqual(ask3["feasibility"], 0.0)

        # an ask records the task it asked about and the cycle
        r = b.act("ask", goal_id="ask", about="task_B")
        self.assertEqual(r["outcome"], "waiting for user")
        self.assertEqual(r["about"], "task_B")
        self.assertEqual(b.state["work"]["ask_task"], "task_B")
        self.assertEqual(b.state["last_ask"], b.state["cycle"])
        self.assertIn("task_B", b.state["episodic"][-1]["tags"])

    # --- fading help: 2 solo successes turn it off, 2 failures bring it back ---
    def test_help_is_accepted_only_when_unsure_then_fades(self):
        b, _ = self.make()
        st = b.state
        self.assertTrue(social.help_offered(st, "task_E"))
        r1 = b.act("solve", "task_E")            # unsure (uncertainty 1.0): helped
        self.assertTrue(r1["helped"])
        h = social.help_state(st, "task_E")
        self.assertEqual((h["solo"], h["helped"], h["level"]), (0, 1, 2))
        self.assertTrue(social.help_offered(st, "task_E"))
        self.assertIn("helped", st["episodic"][-1]["tags"])

        r2 = b.act("solve", "task_E")            # now sure: solo success 1
        self.assertFalse(r2["helped"])
        self.assertEqual(h["solo"], 1)
        self.assertTrue(social.help_offered(st, "task_E"))

        r3 = b.act("solve", "task_E")            # solo success 2: help turns off
        self.assertFalse(r3["helped"])
        self.assertEqual(h["solo"], 2)
        self.assertFalse(social.help_offered(st, "task_E"))
        self.assertEqual(h["level"], 4)          # 1 -> 2 -> 3 -> 4

    def test_two_failures_bring_help_back_by_one_step(self):
        b, _ = self.make()
        st = b.state
        st["stats"]["task_D"] = {"tries": 9, "success": 7, "recent": [1.0] * 9}
        b.act("solve", "task_D")
        b.act("solve", "task_D")
        h = social.help_state(st, "task_D")
        self.assertEqual(h["solo"], 2)
        self.assertFalse(social.help_offered(st, "task_D"))
        level_off = h["level"]
        self.assertEqual(level_off, 3)

        # make the next attempts fail: recall copies a missing answer
        os.remove(os.path.join(b.store.sandbox, "answers", "task_D.txt"))
        st["strategies"]["task_D"] = {"compute": 0.2, "recall": 0.9, "guess": 0.3}
        r1 = b.act("solve", "task_D")
        self.assertEqual(r1["outcome"], "failure")
        self.assertFalse(social.help_offered(st, "task_D"))   # one failure: not yet
        r2 = b.act("solve", "task_D")
        self.assertEqual(r2["outcome"], "failure")
        self.assertTrue(social.help_offered(st, "task_D"))    # two failures: back
        self.assertEqual(h["level"], level_off - 1)           # by 1 step
        self.assertEqual(h["fails"], 0)

    # --- a short conversation is saved as one diary line ---
    def test_short_conversation_is_one_diary_line(self):
        b, _ = self.make()
        b.user_message("hi")
        b.user_message("look at task_A")
        b.user_message("please help")
        b.tick()
        conv = [e for e in b.state["episodic"] if e["source"] == "user_message"]
        self.assertEqual(len(conv), 1)
        line = conv[0]
        self.assertEqual(line["tags"][0], "conversation")
        self.assertIn("hi", line["event"])
        self.assertIn("look at task_A", line["event"])
        self.assertIn("please help", line["event"])
        self.assertIn("I chose", line["event"])
        self.assertAlmostEqual(line["confidence"], 0.7, places=6)
        self.assertEqual(b.state["conversation"], [])

        # a second conversation adds one new line, not the old words again
        b.user_message("one more thing")
        b.tick()
        conv = [e for e in b.state["episodic"] if e["source"] == "user_message"]
        self.assertEqual(len(conv), 2)
        self.assertIn("one more thing", conv[1]["event"])
        self.assertNotIn("please help", conv[1]["event"])

        # a message before sleep is still saved as one line, with the sleep reply
        b2, _ = self.make()
        b2.state["drives"]["tiredness"]["x"] = 0.85
        b2.user_message("good night")
        self.assertEqual(b2.tick(), "sleep")
        conv2 = [e for e in b2.state["episodic"] if e["source"] == "user_message"]
        self.assertEqual(len(conv2), 1)
        self.assertIn("good night", conv2[0]["event"])
        self.assertIn("I chose sleep", conv2[0]["event"])

    def test_narrator_ask_line_is_honest(self):
        st = new_state()
        text = narrator.line(st, "ask", "ask", "waiting for user")
        self.assertIn("I am unsure, so I ask the user.", text)
        for w in narrator.BLOCKLIST:
            self.assertNotIn(w, text.lower())

    # --- old state files load after the Step 5 fields were added ---
    def test_old_state_file_is_upgraded(self):
        home = tempfile.mkdtemp(prefix="being_test_")
        self.addCleanup(shutil.rmtree, home, True)
        b = Being(home)
        del b.state["user_model"]
        del b.state["help"]
        del b.state["conversation"]
        b.state["work"].pop("ask_task", None)
        b.store.save(b.state)
        b2 = Being(home)
        self.assertEqual(b2.state["user_model"], [])
        self.assertEqual(b2.state["help"], {})
        self.assertEqual(b2.state["conversation"], [])
        self.assertIsNone(b2.state["work"]["ask_task"])


if __name__ == "__main__":
    unittest.main()
