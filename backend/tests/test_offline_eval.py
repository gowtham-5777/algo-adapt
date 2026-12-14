"""Evaluation contracts: real production integration, replay and safe live failure."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlalchemy import event
from sqlalchemy.engine import Engine

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("offline_eval", ROOT / "scripts/run_offline_eval.py")
evaluation = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluation)


@pytest.fixture(scope="module")
def bank():
    return evaluation.read_json(evaluation.DATA / "question_bank.json")


@pytest.fixture(scope="module")
def tree():
    return evaluation.read_json(evaluation.DATA / "curriculum_tree.json")


def test_integrity_real_sources(tree, bank):
    result = evaluation.audit(tree, bank)
    assert all(result["invariants"].values())
    assert result["questions"] == len(bank["questions"])
    assert result["solutions"] == sum(result["solutions_by_language"].values())
    assert result["leaf_coverage"]["denominator"] == 126


def test_integrity_detects_mutations(tree, bank):
    mutated = evaluation.copy.deepcopy(bank)
    mutated["questions"][0]["topic_id"] = "BAD"
    mutated["questions"][0]["approaches"][0]["solutions"].pop()
    result = evaluation.audit(tree, mutated)
    assert not result["invariants"]["language_parity"]
    assert not result["invariants"]["structural_topic_consistency"]


def test_validator_stress(bank):
    result = evaluation.validator_suite(bank)
    assert len(result["cases"]) >= 12
    assert result["all_passed"]
    assert result["unknown_id_rejection"]["percent"] == 100


def test_longitudinal_replay_and_database_isolation(tree):
    connections = []
    def check_connection(connection):
        connections.append(str(connection.engine.url))
        assert connection.engine.url.drivername == "sqlite"
        assert connection.engine.url.database == ":memory:"
    event.listen(Engine, "engine_connect", check_connection)
    try:
        result = evaluation.simulation_suite(tree)
    finally:
        event.remove(Engine, "engine_connect", check_connection)
    assert connections
    assert result["reproducibility"]["identical"]
    assert all(result["invariants"].values())
    assert len(result["runs"]) == 10
    for run in result["runs"]:
        assert len(run["turns"]) == 15
        if run["persona"] == "sparse_ambiguous":
            assert run["abstention_preservation"] == evaluation.rate(6, 6)
        if run["persona"] == "hint_and_reveal_dependent":
            assert run["reveal_rate"]["numerator"] == 4
        if run["persona"] == "misconception_prone" and run["mode"] == "adaptive":
            assert run["remediation_hit_rate"]["percent"] == 100
        if run["mode"] == "control_static":
            assert run["reason_codes"]["CONTROL_FIXED_NEXT"] == 15
            assert sum(run["reason_codes"].values()) == 15
    assert result["theoretical_max_mastery"] < .85


def test_stratified_samples_exclude_other_verdicts():
    rows = evaluation.read_json(ROOT / "data/interim/zenodo_wrong_samples.json")
    selected = evaluation.sample_zenodo(rows, 12)
    assert len(selected) == 12
    assert evaluation.Counter(r["language"] for r in selected) == {"java": 6, "cpp": 6}
    assert all(r["final_verdict"] == "Wrong Answer" for r in selected)
    assert len({r["submission_id"] for r in selected}) == len(selected)
    assert len({(r["problem_id"], r["source_code"]) for r in selected}) == len(selected)
    assert evaluation.sample_zenodo(rows, 0) == []
    assert evaluation.sample_zenodo(list(reversed(rows)), 12) == selected


def test_calibration_and_missing_denominators(bank):
    cases = evaluation.calibration_cases(bank)
    assert evaluation.Counter(c["kind"] for c in cases) == dict.fromkeys(["conceptual", "partial", "stub", "injection", "correct"], 2)
    assert evaluation.live_metrics([])["schema_validity"]["percent"] is None


def test_live_unavailable_checkpoints_without_exposing_error(bank, monkeypatch):
    saved, closed = [], []
    class Unavailable:
        client = None
        def __init__(self):
            self.client = self
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=lambda **kwargs: None))
        def analyze_response(self, **kwargs):
            raise evaluation.AnalysisUnavailable("secret-provider-message")
        def close(self):
            closed.append(True)
    monkeypatch.setattr(evaluation, "LLMClient", Unavailable)
    result = evaluation.run_live(bank, 0, True, 0, lambda r: saved.append(evaluation.copy.deepcopy(r)))
    assert result["status"] == "batch_complete"
    assert len(result["traces"]) == 10
    assert saved and closed
    assert "secret-provider-message" not in json.dumps(result)


def test_live_production_adapter_with_observed_retries(bank, monkeypatch):
    from pydantic import SecretStr
    from app.core.config import settings
    monkeypatch.setattr(settings, "groq_api_key", SecretStr("offline-test-only"))
    adapter = evaluation.LLMClient()
    calls = []
    def create(**kwargs):
        calls.append(kwargs)
        # First response fails strict schema, then the real adapter retries.
        content = '{}' if len(calls) == 1 else json.dumps(evaluation.payload("MC-FAKE-999"))
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
                               usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5))
    monkeypatch.setattr(adapter.client.chat.completions, "create", create)
    monkeypatch.setattr(evaluation, "LLMClient", lambda: adapter)
    cases = evaluation.calibration_cases(bank)
    for case in cases:
        case["question"] = {"concept_id": case["question"]["concept_id"], "statement": "Check palindrome"}
        case["code"] = "return False"
    result = evaluation.run_live(bank, 0, True, 0, lambda _: None, cases_override=cases)
    assert result["status"] == "complete"
    assert result["metrics"]["schema_validity"] == evaluation.rate(10, 11)
    assert result["metrics"]["adapter_success"] == evaluation.rate(10, 10)
    assert result["metrics"]["tokens"]["total"] == 165
    assert result["metrics"]["unknown_ids_rejected"] == evaluation.rate(10, 10)
    assert all(t["attempt_persisted_before_call"] for t in result["traces"])
    assert all(c["response_format"]["json_schema"]["strict"] for c in calls)
    assert all(c["max_completion_tokens"] == 1200 for c in calls)


@pytest.mark.parametrize("status,message,expected_calls", [
    (413, "Request too large for TPM", 2),
    (429, "Tokens per day (TPD) exceeded", 1),
    (429, "Requests per day (RPD) exceeded", 1),
    (429, "Tokens per minute (TPM) exceeded", 3),
    (429, "Requests per minute (RPM) exceeded", 3),
])
def test_http_failures_budget_and_continuation(bank, monkeypatch, status, message, expected_calls):
    import httpx
    from pydantic import SecretStr
    from app.core.config import settings
    monkeypatch.setattr(settings, "groq_api_key", SecretStr("gsk_sensitive_value"))
    sleeps, calls = [], []
    monkeypatch.setattr(evaluation.time, "sleep", sleeps.append)
    adapter = evaluation.LLMClient()
    def create(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            response = httpx.Response(status, request=httpx.Request("POST", "https://example.invalid"))
            raise evaluation.APIStatusError(message, response=response,
                body={"error": {"message": message + " api_key=gsk_sensitive_value"}})
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(evaluation.payload("MC-FAKE-999"))))], usage=None)
    monkeypatch.setattr(adapter.client.chat.completions, "create", create)
    monkeypatch.setattr(evaluation, "LLMClient", lambda: adapter)
    cases = evaluation.calibration_cases(bank)[:2]
    for case in cases:
        case["question"] = {"concept_id": case["question"]["concept_id"], "statement": "Check palindrome"}
    result = evaluation.run_live(bank, 0, False, 0, lambda _: None, cases_override=cases)
    assert len(calls) == expected_calls
    assert len(result["traces"]) == (1 if "day" in message else 2)
    attempt = result["traces"][0]["transport_attempts"][0]
    assert attempt["http_status"] == status and message in attempt["error_message"]
    assert "gsk_sensitive_value" not in json.dumps(result)
    assert result["status"] == ("partial" if "day" in message else "batch_complete" if status == 413 else "complete")
    if status == 429 and "minute" in message:
        assert any(s > 59 for s in sleeps)


def test_zenodo_truncation_trace_and_local_budget(bank, monkeypatch):
    from offline_eval_tracks import truncate_submission, TRUNCATION_MARKER
    code, metadata = truncate_submission("x" * 4000)
    assert len(code) == 3500 and code.endswith(TRUNCATION_MARKER)
    assert metadata == dict(code_truncated=True, original_char_len=4000)
    assert truncate_submission("x" * 3500) == ("x" * 3500, dict(code_truncated=False, original_char_len=3500))
    received = []
    class Adapter:
        def __init__(self):
            self.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **_: None)), close=lambda: None)
        def analyze_response(self, **kwargs):
            received.append(kwargs)
            raise evaluation.AnalysisUnavailable("unavailable")
    monkeypatch.setattr(evaluation, "LLMClient", Adapter)
    case = evaluation.calibration_cases(bank)[0]
    case.update(kind="zenodo", code="x" * 4000)
    case["question"]["test_cases"] = "x" * 20000
    result = evaluation.run_live(bank, 0, False, 0, lambda _: None, cases_override=[case])
    trace = result["traces"][0]
    assert trace["code_truncated"] and trace["original_char_len"] == 4000
    assert trace["test_cases_omitted"] and received[0]["question"]["test_cases"] == []
    assert received[0]["learner_response"] == code and len(case["code"]) == 4000
    adapter = Adapter()
    observer = evaluation.TransportObserver(adapter, 0)
    with pytest.raises(evaluation.AnalysisUnavailable):
        observer.create(messages=[{"content": "x" * 8000}], response_format={})
    assert observer.attempts[0]["error"] == "local_request_budget_exceeded"
    observer.close()


def test_skip_live_cli(tmp_path):
    process = subprocess.run([sys.executable, str(ROOT / "scripts/run_offline_eval.py"), "--skip-live",
                              "--output-dir", str(tmp_path)], cwd=ROOT, capture_output=True, text=True, timeout=180)
    assert process.returncode == 0, process.stdout + process.stderr
    result = json.loads((tmp_path / "evaluation_results.json").read_text(encoding="utf-8"))
    assert result["all_invariants_passed"]
    assert result["live"]["status"] == "skipped"
    summary = (tmp_path / "evaluation_summary.md").read_text(encoding="utf-8")
    assert "no ground-truth misconception labels" in summary
    assert "unreachable" in summary


def test_extractor_strict_filters_and_archive_integrity():
    from extract_zenodo_wrong_samples import extract, select_records, ARCHIVE
    before = evaluation.digest(ARCHIVE)
    rows = extract(limit=24)
    assert evaluation.digest(ARCHIVE) == before
    assert evaluation.Counter(r["language"] for r in rows) == {"java": 12, "cpp": 12}
    assert all(r["final_verdict"] == "Wrong Answer" and len(r["source_code"].strip()) >= 80 for r in rows)
    assert len({(r["problem_id"], r["source_code"]) for r in rows}) == 24
    source = dict(problem_id="p", source_code="x"*80, submission_id="s", programming_language="c++", final_verdict="Wrong Answer", user_id="u")
    invalid = [{**source, "submission_id": str(i), "final_verdict": verdict} for i, verdict in enumerate(
        ["Compilation Error", "Presentation Error", "Accepted", "Time Limit Exceeded"])]
    invalid += [{**source, "programming_language": "c"}, {**source, "source_code": " "*100}, {**source, "source_code": "x"*79}]
    result = select_records([source, {**source, "submission_id": "duplicate"}, *invalid], {"p": {"problem_description": "array"}}, 24)
    assert len(result) == 1 and result[0]["language"] == "cpp"


def test_benchmark_plan_exact_languages_scenarios_and_labels(tree, bank):
    from build_leaf_eval_benchmark import benchmark_plan
    plan = benchmark_plan(tree, bank)
    assert len(plan) == len({c["concept_id"] for c in plan}) == 126
    assert evaluation.Counter(c["language"] for c in plan) == {"python": 42, "java": 42, "cpp": 42}
    assert [c["language"] for c in plan] == ["python", "java", "cpp"] * 42
    assert evaluation.Counter(c["scenario"] for c in plan) == {"misconception": 88, "partial_edge_case": 13, "stub_abstain": 13, "correct_solution": 12}
    assert len({c["topic_id"] for c in plan}) == 16
    mids = {m["misconception_id"]: m for m in bank["misconceptions"]}
    for case in plan:
        if case["scenario"] == "misconception":
            assert mids[case["expected_misconception_id"]]["concept_id"] == case["concept_id"]
        else:
            assert case["expected_misconception_id"] is None
        assert case["expect_abstain"] == (case["scenario"] == "stub_abstain")
    assert benchmark_plan(tree, bank) == plan


def test_benchmark_builder_local_and_quota_resume(tree, bank, tmp_path):
    from build_leaf_eval_benchmark import build, DailyQuotaExhausted, load_cases, benchmark_plan
    path = tmp_path / "benchmark.json"
    local = build(tree, bank, path, max_new=126, delay=0, local_only=True,
                  generator=lambda *_: pytest.fail("Local build must not use Groq"))
    assert len(local["cases"]) == 25
    assert all(c["reasoning_text"] == "" for c in local["cases"] if c["scenario"] == "stub_abstain")
    visited = []
    def generated(planned, question, misconception):
        visited.append(planned["case_id"])
        if len(visited) == 3:
            raise DailyQuotaExhausted()
        return dict(source_code="int solve() { return 0; }", reasoning_text="I apply the wrong rule here.",
                    flaw_explanation="Intentional conceptual flaw.", counterexample="An illustrative failing input.", label_status="synthetic_unreviewed")
    first = build(tree, bank, path, 63, 0, generator=generated)
    assert first["status"] == "quota_exhausted" and len(first["cases"]) == 27
    saved = {c["case_id"] for c in first["cases"]}
    resumed_ids = []
    def success(planned, question, misconception):
        resumed_ids.append(planned["case_id"])
        return dict(source_code="int solve() { return 0; }", reasoning_text="I apply the wrong rule here.",
                    flaw_explanation="Intentional conceptual flaw.", counterexample="An illustrative failing input.", label_status="synthetic_unreviewed")
    complete = build(tree, bank, path, 126, 0, generator=success)
    assert complete["status"] == "complete" and len(complete["cases"]) == 126
    assert not saved.intersection(resumed_ids)
    assert len(load_cases(path, benchmark_plan(tree, bank))) == 126
    changed = evaluation.copy.deepcopy(complete)
    changed["cases"][0]["language"] = "c"
    path.write_text(json.dumps(changed))
    with pytest.raises(ValueError):
        load_cases(path, benchmark_plan(tree, bank))


def test_generator_uses_existing_adapter_schema_and_stops_on_429(tree, bank, monkeypatch):
    import httpx
    from openai import APIStatusError
    from pydantic import SecretStr
    import build_leaf_eval_benchmark as builder
    from app.core.config import settings
    monkeypatch.setattr(settings, "groq_api_key", SecretStr("test-only"))
    planned = next(c for c in builder.benchmark_plan(tree, bank) if c["scenario"] == "misconception")
    q = next(q for q in bank["questions"] if q["question_id"] == planned["question_id"])
    m = next(m for m in bank["misconceptions"] if m["misconception_id"] == planned["expected_misconception_id"])
    calls = []
    def create(**kwargs):
        calls.append(kwargs)
        response = httpx.Response(429, request=httpx.Request("POST", "https://example.invalid"))
        raise APIStatusError("sensitive-provider-body", response=response, body=None)
    adapter = SimpleNamespace(client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create))))
    with pytest.raises(builder.DailyQuotaExhausted, match="429") as error:
        builder.generate_submission(adapter, planned, q, m)
    assert "sensitive" not in str(error.value) and len(calls) == 1
    assert calls[0]["model"] == "openai/gpt-oss-120b"
    assert calls[0]["response_format"]["json_schema"]["strict"]
    assert calls[0]["extra_body"] == {"reasoning_effort": "low"}


def test_labelled_precision_recall_and_abstention():
    from offline_eval_tracks import labelled_metrics
    def trace(cid, prediction):
        return dict(case_id=cid, kind="misconception", language="python", schema_valid=True,
                    expected_correctness=["incorrect", "partially_correct"], expected_misconception_id="expected",
                    output=dict(correctness="incorrect", correctness_score=.2, insufficient_evidence=False),
                    candidates=[dict(misconception_id=prediction, supporting_evidence=["concrete code"])] if prediction else [],
                    wall_latency_ms=10, transport_attempts=[])
    traces = [trace("hit", "expected"), trace("wrong", "other"), trace("abstain", None)]
    metrics = labelled_metrics(traces, evaluation.live_metrics, evaluation.rate)
    assert metrics["diagnostic_counts"] == dict(tp=1, fp=1, fn=2)
    assert metrics["diagnostic_precision"] == evaluation.rate(1, 2)
    assert metrics["diagnostic_recall"] == evaluation.rate(1, 3)
    assert metrics["misconception_top1_match"] == evaluation.rate(1, 3)
    assert set(metrics["per_language"]) == {"python", "java", "cpp"}


def test_dual_tracks_resume_and_skip_live_preserves_traces(tree, bank, tmp_path, monkeypatch):
    benchmark_path = tmp_path / "missing-benchmark.json"
    report_path = tmp_path / "evaluation_results.json"
    live, available = evaluation.prepare_live(tree, bank, benchmark_path, report_path)
    calls = []
    def execute(bank, n, calibration, delay, checkpoint, *, cases_override):
        traces = []
        for case in cases_override:
            calls.append(case["case_id"])
            traces.append({**{k: v for k, v in case.items() if k not in ("code", "question")},
                "schema_valid": True, "candidates": [], "output": dict(correctness="incorrect", correctness_score=.1, insufficient_evidence=True),
                "wall_latency_ms": 1, "transport_attempts": []})
            checkpoint(dict(status="running", traces=traces))
        checkpoint(dict(status="complete", traces=traces))
    monkeypatch.setattr(evaluation, "run_live", execute)
    evaluation.run_tracks(bank, live, available, 2, 0, 0, lambda _: None)
    first_ids = set(calls)
    assert len(first_ids) == 6  # two external + four injections
    failed = live["tracks"]["external"]["traces"][0]
    failed["schema_valid"] = False
    failed["transport_attempts"] = [{"http_status": 413}]
    evaluation.atomic_json(report_path, dict(live=live))
    resumed, available = evaluation.prepare_live(tree, bank, benchmark_path, report_path)
    calls.clear()
    evaluation.run_tracks(bank, resumed, available, 2, 0, 0, lambda _: None)
    assert len(calls) == 2 and first_ids.intersection(calls) == {failed["case_id"]}
    evaluation.atomic_json(report_path, dict(live=resumed))
    monkeypatch.setattr(evaluation, "run_tracks", lambda *_: pytest.fail("--skip-live must never call a live adapter"))
    assert evaluation.main(["--skip-live", "--benchmark", str(benchmark_path), "--output-dir", str(tmp_path)]) == 0
    saved = evaluation.read_json(report_path)["live"]
    for name in ("external", "labelled"):
        assert saved["tracks"][name]["traces"] == resumed["tracks"][name]["traces"]
    fresh, _ = evaluation.prepare_live(tree, bank, benchmark_path, report_path, fresh=True)
    assert all(not t["traces"] for t in fresh["tracks"].values())
