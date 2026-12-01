from agents.critic_agent import CriticAgent


class FakeLLM:
    def complete(self, system: str, user: str) -> str:
        return "{}"


def test_critic_accepts_correctly_flagged_unsupported_claim():
    agent = CriticAgent(FakeLLM())

    draft = {
        "draft_id": "coverage_test",
        "claims": [
            {
                "claim_id": "claim_001",
                "claim": "Transformer models outperform CNN models.",
            }
        ],
    }

    evidence = {
        "draft_id": "coverage_test",
        "claim_checks": [
            {
                "claim_id": "claim_001",
                "status": "unsupported",
                "evidence": [],
                "reason": "No evidence supports the claim.",
            }
        ],
    }

    valid_result = {
        "draft_id": "coverage_test",
        "flags": [
            {
                "claim_id": "claim_001",
                "reason": "The claim has no supporting evidence.",
                "severity": "major",
                "revision_instruction": "Remove this unsupported claim.",
                "allowed_action": "remove",
            }
        ],
        "decision": "revise",
    }

    agent._validate_response_structure(
        valid_result,
        draft,
        evidence,
    )

    print("Critic unsupported coverage positive test passed.")

def test_critic_rejects_unflagged_unsupported_claim():
    agent = CriticAgent(FakeLLM())

    draft = {
        "draft_id": "coverage_test",
        "claims": [
            {
                "claim_id": "claim_001",
                "claim": "Transformer models outperform CNN models.",
            }
        ],
    }

    evidence = {
        "draft_id": "coverage_test",
        "claim_checks": [
            {
                "claim_id": "claim_001",
                "status": "unsupported",
                "evidence": [],
                "reason": "No evidence supports the claim.",
            }
        ],
    }

    invalid_result = {
        "draft_id": "coverage_test",
        "flags": [],
        "decision": "accept",
    }

    try:
        agent._validate_response_structure(
            invalid_result,
            draft,
            evidence,
        )
    except ValueError as exc:
        assert "failed to flag unsupported or partially supported Evidence claims" in str(exc)
        assert "claim_001" in str(exc)
        print("Critic unflagged unsupported claim rejection test passed.")
    else:
        raise AssertionError(
            "Critic accepted an unsupported claim without a flag."
        )

def test_critic_rejects_unflagged_partially_supported_claim():
    agent = CriticAgent(FakeLLM())

    draft = {
        "draft_id": "coverage_test",
        "claims": [
            {
                "claim_id": "claim_001",
                "claim": "Transformer models outperform CNN models.",
            }
        ],
    }

    evidence = {
        "draft_id": "coverage_test",
        "claim_checks": [
            {
                "claim_id": "claim_001",
                "status": "partially_supported",
                "evidence": [],
                "reason": "Only part of the claim is supported.",
            }
        ],
    }

    invalid_result = {
        "draft_id": "coverage_test",
        "flags": [],
        "decision": "accept",
    }

    try:
        agent._validate_response_structure(
            invalid_result,
            draft,
            evidence,
        )
    except ValueError as exc:
        assert "claim_001" in str(exc)
        print(
            "Critic unflagged partially supported claim rejection test passed."
        )
    else:
        raise AssertionError(
            "Critic accepted a partially supported claim without a flag."
        )

if __name__ == "__main__":
    test_critic_accepts_correctly_flagged_unsupported_claim()
    test_critic_rejects_unflagged_unsupported_claim()
    test_critic_rejects_unflagged_partially_supported_claim()