#!/usr/bin/env python3
"""Run the dependency-free tests supported by a sanitized public snapshot."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))


PUBLIC_TEST_MODULES = (
    "tests.test_agentic",
    "tests.test_challenger",
    "tests.test_checks",
    "tests.test_cli",
    "tests.test_coding",
    "tests.test_coding_harness_report",
    "tests.test_coding_nightwatch",
    "tests.test_coding_track_a_report",
    "tests.test_core_suite",
    "tests.test_core_comparison_assessment",
    "tests.test_comprehensive_comparison",
    "tests.test_comprehensive_runtime",
    "tests.test_comprehensive_paths",
    "tests.test_comprehensive_monitor",
    "tests.test_comprehensive_admission",
    "tests.test_comprehensive_study",
    "tests.test_comprehensive_study_executor",
    "tests.test_core_records",
    "tests.test_core_records_v03",
    "tests.test_external_cli",
    "tests.test_external_cli_qualification",
    "tests.test_falling_blocks",
    "tests.test_game_feedback",
    "tests.test_log_incident",
    "tests.test_log_incident_checkout_v02",
    "tests.test_log_incident_mini",
    "tests.test_log_incident_mini_qualification",
    "tests.test_log_incident_mini_smoke_plan",
    "tests.test_log_incident_mini_v02",
    "tests.test_log_incident_mini_v03",
    "tests.test_log_incident_mini_v04",
    "tests.test_log_incident_mini_v05",
    "tests.test_log_incident_pi_qualification",
    "tests.test_log_incident_smokes",
    "tests.test_log_incident_sweep_quality_audit_v05",
    "tests.test_log_incident_v02",
    "tests.test_log_incident_v02_harness_qualifications",
    "tests.test_log_incident_v02_qualification",
    "tests.test_log_incident_v02_smoke_plans",
    "tests.test_log_incident_v02_smoke_report",
    "tests.test_log_incident_v03",
    "tests.test_log_incident_v03_qualification",
    "tests.test_log_incident_v04",
    "tests.test_log_incident_v04_qualification",
    "tests.test_log_incident_v05",
    "tests.test_log_verification",
    "tests.test_log_incident_v05_qualification",
    "tests.test_mini_v03_adapter",
    "tests.test_mini_v03_qualification",
    "tests.test_mini_v03_report",
    "tests.test_mini_v03_smoke_plan",
    "tests.test_mini_v03_smoke_report",
    "tests.test_mini_v03_sweep",
    "tests.test_mini_v03_sweep_plan",
    "tests.test_model_catalog",
    "tests.test_model_lifecycle",
    "tests.test_mistral_qualification",
    "tests.test_mistral_suite",
    "tests.test_mistral_suite_lifecycles",
    "tests.test_multi_format_canonical",
    "tests.test_multi_format_confirmation",
    "tests.test_multi_format_confirmation_quality_audit",
    "tests.test_multi_format_document_analysis",
    "tests.test_multi_format_harness_qualification",
    "tests.test_multi_format_metrics_v02",
    "tests.test_multi_format_quality_audit",
    "tests.test_multi_format_pi_v02_smoke",
    "tests.test_multi_format_pi_v03_smoke",
    "tests.test_multi_format_smoke_report",
    "tests.test_multi_format_study",
    "tests.test_multi_format_transfer",
    "tests.test_multi_format_transfer_v021",
    "tests.test_multi_format_transfer_system_qualification",
    "tests.test_multi_format_transfer_smoke",
    "tests.test_multi_format_transfer_smoke_v03",
    "tests.test_ollama",
    "tests.test_opencode_qualification_card",
    "tests.test_opencode",
    "tests.test_opencode_tools",
    "tests.test_pi_report",
    "tests.test_pi_v03_config",
    "tests.test_pi_v03_qualification",
    "tests.test_pi_v03_report",
    "tests.test_performance_reliability",
    "tests.test_json_schema",
    "tests.test_quality_evaluation_v02",
    "tests.test_quality_stochasticity",
    "tests.test_public_snapshot",
    "tests.test_report",
    "tests.test_repository_cases",
    "tests.test_repository_challenges",
    "tests.test_repository_diagnostics",
    "tests.test_repository_tools",
    "tests.test_ripple_memory_resume",
    "tests.test_ripple_profile",
    "tests.test_ripple_qualification",
    "tests.test_ripple_suite",
    "tests.test_ripple_suite_lifecycles",
    "tests.test_rollout_verification",
    "tests.test_suite_resume",
    "tests.test_supplier_execution",
    "tests.test_text_use_review",
    "tests.test_track_b_replication_report",
    "tests.test_track_b_system_report",
)


def main() -> int:
    suite = unittest.defaultTestLoader.loadTestsFromNames(PUBLIC_TEST_MODULES)
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
