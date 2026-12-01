import json

import pytest

from agents.evidence_agent import EvidenceAgent


class FakeLLM:
    def __init__(self, evidence):
        self.evidence = evidence

    def complete(self, system, user):
        return json.dumps({
            "draft_id": "partial_support_test",
            "claim_checks": [
                {
                    "claim_id": "claim_001",
                    "status": "partially_supported",
                    "evidence": self.evidence,
                    "reason": "Only part of the claim is supported.",
                }
            ],
        })


with open(
    "phase0/mocks/comparison_happy.json",
    "r",
    encoding="utf-8",
) as f:
    comparison_input = json.load(f)


draft = {
    "research_question": comparison_input["research_question"],
    "draft_id": "partial_support_test",
    "claims": [
        {
            "claim_id": "claim_001",
            "claim": "Test claim.",
            "supporting_comparison_ids": ["cmp_001"],
        }
    ],
    "report": "Test claim.",
}


@pytest.mark.parametrize(
    "evidence, expected_status, expected_count",
    [
        (
            [{"comparison_id": "cmp_001", "arxiv_id": "mock-001"}],
            "partially_supported",
            1,
        ),
        (
            [{"comparison_id": "invalid_cmp", "arxiv_id": "invalid-paper"}],
            "unsupported",
            0,
        ),
    ],
)
def test_partially_supported_validation(
    evidence,
    expected_status,
    expected_count,
):
    agent = EvidenceAgent(FakeLLM(evidence))
    result = agent.check(draft, comparison_input)

    check = result["claim_checks"][0]

    assert check["status"] == expected_status
    assert len(check["evidence"]) == expected_count