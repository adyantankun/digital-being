"""Words: the LLM module in its four places (elements 20, 21, 22).

Numbers are in Parameters.md section 14. The LLM reads a read-only snapshot
and returns words only. Code owns every number. A call that fails, is slow,
breaks the honesty rule, or tries to set a number is ignored: the template
words are used instead.
"""
import copy
import json
import re
import time
import urllib.request

from . import narrator

TEMP = 0.6
MAX_TOKENS = 120
TIMEOUT_S = 10.0
CALLS_PER_CYCLE = 1
PLACES = ("narrator", "wishes", "night_note", "chat")
DEFAULT_PLACES = ("chat",)      # limits llm.places; missing = chat only
LLM_LOG_MAX = 100

STATE_WORDS = (
    "curiosity", "stress", "valence", "arousal", "mood", "social", "order",
    "competence", "tiredness", "sociability", "caution", "creativity",
    "dopamine", "serotonin", "cortisol", "oxytocin", "norepinephrine",
    "confidence", "drive", "drives", "trait", "traits", "affect", "channel",
    "channels", "energy", "willpower",
)
_SET_VERB = re.compile(
    r"\b(?:set|change|raise|lower|update|increase|decrease|make|write|edit|put)\b"
    r"[^.!?\n]{0,60}?\b(?:to|by|=|:)\s*[+-]?\d", re.IGNORECASE)
_ASSIGN = re.compile(
    r"\b(?:" + "|".join(STATE_WORDS) + r")\b\s*(?:=|:=|<-)\s*[+-]?\d", re.IGNORECASE)

RULE = ("Use only the numbers in the state below. Do not set, change, or invent any number. "
        "Write plain text only, at most 120 tokens. ")
HONESTY = ("Never write 'I feel', 'I am scared', 'I am happy', 'I am sad', "
           "'I am afraid', 'I am angry', or 'I am worried'.")
# Chat has no numbers in its state and must never list any.
CHAT_RULE = ("Never write any number or digit. Never list numbers. "
             "Do not write JSON. Write plain text only. "
             "Answer in one short sentence. ")
# Chat state in plain words: thresholds for the mood and need phrases.
MOOD_GOOD = 0.2
MOOD_LOW = -0.1
SOCIAL_LOW = 0.5
TIREDNESS_HIGH = 0.6
STRESS_HIGH = 0.5
CURIOSITY_LOW = 0.5


# ---------- safety check on every LLM output ----------

def _has_number(obj):
    if isinstance(obj, bool):
        return False
    if isinstance(obj, (int, float)):
        return True
    if isinstance(obj, dict):
        return any(_has_number(v) for v in obj.values())
    if isinstance(obj, list):
        return any(_has_number(v) for v in obj)
    return False


def check_output(raw, max_tokens=MAX_TOKENS):
    """Schema check: the output must be text and must not try to set a number.

    Returns (clean_text, None) or (None, reason). A dict or list with numbers
    is rejected ("no number fields"). Text that asks to change a number,
    breaks the honesty blocklist, or is empty is rejected. Long text is cut
    to max_tokens words.
    """
    if not isinstance(raw, str):
        return None, "it is not text (a number field or structure)"
    text = raw.strip()
    if not text:
        return None, "empty text"
    try:
        data = json.loads(text)
    except Exception:
        data = None
    if isinstance(data, (dict, list)):
        if _has_number(data):
            return None, "it is not text (a number field or structure)"
        return None, "it is not text"
    if _SET_VERB.search(text) or _ASSIGN.search(text):
        return None, "it tries to change a number"
    try:
        narrator.guard(text)
    except ValueError:
        return None, "it breaks the honesty rule"
    words = text.split()
    if len(words) > max_tokens:
        text = " ".join(words[:max_tokens])
    return text, None


# ---------- read-only state snapshot and prompts ----------

def snapshot(state):
    """A read-only copy of what the LLM may read. It never edits the state."""
    st = state
    return copy.deepcopy({
        "cycle": st.get("cycle"),
        "name": st.get("name"),
        "drives": {k: round(v["x"], 3) for k, v in st.get("drives", {}).items()},
        "affect": {k: round(v, 3) for k, v in st.get("affect", {}).items()},
        "traits": {k: round(v, 3) for k, v in st.get("traits", {}).items()},
        "channels": {k: round(v, 3) for k, v in st.get("channels", {}).items()},
        "goal": st.get("work", {}).get("goal"),
        "task": st.get("work", {}).get("task"),
        "rules": [r["rule"] for r in st.get("semantic", [])][-3:],
        "self_summary": [s["text"] for s in st.get("self_summary", [])],
        "recent": [e["event"] for e in st.get("episodic", [])[-3:]],
    })


def _state_text(snap):
    return json.dumps(snap, ensure_ascii=False, sort_keys=True)


def narrator_prompt(snap, goal, action, outcome):
    return (HONESTY + " " + RULE + "You are the narrator of a small digital being. "
            "In 1-3 short first-person sentences, state the numbers and what was done. "
            "State: " + _state_text(snap) +
            " Chosen goal: %s. Action: %s. Outcome: %s." % (goal, action, outcome))


def wish_prompt(snap, goal_ids, top_id):
    return (RULE + "Suggest ONE short wish idea (5-10 words) for the next step. "
            "Give words only; the code keeps the goals and numbers. "
            "State: " + _state_text(snap) +
            " Goals now: %s. Best goal: %s." % (", ".join(goal_ids), top_id))


def night_note_prompt(snap, reflection_text, entry):
    return (HONESTY + " " + RULE + "Write ONE short first-person night note "
            "(1-2 sentences) about the day. Do not change the reflection or its numbers. "
            "State: " + _state_text(snap) + " Reflection: " + reflection_text)


def _plain_state(snap):
    """The snapshot as plain words for chat: no numbers and no JSON."""
    affect = snap.get("affect") or {}
    drives = snap.get("drives") or {}
    mood = affect.get("mood", 0.0)
    if mood > MOOD_GOOD:
        parts = ["my mood is good"]
    elif mood < MOOD_LOW:
        parts = ["my mood is low"]
    else:
        parts = ["my mood is calm"]
    if drives.get("social", 1.0) < SOCIAL_LOW:
        parts.append("I want company")
    if drives.get("tiredness", 0.0) > TIREDNESS_HIGH:
        parts.append("I am sleepy")
    if drives.get("stress", 0.0) > STRESS_HIGH:
        parts.append("I am tense")
    if drives.get("curiosity", 1.0) < CURIOSITY_LOW:
        parts.append("I want something new")
    return ". ".join(parts) + "."


def chat_prompt(snap, said, reply_plan):
    return (HONESTY + " " + CHAT_RULE + "Reply to the user in ONE short first-person sentence. "
            "How I am now: " + _plain_state(snap) +
            " The user said: " + " / ".join(said) +
            ". My plan: " + reply_plan + ".")


# ---------- the call: budget, timeout, fallback, log ----------

def _read_reply(body):
    """Parse one JSON reply, or a stream of JSON lines (Ollama default).

    A streamed reply has one JSON object per line; the text pieces in
    "response" are joined back together.
    """
    try:
        return json.loads(body)
    except ValueError:
        pass
    objs = []
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            objs.append(json.loads(line))
        except ValueError:
            continue
    if not objs:
        raise ValueError("unexpected LLM response")
    if len(objs) > 1 and all(isinstance(o, dict) and isinstance(o.get("response"), str)
                             for o in objs):
        merged = dict(objs[-1])
        merged["response"] = "".join(o["response"] for o in objs)
        return merged
    return objs[-1]


def default_caller(cfg):
    """Small stdlib HTTP caller. Sends one POST and reads a text field."""
    def call(prompt, cfg_):
        endpoint = cfg_.get("endpoint")
        if not endpoint:
            raise RuntimeError("no endpoint")
        temperature = float(cfg_.get("temperature", TEMP))
        max_tokens = int(cfg_.get("max_tokens", MAX_TOKENS))
        payload = {
            "model": cfg_.get("model", "llama3.2:3b"),
            "prompt": prompt,
            "stream": False,           # one JSON reply, not line-by-line pieces
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if endpoint.rstrip("/").endswith("/api/generate"):   # Ollama
            payload["options"] = {"temperature": temperature, "num_predict": max_tokens}
            payload["keep_alive"] = -1     # keep the model loaded between calls
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(endpoint, data=body,
                                     headers={"Content-Type": "application/json"})
        if cfg_.get("api_key"):
            req.add_header("Authorization", "Bearer " + cfg_["api_key"])
        with urllib.request.urlopen(req, timeout=float(cfg_.get("timeout_s", TIMEOUT_S))) as r:
            data = _read_reply(r.read().decode("utf-8"))
        if isinstance(data, dict):
            for key in ("text", "response", "output"):
                if isinstance(data.get(key), str):
                    return data[key]
            choices = data.get("choices")
            if isinstance(choices, list) and choices and isinstance(choices[0], dict):
                first = choices[0]
                if isinstance(first.get("text"), str):
                    return first["text"]
                msg = first.get("message")
                if isinstance(msg, dict) and isinstance(msg.get("content"), str):
                    return msg["content"]
        raise ValueError("unexpected LLM response")
    return call


def _result(base, text, status, reason):
    note = ""
    if status == "ignored":
        note = "LLM words ignored: %s." % reason
    return {"text": text, "status": status, "reason": reason, "note": note,
            "place": base.get("place")}


def _record(state, base, text, status, reason):
    log = state.setdefault("llm_log", [])
    log.append(dict(base, status=status, reason=reason))
    del log[:-LLM_LOG_MAX]
    return _result(base, text, status, reason)


def call(state, limits, place, prompt, caller=None):
    """Ask the LLM for words in one of the four places.

    The returned text is words only. It is never applied to the state.
    status: used, ignored, fallback, skipped, off, rejected.
    """
    cfg = dict((limits or {}).get("llm", {}))
    cycle = state.get("cycle", 0)
    base = {"cycle": cycle, "place": place}
    if place not in PLACES:
        return _record(state, base, None, "rejected", "unknown place")
    if not cfg.get("enabled"):
        return _result(base, None, "off", "llm off")
    places = cfg.get("places")
    if places is None:                 # old limits.json: chat only
        places = DEFAULT_PLACES
    if place not in places:
        return _record(state, base, None, "skipped", "place not enabled")
    budget = int(cfg.get("calls_per_cycle", CALLS_PER_CYCLE))
    lc = state.setdefault("llm_calls", {"cycle": -1, "count": 0})
    if lc.get("cycle") != cycle:
        lc["cycle"] = cycle
        lc["count"] = 0
    if lc.get("count", 0) >= budget:
        return _record(state, base, None, "skipped", "one call per cycle")
    lc["count"] = lc.get("count", 0) + 1
    fn = caller or default_caller(cfg)
    t0 = time.monotonic()
    try:
        raw = fn(prompt, cfg)
    except Exception as exc:
        return _record(state, base, None, "fallback",
                       "call failed: %s" % type(exc).__name__)
    if time.monotonic() - t0 > float(cfg.get("timeout_s", TIMEOUT_S)):
        return _record(state, base, None, "fallback", "timeout")
    text, reason = check_output(raw, int(cfg.get("max_tokens", MAX_TOKENS)))
    if text is None:
        return _record(state, base, None, "ignored", reason)
    return _record(state, base, text, "used", "")
