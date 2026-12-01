"""Demo: the revision loop correcting a wrong number against the frozen baseline.

Run from the project root:

    python -B -m tests.test_pipeline_real_revision_manual

What runs for real: the Synthesis, Evidence and Critic agents, the Evidence
agent's deterministic checks against the frozen comparison data, the Critic's
validator, the retry loop and the revision log.
What is scripted: the LLM replies (so the demo is deterministic and offline).

This script only READS phase1/results/baseline/comparison_output.json and
prints to the terminal. It writes no files (the -B flag also stops Python
from writing __pycache__).
"""

import json
from pathlib import Path

from agents.pipeline import ResearchPipeline


ROOT = Path(__file__).resolve().parents[1]
COMPARISON_PATH = (
    ROOT / "phase1" / "results" / "baseline" / "comparison_output.json"
)

RESEARCH_QUESTION = (
    "How do transformer-based models compare with "
    "convolutional/recurrent deep-learning approaches "
    "for EEG-based emotion recognition?"
)
DRAFT_ID = "pipeline_real_revision_test"
CLAIM_ID = "claim_real_001"

WRONG_CLAIM = "AMDET achieved 99.99% accuracy on the SEED-IV dataset."
FIXED_CLAIM = (
    "AMDET achieved a reported accuracy of 87.32% on the SEED-IV dataset."
)

STAGE_BY_CALL = {
    1: "Synthesis  - drafts the report",
    2: "Evidence   - checks the draft against the frozen comparison data",
    3: "Critic     - reviews the evidence result",
    4: "Synthesis  - revises the flagged claim",
    5: "Evidence   - re-checks the full revised draft",
    6: "Critic     - reviews the revised draft",
}


def _draft(claim_text):
    return json.dumps({
        "research_question": RESEARCH_QUESTION,
        "draft_id": DRAFT_ID,
        "claims": [
            {
                "claim_id": CLAIM_ID,
                "claim": claim_text,
                "supporting_comparison_ids": ["cmp-012"],
            }
        ],
        "report": claim_text,
    })


def _evidence(status, reason):
    return json.dumps({
        "draft_id": DRAFT_ID,
        "claim_checks": [
            {
                "claim_id": CLAIM_ID,
                "status": status,
                "evidence": [
                    {"comparison_id": "cmp-012", "arxiv_id": "2212.12134"}
                ],
                "reason": reason,
            }
        ],
    })


class ScriptedLLM:
    """Returns pre-written replies, one per pipeline LLM call."""

    def __init__(self):
        self.call_count = 0

    def complete(self, system, user):
        self.call_count += 1
        n = self.call_count
        print(f"  [{n}] {STAGE_BY_CALL.get(n, 'unexpected call')}")

        if n == 1:
            return _draft(WRONG_CLAIM)

        if n == 2:
            # Right paper and dataset, wrong figure -> partially supported.
            # (A fully unsupported claim must be removed, not rewritten.)
            return _evidence(
                "partially_supported",
                "The cited row (cmp-012) covers AMDET on SEED-IV, but it "
                "reports 87.32% accuracy, not 99.99%.",
            )

        if n == 3:
            return json.dumps({
                "draft_id": DRAFT_ID,
                "flags": [
                    {
                        "claim_id": CLAIM_ID,
                        "reason": (
                            "The claim reports 99.99% accuracy, but the "
                            "frozen comparison data reports 87.32% for "
                            "SEED-IV."
                        ),
                        "severity": "major",
                        "revision_instruction": (
                            "Replace 99.99% with the reported SEED-IV "
                            "accuracy of 87.32%."
                        ),
                        "allowed_action": "rewrite",
                    }
                ],
            })

        if n == 4:
            return _draft(FIXED_CLAIM)

        if n == 5:
            return _evidence(
                "supported",
                "The frozen comparison data reports 87.32% accuracy for "
                "AMDET on SEED-IV.",
            )

        if n == 6:
            return json.dumps({"draft_id": DRAFT_ID, "flags": []})

        raise AssertionError(f"Unexpected LLM call number: {n}")


def main():
    with COMPARISON_PATH.open("r", encoding="utf-8") as f:
        comparison_input = json.load(f)

    llm = ScriptedLLM()
    pipeline = ResearchPipeline(llm)

    print("=" * 70)
    print("Revision loop on the frozen baseline (scripted LLM replies)")
    print("=" * 70)

    result = pipeline.run(comparison_input)

    row = result["revision_log"][0]
    outcome = result["outcome"]

    print()
    print("-" * 70)
    print("RESULT")
    print("-" * 70)
    print(f"Before : {row['before_claim']}")
    print(f"After  : {row['after_claim']}")
    print(f"Why    : {row['flag_reason']}")
    print(
        f"Action : {row['revision_action']}   "
        f"severity: {row['flag_severity']}   "
        f"resolved: {row['resolved']}"
    )
    print()
    print(f"Final status    : {outcome['final_status']}")
    print(f"Revisions       : {outcome['revision_count']}")
    print(
        f"Claims revised  : {outcome['claims_revised']} "
        f"of {outcome['claims_total']}"
    )
    print(f"Flags remaining : {outcome['flags_remaining']}")
    print(f"Critic decision : {result['critic']['decision']}")
    print()
    print("Full pipeline result:")
    print(json.dumps(result, indent=2))

    # ----- checks -----
    assert result["draft"]["draft_id"] == DRAFT_ID

    final_claim = result["draft"]["claims"][0]["claim"]
    assert "87.32%" in final_claim
    assert "99.99%" not in final_claim

    assert result["critic"]["decision"] == "accept"
    assert llm.call_count == 6

    assert len(result["revision_log"]) == 1
    assert row["claim_id"] == CLAIM_ID
    assert row["revision_number"] == 1
    assert "99.99%" in row["before_claim"]
    assert "87.32%" in row["after_claim"]
    assert row["revision_action"] == "rewrite"
    assert row["resolved"] is True
    assert row["final_status"] == "revised"

    assert outcome["final_status"] == "revised_and_accepted"
    assert outcome["claims_revised"] == 1
    assert outcome["flags_remaining"] == 0

    print()
    print("Real frozen-baseline revision test passed.")


if __name__ == "__main__":
    main()