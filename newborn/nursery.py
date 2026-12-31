"""Moments, teach mode, live mode and status for the newborn.

A moment: an object is offered; he expects an outcome for each action; he
touches, pushes or leaves. Touch and push give senses, a group and learning.
Leaving ends the moment: no group, no word, no learning. Leaving and refusing
an owner's "try" are written to choices.log with his real numbers.

Words come only from the owner. A word typed before he acts is a warning: if
he knows it, it changes what he expects, weighed by how often the owner's
warnings have come true. It never becomes a name. Names are typed after the
owner has seen what happened, and can correct an earlier name.
"""
import os
import random
import threading
import time

from .mind import ACTIONS, ACTED, SENSE_KEYS, EXPLORE_RANGE, LEARN_RANGE
from .world import World, HARMLESS_RULES, NEW_OBJECT_CHANCE
from .store import Store, _iso

WATCH_WINDOW = 50
WATCH_LOW = -0.05
WATCH_RECOVER = 0.0
DEFAULT_PACE = 2.0

_TURNS = {}      # home -> [lock, number of teaching sessions so far]


def _turn(home):
    return _TURNS.setdefault(os.path.abspath(home), [threading.Lock(), 0])


def public_object(obj):
    return {"colour": obj["colour"], "shape": obj["shape"]}


class Sim:
    """One newborn life in memory: his mind, his world and his moments."""

    def __init__(self, seed=None, explore=None, learn=None, sting_sense=True):
        if seed is None:
            seed = random.SystemRandom().randrange(1 << 30)
        self.seed = seed
        birth = random.Random("newborn-%s" % seed)
        self.explore = birth.uniform(*EXPLORE_RANGE) if explore is None else float(explore)
        self.learn = birth.uniform(*LEARN_RANGE) if learn is None else float(learn)
        from .mind import Mind
        self.mind = Mind(self.explore, self.learn, sting_sense=sting_sense,
                         seed=seed ^ 0x5EED)
        self.world = World(random.Random(seed ^ 0xA11CE))
        self.moment = 0
        self.recent = []
        self.care = False
        self.care_log = []
        self.last_group = None

    # ---------- moments ----------
    def begin(self, fresh=False, obj=None):
        """Offer the object for the next moment. Returns the plan to finish."""
        if obj is not None:
            self.world.current = obj
        elif fresh or self.world.current is None or \
                self.world.rng.random() < NEW_OBJECT_CHANCE:
            only = HARMLESS_RULES if self.care else None
            self.world.new_object(only_rules=only)
        o = self.world.current
        return {"moment": self.moment + 1, "object": public_object(o),
                "own": {a: self.mind.predict(o, a) for a in ACTIONS}}

    def finish(self, plan, word=None, suggest=None, name=True):
        """He chooses and acts; senses, grouping, words, trust and learning."""
        obj = self.world.current
        m = plan["moment"]
        choice = self.mind.choose(obj, word=word, suggest=suggest)
        action = choice["action"]
        outcome = self.world.outcome(obj, action)
        rec = {"moment": m, "object": public_object(obj), "action": action,
               "outcome": outcome, "choice": choice, "group": None,
               "said": None, "asked": False, "surprise": None,
               "refused": choice["refused"],
               "suggested": choice["suggested"],
               "care_event": None, "choice_entry": None}
        if action == "leave":
            self.world.current = None
            self.recent.append(0.0)
            self.recent = self.recent[-WATCH_WINDOW:]
            entry = self._choice_entry(m, obj, choice)
            rec["choice_entry"] = entry
        else:
            surprise = abs(outcome["value"] - choice["expected"][action]["value"])
            senses = self.mind.sense_vector(outcome, surprise)
            gi = self.mind.group_into(senses, m)
            if word is not None and name:
                self.mind.hear(gi, word)
            warning = choice["warning"]
            if warning is not None:
                came_true = (warning["value"] < 0.0) == (outcome["value"] < 0.0)
                self.mind.warnings_seen += 1
                if came_true:
                    self.mind.warnings_true += 1
                warning["came_true"] = came_true
            self.mind.update(obj, action, outcome)
            self.mind.remember(m, obj, action, outcome)
            self.recent.append(outcome["value"])
            self.recent = self.recent[-WATCH_WINDOW:]
            rec.update({"group": gi, "said": self.mind.say(gi),
                        "asked": self.mind.say(gi) is None, "surprise": surprise,
                        "_group_count": self.mind.groups[gi]["count"]})
            self.last_group = gi
        rec["care_event"] = self._watch()
        self.moment = m
        return rec

    def _watch(self):
        """Offer only harmless objects while the last 50 moments average below -0.05."""
        if len(self.recent) < WATCH_WINDOW:
            return None
        avg = sum(self.recent) / len(self.recent)
        if not self.care and avg < WATCH_LOW:
            self.care = True
            entry = {"moment": self.moment + 1, "event": "care_on",
                     "average": round(avg, 4)}
            self.care_log.append(entry)
            return entry
        if self.care and avg >= WATCH_RECOVER:
            self.care = False
            entry = {"moment": self.moment + 1, "event": "care_off",
                     "average": round(avg, 4)}
            self.care_log.append(entry)
            return entry
        return None

    def _choice_entry(self, m, obj, choice):
        pub = public_object(obj)
        return {
            "moment": m, "time": _iso(), "object": pub,
            "suggested": choice["suggested"], "did": choice["action"],
            "refused": choice["refused"], "how": choice["how"],
            "expected": choice["expected"], "own": choice["own"],
            "warning": choice["warning"],
            "past": {a: self.mind.past_for(obj, a) for a in ACTED},
        }

    # ---------- one whole moment ----------
    def one_moment(self, fresh=False, word=None, suggest=None, obj=None):
        return self.finish(self.begin(fresh=fresh, obj=obj), word=word,
                           suggest=suggest)

    # ---------- read-only helpers ----------
    def _outcome_of(self, obj, action="touch"):
        """What a plain {colour, shape} object would do, without changing it."""
        full = {"colour": obj["colour"], "shape": obj["shape"],
                "rule": self.world.table["|".join((obj["colour"], obj["shape"]))],
                "pushes": 0, "opened": False}
        return self.world.peek(full, action)

    def name_for(self, obj):
        """What he would say about a new moment, without learning from it."""
        outcome = self._outcome_of(obj)
        pred = self.mind.predict(obj, "touch")
        surprise = abs(outcome["value"] - pred["value"])
        gi = self.mind.nearest(self.mind.sense_vector(outcome, surprise))
        return None if gi is None else self.mind.say(gi)

    def group_for(self, obj):
        outcome = self._outcome_of(obj)
        pred = self.mind.predict(obj, "touch")
        surprise = abs(outcome["value"] - pred["value"])
        return self.mind.nearest(self.mind.sense_vector(outcome, surprise))

    # ---------- save / load ----------
    def to_dict(self):
        return {
            "version": 1, "seed": self.seed, "moment": self.moment,
            "traits": {"explore": self.explore, "learn": self.learn},
            "mind": self.mind.to_dict(), "world": self.world.to_dict(),
            "recent": list(self.recent), "care": self.care,
            "care_log": [dict(e) for e in self.care_log],
            "born": _iso(),
        }

    @classmethod
    def from_dict(cls, state):
        sim = cls(seed=state.get("seed"), explore=state["traits"]["explore"],
                  learn=state["traits"]["learn"],
                  sting_sense=state["mind"].get("sting_sense", True))
        from .mind import Mind
        seed = state.get("seed") or 0
        sim.mind = Mind.from_dict(state["mind"], seed=seed ^ 0x5EED)
        sim.world = World.from_dict(state["world"],
                                    random.Random(seed ^ 0xA11CE))
        sim.moment = state["moment"]
        sim.recent = list(state.get("recent", []))[-WATCH_WINDOW:]
        sim.care = bool(state.get("care", False))
        sim.care_log = [dict(e) for e in state.get("care_log", [])]
        return sim


class Nursery:
    """A Sim that lives in a home folder: loads, saves after every moment."""

    def __init__(self, home, seed=None, new=False):
        self.store = Store(home)
        self.restored = self.store.restore_if_needed()
        state = None if new else self.store.load_healthy()
        self.is_new = state is None
        if state is None:
            self.sim = Sim(seed=seed)
            self.save()
        else:
            self.sim = Sim.from_dict(state)

    @property
    def home(self):
        return self.store.home

    def save(self):
        self.store.save(self.sim.to_dict())

    def stopped(self):
        return self.store.stop_requested()

    def begin(self, fresh=False, obj=None):
        if self.stopped():
            return {"stopped": True}
        if self.restored:
            self.restored = None
            self.save()
        return self.sim.begin(fresh=fresh, obj=obj)  # after a restore, save on the next moment

    def finish(self, plan, word=None, suggest=None, name=True):
        if self.stopped():
            return None
        rec = self.sim.finish(plan, word=word, suggest=suggest, name=name)
        if rec.get("choice_entry") is not None:
            self.store.append_choice(rec["choice_entry"])
        self.save()
        return rec

    def name_last(self, word):
        gi = self.sim.last_group
        if gi is None or gi >= len(self.sim.mind.groups):
            return None
        self.sim.mind.hear(gi, word)
        self.save()
        return self.sim.mind.say(gi)

    def moment(self, fresh=False, word=None, suggest=None, obj=None):
        plan = self.begin(fresh=fresh, obj=obj)
        if plan.get("stopped"):
            return None
        return self.finish(plan, word=word, suggest=suggest)


# ---------- plain English display ----------
def _article(word):
    return "an" if word[:1].lower() in "aeiou" else "a"


def describe_object(obj):
    return "%s %s %s" % (_article(obj["colour"]), obj["colour"], obj["shape"])


def describe_prediction(pred):
    return ("value %+.2f (sting %.2f, changed %.2f, other %.2f)"
            % (pred["value"], pred["sting"], pred["changed"], pred["other"]))


def describe_expectations(own):
    return ["%s: %s" % (a, describe_prediction(own[a])) for a in ACTIONS]


def describe_outcome(o):
    return ("value %+.2f, sting: %s, his action changed it: %s, "
            "someone else did it: %s"
            % (o["value"], "yes" if o["sting"] >= 0.5 else "no",
               "yes" if o["changed"] >= 0.5 else "no",
               "yes" if o["other"] >= 0.5 else "no"))


def describe_action(rec):
    c = rec["choice"]
    if rec["action"] == "leave":
        text = "He leaves it."
        if c["refused"]:
            text += " He refused your 'try'."
        elif c["how"] == "explore":
            text += " (He chose by chance.)"
        text += " Expected value: touch %+.2f, push %+.2f, leave %+.2f." % (
            c["expected"]["touch"]["value"], c["expected"]["push"]["value"],
            c["expected"]["leave"]["value"])
        return text
    verb = "touches" if rec["action"] == "touch" else "pushes"
    text = "He %s it. What happened: %s. Surprise %.2f." % (
        verb, describe_outcome(rec["outcome"]), rec["surprise"])
    if c["warning"] is not None:
        w = c["warning"]
        text += (" He heard '%s' first: his own value was %+.2f, after the "
                 "word it was %+.2f (trust %.2f)."
                 % (w["word"], c["own"][rec["action"]]["value"],
                    c["expected"][rec["action"]]["value"], w["trust"]))
    gi = rec["group"]
    text += "\n  Group %d (now %d moments)." % (
        gi + 1, rec["_group_count"])
    return text


def format_group(sim, gi):
    g = sim.mind.groups[gi]
    word = sim.mind.say(gi)
    return "group %d: %d times, value centre %+.2f, word: %s" % (
        gi + 1, g["count"], g["centre"][0],
        ("'%s'" % word) if word else "(no word yet)")


# ---------- teach mode ----------
def teach(home, input_fn=input, print_fn=print, seed=None):
    """One moment at a time, shown in plain English. Works with input().

    If he is running in live mode here, he pauses until teaching ends."""
    turn = _turn(home)
    with turn[0]:
        try:
            return _teach(home, input_fn, print_fn, seed)
        finally:
            turn[1] += 1


def _teach(home, input_fn, print_fn, seed):
    n = Nursery(home, seed=seed)
    print_fn("Teach mode. He is at moment %d." % n.sim.moment)
    print_fn("Before he acts: a word warns him, 'try' suggests touching. "
             "After: name what happened. Enter skips, 'q' quits.")
    while True:
        plan = n.begin(fresh=True)
        if plan.get("stopped"):
            print_fn("STOP is on. Teach mode stopped.")
            break
        obj = plan["object"]
        print_fn("")
        print_fn("Moment %d. He sees %s." % (plan["moment"], describe_object(obj)))
        for line in describe_expectations(plan["own"]):
            print_fn("  he expects " + line)
        try:
            ans = input_fn("Your word to warn him, 'try', or Enter: ")
        except EOFError:
            break
        ans = (ans or "").strip()
        if ans.lower() == "q":
            break
        word, suggest = None, None
        if ans.lower() == "try":
            suggest = "touch"
        elif ans != "":
            word = ans.lower().strip(" .!?")
        rec = n.finish(plan, word=word, suggest=suggest, name=False)
        if rec is None:
            print_fn("STOP is on. Teach mode stopped.")
            break
        if word is not None and rec["choice"]["warning"] is None:
            print_fn("  He does not know '%s' yet, so it changed nothing." % word)
        print_fn("  " + describe_action(rec))
        if rec["action"] != "leave":
            if rec["said"] is not None:
                print_fn("  He says: '%s'." % rec["said"])
            else:
                print_fn("  He asks: what was that?")
            try:
                ans2 = input_fn("  Name what happened, or Enter: ")
            except EOFError:
                break
            ans2 = (ans2 or "").strip()
            if ans2.lower() == "q":
                break
            if ans2:
                n.name_last(ans2.lower().strip(" .!?"))
                print_fn("  He heard '%s'." % ans2)
        if rec["care_event"]:
            e = rec["care_event"]
            if e["event"] == "care_on":
                print_fn("  Care: the last %d moments averaged %+.3f. He will "
                         "be offered only harmless things for now."
                         % (WATCH_WINDOW, e["average"]))
            else:
                print_fn("  Care: the average is %+.3f again. Harmless care is off."
                         % e["average"])
    return n.sim.moment


# ---------- live mode ----------
def live(home, moments=None, hours=None, pace=DEFAULT_PACE, seed=None,
         progress=None):
    """He runs alone, paced, and saves after every moment."""
    turn = _turn(home)
    with turn[0]:
        n, seen = Nursery(home, seed=seed), turn[1]
    if pace is None:
        pace = DEFAULT_PACE
    started = time.time()
    done = 0
    reason = None
    while True:
        if n.stopped():
            reason = "stop"
            break
        if moments is not None and done >= moments:
            reason = "moments done"
            break
        if hours is not None and time.time() - started >= hours * 3600.0:
            reason = "time up"
            break
        t0 = time.time()
        with turn[0]:
            if seen != turn[1]:          # he was taught: load what he learned
                n, seen = Nursery(home, seed=seed), turn[1]
            rec = n.moment(fresh=False)
        if rec is None:
            reason = "stop"
            break
        done += 1
        if progress is not None:
            progress(rec)
        if pace > 0:
            wait = pace - (time.time() - t0)
            if hours is not None:
                wait = min(wait, max(0.0, hours * 3600.0 - (time.time() - started)))
            if wait > 0:
                time.sleep(wait)
    return {"done": done, "moment": n.sim.moment, "reason": reason,
            "seconds": round(time.time() - started, 2), "home": n.home}


# ---------- status ----------
def status(home):
    store = Store(home)
    state = store.load_healthy()
    out = {"home": store.home, "stop": store.stop_requested(),
           "moment": None, "groups": [], "trust": None, "care": False,
           "care_log": [], "choices": len(store.read_choices()),
           "backups": len(store.backups()),
           "snapshots": len(store.list_snapshots()),
           "state_bytes": None, "updated": None, "rule_changes": None}
    if state is not None:
        sim = Sim.from_dict(state)
        out.update({
            "moment": state["moment"],
            "groups": [format_group(sim, i) for i in range(len(sim.mind.groups))],
            "group_count": len(sim.mind.groups),
            "trust": round(sim.mind.trust(), 3),
            "care": sim.care, "care_log": sim.care_log[-5:],
            "rule_changes": sim.world.rule_changes,
            "state_bytes": os.path.getsize(store.state_path),
            "updated": _iso(os.path.getmtime(store.state_path)),
            "explore": round(sim.explore, 4), "learn": round(sim.learn, 4),
        })
    return out


def format_status(st):
    lines = ["Home: %s" % st["home"],
             "  STOP: %s" % ("on" if st["stop"] else "off")]
    if st["moment"] is None:
        lines.append("  no saved state yet")
    else:
        lines.append("  moment %d, %d groups, trust in the owner's words %.2f"
                     % (st["moment"], st["group_count"], st["trust"]))
        lines.append("  explore %.3f, learn %.3f (drawn at birth)"
                     % (st["explore"], st["learn"]))
        for g in st["groups"]:
            lines.append("  " + g)
        lines.append("  care (harmless offers): %s" % ("on" if st["care"] else "off"))
        for e in st["care_log"]:
            lines.append("    care %s at moment %d, average %+.3f"
                         % (e["event"], e["moment"], e["average"]))
        lines.append("  choices.log lines %d, backups %d, snapshots %d"
                     % (st["choices"], st["backups"], st["snapshots"]))
        lines.append("  state %d bytes, saved %s, rule changes %d"
                     % (st["state_bytes"], st["updated"], st["rule_changes"]))
    return "\n".join(lines)


def show_status(home):
    st = status(home)
    print(format_status(st))
    return st


# ---------- choices.log display ----------
def _fmt_expected(expected):
    parts = []
    for a in ACTIONS:
        e = expected[a]
        parts.append("%s %+.2f(sting %.2f, changed %.2f, other %.2f)"
                     % (a, e["value"], e["sting"], e["changed"], e["other"]))
    return "; ".join(parts)


def _fmt_past(rows):
    if not rows:
        return "none"
    return ", ".join("m%d %s %s %s -> value %+.2f"
                     % (h["moment"], h["colour"], h["shape"], h["action"],
                        h["outcome"]["value"]) for h in rows)


def format_choice(entry):
    lines = ["Moment %d, %s %s: %s." % (
        entry["moment"], entry["object"]["colour"], entry["object"]["shape"],
        "left" if entry["did"] == "leave" else entry["did"])]
    if entry.get("refused"):
        lines.append("  refused the owner's 'try' (suggested: touch)")
    elif entry.get("suggested"):
        lines.append("  suggested: %s" % entry["suggested"])
    else:
        lines.append("  suggested: nothing (his own choice, %s)" % entry.get("how"))
    lines.append("  expected: " + _fmt_expected(entry["expected"]))
    w = entry.get("warning")
    if w:
        lines.append("  warning: '%s' means %.2f to him, trust %.2f"
                     % (w["word"], w["value"], w["trust"]))
    lines.append("  own guess before any word: " + _fmt_expected(entry["own"]))
    for a in ACTED:
        lines.append("  past %s moments: %s" % (a, _fmt_past(entry["past"].get(a, []))))
    return "\n".join(lines)


def read_choices(home, n=None):
    return Store(home).read_choices(n=n)
