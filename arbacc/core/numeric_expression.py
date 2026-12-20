"""Restricted numeric expressions evaluated in the selected backend (no eval)."""

import ast
from functools import lru_cache


@lru_cache(maxsize=256)
def parse(expression):
    """Разобрать строку expression, разрешая только поддерживаемый арифметический синтаксис."""
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 2048:
        raise ValueError("expected a nonempty numeric expression, max 2048 characters")
    tree = ast.parse(expression, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 128:
        raise ValueError("expression too complex")
    return tree.body


def numeric_expression(expression, ctx, **variables):
    """Вычислить строку expression в контексте ctx. Имена в variables задают числовые
    аргументы выражения.
    """
    b, d = ctx.backend, ctx.dps
    binary = {ast.Add: b.add, ast.Sub: b.sub, ast.Mult: b.mul, ast.Div: b.div, ast.Pow: b.pow}
    unary = {"sin": b.sin, "cos": b.cos, "exp": b.exp, "log": b.log, "abs": b.abs_val}

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return ctx.number(ast.get_source_segment(expression, node))
        if isinstance(node, ast.Name):
            if node.id == "pi":
                return b.pi(d)
            if node.id in variables:
                return variables[node.id]
        if isinstance(node, ast.BinOp) and type(node.op) in binary:
            return binary[type(node.op)](visit(node.left), visit(node.right), d)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            v = visit(node.operand)
            return b.neg(v, d) if isinstance(node.op, ast.USub) else v
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in unary
            and len(node.args) == 1
            and not node.keywords
        ):
            return unary[node.func.id](visit(node.args[0]), d)
        raise ValueError("unsupported expression element: " + type(node).__name__)

    tree = parse(expression)
    if isinstance(tree, ast.Lambda):
        args = tree.args
        if (
            args.posonlyargs
            or args.kwonlyargs
            or args.defaults
            or args.vararg
            or args.kwarg
            or any(a.arg not in variables for a in args.args)
        ):
            raise ValueError("lambda parameters must be supplied numerical variables")
        tree = tree.body
    value = visit(tree)
    if not b.is_finite(value, d):
        raise ArithmeticError("nonfinite expression result")
    return value
