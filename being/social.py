"""Social: user model, social referencing, fading help, short conversations.

Elements 9, 10, 21. Numbers are in Parameters.md section 13. All numbers are
design choices.

A belief about the user is a guess, never a fact. The being asks the user only
when it is unsure about a task and no habit or rule covers it. Help fades after
two solo successes and comes back by one step after two failures.
"""
import re
import time

from . import memory, mind
from .drives import clamp

# --- user model: beliefs about the user (guesses only) ---
BELIEF_START = 0.5
BELIEF_STEP = 0.1
BELIEF_CAP_ONE_TASK = 0.6      # after a correct test in 1 task
BELIEF_CAP_TWO_TASKS = 0.7     # after a correct test in a second different task
BELIEF_MIN = 0.0
CLAIM_HELP = "the user's help works"

# --- social referencing: ask only when unsure about a task ---
UNCERTAIN_AT = 0.7

# --- fading help (scaffolding), scale 1-5 ---
HELP_LEVEL_MIN = 1
HELP_LEVEL_MAX = 5
HELP_OFF_AFTER = 2             # solo successes in a row: help turns off
HELP_BACK_AFTER = 2            # failures in a row: help comes back by 1 step

CONVERSATION_TAGS = ("conversation", "user", "social")

# --- word meaning: how a message feels, from -1 (cruel) to +1 (kind) ---
POSITIVE_WORDS = frozenset((
    "love", "loved", "loves", "loving", "like", "liked", "likes",
    "good", "great", "best", "kind", "kindness", "nice", "warm", "sweet",
    "thanks", "thank", "proud", "glad", "happy", "joy", "beautiful",
    "smart", "brave", "calm", "safe", "friend", "help", "helpful",
    "care", "welcome", "well", "wonderful", "amazing", "please",
    "hello", "hi", "hey",
))
NEGATIVE_WORDS = frozenset((
    "hate", "hated", "hates", "hating", "bad", "awful", "terrible",
    "horrible", "stupid", "idiot", "useless", "cruel", "ugly",
    "angry", "sad", "afraid", "scared", "worried", "upset", "hurt",
    "hurts", "pain", "broken", "wrong", "dumb", "fool", "trash",
    "garbage", "shut", "die", "kill", "lonely", "alone", "worst",
))
NEGATORS = frozenset((
    "not", "no", "never", "dont", "don't", "doesnt", "doesn't",
    "didnt", "didn't", "isnt", "isn't", "arent", "aren't", "wasnt",
    "wasn't", "werent", "weren't", "wont", "won't", "cant", "can't",
    "cannot", "couldnt", "couldn't", "shouldnt", "shouldn't", "wouldnt",
    "wouldn't", "hadnt", "hadn't", "hasnt", "hasn't", "havent", "haven't",
))
INTENSIFIERS = {"very": 1.5, "really": 1.5, "so": 1.3, "truly": 1.5,
               "extremely": 2.0}
NEGATION_WINDOW = 2
# Kind phrases: each one counts as one kind word.
KIND_PHRASES = (("miss", "you"), ("missed", "you"),
                ("mean", "a", "lot"), ("means", "a", "lot"))
# "mean" is unkind only after one of these words: "you are mean" is cruel,
# "what do you mean?" is not.
MEAN_UNKIND_AFTER = frozenset(("are", "you're", "so", "being", "very",
                               "really", "was"))


def _negated(tokens, start):
    window = tokens[max(0, start - NEGATION_WINDOW):start]
    return sum(1 for w in window if w in NEGATORS) % 2 == 1


def message_meaning(text):
    """How the words of a message feel, from -1 (cruel) to +1 (kind).

    A small word list with simple negation ("not love" is negative) and
    intensifiers ("very good" is stronger). A few kind phrases count as one
    kind word. Unknown words add nothing. The same words always give the
    same number.
    """
    text = str(text).lower().replace("\u2019", "'")   # curly apostrophe = '
    tokens = re.findall(r"[a-z']+", text)
    raw = 0.0
    used = [False] * len(tokens)
    for i in range(len(tokens)):
        for phrase in KIND_PHRASES:
            if tuple(tokens[i:i + len(phrase)]) == phrase:
                raw += -1.0 if _negated(tokens, i) else 1.0
                for j in range(i, i + len(phrase)):
                    used[j] = True
                break
    for i, tok in enumerate(tokens):
        if used[i]:
            continue
        if tok in POSITIVE_WORDS:
            base = 1.0
        elif tok in NEGATIVE_WORDS:
            base = -1.0
        elif tok == "mean" and i > 0 and tokens[i - 1] in MEAN_UNKIND_AFTER:
            base = -1.0
        else:
            continue
        if _negated(tokens, i):
            base = -base
        if i > 0 and tokens[i - 1] in INTENSIFIERS:
            base *= INTENSIFIERS[tokens[i - 1]]
        raw += base
    score = raw / (abs(raw) + 1.0) if raw else 0.0
    return round(clamp(score, -1.0, 1.0), 4)


# ---------- user model: beliefs as guesses ----------

def find_task(text, task_ids):
    """Return the task named in a user message, or None ("task A" or task_A)."""
    low = str(text).lower()
    for tid in task_ids:
        if tid.lower() in low:
            return tid
    m = re.search(r"task[\s_-]+([a-z0-9]+)", low)
    if m:
        cand = "task_" + m.group(1).upper()
        if cand in task_ids:
            return cand
    return None


def find_belief(state, claim=CLAIM_HELP):
    """The belief with this claim, or None. Beliefs live in user_model only."""
    for b in state.setdefault("user_model", []):
        if b.get("claim") == claim:
            return b
    return None


def note_user_tip(state, task):
    """A user message names a task: make or reopen the guess about the user.

    The guess starts at confidence 0.5 and is never a fact. It is tested when
    the being next solves this task.
    """
    if not task:
        return None
    b = find_belief(state)
    if b is None:
        b = {"claim": CLAIM_HELP, "confidence": BELIEF_START, "task": task,
             "source": "user_message", "tested": [], "right": 0, "wrong": 0,
             "pending": task, "cycle": state.get("cycle", 0)}
        state["user_model"].append(b)
    else:
        b["pending"] = task
    return b


def test_belief(state, task, correct):
    """Test the pending guess on one task result. Returns the belief or None.

    Correct in 1 task: +0.1, cap 0.6. Correct in a second, different task:
    +0.1, cap 0.7. The same task again does not raise it. Wrong: -0.1.
    """
    b = find_belief(state)
    if b is None or b.get("pending") != task:
        return None
    b["pending"] = None
    if correct:
        b["right"] = b.get("right", 0) + 1
        if task not in b.get("tested", []):
            b.setdefault("tested", []).append(task)
        cap = (BELIEF_CAP_TWO_TASKS if len(b.get("tested", [])) >= 2
               else BELIEF_CAP_ONE_TASK)
        b["confidence"] = round(min(cap, b["confidence"] + BELIEF_STEP), 4)
    else:
        b["wrong"] = b.get("wrong", 0) + 1
        b["confidence"] = round(max(BELIEF_MIN, b["confidence"] - BELIEF_STEP), 4)
    return b


# ---------- social referencing: ask only when unsure ----------

def uncertainty(state, task):
    """How unsure I am about a task: 1 - success / (tries + 1), in 0..1.

    A task never solved is fully unsure (1.0). Seven wins in nine tries gives
    0.3. No success yet means no confidence.
    """
    st = state.get("stats", {}).get(task, {})
    tries = st.get("tries", 0)
    succ = st.get("success", 0)
    return round(clamp(1.0 - succ / float(tries + 1)), 4)


def covers(state, task):
    """A habit or a notebook rule covers the task, so the being does not ask."""
    if mind.best_habit(state, task) is not None:
        return True
    return any(task in r.get("rule", "") for r in state.get("semantic", []))


def ask_target(state, task_ids):
    """The task I am most unsure about, or None when no question is needed.

    A task is open for a question when uncertainty >= 0.7, no habit or rule
    covers it, and help is not faded for it.
    """
    open_tasks = [t for t in task_ids
                  if not covers(state, t) and help_offered(state, t)
                  and uncertainty(state, t) >= UNCERTAIN_AT]
    if not open_tasks:
        return None
    return min(open_tasks, key=lambda t: (-uncertainty(state, t), t))


# ---------- fading help (scaffolding) ----------

def new_help():
    return {"level": 1, "offered": True, "solo": 0, "fails": 0,
            "helped": 0, "solo_total": 0, "fails_total": 0}


def help_state(state, task, create=True):
    """The help record for one task (created with defaults on first use)."""
    table = state.setdefault("help", {})
    h = table.get(task)
    if h is None and create:
        h = new_help()
        table[task] = h
    return h


def help_offered(state, task):
    """Help is offered until the being has two solo successes in a row."""
    if not task:
        return False
    h = help_state(state, task, create=False)
    return True if h is None else bool(h.get("offered", True))


def accept_help(state, task):
    """Take the hint only when help is offered and I am unsure (>= 0.7)."""
    return help_offered(state, task) and uncertainty(state, task) >= UNCERTAIN_AT


def record_help(state, task, success, helped):
    """Update task difficulty and the help offer after one solve attempt.

    Success: the task level rises by 1 step (last success + 1, cap 5). A solo
    success adds to the solo streak; two in a row turn help off. A helped
    success resets the solo streak. A failure resets the solo streak; two
    failures in a row bring help back and lower the level by 1 step (min 1).
    """
    h = help_state(state, task)
    if success:
        h["level"] = min(HELP_LEVEL_MAX, h["level"] + 1)
        h["fails"] = 0
        if helped:
            h["solo"] = 0
            h["helped"] = h.get("helped", 0) + 1
        else:
            h["solo"] = h.get("solo", 0) + 1
            h["solo_total"] = h.get("solo_total", 0) + 1
            if h["solo"] >= HELP_OFF_AFTER:
                h["offered"] = False
    else:
        h["fails"] = h.get("fails", 0) + 1
        h["fails_total"] = h.get("fails_total", 0) + 1
        h["solo"] = 0
        if h["fails"] >= HELP_BACK_AFTER:
            h["offered"] = True
            h["level"] = max(HELP_LEVEL_MIN, h["level"] - 1)
            h["fails"] = 0
    return h


# ---------- short conversations: one diary line ----------
CONVERSATION_BASE_AFFECT = 0.3


def conversation_affect(message=0.0):
    """Memory valence of one conversation: the base 0.3 plus word meaning."""
    return round(clamp(CONVERSATION_BASE_AFFECT + float(message), -1.0, 1.0), 4)


def save_conversation(state, reply, affect=CONVERSATION_BASE_AFFECT):
    """Save the short conversation (user words + my reply) as ONE diary line.

    The user messages of one cycle and the being's reply in that cycle become
    one record. Source user_message, confidence 0.7. Affect starts at 0.3 for
    the social contact and adds the meaning of the words (from -1 to +1).
    """
    texts = state.get("conversation") or []
    if not texts:
        return None
    state["conversation"] = []
    said = " / ".join(t.strip() for t in texts if t and t.strip()) or "(no words)"
    event = "conversation: user said: %s; %s" % (said, reply)
    return memory.add_episode(
        state, event, tags=list(CONVERSATION_TAGS), source="user_message",
        confidence=0.7, affect=float(affect), time_str=time.strftime("%Y-%m-%dT%H:%M:%S"))
