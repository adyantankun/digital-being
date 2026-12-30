"""Phase 2 checks: message meaning, a visible reply field, and chat priority.

Run from the repo root:
    python3 -m unittest being.tests.test_phase2 -v
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from being import memory, runner, social  # noqa: E402
from being.loop import Being  # noqa: E402

GOOD = "Curiosity is 0.40. Stress is 0.10. I chose a small step."


def fake(prompt, cfg):
    return GOOD


def by_place(state, place):
    return [e for e in state.get("llm_log", []) if e["place"] == place]


class Phase2MessageTest(unittest.TestCase):
    def make(self, seed=7):
        home = tempfile.mkdtemp(prefix="being_phase2_")
        self.addCleanup(shutil.rmtree, home, True)
        b = Being(home, seed=seed)
        return b, home

    def after_words(self, text):
        b, _ = self.make(seed=7)
        b.store.save = lambda s: None
        if text is not None:
            b.user_message(text)
        b.tick()
        return b

    def test_word_meaning_handles_kind_cruel_neutral_and_negation(self):
        self.assertGreater(social.message_meaning("I love you, my boy."), 0.0)
        self.assertLess(social.message_meaning("I hate you."), 0.0)
        self.assertEqual(social.message_meaning("the task is on the table"), 0.0)
        self.assertLess(social.message_meaning("I do not love you."), 0.0)
        self.assertGreater(social.message_meaning("You are not bad."), 0.0)
        self.assertGreater(social.message_meaning("I am very happy."),
                           social.message_meaning("I am happy."))

    def test_word_meaning_phrases_apostrophes_and_mean(self):
        m = social.message_meaning
        self.assertGreater(m("you mean a lot to me"), 0.0)
        self.assertEqual(m("what do you mean?"), 0.0)
        self.assertLess(m("you are mean"), 0.0)
        self.assertGreater(m("I don\u2019t hate you"), 0.0)   # curly apostrophe
        self.assertGreater(m("I missed you"), 0.0)
        # the other kind phrase and the other words before "mean"
        self.assertGreater(m("that means a lot"), 0.0)
        self.assertGreater(m("I miss you"), 0.0)
        for cruel in ("you're mean", "so mean", "you are being mean",
                      "very mean", "really mean", "he was mean"):
            self.assertLess(m(cruel), 0.0, cruel)
        # a negated kind phrase is not kind
        self.assertLess(m("I do not miss you"), 0.0)
        self.assertLess(m("I don\u2019t miss you"), 0.0)
        self.assertEqual(m("I don\u2019t like it"), m("I don't like it"))

    def test_kind_words_lift_feelings_and_cruel_words_lower_them(self):
        kind = self.after_words("I love you, my boy.")
        neutral = self.after_words("the task is on the table")
        cruel = self.after_words("I hate you.")
        self.assertGreater(kind.state["affect"]["valence"],
                           neutral.state["affect"]["valence"])
        self.assertGreater(neutral.state["affect"]["valence"],
                           cruel.state["affect"]["valence"])
        self.assertGreater(kind.state["affect"]["mood"],
                           neutral.state["affect"]["mood"])
        self.assertGreater(neutral.state["affect"]["mood"],
                           cruel.state["affect"]["mood"])
        # the two lives really differ, not just one rounded field
        def core(b):
            return json.dumps([b.state[k] for k in ("drives", "affect", "channels", "traits")],
                              sort_keys=True)
        self.assertNotEqual(core(kind), core(cruel))

        # the conversation memory keeps the feeling of the words
        ke = [e for e in kind.state["episodic"] if e["tags"][0] == "conversation"][-1]
        ce = [e for e in cruel.state["episodic"] if e["tags"][0] == "conversation"][-1]
        self.assertGreater(ke["valence"], 0.0)
        self.assertLess(ce["valence"], 0.0)

    def test_blocked_action_keeps_the_feeling_for_the_next_cycle(self):
        b, _ = self.make(seed=7)
        limits = b.store.limits()
        good_actions = list(limits["allowed_actions"])
        limits["allowed_actions"] = ["nothing"]
        with open(b.store.limits_path, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)
        b.user_message("I love you, my boy.")
        b.store.save = lambda s: None
        b.tick()
        blocked = b.store.log_lines()[-1]
        self.assertEqual(blocked["outcome"], "blocked")
        self.assertIsNone(blocked["reply"])
        limits = b.store.limits()
        limits["allowed_actions"] = good_actions
        with open(b.store.limits_path, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)
        b.tick()
        talk = b.store.log_lines()[-1]
        self.assertNotEqual(talk["outcome"], "blocked")
        self.assertIsInstance(talk["reply"], str)
        conv = [e for e in b.state["episodic"]
                if e["tags"][0] == "conversation"][-1]
        self.assertGreater(conv["valence"], 0.3)   # 0.3 base + the kept meaning

    def test_message_on_a_sleep_cycle_still_changes_feelings(self):
        results = {}
        for name, text in (("kind", "I love you, my boy."), ("cruel", "I hate you.")):
            b, _ = self.make(seed=7)
            b.store.save = lambda s: None
            b.state["drives"]["tiredness"]["x"] = 0.85
            b.user_message(text)
            self.assertEqual(b.tick(), "sleep")
            results[name] = b
        self.assertGreater(results["kind"].state["affect"]["valence"],
                           results["cruel"].state["affect"]["valence"])
        self.assertGreater(results["kind"].state["affect"]["mood"],
                           results["cruel"].state["affect"]["mood"])
        conv = [e for e in results["cruel"].state["episodic"]
                if e["tags"][0] == "conversation"][-1]
        self.assertLess(conv["valence"], 0.0)


class Phase2ReplyTest(unittest.TestCase):
    def make(self, seed=7, llm=None):
        home = tempfile.mkdtemp(prefix="being_phase2_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed, llm=llm), home

    def test_diary_line_has_a_visible_reply_field(self):
        b, home = self.make()
        b.tick()
        quiet = b.store.log_lines()[-1]
        self.assertIn("reply", quiet)
        self.assertIsNone(quiet["reply"])

        b.user_message("hello there")
        b.tick()
        talk = b.store.log_lines()[-1]
        self.assertIsInstance(talk["reply"], str)
        self.assertIn("I chose", talk["reply"])
        # the same reply is visible through the runner helpers
        entries = runner.recent_entries(home, 2)
        self.assertEqual(entries[-1]["reply"], talk["reply"])
        self.assertEqual(runner.recent_log(home, 2)[-1][0], talk["cycle"])

        # a sleep cycle with words has its own reply too
        b2, _ = self.make()
        b2.state["drives"]["tiredness"]["x"] = 0.85
        b2.user_message("good night")
        self.assertEqual(b2.tick(), "sleep")
        self.assertIn("sleep", b2.store.log_lines()[-1]["reply"])

    def test_reply_field_shows_the_language_model_words(self):
        b, home = self.make(llm=fake)
        limits = b.store.limits()
        limits["llm"] = {"enabled": True, "endpoint": "", "timeout_s": 10,
                         "temperature": 0.6, "max_tokens": 120, "calls_per_cycle": 1}
        with open(b.store.limits_path, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)
        b.user_message("hello there")
        b.tick()
        last = runner.recent_entries(home, 1)[-1]
        self.assertEqual(last["reply"], GOOD)


class Phase2ChatPriorityTest(unittest.TestCase):
    def make(self, seed=7, llm=None):
        home = tempfile.mkdtemp(prefix="being_phase2_")
        self.addCleanup(shutil.rmtree, home, True)
        return Being(home, seed=seed, llm=llm), home

    def enable_llm(self, being):
        limits = being.store.limits()
        limits["llm"] = {"enabled": True, "endpoint": "", "timeout_s": 10,
                         "temperature": 0.6, "max_tokens": 120, "calls_per_cycle": 1}
        with open(being.store.limits_path, "w", encoding="utf-8") as f:
            json.dump(limits, f, indent=1)

    def test_chat_beats_night_note_on_a_reflection_cycle(self):
        b, _ = self.make(llm=fake)
        self.enable_llm(b)
        st = b.state
        st["cycle"] = 19
        for _ in range(3):
            memory.add_episode(st, "explore task_A: seen",
                               ["explore", "task_A", "seen"], affect=0.4)
        b.user_message("hello there")
        b.tick()
        logs = [e for e in st["llm_log"] if e["cycle"] == 20]
        self.assertEqual([e["place"] for e in logs if e["status"] == "used"], ["chat"])
        self.assertFalse(any(e["place"] == "night_note" and e["status"] == "used"
                             for e in logs))
        self.assertEqual(st["reflect_log"][-1]["cycle"], 20)
        self.assertEqual(st["reflect_log"][-1]["words"], "template")
        self.assertEqual(b.store.log_lines()[-1]["reply"], GOOD)

    def test_chat_beats_wish_idea_when_a_need_pushes(self):
        b, _ = self.make(llm=fake)
        self.enable_llm(b)
        st = b.state
        st["drives"]["curiosity"]["x"] = 0.20
        st["streaks"]["curiosity"] = 5
        b.user_message("hello there")
        b.tick()
        self.assertEqual(by_place(st, "chat")[-1]["status"], "used")
        self.assertFalse(any(e["place"] == "wishes" and e["status"] == "used"
                             for e in st["llm_log"]))
        self.assertEqual(st["wish_ideas"], [])
        self.assertEqual(by_place(st, "narrator")[-1]["status"], "skipped")
        self.assertEqual(b.store.log_lines()[-1]["reply"], GOOD)


if __name__ == "__main__":
    unittest.main()
