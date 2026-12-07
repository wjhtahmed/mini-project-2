from app.engine.fixer import generate_heuristic_fix, compute_unified_diff
from app.engine.ai_engine import AIEngine

def test_python_heuristic_fix():
    buggy_code = """
def calc(x=[]):
    if x == None:
        pass
    try:
        y = 1
    except:
        pass
"""
    fixed = generate_heuristic_fix(buggy_code, "python", [])
    assert "x=None" in fixed
    assert "if x is None:" in fixed
    assert "    x = []" in fixed
    assert "is None" in fixed
    assert "except Exception:" in fixed


def test_python_mutable_default_fix_preserves_independent_calls():
    source = "def collect(items=[]):\n    items.append(1)\n    return items\n"
    fixed = generate_heuristic_fix(source, "python", [])

    namespace = {}
    exec(fixed, namespace)
    assert namespace["collect"]() == [1]
    assert namespace["collect"]() == [1]

def test_python_heuristic_fixer_leaves_invalid_source_unchanged():
    source = "def broken(:\n    pass\n"
    assert generate_heuristic_fix(source, "python", []) == source

def test_heuristic_fixer_does_not_rewrite_strings_or_markup():
    source = (
        'message = "x == None"\n'
        'element.innerHTML = "<strong>hello</strong>";\n'
        'result = eval("2 + 2")\n'
    )
    fixed = generate_heuristic_fix(source, "javascript", [])
    assert fixed == source


def test_ai_engine_uses_final_matching_code_block():
    response = (
        "Example:\n```python\nprint('original')\n```\n"
        "Corrected version:\n```py\nprint('fixed')\n```"
    )
    assert AIEngine()._extract_code_block(response, "python") == "print('fixed')"

def test_ai_engine_does_not_use_code_block_for_another_language():
    response = "Corrected version:\n```javascript\nconsole.log('not python');\n```"
    assert AIEngine()._extract_code_block(response, "python") is None

def test_unified_diff():
    orig = "a = 1\nb = 2\n"
    corr = "a = 1\nb = 3\n"
    diff = compute_unified_diff(orig, corr, "test.py")
    assert "-b = 2" in diff
    assert "+b = 3" in diff
