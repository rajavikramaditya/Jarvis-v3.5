# =========================================================
# FILE: core/services/runtime_replay_harness.py
# JARVIS v3.5 - REPLAY AND REGRESSION HARNESS (Phase 13)
# =========================================================
#
# CONTRACT:
# - Replay stored replay cases and golden tasks through RuntimeOutcomeHarness.
# - Compare current results vs expected baselines deterministically.
# - Produce structured regression reports (pass, fail, regression).
# - No LLM evaluation, runtime redesign, or modifications to frozen modules.
# =========================================================

from pathlib import Path

from core.services.runtime_golden_tasks import list_golden_tasks
from core.services.runtime_outcome_harness import RuntimeOutcomeHarness
from core.services.runtime_replay_case_service import RuntimeReplayCaseService


class RuntimeReplayHarness:
    SERVICE_NAME = "runtime_replay_harness"
    STATUS_PASS = "pass"
    STATUS_FAIL = "fail"
    STATUS_REGRESSION = "regression"

    _METRIC_KEYS = (
        "completed",
        "verified",
        "outcome",
        "run_status",
        "learning_processed",
    )

    def __init__(
        self,
        outcome_harness: RuntimeOutcomeHarness,
        replay_service: RuntimeReplayCaseService | None = None,
        golden_tasks=None,
    ):
        if not isinstance(outcome_harness, RuntimeOutcomeHarness):
            raise ValueError("outcome_harness_must_be_runtime_outcome_harness")
        if replay_service is not None and not isinstance(
            replay_service,
            RuntimeReplayCaseService,
        ):
            raise ValueError("replay_service_must_be_runtime_replay_case_service")

        self.outcome_harness = outcome_harness
        self.replay_service = replay_service or RuntimeReplayCaseService(
            outcome_harness.memory_service,
        )
        self.golden_tasks = (
            list(golden_tasks) if golden_tasks is not None else list_golden_tasks()
        )

    def run_golden_suite(self, base_dir) -> dict:
        if base_dir is None or not str(base_dir).strip():
            raise ValueError("base_dir_required")

        case_results = []
        for task in self.golden_tasks:
            self._apply_setup(base_dir, task.get("setup") or {})
            actual = self.outcome_harness.run(task["goal_input"], base_dir)
            comparison = self.compare_result(actual, task["expected"])
            case_results.append(
                self._case_report(
                    case_id=task["task_id"],
                    case_kind="golden",
                    goal_input=task["goal_input"],
                    baseline=task["expected"],
                    actual=actual,
                    comparison=comparison,
                    protected=task.get("protected") is True,
                ),
            )

        return self._suite_report("golden_suite", case_results)

    def replay_stored_cases(self, base_dir, *, replay_cases=None) -> dict:
        if base_dir is None or not str(base_dir).strip():
            raise ValueError("base_dir_required")

        cases = replay_cases
        if cases is None:
            cases = self.replay_service.list_all()
        if not isinstance(cases, list):
            raise ValueError("replay_cases_must_be_list")

        case_results = []
        for replay_case in cases:
            goal_input = replay_case.get("goal_input")
            if not isinstance(goal_input, dict):
                raise ValueError("replay_case_missing_goal_input")
            actual = self.outcome_harness.run(goal_input, base_dir)
            baseline = self._baseline_from_replay_case(replay_case)
            comparison = self.compare_result(actual, baseline)
            case_results.append(
                self._case_report(
                    case_id=replay_case.get("replay_case_id"),
                    case_kind="stored_replay",
                    goal_input=goal_input,
                    baseline=baseline,
                    actual=actual,
                    comparison=comparison,
                    protected=False,
                    source_run_id=replay_case.get("run_id"),
                ),
            )

        return self._suite_report("stored_replay_suite", case_results)

    def run_regression_eval(self, base_dir) -> dict:
        golden_report = self.run_golden_suite(base_dir)
        replay_report = self.replay_stored_cases(base_dir)
        combined_cases = golden_report["cases"] + replay_report["cases"]
        report = self._suite_report("regression_eval", combined_cases)
        report["suites"] = {
            "golden": golden_report["summary"],
            "stored_replay": replay_report["summary"],
        }
        return report

    def compare_result(self, actual, expected_baseline) -> dict:
        if not isinstance(actual, dict):
            raise ValueError("actual_must_be_dict")
        if not isinstance(expected_baseline, dict):
            raise ValueError("expected_baseline_must_be_dict")

        actual_metrics = self._metrics_from_result(actual)
        expected_metrics = self._normalize_baseline(expected_baseline)
        deltas = self._deltas(expected_metrics, actual_metrics)
        matches = deltas == {}

        if matches:
            status = self.STATUS_PASS
        elif self._is_regression(expected_metrics, actual_metrics):
            status = self.STATUS_REGRESSION
        elif self._is_improvement(expected_metrics, actual_metrics):
            status = self.STATUS_PASS
        else:
            status = self.STATUS_FAIL

        return {
            "status": status,
            "expected": expected_metrics,
            "actual": actual_metrics,
            "deltas": deltas,
            "measurable_change": not matches,
        }

    def _suite_report(self, suite_name, case_results) -> dict:
        summary = self._summarize(case_results)
        failures = [
            case
            for case in case_results
            if case["comparison"]["status"] in (self.STATUS_FAIL, self.STATUS_REGRESSION)
        ]
        return {
            "service": self.SERVICE_NAME,
            "suite": suite_name,
            "summary": summary,
            "cases": case_results,
            "failures": failures,
            "passed": summary["pass"] == summary["total"] and summary["total"] > 0,
        }

    def _case_report(
        self,
        *,
        case_id,
        case_kind,
        goal_input,
        baseline,
        actual,
        comparison,
        protected,
        source_run_id=None,
    ) -> dict:
        return {
            "case_id": case_id,
            "case_kind": case_kind,
            "goal_input": goal_input,
            "baseline": baseline,
            "actual_metrics": comparison["actual"],
            "comparison": comparison,
            "protected": protected,
            "source_run_id": source_run_id,
            "run_id": (actual.get("run") or {}).get("run_id"),
        }

    def _summarize(self, case_results) -> dict:
        counts = {
            self.STATUS_PASS: 0,
            self.STATUS_FAIL: 0,
            self.STATUS_REGRESSION: 0,
        }
        measurable_changes = 0
        for case in case_results:
            status = case["comparison"]["status"]
            counts[status] = counts.get(status, 0) + 1
            if case["comparison"]["measurable_change"]:
                measurable_changes += 1
        total = len(case_results)
        return {
            "total": total,
            "pass": counts[self.STATUS_PASS],
            "fail": counts[self.STATUS_FAIL],
            "regression": counts[self.STATUS_REGRESSION],
            "measurable_changes": measurable_changes,
        }

    def _baseline_from_replay_case(self, replay_case: dict) -> dict:
        outcome = replay_case.get("outcome") or "unknown"
        baseline = {
            "outcome": outcome,
            "learning_processed": True,
        }
        if outcome == "success":
            baseline.update(
                {
                    "completed": True,
                    "verified": True,
                },
            )
        elif outcome == "failure":
            baseline.update(
                {
                    "completed": False,
                    "verified": False,
                    "run_status": "failed",
                },
            )
        return baseline

    def _metrics_from_result(self, result: dict) -> dict:
        run = result.get("run") or {}
        return {
            "completed": result.get("completed") is True,
            "verified": result.get("verified") is True,
            "outcome": self._derive_outcome(result),
            "run_status": run.get("status"),
            "learning_processed": result.get("learning_processed") is True,
        }

    def _normalize_baseline(self, baseline: dict) -> dict:
        normalized = {}
        for key in self._METRIC_KEYS:
            if key in baseline:
                normalized[key] = baseline[key]
        if "outcome" not in normalized:
            normalized["outcome"] = self._derive_outcome_from_metrics(normalized)
        return normalized

    def _derive_outcome(self, result: dict) -> str:
        if result.get("completed") is True and result.get("verified") is True:
            return "success"
        run = result.get("run") or {}
        if run.get("status") == "failed":
            return "failure"
        return "unknown"

    def _derive_outcome_from_metrics(self, metrics: dict) -> str:
        if metrics.get("completed") is True and metrics.get("verified") is True:
            return "success"
        if metrics.get("run_status") == "failed":
            return "failure"
        outcome = metrics.get("outcome")
        if isinstance(outcome, str) and outcome.strip():
            return outcome.strip()
        return "unknown"

    def _deltas(self, expected: dict, actual: dict) -> dict:
        deltas = {}
        for key in self._METRIC_KEYS:
            if key not in expected:
                continue
            if expected.get(key) != actual.get(key):
                deltas[key] = {
                    "expected": expected.get(key),
                    "actual": actual.get(key),
                }
        return deltas

    def _is_regression(self, expected: dict, actual: dict) -> bool:
        if expected.get("outcome") != "success":
            return False
        if actual.get("outcome") != "success":
            return True
        if expected.get("verified") is True and actual.get("verified") is not True:
            return True
        if expected.get("completed") is True and actual.get("completed") is not True:
            return True
        return False

    def _is_improvement(self, expected: dict, actual: dict) -> bool:
        if expected.get("outcome") != "failure":
            return False
        return actual.get("outcome") == "success" and actual.get("verified") is True

    def _apply_setup(self, base_dir, setup: dict) -> None:
        files = setup.get("files") or {}
        if not isinstance(files, dict):
            raise ValueError("setup_files_must_be_dict")
        base_path = Path(base_dir)
        for name, body in files.items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError("setup_file_name_required")
            if body is None:
                body = ""
            if not isinstance(body, str):
                raise ValueError("setup_file_body_must_be_text")
            target = base_path / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(body, encoding="utf-8")
