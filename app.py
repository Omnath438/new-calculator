"""
Professional Calculator — Flask Backend
----------------------------------------
Serves the calculator UI and exposes a JSON API that safely evaluates
arithmetic expressions using Python's `ast` module (NOT `eval`), so
arbitrary code execution is impossible. Handles every error case a
calculator can hit: division/modulo by zero, malformed expressions,
unsupported characters, overflow, and unmatched parentheses.
"""

import ast
import math
import operator
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

# ----------------------------------------------------------------------
# Safe expression evaluator
# ----------------------------------------------------------------------

# Map of AST binary/unary operator nodes -> actual Python operator functions
_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.FloorDiv: operator.floordiv,
}

_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

# Functions/constants exposed to the calculator (e.g. sqrt(9), pi)
_FUNCTIONS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log10,
    "ln": math.log,
    "round": round,
}

_CONSTANTS = {
    "pi": math.pi,
    "e": math.e,
}

MAX_RESULT_MAGNITUDE = 1e308  # guard against silent inf "overflow"


class CalculatorError(Exception):
    """Raised for any user-facing calculation problem."""


def _eval_node(node):
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise CalculatorError("Only numbers are allowed.")

    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in _BIN_OPS:
            raise CalculatorError("That operator isn't supported.")
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        try:
            if op_type in (ast.Div, ast.FloorDiv) and right == 0:
                raise CalculatorError("Can't divide by zero.")
            if op_type is ast.Mod and right == 0:
                raise CalculatorError("Can't divide by zero.")
            result = _BIN_OPS[op_type](left, right)
        except ZeroDivisionError:
            raise CalculatorError("Can't divide by zero.")
        except OverflowError:
            raise CalculatorError("Number is too large to calculate.")
        if isinstance(result, complex):
            raise CalculatorError("Result is not a real number.")
        return result

    if isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in _UNARY_OPS:
            raise CalculatorError("That operator isn't supported.")
        return _UNARY_OPS[op_type](_eval_node(node.operand))

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            raise CalculatorError("Unknown function.")
        if node.keywords:
            raise CalculatorError("Keyword arguments aren't supported.")
        args = [_eval_node(a) for a in node.args]
        try:
            return _FUNCTIONS[node.func.id](*args)
        except ValueError:
            raise CalculatorError("Invalid input for that function.")
        except TypeError:
            raise CalculatorError("Wrong number of arguments for that function.")

    if isinstance(node, ast.Name):
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise CalculatorError(f"Unknown symbol '{node.id}'.")

    raise CalculatorError("Expression contains something unsupported.")


def safe_evaluate(expression: str) -> float:
    """Parse and evaluate a math expression string safely.

    Raises CalculatorError with a human-readable message on any problem.
    """
    if not expression or not expression.strip():
        raise CalculatorError("Enter an expression first.")

    cleaned = expression.replace("×", "*").replace("÷", "/").replace("^", "**")

    if len(cleaned) > 200:
        raise CalculatorError("Expression is too long.")

    try:
        tree = ast.parse(cleaned, mode="eval")
    except (SyntaxError, ValueError):
        raise CalculatorError("That expression isn't valid.")

    result = _eval_node(tree.body)

    if isinstance(result, float):
        if math.isnan(result):
            raise CalculatorError("Result is undefined.")
        if math.isinf(result) or abs(result) > MAX_RESULT_MAGNITUDE:
            raise CalculatorError("Result is too large to display.")

    return result


# ----------------------------------------------------------------------
# Routes
# ----------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/calculate", methods=["POST"])
def calculate():
    payload = request.get_json(silent=True)
    if payload is None or "expression" not in payload:
        return jsonify(error="Request must include an 'expression' field."), 400

    expression = payload.get("expression", "")
    if not isinstance(expression, str):
        return jsonify(error="Expression must be text."), 400

    try:
        result = safe_evaluate(expression)
    except CalculatorError as exc:
        return jsonify(error=str(exc)), 400
    except RecursionError:
        return jsonify(error="Expression is too complex."), 400
    except Exception:
        # Catch-all so an unexpected internal issue never leaks a stack trace
        return jsonify(error="Something went wrong evaluating that expression."), 500

    if isinstance(result, float) and result.is_integer() and abs(result) < 1e15:
        result = int(result)

    return jsonify(result=result)


@app.errorhandler(404)
def not_found(_):
    return jsonify(error="Not found."), 404


@app.errorhandler(405)
def method_not_allowed(_):
    return jsonify(error="Method not allowed."), 405


@app.errorhandler(500)
def server_error(_):
    return jsonify(error="Internal server error."), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
