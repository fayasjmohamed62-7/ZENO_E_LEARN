import pytest
from app.tools.calculator import evaluate_expression
from app.tools.clock import get_current_time
from app.tools.registry import ToolRegistry

def test_calculator_basic():
    res = evaluate_expression("(17 * 23) + sqrt(81)")
    assert "result" in res
    assert res["result"] == 400

def test_calculator_division_by_zero():
    res = evaluate_expression("10 / 0")
    assert "error" in res

def test_calculator_disallowed_syntax():
    res = evaluate_expression("__import__('os').system('ls')")
    assert "error" in res

def test_calculator_exponent_limit():
    res = evaluate_expression("2 ** 5000")
    assert "error" in res

def test_clock_tool():
    res = get_current_time()
    assert "datetime" in res
    assert "date" in res
    assert "timezone" in res

def test_tool_registry_unknown():
    res = ToolRegistry.execute("non_existent_tool", {})
    assert "error" in res
