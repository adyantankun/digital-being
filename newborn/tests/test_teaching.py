"""Teaching the way the owner can: names come after seeing what happened."""
import os
import tempfile
import time
import unittest

from newborn import nursery, run


def session(home, moments, first="", after=None):
    out, n = [], [0]

    def ask(prompt):
        if prompt.startswith("  Name"):
            line = [l for l in out if "What happened" in l][-1]
            return after(line) if after else ""
        n[0] += 1
        return "q" if n[0] > moments else first

    nursery.teach(home, input_fn=ask, print_fn=lambda s: out.append(str(s)), seed=3)
    return out


def words(home):
    return [w for g in nursery.Nursery(home).sim.mind.groups for w in g["words"]]


def honest(line):
    if "sting: yes" in line:
        return "ouch"
    return "yay" if "value +1.00" in line else "stuck"


class TeachingTest(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()

    def test_wrong_warning_does_not_rename_anything(self):
        session(self.home, 60, after=honest)
        before = words(self.home)
        session(self.home, 60, first="ouch")          # warns about everything
        self.assertEqual(words(self.home), before)

    def test_a_wrong_name_can_be_corrected_in_two_tries(self):
        mind = nursery.Sim(seed=1).mind
        mind.group_into([1.0, 0.0, 1.0, 0.0, 0.1], 1)
        for _ in range(20):
            mind.hear(0, "bad")
        mind.hear(0, "yay")
        mind.hear(0, "yay")
        self.assertEqual(mind.say(0), "yay")

    def test_teaching_while_live_pauses_him_and_both_survive(self):
        session(self.home, 3)
        t = run.start(self.home, pace=0.02)
        try:
            time.sleep(0.5)

            def slow(line):
                time.sleep(0.1)
                return "mama"

            session(self.home, 10, after=slow)
            taught_at = nursery.status(self.home)["moment"]
            time.sleep(0.5)
            self.assertTrue(t.is_alive(), t.result)
            self.assertIn("mama", words(self.home))
            self.assertGreater(nursery.status(self.home)["moment"], taught_at)
        finally:
            run.stop(self.home)
            t.join(10)
