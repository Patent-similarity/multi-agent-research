import json

from agents.evidence_agent import EvidenceAgent


class FakeLLM:
    def complete(self, system, user):
        return json.dumps({
            "draft_id": "disagreement_guard_test",
            "claim_checks": [
                {
                    "claim_id": "claim_001",
                    "status": "supported",
                    "evidence": [
                        {
                            "comparison_id": "cmp_001",
                            "arxiv_id": "mock-001",
                        }
                    ],
                    "reason": "The cited comparison row supports the claim.",
                }
            ],
        })


comparison_input = {
    "research_question": "Test question",
    "comparison": [
        {
            "comparison_id": "cmp_001",
            "source_claim_id": "source_001",
            "sub_question_id": "approaches",
            "claim": "Transformer models were applied to EEG emotion recognition.",
            "approach": "Transformer",
            "dataset": "DEAP",
            "architecture": "Transformer encoder",
            "metrics": ["accuracy"],
            "reported_performance": [],
            "evidence": [
                {
                    "arxiv_id": "mock-001",
                    "title": "Mock Transformer EEG Study",
                    "source_text": "Transformer model applied to EEG emotion recognition.",
                },
                
            ],
            "comparison_group": "transformer",
            "disagreement": {
                "present": True,
                "description": "This row is not marked as a disagreement.",
            },
            "confidence": "high",
        }
    ],
}


draft = {
    "research_question": comparison_input["research_question"],
    "draft_id": "disagreement_guard_test",
    "claims": [
        {
            "claim_id": "claim_001",
            "claim": (
                "Published studies report disagreements in EEG "
                "emotion-recognition findings."
            ),
            "supporting_comparison_ids": ["cmp_001"],
        }
    ],
    "report": (
        "Published studies report disagreements in EEG "
        "emotion-recognition findings."
    ),
}


agent = EvidenceAgent(FakeLLM())

from agents.evidence_agent import is_explicit_comparison

print("CLAIM:", repr(draft["claims"][0]["claim"]))
print("REPORT:", repr(draft["report"]))
print(
    "EXPLICIT COMPARISON:",
    is_explicit_comparison(draft["claims"][0]["claim"])
)
result = agent.check(draft, comparison_input)

check = result["claim_checks"][0]
print(json.dumps(check, indent=2))

assert check["claim_id"] == "claim_001"
assert check["status"] == "unsupported"
assert check["evidence"] == []
assert "two distinct" in check["reason"].lower()

print("Evidence disagreement guard single-source test passed.")

def test_unmarked_disagreement_row_is_rejected():
    unmarked_input = json.loads(json.dumps(comparison_input))
    unmarked_input["comparison"][0]["disagreement"]["present"] = False
    unmarked_input["comparison"][0]["evidence"].append({
    "arxiv_id": "mock-002",
    "title": "Mock Second EEG Study",
    "source_text": "A second study relevant to EEG emotion recognition.",
})

    unmarked_result = agent.check(draft, unmarked_input)
    unmarked_check = unmarked_result["claim_checks"][0]

    assert unmarked_check["claim_id"] == "claim_001"
    assert unmarked_check["status"] == "unsupported"
    assert unmarked_check["evidence"] == []
    assert "disagreement" in unmarked_check["reason"].lower()

# Mixed-validity case:
# One disagreement row has two distinct sources.
# The other has only one source.
# The strict guard should reject the entire claim.

mixed_input = {
    "research_question": "Test question",
    "comparison": [
        {
            "comparison_id": "cmp_valid",
            "evidence": [
                {"arxiv_id": "mock-valid-001"},
                {"arxiv_id": "mock-valid-002"},
            ],
            "disagreement": {
                "present": True,
                "description": "Valid disagreement evidence.",
            },
        },
        {
            "comparison_id": "cmp_invalid",
            "evidence": [
                {"arxiv_id": "mock-invalid-001"},
            ],
            "disagreement": {
                "present": True,
                "description": "Insufficient disagreement evidence.",
            },
        },
    ],
}

mixed_draft = {
    "research_question": "Test question",
    "draft_id": "mixed_disagreement_test",
    "claims": [
        {
            "claim_id": "claim_mixed",
            "claim": "Published studies disagree about EEG emotion recognition.",
            "supporting_comparison_ids": ["cmp_valid", "cmp_invalid"],
        }
    ],
    "report": "",
}

class MixedFakeLLM:
    def complete(self, system, user):
        return json.dumps({
            "draft_id": "mixed_disagreement_test",
            "claim_checks": [
                {
                    "claim_id": "claim_mixed",
                    "status": "supported",
                    "evidence": [
                        {
                            "comparison_id": "cmp_valid",
                            "arxiv_id": "mock-valid-001",
                        },
                        {
                            "comparison_id": "cmp_invalid",
                            "arxiv_id": "mock-invalid-001",
                        },
                    ],
                    "reason": "Mixed evidence test.",
                }
            ],
        })


mixed_agent = EvidenceAgent(MixedFakeLLM())
mixed_result = mixed_agent.check(mixed_draft, mixed_input)
mixed_check = mixed_result["claim_checks"][0]

assert mixed_check["status"] == "unsupported"
assert mixed_check["evidence"] == []
assert "fewer than two distinct arxiv sources" in mixed_check["reason"].lower()

print("Mixed-validity disagreement test passed.")