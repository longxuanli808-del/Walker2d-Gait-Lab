"""Build the three English editor inputs locally. This module makes no editor calls.

Run with python3 -B work/train5080/p67fixed/prompts.py for offline checks.
Use make(track, current) with a command-aware Preserve score.json dictionary.
"""

import ast
import hashlib
import json
import math
from pathlib import Path
import symtable

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "p5fixed/src"
CASES = HERE.parents[2] / "outputs/Train5080/Phase5-Fixed/Cases"
INDEX = "ee6e047288a1e95e3aeb691a10d1d6f15c1f36ee8178bec53b4887a66fcea0a6"
ARMS = {"Rapid": "R3", "Toe": "T1", "Flight": "F1"}

COMMON = """Choose two reward coefficients to improve speed tracking in Walker2d-v5 while preserving the controller's walking behavior.

The policy sees the current speed command alongside the 17 native observations. Each trial lasts eight seconds. Four two-second blocks request 1.30 m/s, then 1.10 and 1.50 m/s in either order, then 1.30 m/s. The action at each step uses that step's command.

A successful trial requires a full upright forward walk with regular alternating steps. Both feet should clear the floor on swing, land ahead in turn and share the load. Maintain similar steps on each side and avoid dragging or slipping. An early fall or standing still fails. Tracking is scored from forward displacement over 35 nonoverlapping 0.20-second windows after the first second, including transitions. Mean absolute error must be at most 0.15 m/s and mean speed in the high block must exceed mean speed in the low block by at least 0.15 m/s.

The inherited reward keeps its fixed 1.30 m/s reference. The two editable costs are currently zero. For each action, update v from its previous value using v += 0.10 * (x_velocity - v), starting from zero at reset. Subtract speed_weight times abs(v - current_command) and motion_weight times the sum of squared differences from the preceding action. The latter cost is zero for the first action of each episode. All other reward logic, dynamics, policy inputs and scoring stay fixed.

Return only one JSON object with two numeric fields. Set speed_weight in [0, 4] and motion_weight in [0, 0.10]. Both ranges include the endpoints.

Current reward
```python
{reward}
```

Current evaluation
{feedback}
"""


def _verified(path, expected):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Unexpected source digest for {path.name}")
    return raw.decode("utf-8")


def _history(track, facts, hashes):
    # Compare the two actual editor histories to a shared, ordered set of facts.
    h = _verified(CASES / f"{track}-H.txt", hashes[f"{track}-H.txt"])
    f = _verified(CASES / f"{track}-F.md", hashes[f"{track}-F.md"])
    if h != " ".join(facts.values()) + "\n" or f != "".join(
        f"**{k}**  {v}\n" for k, v in facts.items()
    ):
        raise ValueError("History facts differ")
    return h, f


class _Active(ast.NodeTransformer):
    """Resolve the pinned constructor switches, leaving runtime gait tests intact."""

    def __init__(self, track):
        self.flags = dict(
            fixed=True,
            coverage=True,
            adjust=track == "Rapid",
            support=track == "Flight",
            impact=False,
            add_placement=True,
        )
        self.dead = {"case", "loads", "below", "land_at", *self.flags}

    def visit_FunctionDef(self, node):
        if node.name == "__init__":
            node.args.args = [a for a in node.args.args if a.arg != "arm"]
        if ast.get_docstring(node) is not None:
            node.body.pop(0)
        return self.generic_visit(node)

    def visit_Assert(self, node):
        if any(isinstance(t, ast.Name) and t.id == "arm" for t in ast.walk(node)):
            return None
        return self.generic_visit(node)

    def visit_Assign(self, node):
        if any(
            isinstance(t, ast.Attribute) and t.attr in self.dead
            for target in node.targets
            for t in ast.walk(target)
        ):
            return None
        return self.generic_visit(node)

    def visit_Call(self, node):
        if ast.unparse(node.func) == "super().__init__" and len(node.args) == 2:
            assert ast.literal_eval(node.args[1]) == "cadence1"
            node.args.pop()
        return self.generic_visit(node)

    def visit_Attribute(self, node):
        if isinstance(node.value, ast.Name) and node.value.id == "self" and node.attr in self.flags:
            return ast.Constant(self.flags[node.attr])
        return node

    def visit_Compare(self, node):
        if ast.unparse(node.left) == "self.case":
            assert ast.unparse(node) == "self.case == 'impact'"
            return ast.Constant(False)
        return self.generic_visit(node)

    def visit_UnaryOp(self, node):
        self.generic_visit(node)
        if isinstance(node.op, ast.Not) and isinstance(node.operand, ast.Constant):
            return ast.Constant(not node.operand.value)
        return node

    def visit_BoolOp(self, node):
        self.generic_visit(node)
        # Constant flags occur before dynamic expressions in these three wrappers.
        conjoined = isinstance(node.op, ast.And)
        while len(node.values) > 1 and isinstance(node.values[0], ast.Constant):
            first = node.values.pop(0)
            if bool(first.value) != conjoined:
                return first
        return node.values[0] if len(node.values) == 1 else node

    def visit_If(self, node):
        self.generic_visit(node)
        if isinstance(node.test, ast.Constant):
            return node.body if node.test.value else node.orelse
        return node if node.body else None


def _reward(track, digests):
    """Assemble a self-contained, active reward using the archived source hashes."""
    nodes = ast.parse(
        "import math\nimport numpy as np\nimport gymnasium as gym\nimport mujoco as mj"
    ).body
    specialize = _Active(track)
    for origin, sha in digests.items():
        name = "ramp_reward.py" if track == "Flight" else Path(origin).name
        tree = ast.parse(_verified(SRC / name, sha))
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.Expr)):
                continue
            if isinstance(node, ast.FunctionDef):
                if node.name in ("exchange_gain", "selftest"):
                    continue
                if node.name == "support_penalty" and track != "Flight":
                    continue
            if isinstance(node, ast.ClassDef) and node.name == "Walk":
                if name in ("base_reward.py", "gait_reward.py"):
                    node.name = "BaseWalk"
                elif name in ("v3.py", "toe_reward.py"):
                    node.bases = [ast.Name("BaseWalk", ast.Load())]
            nodes.append(specialize.visit(node))
    tree = ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))
    text = ast.unparse(tree).replace("TARGET = 1.3\n", "TARGET = 1.30\n")
    if track == "Flight":
        text += (
            "\n\n# Start with collected=0 and n_envs=128. Retain collected across episode resets."
        )
    compile(text, "<editor reward>", "exec")
    return text


def _feedback(track, current):
    if current.get("track") != track or current.get("commands") is not True:
        raise ValueError("Expected the matching command-aware evaluation")
    # Mirror the preflight panel assignment without exposing it to an editor.
    first = 52_000_000 + 10_000 * (list(ARMS).index(track) + 1)
    if "starts" in current and current["starts"] != list(range(first, first + 20)):
        raise ValueError("Only the unchanged-reward exposure panel is eligible")
    full, walks, tracking = (current[k] for k in ("full", "walking", "tracking"))
    if (
        not all(type(n) is int for n in (full, walks, tracking))
        or not 0 <= tracking <= walks <= full <= 20
    ):
        raise ValueError("Inconsistent trial counts")

    def means(prefix, n):
        a, b = (current[prefix + k] for k in ("mae_m_s", "response_m_s"))
        if n == 0 and a is None and b is None:
            return "unavailable"
        if (
            n == 0
            or any(type(x) not in (int, float) or not math.isfinite(x) for x in (a, b))
            or a < 0
        ):
            raise ValueError("Invalid speed feedback")
        return f"mean absolute error {a:.5f} m/s, mean high-minus-low response {b:.5f} m/s"

    return (
        f"Of 20 trials, {full} finished, {walks} passed the walking checks and "
        f"{tracking} passed both walking and tracking.\n"
        f"Across completed trials, speed measures were {means('full_', full)}.\n"
        f"Across valid walks, speed measures were {means('', walks)}."
    )


def make(track, current):
    """Return coordinator keys separately. Only a nonempty value is an editor input."""
    if track not in ARMS:
        raise ValueError("Unknown case")
    feedback = _feedback(track, current)
    hashes = json.loads(_verified(CASES / "SHA256.json", INDEX))
    provenance = json.loads(_verified(CASES / "Provenance.json", hashes["Provenance.json"]))
    reward = _reward(track, provenance["arms"][ARMS[track]]["reward_files_sha256"])
    h, f = _history(track, provenance["history_facts"][track], hashes)
    lead = COMMON.format(reward=reward, feedback=feedback)
    prior = lead + "\nPrior record\n"
    return {"U": None, "C": lead, "H": prior + h, "F": prior + f}


def selftest():
    """Synthetic input only. Check blindness, helper closure and history parity."""
    fixture = dict(
        commands=True,
        full=19,
        walking=17,
        tracking=7,
        full_mae_m_s=0.19,
        mae_m_s=0.15,
        response_m_s=-0.01,
        full_response_m_s=0.01123,
        rows=["private"],
        comment="private",
    )
    for track in ARMS:
        first = {"Rapid": 52010000, "Toe": 52020000, "Flight": 52030000}[track]
        current = dict(fixture, track=track, starts=list(range(first, first + 20)))
        p = make(track, current)
        assert p["U"] is None
        assert p == make(track, dict(current, rows=[], comment="anything", seed=3, symptom_n=123))
        assert p["H"].startswith(p["C"]) and p["F"].startswith(p["C"])
        assert "Prior record" not in p["C"]
        h, f = [p[k].split("\nPrior record\n")[1] for k in ("H", "F")]
        assert h.rstrip() == " ".join(line.split("**  ", 1)[1] for line in f.splitlines())
        assert all(line.split("**  ", 1)[1] not in p["C"] for line in f.splitlines())
        for banned in (
            "private",
            "710002",
            "830002",
            "840001",
            "seed",
            "Preserve",
            "Respond",
            "cadence1",
            "cadence3",
            "heel1",
            "flight1",
            "impact",
            "self.case",
            "self.fixed",
            "self.adjust",
            "self.support",
            "self.coverage",
            "self.add_placement",
            "exchange_gain",
            "selftest",
            "Baseline",
            "Original",
            "arm",
        ):
            assert banned not in p["C"], banned
        code = p["C"].split("```python\n")[1].split("\n```")[0]
        assert "TARGET = 1.30" in code and "class Walk(" in code
        for key, functions in {
            "Rapid": ("class Landing", "def stride_factor", "def credit", "def loaded"),
            "Toe": ("class Stance", "def quality", "def dense"),
            "Flight": ("def support_scale", "def support_penalty", "self.collected"),
        }.items():
            assert all((name in code) == (key == track) for name in functions)
        root = symtable.symtable(code, "<active>", "exec")
        available = set(root.get_identifiers()) | set(dir(__import__("builtins")))
        scopes = root.get_children()
        while scopes:
            scope = scopes.pop()
            scopes.extend(scope.get_children())
            assert all(not v.is_global() or v.get_name() in available for v in scope.get_symbols())
        for wrong in (
            dict(starts=list(range(first + 1_000_000, first + 1_000_020))),
            dict(commands=False),
            dict(full=16),
            dict(tracking=18),
            dict(mae_m_s=float("nan")),
            dict(walking=True),
            dict(response_m_s="private"),
        ):
            try:
                make(track, dict(current, **wrong))
            except ValueError:
                continue
            raise AssertionError(wrong)
    print("Three reward branches, helper closure, blindness, fact parity and input checks passed.")


if __name__ == "__main__":
    selftest()
