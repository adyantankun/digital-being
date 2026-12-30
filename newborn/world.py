"""The world he lives in: objects, hidden rules and what happens.

An object has a colour and a shape. Its hidden rule decides what happens
when he touches or pushes it:
    good   value +1, his action changed it
    sting  value -0.3, a sting (mild; at most 1 object in 10 stings)
    stuck  value -0.2, nothing changes; after 3 pushes some open (then good)
    gift   value +1, but someone else did it (the owner)
    lucky  value +1, and nobody did it
Leaving always works and does nothing to the object.

The shape decides sting and stuck. The colour decides good, gift or lucky
for the other shapes. The mind never sees the hidden rule. It only sees its
own senses.
"""
import random

COLOURS = ("red", "orange", "yellow", "green", "teal",
           "blue", "purple", "pink", "brown", "grey")
SHAPES = ("ring", "box", "ball", "stick", "bowl",
          "plate", "tube", "block", "disc", "cone")
RULES = ("good", "sting", "stuck", "gift", "lucky")

STING_SHAPE = "ring"
STUCK_SHAPE = "box"
COLOUR_RULE = {
    "red": "good", "green": "good", "pink": "good",
    "teal": "gift", "brown": "gift",
    "orange": "lucky", "yellow": "lucky", "blue": "lucky",
    "purple": "lucky", "grey": "lucky",
}
HARMLESS_RULES = ("good", "gift", "lucky")

GOOD_VALUE = 1.0
STING_VALUE = -0.3
STUCK_VALUE = -0.2
PUSHES_TO_OPEN = 3
MAX_STING_KEYS = 10         # 10 of 100 pairs = 1 in 10
NEW_OBJECT_CHANCE = 0.25
RULE_CHANGE_CHANCE = 0.002


def key(colour, shape):
    return colour + "|" + shape


def base_table():
    """The hidden rule for each (colour, shape) pair at the start of life."""
    table = {}
    for c in COLOURS:
        for s in SHAPES:
            if s == STING_SHAPE:
                rule = "sting"
            elif s == STUCK_SHAPE:
                rule = "stuck"
            else:
                rule = COLOUR_RULE[c]
            table[key(c, s)] = rule
    return table


def outcome_for(rule, action, pushes_before, opened):
    """What a rule gives for an action, without changing anything."""
    if action == "leave":
        return {"value": 0.0, "sting": 0.0, "changed": 1.0, "other": 0.0}
    if rule == "stuck" and not opened:
        if action == "push" and pushes_before + 1 >= PUSHES_TO_OPEN:
            return {"value": GOOD_VALUE, "sting": 0.0, "changed": 1.0, "other": 0.0}
        return {"value": STUCK_VALUE, "sting": 0.0, "changed": 0.0, "other": 0.0}
    if rule == "sting":
        # a sting: value -0.3 and the sting sense; the object itself did not change
        return {"value": STING_VALUE, "sting": 1.0, "changed": 0.0, "other": 0.0}
    if rule == "gift":
        return {"value": GOOD_VALUE, "sting": 0.0, "changed": 0.0, "other": 1.0}
    if rule == "lucky":
        return {"value": GOOD_VALUE, "sting": 0.0, "changed": 0.0, "other": 0.0}
    # good, or a stuck thing that has opened
    return {"value": GOOD_VALUE, "sting": 0.0, "changed": 1.0, "other": 0.0}


class World:
    def __init__(self, rng, table=None, next_id=1, objects_made=0,
                 rule_changes=0, current=None):
        self.rng = rng
        self.table = dict(table) if table else base_table()
        self.next_id = int(next_id)
        self.objects_made = int(objects_made)
        self.rule_changes = int(rule_changes)
        self.current = current

    def sting_keys(self):
        return [k for k, r in self.table.items() if r == "sting"]

    def pick_key(self, only_rules=None, only_keys=None, colour=None, shape=None):
        keys = list(self.table.keys())
        if only_keys is not None:
            allowed = set(only_keys)
            keys = [k for k in keys if k in allowed]
        if only_rules is not None:
            keys = [k for k in keys if self.table[k] in only_rules]
        if colour is not None:
            keys = [k for k in keys if k.split("|")[0] == colour]
        if shape is not None:
            keys = [k for k in keys if k.split("|")[1] == shape]
        if not keys:
            raise ValueError("no object matches that request")
        return self.rng.choice(sorted(keys))

    def change_rule(self):
        """A rare rule change. The number of stinging pairs stays at most 10."""
        k = self.rng.choice(sorted(self.table.keys()))
        old = self.table[k]
        choices = [r for r in RULES if r != old]
        if old != "sting":
            choices = [r for r in choices if r != "sting"
                       or len(self.sting_keys()) < MAX_STING_KEYS]
        if not choices:
            return False
        self.table[k] = self.rng.choice(choices)
        self.rule_changes += 1
        return True

    def make(self, colour=None, shape=None, only_rules=None, only_keys=None):
        """Make one new object and make it the current one."""
        k = self.pick_key(only_rules=only_rules, only_keys=only_keys,
                          colour=colour, shape=shape)
        c, s = k.split("|")
        obj = {"id": self.next_id, "colour": c, "shape": s,
               "rule": self.table[k], "pushes": 0, "opened": False}
        self.next_id += 1
        self.objects_made += 1
        self.current = obj
        return obj

    def new_object(self, only_rules=None, only_keys=None):
        """Offer a new object. Rules change rarely, on new objects."""
        if self.rng.random() < RULE_CHANGE_CHANCE:
            self.change_rule()
        return self.make(only_rules=only_rules, only_keys=only_keys)

    def peek(self, obj, action):
        """What would happen, without changing the object."""
        return outcome_for(obj["rule"], action, obj["pushes"], obj["opened"])

    def outcome(self, obj, action):
        """What happens, and change the object (stuck things open by pushing)."""
        pushes_before = obj["pushes"]
        if obj["rule"] == "stuck" and not obj["opened"] and action == "push":
            obj["pushes"] += 1
            if obj["pushes"] >= PUSHES_TO_OPEN:
                obj["opened"] = True
        return outcome_for(obj["rule"], action, pushes_before, obj["opened"])

    def to_dict(self):
        return {"table": dict(self.table), "next_id": self.next_id,
                "objects_made": self.objects_made,
                "rule_changes": self.rule_changes, "current": self.current}

    @classmethod
    def from_dict(cls, data, rng):
        return cls(rng, table=data.get("table"), next_id=data.get("next_id", 1),
                   objects_made=data.get("objects_made", 0),
                   rule_changes=data.get("rule_changes", 0),
                   current=data.get("current"))
