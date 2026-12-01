import json

from agents.evidence_agent import EvidenceAgent


class FakeLLM:
    def complete(self, system, user):
        return json.dumps({
            "draft_id": "duplicate_evidence_test",
            "claim_checks": [
                {
                    "claim_id": "claim_001",
                    "status": "supported",
                    "evidence": [
                        {
                            "comparison_id": "cmp_001",
                            "arxiv_id": "mock-001",
                        },
                        {
                            "comparison_id": "cmp_001",
                            "arxiv_id": "mock-001",
                        },
                    ],
                    "reason": "Duplicate evidence test.",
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
    "draft_id": "duplicate_evidence_test",
    "claims": [
        {
            "claim_id": "claim_001",
            "claim": "Test claim.",
            "supporting_comparison_ids": ["cmp_001"],
        }
    ],
    "report": "Test claim.",
}


agent = EvidenceAgent(FakeLLM())
result = agent.check(draft, comparison_input)

evidence = result["claim_checks"][0]["evidence"]

assert len(evidence) == 1, (
    f"Expected one unique evidence reference, got {len(evidence)}"
)

assert evidence[0] == {
    "comparison_id": "cmp_001",
    "arxiv_id": "mock-001",
}

print("Duplicate evidence reference test passed.")