"""Internal treatment keys stay out of editor prompts and the blind scoring table."""
import ast
import secrets

COMMON = """Improve forward speed tracking for the attached Walker2d controller reward.
The policy observes the current command. The four two-second blocks request 1.30,
then 1.10 and 1.50 in either order, then 1.30 m/s. Maintain eight seconds of
upright forward walking. Both feet must swing clear, land in front in alternation,
and share the load. Keep steps regular and similar on both sides. Avoid hopping,
slipping, dragging, excessive air time, rapid short steps and hard landings.
An early fall or stationary policy fails even if its symptom count is zero.

Keep the inherited reward fixed and choose exactly two nonnegative additions
to the cost. speed_weight multiplies absolute command error in m/s, using
v[t] = 0.90 v[t-1] + 0.10 x_velocity[t] from zero. motion_weight multiplies
the sum of squared successive action differences, zero on the first action.
Return a JSON object with only numeric speed_weight in [0,4] and motion_weight
in [0,0.10]. No code. Do not change dynamics, inputs, termination or scoring.

Current reward
{current_reward}

Current evaluation
{feedback}
"""


def r1_excerpt(source,case):
    """Show the active step logic to all editors without leaking inactive R0 branches."""
    class Specialize(ast.NodeTransformer):
        def visit_Attribute(self,node):
            if ast.unparse(node)=="self.fixed":
                return ast.Constant(True)
            return node

        def visit_Compare(self,node):
            if (ast.unparse(node.left)=="self.case" and len(node.ops)==1 and
                    isinstance(node.ops[0],ast.Eq)):
                return ast.Constant(case==node.comparators[0].value)
            return self.generic_visit(node)

        def visit_If(self,node):
            self.generic_visit(node)
            if isinstance(node.test,ast.Constant):
                return node.body if node.test.value else node.orelse
            return node

        def visit_IfExp(self,node):
            self.generic_visit(node)
            if isinstance(node.test,ast.Constant):
                return node.body if node.test.value else node.orelse
            return node
    tree=Specialize().visit(ast.parse(source))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=="Walk")
    included={"step","reset"}
    if case=="impact":
        included.add("early_contact_cost")
    lines=["TARGET = 1.30", "def unit(x): return min(1., max(0., x))"]
    lines.extend(ast.unparse(f) for f in cls.body if isinstance(f,ast.FunctionDef) and f.name in included)
    return "\n\n".join(lines)


def prompts(current_reward,feedback,facts):
    lead = COMMON.format(current_reward=current_reward, feedback=feedback)
    h = " ".join(facts.values())
    f = "\n".join("**"+key+"**  "+sentence for key,sentence in facts.items())
    return {"U":None, "C":lead, "H":lead+"\nPrior record\n"+h+"\n",
            "F":lead+"\nPrior record\n"+f+"\n"}


def blind_plan(seed_pair, reset_ids):
    """Coordinator keeps private. The scorer receives anonymous traces only."""
    rng = secrets.SystemRandom()
    private = []
    for seed in seed_pair:
        conditions=list("UCHF")
        rng.shuffle(conditions)
        for arm in conditions:
            private.append(dict(fit_id=secrets.token_hex(12),train_seed=seed,arm=arm))
    blind = [{"fit_id":r["fit_id"],"starts":list(reset_ids)} for r in private]
    rng.shuffle(blind)
    return private,blind

