import ast
import math
import operator
from typing import Any, Dict

SAFE_OPERATORS: Dict[type, Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

SAFE_FUNCTIONS: Dict[str, Any] = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "log": math.log,
    "log10": math.log10,
    "exp": math.exp,
    "abs": abs,
    "round": round,
    "floor": math.floor,
    "ceil": math.ceil,
    "pow": math.pow,
    "pi": math.pi,
    "e": math.e,
}

MAX_EXPRESSION_LENGTH = 200
MAX_POWER_EXPONENT = 1000
MAX_RESULT_MAGNITUDE = 1e100

def _eval_node(node: ast.AST) -> Any:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    elif isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError("Only numeric constants allowed")
    elif isinstance(node, ast.Name):
        if node.id in SAFE_FUNCTIONS and isinstance(SAFE_FUNCTIONS[node.id], (int, float)):
            return SAFE_FUNCTIONS[node.id]
        raise ValueError(f"Unknown constant or function: {node.id}")
    elif isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in SAFE_OPERATORS:
            raise ValueError(f"Unsupported binary operator: {op_type.__name__}")
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if op_type == ast.Pow:
            if abs(right) > MAX_POWER_EXPONENT:
                raise ValueError("Exponent exceeds safe limit")
            if abs(left) > 1e10 and right > 10:
                raise ValueError("Power computation exceeds safe magnitude")
        if op_type in (ast.Div, ast.FloorDiv, ast.Mod) and right == 0:
            raise ZeroDivisionError("Division by zero")
        res = SAFE_OPERATORS[op_type](left, right)
        if isinstance(res, (int, float)) and abs(res) > MAX_RESULT_MAGNITUDE:
            raise ValueError("Result exceeds safe magnitude")
        return res
    elif isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in SAFE_OPERATORS:
            raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
        operand = _eval_node(node.operand)
        return SAFE_OPERATORS[op_type](operand)
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only direct named functions allowed")
        func_name = node.func.id
        if func_name not in SAFE_FUNCTIONS or not callable(SAFE_FUNCTIONS[func_name]):
            raise ValueError(f"Unsupported function: {func_name}")
        args = [_eval_node(arg) for arg in node.args]
        res = SAFE_FUNCTIONS[func_name](*args)
        if isinstance(res, (int, float)) and abs(res) > MAX_RESULT_MAGNITUDE:
            raise ValueError("Result exceeds safe magnitude")
        return res
    else:
        raise ValueError(f"Unsupported syntax: {type(node).__name__}")

def evaluate_expression(expression: str) -> Dict[str, Any]:
    cleaned = expression.strip()
    if not cleaned:
        return {"error": "Expression is empty"}
    if len(cleaned) > MAX_EXPRESSION_LENGTH:
        return {"error": "Expression exceeds maximum length"}
    try:
        parsed = ast.parse(cleaned, mode="eval")
        result = _eval_node(parsed)
        if isinstance(result, float) and result.is_integer():
            result = int(result)
        return {"expression": cleaned, "result": result}
    except Exception as exc:
        return {"error": str(exc), "expression": cleaned}
