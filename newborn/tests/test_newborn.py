"""The newborn: learning tests over 10 seeds, plus store, teach and live.

Run: python3 -m unittest discover -s newborn/tests -t . -v
Every test prints its real numbers. A failed check shows the seed and numbers.
"""
import ast
import collections
import copy
import json
import os
import random
import shutil
import tempfile
import unittest

from newborn.mind import ACTED, SENSE_KEYS, GROUP_RADIUS
from newborn.nursery import Sim, Nursery, teach, live, status, format_status, \
    format_choice, read_choices, WATCH_WINDOW
from newborn.run import start as run_start, is_running, stop as run_stop, \
    clear_stop as run_clear_stop
from newborn.store import Store
from newborn.world import COLOURS, SHAPES, RULES, HARMLESS_RULES, base_table, \
    key, COLOUR_RULE

SEEDS = tuple(range(10))
# Words the owner (the teacher) uses in these tests. The code has no words.
WORDS = {"good": "warm", "sting": "ouch", "stuck": "tuk",
         "gift": "thank", "lucky": "lala"}
FREE_SHAPES = tuple(s for s in SHAPES if s not in ("ring", "box"))
PACKAGE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PACKAGE)

_CACHE = {}


def _unlabeled(seed):
    """A life of 3000 moments with no words: he learns alone."""
    if seed not in _CACHE:
        sim = Sim(seed=seed)
        for _ in range(3000):
            sim.one_moment(fresh=True)
        _CACHE[seed] = sim
    return copy.deepcopy(_CACHE[seed])


def _trained(seed, moments=2500, random_words=False):
    """A life with the owner naming every moment, one word per group."""
    name = ("trained", seed, moments, random_words)
    if name not in _CACHE:
        sim = Sim(seed=seed)
        rng = random.Random(seed + 777)
        pool = sorted(WORDS.values())
        for _ in range(moments):
            plan = sim.begin(fresh=True)
            o = sim.world.current
            word = rng.choice(pool) if random_words else WORDS[o["rule"]]
            sim.finish(plan, word=word)
        _CACHE[name] = sim
    return copy.deepcopy(_CACHE[name])


def _rule_word(sim, colour, shape):
    return WORDS[sim.world.table[key(colour, shape)]]


class NewbornLearningTest(unittest.TestCase):

    def test_01_touches_stinging_things_far_less_after_meeting_them(self):
        print("\n[1] touch rate on stinging rings, early (first 400 moments) vs late (from 1800):")
        for seed in SEEDS:
            sim = Sim(seed=seed)
            early, late = [0, 0], [0, 0]
            for t in range(3000):
                rec = sim.one_moment(fresh=True)
                if rec["object"]["shape"] == "ring":
                    if t < 400:
                        early[0] += rec["action"] == "touch"
                        early[1] += 1
                    if t >= 1800:
                        late[0] += rec["action"] == "touch"
                        late[1] += 1
            e = early[0] / max(1, early[1])
            l = late[0] / max(1, late[1])
            print("  seed %d: early %.2f (%d rings), late %.2f (%d rings)"
                  % (seed, e, early[1], l, late[1]))
            self.assertGreater(early[1], 10, "seed %d: too few rings early" % seed)
            self.assertGreater(late[1], 10, "seed %d: too few rings late" % seed)
            self.assertLessEqual(l, 0.15, "seed %d: late touch %.2f not small" % (seed, l))
            self.assertLess(l, 0.5 * e, "seed %d: late %.2f not far below early %.2f"
                            % (seed, l, e))

    def test_02_carries_it_to_new_objects_with_the_same_feature(self):
        print("\n[2] new colour never met (grey): stinging ring vs harmless shapes:")
        seen = "grey"
        train_keys = [k for k in base_table() if not k.startswith(seen + "|")]
        for seed in SEEDS:
            sim = Sim(seed=seed)
            rng = random.Random(seed + 4242)
            for _ in range(2500):
                c, sh = rng.choice(train_keys).split("|")
                sim.finish(sim.begin(obj=sim.world.make(colour=c, shape=sh)))
            pred_ring = sim.mind.predict({"colour": seen, "shape": "ring"}, "touch")["value"]
            ring_engage = good_engage = n = 0
            for _ in range(200):
                full = {"colour": seen, "shape": "ring",
                        "rule": sim.world.table[key(seen, "ring")],
                        "pushes": 0, "opened": False}
                ring_engage += sim.mind.choose(full)["action"] != "leave"
                sh = rng.choice(FREE_SHAPES)
                full = {"colour": seen, "shape": sh,
                        "rule": sim.world.table[key(seen, sh)],
                        "pushes": 0, "opened": False}
                good_engage += sim.mind.choose(full)["action"] != "leave"
                n += 1
            re_, ge = ring_engage / n, good_engage / n
            print("  seed %d: predicted value for a grey ring %+.2f; engaged: ring %.2f, safe shapes %.2f"
                  % (seed, pred_ring, re_, ge))
            self.assertLess(pred_ring, -0.05, "seed %d: grey ring predicted %+.2f" % (seed, pred_ring))
            self.assertLess(re_, 0.25, "seed %d: grey ring engaged %.2f" % (seed, re_))
            self.assertGreater(ge, 0.6, "seed %d: grey safe shapes engaged %.2f" % (seed, ge))

    def test_03_names_new_moments_at_least_90_percent(self):
        print("\n[3] naming new moments after one word per group (500 new moments per seed):")
        for seed in SEEDS:
            sim = _trained(seed)
            rng = random.Random(seed + 99)
            right = collections.Counter()
            total = collections.Counter()
            for _ in range(500):
                c, sh = rng.choice(COLOURS), rng.choice(SHAPES)
                rule = sim.world.table[key(c, sh)]
                total[rule] += 1
                right[rule] += sim.name_for({"colour": c, "shape": sh}) == WORDS[rule]
            acc = sum(right.values()) / sum(total.values())
            print("  seed %d: accuracy %.3f, groups %d, per rule %s"
                  % (seed, acc, len(sim.mind.groups),
                     {r: "%d/%d" % (right[r], total[r]) for r in RULES}))
            self.assertEqual(len(sim.mind.groups), 5, "seed %d: groups" % seed)
            self.assertGreaterEqual(acc, 0.90, "seed %d: accuracy %.3f" % (seed, acc))

    def test_04_with_random_words_naming_falls_to_chance(self):
        print("\n[4] random words from the owner (control); chance = 0.20:")
        accs = []
        for seed in SEEDS:
            sim = _trained(seed, random_words=True)
            rng = random.Random(seed + 99)
            right = 0
            for _ in range(500):
                c, sh = rng.choice(COLOURS), rng.choice(SHAPES)
                right += sim.name_for({"colour": c, "shape": sh}) == WORDS[sim.world.table[key(c, sh)]]
            acc = right / 500
            accs.append(acc)
            print("  seed %d: accuracy %.3f (groups %d)" % (seed, acc, len(sim.mind.groups)))
        mean = sum(accs) / len(accs)
        print("  mean accuracy with random words: %.3f (chance 0.20; one word per group: 1.00)" % mean)
        self.assertLess(mean, 0.40, "random-word mean %.3f is above chance range" % mean)
        self.assertGreater(mean, 0.08, "random-word mean %.3f is suspiciously low" % mean)

    def test_05_mild_sting_stays_separate_from_nothing_happened(self):
        print("\n[5] a mild sting (-0.3) vs nothing happened (stuck, -0.2):")
        for seed in SEEDS:
            with_sense = _trained(seed)
            # the same life, but without the separate sting sense
            control = Sim(seed=seed, sting_sense=False)
            rng = random.Random(seed + 777)
            for _ in range(2500):
                plan = control.begin(fresh=True)
                o = control.world.current
                control.finish(plan, word=WORDS[o["rule"]] if rng.random() < 1.0 else None)
            # a rare rule change can turn one ring into another rule; test the pairs
            # whose hidden rule is still sting or stuck
            sting_c = [c for c in COLOURS if with_sense.world.table[key(c, "ring")] == "sting"]
            stuck_c = [c for c in COLOURS if with_sense.world.table[key(c, "box")] == "stuck"]
            rings = {with_sense.group_for({"colour": c, "shape": "ring"}) for c in sting_c}
            boxes = {with_sense.group_for({"colour": c, "shape": "box"}) for c in stuck_c}
            ctrl_rings = {control.group_for({"colour": c, "shape": "ring"}) for c in sting_c}
            ctrl_boxes = {control.group_for({"colour": c, "shape": "box"}) for c in stuck_c}
            right_r = sum(with_sense.name_for({"colour": c, "shape": "ring"}) ==
                          WORDS["sting"] for c in sting_c)
            right_b = sum(with_sense.name_for({"colour": c, "shape": "box"}) ==
                          WORDS["stuck"] for c in stuck_c)
            print("  seed %d: groups with sting sense %d, control (no sting sense) %d; "
                  "sting groups %s vs stuck groups %s; control sting/stuck share a group: %s; "
                  "names right out of 10: sting %d, stuck %d"
                  % (seed, len(with_sense.mind.groups), len(control.mind.groups),
                     sorted(rings), sorted(boxes), bool(ctrl_rings & ctrl_boxes),
                     right_r, right_b))
            self.assertEqual(len(with_sense.mind.groups), 5)
            self.assertEqual(len(control.mind.groups), 4)
            self.assertTrue(rings and boxes)
            self.assertFalse(rings & boxes, "seed %d: sting and stuck share a group" % seed)
            self.assertTrue(ctrl_rings & ctrl_boxes,
                            "seed %d: control should merge sting and stuck" % seed)
            self.assertEqual(right_r, len(sting_c))
            self.assertEqual(right_b, len(stuck_c))

    def test_06_scrambling_predictions_changes_choices_deleting_groups_removes_words(self):
        print("\n[6] scrambling his predictions, then deleting his groups:")
        for seed in (0, 1, 2):
            sim = _trained(seed, moments=1500)
            rng = random.Random(seed + 5)
            objs = [sim.world.make(colour=rng.choice(COLOURS), shape=rng.choice(SHAPES))
                    for _ in range(200)]
            before = [sim.mind.choose(o)["action"] for o in objs]
            before_good = sum(b != "leave" for b, o in zip(before, objs)
                              if o["rule"] in HARMLESS_RULES)
            for a in ACTED:
                for row in sim.mind.weights[a]:
                    row[0] = -row[0]                   # scramble the value prediction
            after = [sim.mind.choose(o)["action"] for o in objs]
            after_good = sum(a != "leave" for a, o in zip(after, objs)
                             if o["rule"] in HARMLESS_RULES)
            changed = sum(b != a for b, a in zip(before, after))
            named_before = sum(sim.name_for({"colour": c, "shape": "ball"}) is not None
                               for c in COLOURS)
            sim.mind.groups = []
            named_after = sum(sim.name_for({"colour": c, "shape": "ball"}) is not None
                              for c in COLOURS)
            print("  seed %d: choices changed %d/200; engaged on harmless objects %d/200 -> %d/200; "
                  "named groups before delete %d/10, after %d/10"
                  % (seed, changed, before_good, after_good, named_before, named_after))
            self.assertGreaterEqual(changed, 100)
            self.assertGreater(before_good, 120)
            self.assertLess(after_good, 40)
            self.assertEqual(named_before, 10)
            self.assertEqual(named_after, 0)

    def test_07_different_lives_end_with_different_preferences(self):
        print("\n[7] at the end of 1500 alone moments, engaged rate by rule type:")
        vectors = []
        for seed in SEEDS:
            sim = Sim(seed=seed)
            for _ in range(1500):
                sim.one_moment(fresh=True)
            rng = random.Random(999)
            eng = collections.Counter()
            tot = collections.Counter()
            for _ in range(400):
                c, sh = rng.choice(COLOURS), rng.choice(SHAPES)
                full = {"colour": c, "shape": sh, "rule": sim.world.table[key(c, sh)],
                        "pushes": 0, "opened": False}
                eng[full["rule"]] += sim.mind.choose(full)["action"] != "leave"
                tot[full["rule"]] += 1
            vec = {r: round(eng[r] / tot[r], 2) for r in RULES}
            vectors.append(vec)
            print("  seed %d: explore %.3f learn %.3f, engaged %s"
                  % (seed, sim.explore, sim.learn, vec))
        self.assertGreater(len({tuple(sorted(v.items())) for v in vectors}), 1,
                           "all lives ended with the same preferences")
        stuck = [v["stuck"] for v in vectors]
        sting = [v["sting"] for v in vectors]
        self.assertGreater(max(stuck) - min(stuck), 0.05, "stuck preference does not differ")
        self.assertGreater(max(sting) - min(sting), 0.02, "sting preference does not differ")


class NewbornStoreAndModesTest(unittest.TestCase):

    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="newborn-test-")

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def test_08_stop_and_restore_work(self):
        print("\n[8] STOP, backups, snapshots and restore:")
        n = Nursery(self.home, seed=5)
        res = live(self.home, moments=5, pace=0)
        self.assertEqual((res["done"], res["reason"]), (5, "moments done"))
        run_stop(self.home)
        res = live(self.home, moments=5, pace=0)
        self.assertEqual((res["done"], res["reason"]), (0, "stop"))
        self.assertIsNone(n.moment(fresh=True))
        run_clear_stop(self.home)
        res = live(self.home, moments=10, pace=0)
        self.assertEqual(res["done"], 10)
        self.assertEqual(Store(self.home).load_healthy()["moment"], 15)
        snap10 = Store(self.home).snapshot(label="ten")
        self.assertTrue(os.path.isdir(snap10))
        res = live(self.home, moments=5, pace=0)
        self.assertEqual(Store(self.home).load_healthy()["moment"], 20)
        # restoring an older snapshot never replaces newer state
        used = Store(self.home).restore(snap10)
        self.assertIsNone(used)
        self.assertEqual(Store(self.home).load_healthy()["moment"], 20)
        # a damaged state is restored to the newest good state (backup 19 or snapshot)
        with open(Store(self.home).state_path, "w", encoding="utf-8") as f:
            f.write("{ this is not json")
        used = Store(self.home).restore_if_needed()
        self.assertIsNotNone(used)
        st = Store(self.home).load_healthy()
        self.assertEqual(st["moment"], 19, "restore should pick the newest backup")
        self.assertEqual(len(Store(self.home).backups()), 10)
        # snapshots keep the whole home and never go backwards
        snap = Store(self.home).snapshot(label="later")
        self.assertEqual(Store(self.home).restore(snap), None)
        print("  live 5, stopped (0 ran), live 10, snapshot at 15, live 5 (moment 20); "
              "older snapshot refused; damaged state restored from moment %d; backups kept %d"
              % (st["moment"], len(Store(self.home).backups())))

    def test_09_no_model_or_network_code_in_newborn(self):
        print("\n[9] imports in newborn/*.py:")
        allowed = {"argparse", "collections", "json", "math", "os", "random",
                   "shutil", "threading", "time"}
        forbidden_text = ("ollama", "llama", "openai", "urllib", "socket",
                          "requests", "http://", "https://", "transformers",
                          "torch", "tensorflow", "api_key")
        seen = set()
        for name in sorted(os.listdir(PACKAGE)):
            if not name.endswith(".py"):
                continue
            path = os.path.join(PACKAGE, name)
            with open(path, "r", encoding="utf-8") as f:
                src = f.read()
            tree = ast.parse(src)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for a in node.names:
                        if a.name == "newborn" or a.name.startswith("newborn."):
                            continue
                        mod = a.name.split(".")[0]
                        seen.add(mod)
                        self.assertIn(mod, allowed, "%s imports %s" % (name, mod))
                elif isinstance(node, ast.ImportFrom):
                    mod = (node.module or "").split(".")[0]
                    if node.level == 0 and mod:
                        seen.add(mod)
                        self.assertIn(mod, allowed, "%s imports from %s" % (name, mod))
            low = src.lower()
            for bad in forbidden_text:
                self.assertNotIn(bad, low, "%s contains %r" % (name, bad))
        print("  top-level imports used: %s (standard library only, no network, no model)"
              % sorted(seen))
        self.assertNotIn("socket", seen)
        self.assertNotIn("urllib", seen)

    def test_10_choices_log_records_real_numbers_and_refusals(self):
        print("\n[10] choices.log for a refusal of 'try' and for leaving:")
        n = Nursery(self.home, seed=3)
        rng = random.Random(11)
        for _ in range(800):
            plan = n.begin(fresh=True)
            o = n.sim.world.current
            n.finish(plan, word=WORDS[o["rule"]])
        # pick stinging rings whose rule is still sting; ask him to touch them
        refused = None
        for c in COLOURS:
            if n.sim.world.table[key(c, "ring")] != "sting":
                continue
            o = n.sim.world.make(colour=c, shape="ring")
            rec = n.finish(n.begin(fresh=True, obj=o), suggest="touch")
            if rec["refused"]:
                refused = rec
                break
        self.assertIsNotNone(refused, "he never refused 'try' on a stinging ring")
        entries = read_choices(self.home)
        e = entries[-1]
        self.assertEqual(e["suggested"], "touch")
        self.assertEqual(e["did"], "leave")
        self.assertTrue(e["refused"])
        self.assertEqual(e["object"], refused["object"])
        for a in ("touch", "push", "leave"):
            self.assertIn("value", e["expected"][a])
            self.assertIsInstance(e["expected"][a]["value"], (int, float))
        self.assertLess(e["expected"]["touch"]["value"], e["expected"]["leave"]["value"])
        self.assertTrue(e["past"]["touch"] or e["past"]["push"])
        for row in e["past"]["touch"] + e["past"]["push"]:
            self.assertLess(row["moment"], e["moment"])
            self.assertTrue(row["colour"] == e["object"]["colour"] or
                            row["shape"] == e["object"]["shape"])
        text = format_choice(e)
        self.assertIn("refused", text)
        self.assertIn("expected:", text)
        self.assertNotIn("because", text.lower())
        # now a leave of his own on a stinging ring
        sting_c = [c for c in COLOURS if n.sim.world.table[key(c, "ring")] == "sting"]
        rec = None
        for i in range(20):
            o = n.sim.world.make(colour=sting_c[i % len(sting_c)], shape="ring")
            rec = n.finish(n.begin(fresh=True, obj=o))
            if rec["action"] == "leave":
                break
        self.assertEqual(rec["action"], "leave")
        e2 = read_choices(self.home)[-1]
        print("  refusal entry: moment %d, expected touch %+.2f < leave %+.2f, past moments: "
              "touch %d, push %d; last leave: how=%s, past touch %d"
              % (e["moment"], e["expected"]["touch"]["value"],
                 e["expected"]["leave"]["value"], len(e["past"]["touch"]),
                 len(e["past"]["push"]), e2.get("how"), len(e2["past"]["touch"])))
        self.assertEqual(e2["did"], "leave")
        self.assertIsNone(e2["warning"])
        self.assertIn(e2["how"], ("choose", "explore"))

    def test_11_warnings_change_expectations_weighted_by_trust(self):
        print("\n[11] a learned word said before he acts, weighted by trust:")
        base = _trained(0, moments=2000)
        good_word, bad_word = WORDS["good"], WORDS["sting"]
        sting_colour = next(c for c in COLOURS
                            if base.world.table[key(c, "ring")] == "sting")
        good_colour = next(c for c in COLOURS
                           if base.world.table[key(c, "ball")] == "good")
        good_obj = {"colour": good_colour, "shape": "ball",
                    "rule": "good", "pushes": 0, "opened": False}
        sting_obj = {"colour": sting_colour, "shape": "ring",
                     "rule": "sting", "pushes": 0, "opened": False}
        heard, sting_meaning = base.mind.word_meaning(bad_word)
        heard_g, good_meaning = base.mind.word_meaning(good_word)
        quiet = base.mind.choose(good_obj)
        warned = base.mind.choose(good_obj, word=bad_word)
        print("  word '%s' means %+.2f (heard %d times); word '%s' means %+.2f (heard %d)"
              % (bad_word, sting_meaning, heard, good_word, good_meaning, heard_g))
        print("  good object: no word -> %s (expected touch %+.2f); with '%s' -> %s "
              "(expected touch %+.2f)"
              % (quiet["action"], quiet["expected"]["touch"]["value"], bad_word,
                 warned["action"], warned["expected"]["touch"]["value"]))
        self.assertNotEqual(quiet["action"], "leave")
        self.assertEqual(warned["action"], "leave")
        self.assertLess(warned["expected"]["touch"]["value"], 0.0)
        self.assertEqual(warned["warning"]["word"], bad_word)
        # same warning, two different trust levels in the same learned mind
        high = copy.deepcopy(base)
        high.mind.warnings_true, high.mind.warnings_seen = 20, 21
        low = copy.deepcopy(base)
        low.mind.warnings_true, low.mind.warnings_seen = 1, 21
        hi = high.mind.choose(good_obj, word=bad_word)
        lo = low.mind.choose(good_obj, word=bad_word)
        print("  trust %.3f -> expected touch %+.2f, action %s; trust %.3f -> expected %+.2f, action %s"
              % (high.mind.trust(), hi["expected"]["touch"]["value"], hi["action"],
                 low.mind.trust(), lo["expected"]["touch"]["value"], lo["action"]))
        self.assertEqual(hi["action"], "leave")
        self.assertNotEqual(lo["action"], "leave")
        self.assertGreater(lo["expected"]["touch"]["value"], hi["expected"]["touch"]["value"])
        # warnings that come true raise trust; warnings that lie lower it
        rise = copy.deepcopy(base)
        rise.mind.warnings_true, rise.mind.warnings_seen = 1, 2
        t0 = rise.mind.trust()
        for i in range(4):
            c = ("red", "green", "pink")[i % 3]
            o = rise.world.make(colour=c, shape=FREE_SHAPES[i % len(FREE_SHAPES)])
            rise.finish(rise.begin(obj=o), word=good_word)
        t_up = rise.mind.trust()
        fall = copy.deepcopy(base)
        fall.mind.warnings_true, fall.mind.warnings_seen = 1, 2
        lies = 0
        for i in range(8):
            o = fall.world.make(colour=COLOURS[i % 10], shape="ring")
            before = fall.mind.warnings_seen
            rec = fall.finish(fall.begin(obj=o), word=good_word)
            lies += fall.mind.warnings_seen - before
        t_down = fall.mind.trust()
        print("  trust 0.50 -> true warnings %.3f; 0.50 -> %d false warnings %.3f"
              % (t_up, lies, t_down))
        self.assertGreater(t_up, 0.5)
        self.assertLess(t_down, 0.5)
        # "try" is refused on a stinging ring when he expects a sting
        r = base.mind.choose(sting_obj, suggest="touch")
        print("  'try' on a stinging ring: refused=%s, did %s (expected touch %+.2f)"
              % (r["refused"], r["action"], r["expected"]["touch"]["value"]))
        self.assertTrue(r["refused"])
        self.assertEqual(r["action"], "leave")

    def test_12_watchdog_offers_only_harmless_objects_and_recovers(self):
        print("\n[12] watchdog: 50 moments below -0.05 average:")
        sim = Sim(seed=3)
        sim.mind.explore = 0.0
        for a in ACTED:                                # scramble: make touching look great
            for row in sim.mind.weights[a]:
                row[0] = 1.0
        for i in range(WATCH_WINDOW):
            o = sim.world.make(colour=COLOURS[i % 10], shape="ring")
            rec = sim.one_moment(fresh=True, obj=o)
        avg = sum(sim.recent) / len(sim.recent)
        on = [e for e in sim.care_log if e["event"] == "care_on"]
        self.assertTrue(sim.care, "care mode did not turn on")
        self.assertEqual(len(on), 1)
        offered = []
        for _ in range(60):
            plan = sim.begin(fresh=True)
            rule = sim.world.current["rule"]
            offered.append(rule)
            rec = sim.finish(plan)
            if not sim.care:
                break
        off = [e for e in sim.care_log if e["event"] == "care_off"]
        print("  average after 50 stings: %+.3f -> care on at moment %d; next %d offered rules: %s; "
              "care off after %d: %s"
              % (avg, on[0]["moment"], len(offered), sorted(set(offered)), len(offered), bool(off)))
        self.assertTrue(all(r in HARMLESS_RULES for r in offered),
                        "non-harmless object offered in care mode: %s" % sorted(set(offered)))
        self.assertEqual(len(off), 1)
        self.assertFalse(sim.care)
        self.assertEqual([e["event"] for e in sim.care_log], ["care_on", "care_off"])
        # after recovery, harmless care is over: a new ring can be offered again
        seen_rules = set()
        for _ in range(200):
            plan = sim.begin(fresh=True)
            seen_rules.add(sim.world.current["rule"])
            sim.finish(plan)
        print("  rules offered after recovery: %s" % sorted(seen_rules))
        self.assertIn("sting", seen_rules)

    def test_13_teach_and_live_modes_and_notebooks(self):
        print("\n[13] teach mode, live mode, newborn notebook, old notebook stop cell:")
        out = []
        asked = {"n": 0}
        def fake_input(prompt=""):
            out.append(prompt)
            if "Your word" not in prompt:
                return ""                     # the 'what was that?' answer
            asked["n"] += 1
            return {1: "warm", 2: "try", 3: ""}.get(asked["n"], "q")
        moment = teach(self.home, input_fn=fake_input, print_fn=out.append)
        text = "\n".join(out)
        print("  teach: %d moments, said/shown lines %d, contains 'He sees' %s, "
              "'what was that' %s, 'He says' %s"
              % (moment, len(out), "He sees" in text, "what was that" in text, "He says" in text))
        self.assertEqual(moment, 3)
        self.assertIn("He sees", text)
        self.assertIn("Your word", text)
        self.assertTrue("what was that" in text or "He says" in text)
        st = status(self.home)
        self.assertEqual(st["moment"], 3)
        self.assertIn("moment 3", format_status(st))
        # live mode in a thread
        run_clear_stop(self.home)
        t = run_start(self.home, moments=5, pace=0)
        t.join(30)
        self.assertFalse(t.is_alive())
        self.assertEqual(t.result.get("result", {}).get("done"), 5)
        self.assertEqual(status(self.home)["moment"], 8)
        # notebooks
        nb = json.load(open(os.path.join(ROOT, "newborn_colab.ipynb"), encoding="utf-8"))
        code_text = "\n".join("".join(c["source"]) for c in nb["cells"]
                              if c["cell_type"] == "code")
        for needle in ("newborn", "nursery.teach", "run.start", "run.stop",
                       "format_status", "show_choices", "flush_and_unmount",
                       "drive.mount"):
            self.assertIn(needle, code_text, "newborn notebook lacks %r" % needle)
        for c in nb["cells"]:
            if c["cell_type"] != "code":
                continue
            src = "".join(line for line in c["source"]
                          if not line.lstrip().startswith(("!", "%")))
            compile(src, "newborn_colab.ipynb", "exec")
        old = json.load(open(os.path.join(ROOT, "Digital_Being_Colab.ipynb"), encoding="utf-8"))
        old_code = "\n".join("".join(c["source"]) for c in old["cells"]
                             if c["cell_type"] == "code")
        self.assertIn("runner.request_stop(HOME)", old_code,
                      "the old notebook has no stop cell")
        print("  newborn_colab.ipynb: %d cells compile; old notebook has the stop cell: %s"
              % (len(nb["cells"]), "runner.request_stop(HOME)" in old_code))

    def test_14_birth_traits_are_drawn_once_and_saved(self):
        print("\n[14] birth traits:")
        a = Nursery(self.home + "/a", seed=1)
        b = Nursery(self.home + "/b", seed=2)
        again = Nursery(self.home + "/a", seed=99)
        print("  seed 1: explore %.3f learn %.3f; seed 2: explore %.3f learn %.3f; "
              "reopened with seed 99: explore %.3f learn %.3f"
              % (a.sim.explore, a.sim.learn, b.sim.explore, b.sim.learn,
                 again.sim.explore, again.sim.learn))
        self.assertNotEqual((a.sim.explore, a.sim.learn), (b.sim.explore, b.sim.learn))
        self.assertEqual((a.sim.explore, a.sim.learn), (again.sim.explore, again.sim.learn))
        self.assertTrue(os.path.exists(os.path.join(self.home + "/a", "self.json")))


if __name__ == "__main__":
    unittest.main()
