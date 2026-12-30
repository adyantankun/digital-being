"""The cycle: senses -> drives -> goals -> choice -> act -> appraisal -> memory -> words.

Step 1 thin slice: all six systems small, no LLM, no fly data, with the fence.
Step 1.1 adds delta v0.2: sleep-gated self-change, growth counters, two small channels.
Step 2 deepens the Mind: attention narrowing, habits (with safety override and
inhibition cost), overlapping strategies, curiosity by learning progress.
Step 3 deepens the Heart: fuller appraisal, burst fade, mood in goal scores,
serotonin-like patience, more sleep unlocks, drive set-point/decay self-change,
regulation actions (label, reappraise).
Step 4 deepens Memory and Self: a self-summary built only from records,
richer reflection, and a summary refresh with a sleep log in sleep.
Step 5 deepens the Social: user model (beliefs as guesses), asking only when
unsure, fading help, and short conversations saved as one diary line.
Step 6 deepens Words: the LLM in four places (narrator, wish ideas, night note,
chat) with template fallback, a number-safety check, and a Drive copy of the
state every 10 cycles.
Step 9 adds the habits switch in limits.json and keeps the last 100 reflection
rows.
Phase 2: message meaning moves feelings, the diary has a visible reply field,
and a chat reply gets the language-model call before other places.
Live fixes: the model speaks only in chat unless limits llm.places lists
other places; the chat prompt uses plain words, no numbers and no JSON.
"""
import random
import time

from . import (appraisal, drive, drives, goals, memory, mind, narrator, reflect,
               social, words)
from .drives import clamp, need
from .store import Store
from .world import World

GOAL_FOCUS = 7
FOCUS_ITEMS = 7
ACTION_COST = 0.02
SWITCH_COST = 0.05
REFLECT_EVERY = 20
REFLECT_LOG_MAX = 100
FAIL_STRESS = 0.05
FAIL_COMPETENCE = -0.02
REWARD_SCALE = 4.0       # raw need change is divided by this before learning
HABIT_REWARD_MIN = 0.05  # habits grow only when the action relieves real need


def new_state():
    return {
        "schema": 1, "cycle": 0, "name": "Being",
        "traits": {"curiosity": 0.6, "caution": 0.5, "creativity": 0.4, "sociability": 0.5},
        "drives": drives.new_drives(),
        "streaks": {k: 0 for k in drives.DRIVES},
        "affect": {"valence": 0.0, "arousal": 0.0, "mood": 0.0},
        "channels": {"dopamine": 0.5, "norepinephrine": 0.0,
                     "cortisol": 0.5, "oxytocin": 0.5, "serotonin": 0.5},
        "q": {}, "expect": {},
        "affect_params": {"stress_sensitivity": 0.5},
        "proposals": [], "self_mod_log": [], "unlock_log": [],
        "unlocks": {"social_warmth": False, "explore_joy": False,
                    "failure_tolerance": False, "solve_pride": False},
        "counters": {"social_exchange": 0, "solve_success": 0,
                     "frustration": 0, "explore": 0},
        "last_certainty": 0.5,
        "sleep_pressure": 0.0, "sleep_bump": 0.0, "idle": 0, "sleeps": 0,
        "willpower": 1.0,
        "work": {"focus": [], "goal": None, "task": None, "ask_task": None,
                 "last_goal": None, "goal_cycles": 0},
        "seen": {}, "stats": {}, "procedural": {}, "strategies": {},
        "episodic": [], "semantic": [], "next_event_id": 1,
        "self_summary": [], "sleep_log": [],
        "user_model": [], "help": {}, "conversation": [],
        "llm_log": [], "llm_calls": {"cycle": -1, "count": 0}, "wish_ideas": [],
        "drive_log": [],
        "appraisals": [], "reflect_log": [], "last_reflection": 0, "last_ask": -10,
        "inbox": [],
    }


def _upgrade(state):
    """Fill in fields that were added after this state file was first saved."""
    base = new_state()
    for k, v in base.items():
        state.setdefault(k, v)
    for group in ("channels", "affect_params", "unlocks", "counters", "work"):
        for k, v in base[group].items():
            state[group].setdefault(k, v)
    return state


class Being:
    def __init__(self, home, seed=0, llm=None):
        self.store = Store(home)
        self.store.restore_if_needed()   # only if self.json is missing or damaged
        self.rng = random.Random(seed)
        self.world = World(self.store.sandbox)
        self.llm = llm                 # optional text caller for tests or a model
        self._llm_note = None
        self._message_meaning = 0.0    # feeling carried from this cycle's words
        loaded = self.store.load()
        self.state = _upgrade(loaded) if loaded else new_state()

    # ---------- Body: senses (element 3) ----------
    def user_message(self, text):
        st = self.state
        if len(st["inbox"]) < FOCUS_ITEMS:
            st["inbox"].append({"text": text, "aim": text, "confidence": 0.5})
        st["idle"] = 0
        self.store.save(st)

    def _read_inbox_file(self):
        """Read messages left in inbox.txt (e.g. from another process) into the inbox."""
        st = self.state
        path = self.store.inbox_path
        lines = []
        try:
            with open(path, "r", encoding="utf-8") as f:
                lines = [ln.strip() for ln in f if ln.strip()]
        except (OSError, FileNotFoundError):
            return
        # clear the file so each message is read once
        try:
            with open(path, "w", encoding="utf-8"):
                pass
        except OSError:
            pass
        for line in lines:
            st["inbox"].append({"text": line, "aim": line, "confidence": 0.5})

    def _senses(self):
        st = self.state
        self._read_inbox_file()
        items, st["inbox"] = st["inbox"][:FOCUS_ITEMS], []
        ids = self.world.task_ids()
        asked = st["work"].get("ask_task")
        st["work"]["ask_task"] = None
        meanings = []
        for i, it in enumerate(items):
            meanings.append(social.message_meaning(it["text"]))
            drives.change(st["drives"], "social", 0.25)
            ch = st["channels"]
            ch["oxytocin"] = round(clamp(0.8 * ch["oxytocin"] + 0.2 * 1.0), 4)
            st["counters"]["social_exchange"] += 1
            st["conversation"].append(it["text"])
            tid = social.find_task(it["text"], ids)
            if tid is None and i == 0 and asked:
                tid = asked            # a reply to my own question
            if tid:
                social.note_user_tip(st, tid)
            self._focus("heard: " + it["text"])
        # a message kept from a blocked cycle still adds its meaning
        self._message_meaning = round(
            clamp(self._message_meaning + sum(meanings), -1.0, 1.0), 4)
        return items

    def _focus(self, item):
        f = self.state["work"]["focus"]
        f.append(item)
        del f[:-mind.attention_limit(self.state)]

    # ---------- Words / Self ----------
    def _words(self, place, prompt, template):
        """Try the LLM for one place. Returns (text, status); fallback = template."""
        res = words.call(self.state, self.store.limits(), place, prompt, caller=self.llm)
        if res["status"] == "used":
            return res["text"], "used"
        if res["status"] == "ignored" and res.get("note"):
            self._llm_note = res["note"]
        return template, res["status"]

    def _wish_idea(self, cands, notes):
        """Wish ideas place: words only. Code keeps the goals and every number."""
        st = self.state
        pushed = [c for c in cands if c.get("pushed")]
        if not pushed:
            return
        top = pushed[0]
        res = words.call(st, self.store.limits(), "wishes",
                         words.wish_prompt(words.snapshot(st),
                                           [c["id"] for c in cands], top["id"]),
                         caller=self.llm)
        if res["status"] == "used":
            ideas = st.setdefault("wish_ideas", [])
            ideas.append({"cycle": st["cycle"], "goal": top["id"], "idea": res["text"]})
            del ideas[:-10]
            notes.append("Idea: " + res["text"])
        elif res["status"] == "ignored" and res.get("note"):
            self._llm_note = res["note"]

    def reflect(self, use_llm=True):
        st = self.state
        st["last_reflection"] = st["cycle"]
        text, entry = reflect.run(st)
        if use_llm:
            draft, status = self._words(
                "night_note", words.night_note_prompt(words.snapshot(st), text, entry), text)
        else:
            draft, status = text, "off"   # the one call is held for chat
        if status == "used":            # the LLM drafts the words, never the change
            entry["template_text"] = text
            entry["text"] = draft
        entry["words"] = "llm" if status == "used" else "template"
        st["reflect_log"].append(entry)
        del st["reflect_log"][:-REFLECT_LOG_MAX]
        return draft

    # ---------- Learning (element 19) ----------
    def learn(self, key, actual, r_raw):
        st = self.state
        ch = st["channels"]
        v = st["q"].get(key, 0.0)
        # V(next) = V(now): the value of trying this task again. Patience
        # (serotonin-like) raises gamma, so the future weighs more (Step 3).
        # Scale raw need change so learned values keep room to differ.
        delta = r_raw / REWARD_SCALE + appraisal.gamma(st) * v - v
        expected = st["expect"].get(key, 0.5)
        surprise = abs(actual - expected) >= 0.5
        ch["norepinephrine"] = 1.0 if surprise else max(0.0, ch["norepinephrine"] * 0.7)
        st["expect"][key] = 0.7 * expected + 0.3 * actual
        # a surprise raises the learning rate for this very update (same trial)
        alpha = 0.2 * (2.0 if ch["norepinephrine"] > 0.3 else 1.0)
        st["q"][key] = clamp(v + alpha * delta, -1.0, 1.0)
        ch["dopamine"] = clamp(0.5 + delta, 0.0, 1.0)
        if surprise:
            st["sleep_bump"] = 0.02
        return {"delta": round(delta, 4), "alpha": alpha, "surprise": surprise}

    # ---------- Mind: act (element 11) ----------
    def act(self, action, task=None, goal_id=None, about=None):
        st = self.state
        limits = self.store.limits()
        if action not in limits["allowed_actions"]:
            # keep both the words and their feeling for the next allowed action
            out = "blocked"
            self._log(goal_id or action, action, out,
                      narrator.line(st, goal_id or action, action, out))
            self.store.save(st)
            return {"outcome": out, "reason": "not in allowed actions"}
        message = self._message_meaning
        self._message_meaning = 0.0

        need_before = drives.total_need(st["drives"])
        switch = False
        if task is not None and st["work"]["task"] is not None and task != st["work"]["task"]:
            drives.change(st["drives"], "order", -SWITCH_COST)
            switch = True
        if task is not None:
            st["work"]["task"] = task
        st["work"]["goal"] = goal_id or action
        appraisal.note_goal_kept(st, goal_id or action)
        if goal_id:
            self._focus("goal: " + goal_id)

        ev = {"kind": "caution", "newness": 0.0, "goal_fit": 0.0, "certainty": 0.7,
              "causality": 0.5, "control": 0.5, "norm_fit": 1.0, "seen": 0}
        actual = 1.0
        outcome = "done"
        strategy = None
        reply = None

        if action == "explore":
            tid = task
            n_seen = st["seen"].get(tid, 0)
            self.world.read(tid)
            st["seen"][tid] = n_seen + 1
            drives.apply_effects(st["drives"], goals.effects_for("explore"))
            st["counters"]["explore"] += 1
            outcome = "seen"
            ev.update({"kind": "curiosity", "newness": 1.0, "goal_fit": 0.4,
                       "certainty": 0.8, "control": 0.8, "seen": n_seen})
        elif action == "solve":
            tid = task
            n_seen = st["seen"].get(tid, 0)
            helped = social.accept_help(st, tid)
            strategy = mind.pick_strategy(st, tid)
            res = self.world.solve(tid, strategy, rng=self.rng)
            st["seen"][tid] = n_seen + 1        # a solve is an exposure too
            stats = st["stats"].setdefault(tid, {"tries": 0, "success": 0})
            stats["tries"] += 1
            stats.setdefault("recent", [])
            stats["recent"].append(1.0 if res["correct"] else 0.0)
            del stats["recent"][:-goals.PROGRESS_MEMORY]
            mind.record_strategy(st, tid, strategy, res["correct"])
            if res["correct"]:
                outcome = "success"
                pay = self.world.pay(tid)
                drives.apply_effects(st["drives"], goals.effects_for("solve", scale=pay))
                stats["success"] += 1
                st["counters"]["solve_success"] += 1
                ev.update({"kind": "creativity", "newness": 0.2, "goal_fit": 0.8,
                           "certainty": 0.8, "control": 0.8, "seen": n_seen})
                actual = 1.0
            else:
                outcome = "failure"
                drives.apply_effects(st["drives"], goals.FAILURE_EFFECTS["solve"])
                st["counters"]["frustration"] += 1
                ev.update({"kind": "caution", "newness": 0.2, "goal_fit": -0.6,
                           "certainty": 0.7, "control": 0.3, "seen": n_seen})
                actual = 0.0
            social.test_belief(st, tid, res["correct"])
            social.record_help(st, tid, res["correct"], helped)
            if helped and res["correct"]:
                ev["helped"] = True
        elif action == "rest":
            drives.apply_effects(st["drives"], goals.effects_for("rest"))
            st["willpower"] = min(1.0, st.get("willpower", 1.0) + 0.05)
            outcome = "rested"
            ev.update({"kind": "caution", "newness": 0.0, "goal_fit": 0.3,
                       "certainty": 0.7, "control": 0.7})
        elif action == "ask":
            st["last_ask"] = st["cycle"]
            st["work"]["ask_task"] = about
            outcome = "waiting for user"
            drives.apply_effects(st["drives"], goals.effects_for("ask"))
            ev.update({"kind": "social", "newness": 0.4, "goal_fit": -0.1,
                       "certainty": 0.5, "control": 0.3, "social": True})
        elif action == "label":
            outcome = "labelled"
            drives.apply_effects(st["drives"], goals.effects_for("label"))
            ev.update({"kind": "caution", "newness": 0.0, "goal_fit": 0.0,
                       "certainty": 0.5, "control": 0.5, "causality": 0.5})
        elif action == "reappraise":
            ep = memory.last_negative(st)
            drives.apply_effects(st["drives"], goals.effects_for("reappraise"))
            if ep is None:
                outcome = "nothing to reappraise"
                actual = 0.0
                ev.update({"kind": "caution", "newness": 0.0, "goal_fit": 0.0,
                           "certainty": 0.5, "control": 0.5})
            else:
                memory.reappraise(st, ep)
                outcome = "reappraised event %d" % ep["id"]
                ev.update({"kind": "caution", "newness": 0.0, "goal_fit": 0.3,
                           "certainty": 0.7, "control": 0.7})
        elif action == "sleep":
            outcome = "slept"

        need_after = drives.total_need(st["drives"])
        app = appraisal.appraise(st, ev, regulation=("label" if action == "label" else None),
                                 need_change=need_before - need_after, message=message)
        r_raw = need_before - need_after
        key = goals.q_key(action, task)
        self.learn(key, actual, r_raw)
        if action in mind.HABIT_ACTIONS and outcome in ("seen", "success", "rested", "failure"):
            # A habit grows only when the action still relieves a need.
            mind.learn_habit(st, action, task,
                             success=(outcome != "failure" and r_raw >= HABIT_REWARD_MIN))
        st["appraisals"].append({
            "newness": app["newness"], "goal_fit": ev["goal_fit"],
            "social": bool(ev.get("social")),
            "success": actual == 1.0 and key is not None,
        })
        event_text = ("%s %s: %s" % (action, task or "", outcome)).replace("  ", " ").strip()
        tags = ([action, task or action, outcome]
                + (["social"] if ev.get("social") else []))
        if ev.get("helped"):
            tags.append("helped")
        if about:
            tags.append(about)
        memory.add_episode(
            st, event_text, tags=tags, source="own_action", confidence=1.0,
            affect=app["valence"], time_str=time.strftime("%Y-%m-%dT%H:%M:%S"))
        said = list(st.get("conversation") or [])
        if said:
            reply = "I chose %s%s: %s" % (action, " " + task if task else "", outcome)
            reply, _ = self._words(
                "chat", words.chat_prompt(words.snapshot(st), said, reply), reply)
            social.save_conversation(st, reply, affect=social.conversation_affect(message))
        return {"outcome": outcome, "switch": switch, "valence": app["valence"],
                "r_raw": round(r_raw, 4), "key": key, "touch": ev.get("kind"),
                "strategy": strategy, "about": about, "reply": reply,
                "helped": bool(ev.get("helped"))}

    # ---------- Memory & Self: sleep (element 16) ----------
    def sleep_once(self):
        st = self.state
        summary = memory.sleep_consolidate(st, self.rng)
        limits = self.store.limits()
        used, mods = memory.apply_proposals(st, limits)
        summary["self_changes"] = mods
        left = max(0.0, memory.SELF_MOD_CAP_PER_SLEEP - used)
        summary["traits"] = memory.update_traits(st, budget=left)
        summary["unlocks"] = memory.maybe_unlock(st, limits)
        memory.refresh_summary(st)          # after self-changes, so the summary sees them
        summary["summary_lines"] = len(st["self_summary"])
        # Phase 1: sleep restores order/energy and lowers stress.
        st["drives"]["order"]["x"] = max(st["drives"]["order"]["x"], drives.SLEEP_ORDER)
        st["drives"]["stress"]["x"] = round(
            st["drives"]["stress"]["x"] * drives.SLEEP_STRESS_FACTOR, 4)
        st["drives"]["tiredness"]["x"] = 0.10
        st["sleep_pressure"] = 0.0
        st["idle"] = 0
        st["willpower"] = 1.0
        st["sleeps"] = st.get("sleeps", 0) + 1
        return summary

    # ---------- Log (element 5) ----------
    def _log(self, goal, action, outcome, text, habit=None, reply=None):
        st = self.state
        entry = {
            "time": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "cycle": st["cycle"],
            "drives": {k: round(st["drives"][k]["x"], 3) for k in st["drives"]},
            "goal": goal,
            "action": action,
            "outcome": outcome,
            "emotion": {k: round(st["affect"][k], 3) for k in ("valence", "arousal", "mood")},
            "text": text,
            "habit": habit,
            "reply": reply,
        }
        self.store.append_log(entry)

    # ---------- The cycle (element 1) ----------
    def _choose_action(self, chosen, close, notes):
        """Habits fire before the goal list. Returns the log pieces."""
        st = self.state
        limits = self.store.limits()
        # the fence file carries one switch for the side-by-side test (Step 9)
        habits_on = limits.get("habits", {}).get("enabled", True)
        habit = mind.best_habit(st, st["work"]["task"]) if habits_on else None
        habit_status = None
        about = None
        if habit is not None:
            status, use = mind.decide(st, habit, chosen, limits)
            habit_status = status
            if use is not None:
                habit["fired"] = habit.get("fired", 0) + 1
                goal, action, task = "habit " + use["action"], use["action"], use.get("task")
            else:
                habit["overridden"] = habit.get("overridden", 0) + 1
                goal, action, task = chosen["id"], chosen["action"], chosen["task"]
                about = chosen.get("about")
        else:
            goal, action, task = chosen["id"], chosen["action"], chosen["task"]
            about = chosen.get("about")
        result = self.act(action, task, goal_id=goal, about=about)
        template = narrator.line(st, goal, action, result["outcome"])
        text, _ = self._words(
            "narrator", words.narrator_prompt(words.snapshot(st), goal, action,
                                             result["outcome"]), template)
        if close and habit_status is None:
            text += " Two goals were close."
        if habit_status == "fired":
            text += " A habit fired."
        elif habit_status == "overridden_goal":
            text += " I held a habit back."
        elif habit_status == "overridden_safety":
            text += " The safety check stopped a habit. Habit overridden."
        if result.get("helped"):
            text += " A hint helped."
        if self._llm_note:
            text += " " + self._llm_note
            self._llm_note = None
        if notes:
            text += " " + " ".join(notes)
        self._log(goal, action, result["outcome"], text, habit=habit_status,
                  reply=result.get("reply"))
        self.store.save(st)
        return goal

    def _drive_check(self):
        """Save a copy of the state to the Drive folder every N cycles (Step 6)."""
        st = self.state
        cfg = self.store.limits().get("drive", {})
        every = max(1, int(cfg.get("every", drive.DEFAULT_EVERY)))
        if not cfg.get("enabled", True) or st["cycle"] % every != 0:
            return None
        res = drive.save_state(self.store, st, cfg)
        log = st.setdefault("drive_log", [])
        log.append(res)
        del log[:-drive.DRIVE_LOG_MAX]
        self.store.save(st)
        return res

    def tick(self):
        st = self.state
        if self.store.stop_requested():
            return "stopped"
        st["cycle"] += 1
        st["idle"] += 1
        self._llm_note = None
        self._senses()
        said_now = bool(st.get("conversation"))
        drives.tick(st, self.rng)
        appraisal.fade(st)
        appraisal.update_channels(st)

        notes = []
        if st["cycle"] - st["last_reflection"] >= REFLECT_EVERY:
            notes.append(self.reflect(use_llm=not said_now))

        if drives.sleep_due(st):
            message = self._message_meaning
            self._message_meaning = 0.0
            if message:
                appraisal.appraise(st, {"kind": "social", "newness": 0.0,
                                        "goal_fit": 0.0, "certainty": 0.7,
                                        "causality": 0.0, "control": 0.0},
                                  need_change=0.0, message=message)
            said = list(st.get("conversation") or [])
            reply = None
            if said:
                reply = "I chose sleep: slept"
                reply, _ = self._words(
                    "chat", words.chat_prompt(words.snapshot(st), said, reply), reply)
                social.save_conversation(st, reply, affect=social.conversation_affect(message))
            summary = self.sleep_once()
            outcome = ("kept %d memories, %d new rules, %d self-changes, %d summary lines"
                       % (summary["kept"], summary["rules"], len(summary["self_changes"]),
                          summary.get("summary_lines", len(st.get("self_summary", [])))))
            template = narrator.sleep_line(st) + " " + narrator.line(st, "sleep", "sleep", outcome)
            text, _ = self._words(
                "narrator", words.narrator_prompt(words.snapshot(st), "sleep", "sleep",
                                                 outcome), template)
            if self._llm_note:
                text += " " + self._llm_note
                self._llm_note = None
            if notes:
                text += " " + " ".join(notes)
            self._log("sleep", "sleep", outcome, text, reply=reply)
            self.store.save(st)
            self._drive_check()
            return "sleep"

        cands = goals.generate(st, self.world, rng=self.rng)
        if not said_now:
            self._wish_idea(cands, notes)
        chosen, scored, close = goals.select(st, cands)
        goal = self._choose_action(chosen, close, notes)
        self._drive_check()
        return goal

    # ---------- Viewer (element 6): text only ----------
    def print_summary(self, n=5):
        st = self.state
        lines = self.store.log_lines()[-n:]
        out = ["Name: %s  cycle: %d" % (st["name"], st["cycle"])]
        out.append("Drives: " + "  ".join(
            "%s=%.2f" % (k, st["drives"][k]["x"]) for k in drives.DRIVES))
        for ln in lines:
            out.append("  [%d] %s -> %s" % (ln["cycle"], ln["goal"], ln["outcome"]))
        return "\n".join(out)
