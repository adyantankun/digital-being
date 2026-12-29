"""Body: the small sandbox world (element 12). Five tasks in the sandbox only.

Step 2: solve takes a strategy (compute, recall, guess) for overlapping waves.
"""
import json
import os
import random

TASK_SPECS = {
    "task_A": {"kind": "sum", "numbers": [3, 5, 7, 9], "question": "Add all the numbers."},
    "task_B": {"kind": "max", "numbers": [4, 12, 7, 9, 2], "question": "Find the largest number."},
    "task_C": {"kind": "count_lines", "lines": ["red", "blue", "red", "green"],
               "question": "How many lines are there?"},
    "task_D": {"kind": "count_word", "word": "red", "lines": ["red", "blue", "red", "red"],
               "question": "How many times does the word appear?"},
    "task_E": {"kind": "sum_evens", "numbers": [4, 7, 10, 3, 6],
               "question": "Add the even numbers."},
}


def solve_spec(spec):
    k = spec["kind"]
    if k == "sum":
        return sum(spec["numbers"])
    if k == "max":
        return max(spec["numbers"])
    if k == "count_lines":
        return len(spec["lines"])
    if k == "count_word":
        return sum(1 for line in spec["lines"] if line == spec["word"])
    if k == "sum_evens":
        return sum(n for n in spec["numbers"] if n % 2 == 0)
    raise ValueError("unknown task kind: " + str(k))


class World:
    def __init__(self, sandbox):
        self.sandbox = sandbox
        self.task_dir = os.path.join(sandbox, "tasks")
        self.answer_dir = os.path.join(sandbox, "answers")
        os.makedirs(self.task_dir, exist_ok=True)
        os.makedirs(self.answer_dir, exist_ok=True)
        self._specs = {}
        for tid, spec in TASK_SPECS.items():
            path = os.path.join(self.task_dir, tid + ".json")
            if not os.path.exists(path):
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(dict({"id": tid}, **spec), f, indent=1)
            with open(path, "r", encoding="utf-8") as f:
                self._specs[tid] = json.load(f)

    def task_ids(self):
        return sorted(self._specs)

    def read(self, tid):
        return dict(self._specs[tid])

    def pay(self, tid):
        """Reward multiplier for a task (task file field 'pay'; default 1.0)."""
        spec = self._specs.get(tid, {})
        try:
            return max(0.0, float(spec.get("pay", 1.0)))
        except (TypeError, ValueError):
            return 1.0

    def unseen(self, state):
        return [t for t in self.task_ids() if state["seen"].get(t, 0) == 0]

    def seen(self, state):
        return [t for t in self.task_ids() if state["seen"].get(t, 0) > 0]

    def _last_answer(self, tid):
        path = os.path.join(self.answer_dir, tid + ".txt")
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            text = f.read().strip()
        try:
            return int(text)
        except ValueError:
            return None

    def solve(self, tid, strategy="compute", rng=None):
        """Try one strategy: compute the task, recall the last answer, or guess."""
        spec = self._specs[tid]
        true = solve_spec(spec)
        if strategy == "compute":
            answer = true
        elif strategy == "recall":
            answer = self._last_answer(tid)
        elif strategy == "guess":
            r = rng if rng is not None else random
            answer = r.randint(0, max(2, 2 * abs(true) + 2))
        else:
            raise ValueError("unknown strategy: " + str(strategy))
        with open(os.path.join(self.answer_dir, tid + ".txt"), "w", encoding="utf-8") as f:
            f.write("" if answer is None else str(answer))
        return {"answer": answer, "correct": answer == true, "strategy": strategy}
