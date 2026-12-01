import json

import pytest

from run_loader import load_run, validate_run


def valid_run():
    return {
        "run_id": "test-run",
        "draft": {
            "claims": [
                {"claim_id": "claim-001", "claim": "Example claim"}
            ]
        },
        "evidence": {
            "claim_checks": [
                {
                    "claim_id": "claim-001",
                    "status": "supported",
                    "evidence": [
                        {"comparison_id": "cmp-001", "arxiv_id": "1234.5678"}
                    ],
                    "reason": "Supported by the source.",
                }
            ]
        },
        "critic": {"flags": []},
        "revision_number": 0,
        "revision_log": [],
        "outcome": {
            "final_status": "accepted",
            "revision_count": 0,
            "claims_total": 1,
            "claims_revised": 0,
            "flags_remaining": 0,
        },
    }


def test_validate_run_detects_missing_required_key():
    data = valid_run()
    del data["evidence"]

    errors, warnings = validate_run(data)

    assert errors == ["Run is missing required field 'evidence'."]
    assert warnings == []


def test_validate_run_accepts_empty_revision_log():
    errors, warnings = validate_run(valid_run())

    assert errors == []
    assert warnings == []


def test_validate_run_accepts_removed_claim_with_null_after_claim():
    data = valid_run()
    data["revision_log"] = [
        {
            "claim_id": "claim-002",
            "before_claim": "Claim removed after review",
            "after_claim": None,
            "flag_reason": "Insufficient supporting evidence",
            "flag_severity": "major",
            "revision_action": "remove",
        }
    ]

    errors, warnings = validate_run(data)

    assert errors == []
    assert warnings == []


def test_validate_run_rejects_critic_flag_missing_field():
    data = valid_run()
    data["critic"]["flags"] = [
        {
            "claim_id": "claim-001",
            "reason": "Insufficient evidence",
            "severity": "major",
            "revision_instruction": "Remove claim",
        }
    ]

    errors, warnings = validate_run(data)

    assert any("allowed_action" in error for error in errors)


def test_validate_run_rejects_non_string_after_claim():
    data = valid_run()
    data["revision_log"] = [
        {
            "claim_id": "claim-002",
            "before_claim": "Old claim",
            "after_claim": 123,
            "flag_reason": "Reason",
            "flag_severity": "major",
            "revision_action": "revise",
        }
    ]

    errors, warnings = validate_run(data)

    assert any("after_claim must be a string or null" in error for error in errors)


def test_validate_run_warns_when_claim_total_mismatches():
    data = valid_run()
    data["outcome"]["claims_total"] = 5

    errors, warnings = validate_run(data)

    assert errors == []
    assert any("claims_total" in warning for warning in warnings)


def test_validate_run_warns_when_revision_counts_mismatch():
    data = valid_run()
    data["revision_number"] = 2
    data["outcome"]["revision_count"] = 0

    errors, warnings = validate_run(data)

    assert errors == []
    assert any("revision_number" in warning for warning in warnings)


def test_validate_run_warns_when_removed_claim_is_still_present():
    data = valid_run()
    data["revision_log"] = [
        {
            "claim_id": "claim-001",
            "before_claim": "Example claim",
            "after_claim": None,
            "flag_reason": "Reason",
            "flag_severity": "major",
            "revision_action": "remove",
        }
    ]

    errors, warnings = validate_run(data)

    assert errors == []
    assert any("still appear" in warning for warning in warnings)


def test_load_run_rejects_missing_file(tmp_path):
    with pytest.raises(ValueError, match="Could not load run file"):
        load_run(tmp_path / "missing.json")


def test_load_run_rejects_invalid_json(tmp_path):
    path = tmp_path / "invalid.json"
    path.write_text("{invalid json", encoding="utf-8")

    with pytest.raises(ValueError, match="Could not load run file"):
        load_run(path)


def test_load_run_rejects_json_list(tmp_path):
    path = tmp_path / "list.json"
    path.write_text(json.dumps([1, 2, 3]), encoding="utf-8")

    with pytest.raises(ValueError, match="must contain a JSON object"):
        load_run(path)


def test_validate_run_allows_unknown_status_values():
    data = valid_run()
    data["evidence"]["claim_checks"][0]["status"] = "banana"

    errors, warnings = validate_run(data)

    assert errors == []
    assert warnings == []
