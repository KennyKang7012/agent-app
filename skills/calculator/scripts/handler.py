"""
數學計算技能 — handler

使用受限的運算式求值器安全地計算數學運算式。
透過 AST 解析來限制允許的節點類型，避免任意程式碼執行。
支援基本運算（+, -, *, /, **, %）及 math 模組的常用函數。
"""

import ast
import math
import operator

# 允許的二元運算子
_BINARY_OPS: dict[type, callable] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

# 允許的一元運算子
_UNARY_OPS: dict[type, callable] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

# 允許呼叫的數學函數
_ALLOWED_FUNCTIONS: dict[str, callable] = {
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "atan2": math.atan2,
    "log": math.log,
    "log2": math.log2,
    "log10": math.log10,
    "exp": math.exp,
    "abs": abs,
    "ceil": math.ceil,
    "floor": math.floor,
    "round": round,
    "factorial": math.factorial,
    "gcd": math.gcd,
    "degrees": math.degrees,
    "radians": math.radians,
    "hypot": math.hypot,
    "pow": pow,
}

# 允許的常數
_ALLOWED_CONSTANTS: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
    "inf": math.inf,
}


def _safe_eval_node(node: ast.AST) -> float:
    """
    遞迴地安全求值 AST 節點。
    僅允許數值、基本運算、已核准的函數呼叫與常數。

    Raises:
        ValueError: 遇到不被允許的語法節點時
    """
    # 數值常量
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value

    # 一元運算（如 -5, +3）
    if isinstance(node, ast.UnaryOp):
        op_func = _UNARY_OPS.get(type(node.op))
        if op_func is None:
            raise ValueError(f"不支援的一元運算子: {type(node.op).__name__}")
        return op_func(_safe_eval_node(node.operand))

    # 二元運算（如 1 + 2, 3 * 4）
    if isinstance(node, ast.BinOp):
        op_func = _BINARY_OPS.get(type(node.op))
        if op_func is None:
            raise ValueError(f"不支援的二元運算子: {type(node.op).__name__}")
        left = _safe_eval_node(node.left)
        right = _safe_eval_node(node.right)
        # 防止過大的次方運算
        if isinstance(node.op, ast.Pow) and isinstance(right, (int, float)) and abs(right) > 1000:
            raise ValueError("次方指數過大（上限 1000），請縮小數值")
        return op_func(left, right)

    # 函數呼叫（如 sqrt(4), sin(pi)）
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("僅支援直接函數呼叫，不支援屬性存取（如 math.sqrt）")
        func_name = node.func.id
        func = _ALLOWED_FUNCTIONS.get(func_name)
        if func is None:
            raise ValueError(
                f"不支援的函數: {func_name}。"
                f"允許的函數: {', '.join(sorted(_ALLOWED_FUNCTIONS.keys()))}"
            )
        args = [_safe_eval_node(arg) for arg in node.args]
        return func(*args)

    # 名稱（常數，如 pi, e）
    if isinstance(node, ast.Name):
        value = _ALLOWED_CONSTANTS.get(node.id)
        if value is None:
            raise ValueError(
                f"不支援的變數/常數: {node.id}。"
                f"允許的常數: {', '.join(sorted(_ALLOWED_CONSTANTS.keys()))}"
            )
        return value

    raise ValueError(
        f"不支援的語法: {type(node).__name__}。"
        "請使用基本運算式（+, -, *, /, **, %）或允許的數學函數。"
    )


def _safe_eval(expression: str) -> float:
    """
    安全地求值數學運算式。

    透過 ast.parse 解析運算式後，僅允許特定的 AST 節點類型，
    有效防止程式碼注入攻擊。

    參數:
        expression: 數學運算式字串

    回傳:
        計算結果

    Raises:
        ValueError: 運算式無法解析或包含不允許的語法
    """
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"運算式語法錯誤: {exc}") from exc

    return _safe_eval_node(tree.body)


async def execute(params: dict) -> dict:
    """
    數學計算技能的執行入口。

    參數:
        params: 包含 expression（數學運算式）的字典

    回傳:
        包含 result, expression, steps 的字典
    """
    expression = params.get("expression", "").strip()

    if not expression:
        raise ValueError("必須提供數學運算式（expression 參數）")

    # 安全求值
    result = _safe_eval(expression)

    # 處理結果格式：整數結果不帶小數點
    if isinstance(result, float) and result.is_integer():
        result = int(result)

    # 產生簡單的計算步驟說明
    steps = f"{expression} = {result}"

    return {
        "result": result,
        "expression": expression,
        "steps": steps,
    }
