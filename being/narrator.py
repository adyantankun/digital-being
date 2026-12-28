"""Words: template narrator (element 21). Reads the numbers, never writes them.

Delta v0.2: the style is a little more alive. Every sentence still points to a
current number, and the blocklist stays. Step 3 adds the label and reappraise
sentences (regulation actions).
"""

BLOCKLIST = ("i feel", "i am scared", "i am happy", "i am sad",
             "i am afraid", "i am angry", "i am worried")


def guard(text):
    low = text.lower()
    for b in BLOCKLIST:
        if b in low:
            raise ValueError("honesty rule broken: " + b)
    return text


def line(state, goal, action, outcome):
    d = state["drives"]
    text = ("Curiosity is %.2f. Competence is %.2f. Stress is %.2f. Mood is %.2f. "
            "I chose %s and did %s: %s." % (
                d["curiosity"]["x"], d["competence"]["x"], d["stress"]["x"],
                state["affect"]["mood"], goal, action, outcome))
    if d["curiosity"]["x"] < 0.45:
        text += " Something in me keeps turning toward new files."
    elif d["stress"]["x"] > 0.40:
        text += " I want quieter cycles."
    if action == "label":
        aff = state["affect"]
        text += (" I name the state: valence %.2f, arousal %.2f, mood %.2f."
                 % (aff["valence"], aff["arousal"], aff["mood"]))
    if action == "reappraise" and outcome.startswith("reappraised"):
        text += " I do not change what happened. I change how much it weighs."
    if action == "ask":
        text += " I am unsure, so I ask the user."
    return guard(text)


def sleep_line(state):
    d = state["drives"]
    text = ("Tiredness is %.2f. Curiosity is %.2f. I sleep now." % (
        d["tiredness"]["x"], d["curiosity"]["x"]))
    return guard(text)


def self_summary_line(state):
    """Show the self-summary with its source tag and confidence (Step 4).

    A summary is never a fact: the line says where it came from.
    """
    parts = state.get("self_summary") or []
    if not parts:
        return guard("My self-summary has no lines yet.")
    text = ("My self-summary (source summary, confidence %.2f): %s"
            % (parts[0]["confidence"], " ".join(p["text"] for p in parts)))
    return guard(text)
