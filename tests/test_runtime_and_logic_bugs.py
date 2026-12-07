import asyncio
import pytest
from app.engine.analyzers.python_analyzer import PythonAnalyzer
from app.engine.orchestrator import ReviewOrchestrator
from app.models import ReviewRequest
import app.engine.orchestrator as orchestrator_module

def test_user_snippets_catch_bugs_and_penalize_score():
    orchestrator = ReviewOrchestrator()

    # 1. Test "names = ... for i in range(1, 4): print(names[i])"
    code1 = """
names = ["Alice", "Bob", "Charlie"]

for i in range(1, 4):
    print(names[i])
"""
    req1 = ReviewRequest(code=code1, language="python", run_ai_deep_review=False)
    res1 = asyncio.run(orchestrator.execute_review(req1))
    
    # Must catch out-of-bounds error and off-by-one!
    rule_ids1 = [i.rule_id for i in res1.issues]
    assert "BUG-PY-LOOP-INDEX-ERROR" in rule_ids1
    assert "BUG-PY-OFF-BY-ONE-START" in rule_ids1
    # Quality score MUST NOT be 100%!
    assert res1.quality_score.overall_score < 70
    assert res1.quality_score.grade in ("C", "D", "F")
    assert res1.quality_score.reliability_score <= 50

    # 2. Test bare undefined identifier "hi"
    code2 = "hi"
    req2 = ReviewRequest(code=code2, language="python", run_ai_deep_review=False)
    res2 = asyncio.run(orchestrator.execute_review(req2))

    rule_ids2 = [i.rule_id for i in res2.issues]
    assert "BUG-PY-UNDEF-IDENT" in rule_ids2
    # Quality score MUST NOT be 100%!
    assert res2.quality_score.overall_score < 50
    assert res2.quality_score.grade in ("D", "F")
    assert res2.quality_score.reliability_score <= 20

def test_zerodiv_and_type_mismatch():
    orchestrator = ReviewOrchestrator()

    code = "x = 10 / 0\ny = 'text' + 5"
    req = ReviewRequest(code=code, language="python", run_ai_deep_review=False)
    res = asyncio.run(orchestrator.execute_review(req))

    rule_ids = [i.rule_id for i in res.issues]
    assert "BUG-PY-ZERODIV" in rule_ids
    assert "BUG-PY-TYPE-CONCAT" in rule_ids
    assert res.quality_score.overall_score < 50

def test_python_undefined_names_are_resolved_per_scope():
    code = (
        "def broken():\n"
        "    return missing_name\n"
        "\n"
        "def unrelated():\n"
        "    missing_name = 1\n"
        "    local_name = 2\n"
        "    return local_name\n"
    )
    issues = PythonAnalyzer().analyze(code)
    undefined_issues = [issue for issue in issues if issue.rule_id == "BUG-PY-UNDEF-VAR"]

    assert len(undefined_issues) == 1
    assert undefined_issues[0].title == "Undefined Variable 'missing_name' (Runtime NameError)"

def test_invalid_ai_python_refactor_is_not_returned(monkeypatch):
    async def invalid_refactor(**kwargs):
        return "Review complete.", "def broken(:\n    pass\n"

    monkeypatch.setattr(orchestrator_module.ai_engine, "generate_deep_review", invalid_refactor)
    source = "value = 1\n"
    request = ReviewRequest(code=source, language="python", run_ai_deep_review=True)

    response = asyncio.run(ReviewOrchestrator().execute_review(request))

    assert response.corrected_code == source
