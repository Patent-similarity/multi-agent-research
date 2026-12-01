"""Evidence agent: verifies synthesis claims against comparison data."""

import json
import re

from agents.llm_client import parse_json_response


def is_explicit_comparison(claim: str) -> bool:
    text = claim.lower()

    patterns = (
        r"\boutperforms?\b",
        r"\b(?:performs?\s+)?(?:better|worse)\s+than\b",
        r"\b(?:higher|lower)\s+\w+(?:\s+\w+){0,3}\s+than\b",
        r"\b(?:superior|inferior)\s+to\b",
        r"\bmore\s+\w+\s+than\b",
        r"\bless\s+\w+\s+than\b",
        r"\bcompared\s+to\b",
        r"\bcompared\s+with\b",
        r"\bimproves?\s+(?:over|upon)\b",
        r"\bperform(?:s|ing)?\s+best\b",
        r"\bachieve\s+(?:the\s+)?best\s+performance\b",
        r"\bbetter\s+\w+\b",
    )

    if any(re.search(pattern, text) for pattern in patterns):
        return True

    # Detect implicit comparisons where multiple models/entities
    # are reported with quantitative performance values.
    quantitative_model_pattern = (
        r"\b(?:model|transformer|cnn|rnn|lstm|gru|gcn|graph|"
        r"network|architecture|classifier)\b"
        r".{0,100}?\b\d+(?:\.\d+)?\s*%"
    )

    quantitative_matches = re.findall(
        quantitative_model_pattern,
        text,
    )

    return len(quantitative_matches) >= 2

def extract_model_families(text: str) -> set[str]:
        """Extract model families explicitly mentioned in text."""

        text = text.lower()
        families = set()

        patterns = {
            "transformer": r"\btransformers?\b|\bvit\b",
            "cnn": r"\bcnns?\b|\bconvolutional neural networks?\b",
            "rnn": r"\brnns?\b|\blstms?\b|\bbi[\s-]?lstms?\b|\bgrus?\b|\brecurrent neural networks?\b",
            "gcn": r"\bgcns?\b|\bgraph convolutional networks?\b",
            "gat": r"\bgats?\b|\bgraph attention networks?\b",
            "xgboost": r"\bxgboost\b",
            "svm": r"\bsvms?\b|\bsupport vector machines?\b",
            "random_forest": r"\brandom forests?\b",
        }

        for family, pattern in patterns.items():
            if re.search(pattern, text):
                families.add(family)

        return families

class EvidenceAgent:
    """Check synthesis claims against the original comparison data."""

    def __init__(self, llm_client):
        self.llm = llm_client

    def _validate_response_structure(self, result: dict) -> None:
        """Reject malformed LLM evidence responses before semantic validation."""

        if not isinstance(result, dict):
            raise ValueError("Evidence response must be a JSON object.")

        claim_checks = result.get("claim_checks")

        if not isinstance(claim_checks, list):
            raise ValueError("Evidence response claim_checks must be a list.")

        allowed_statuses = {
            "supported",
            "partially_supported",
            "unsupported",
        }

        claim_ids = [
            check.get("claim_id")
            for check in claim_checks
            if isinstance(check, dict)
        ]

        if len(claim_ids) != len(set(claim_ids)):
            raise ValueError(
                "Evidence response contains duplicate claim_ids."
            )

        for check in claim_checks:
            if not isinstance(check, dict):
                raise ValueError("Each evidence claim check must be an object.")

            claim_id = check.get("claim_id")
            if not isinstance(claim_id, str) or not claim_id.strip():
                raise ValueError(
                    "Evidence claim_check claim_id must be a non-empty string."
                )

            status = check.get("status")
            if status not in allowed_statuses:
                raise ValueError(
                    "Evidence claim_check status must be one of: "
                    "supported, partially_supported, unsupported."
                )

            evidence = check.get("evidence")
            if not isinstance(evidence, list):
                raise ValueError(
                    "Evidence claim_check evidence must be a list."
                )

            reason = check.get("reason")
            if not isinstance(reason, str):
                raise ValueError(
                    "Evidence claim_check reason must be a string."
                )

            for evidence_ref in evidence:
                if not isinstance(evidence_ref, dict):
                    raise ValueError(
                        "Each evidence reference must be an object."
                    )

                comparison_id = evidence_ref.get("comparison_id")
                if (
                    not isinstance(comparison_id, str)
                    or not comparison_id.strip()
                ):
                    raise ValueError(
                        "Evidence comparison_id must be a non-empty string."
                    )

                arxiv_id = evidence_ref.get("arxiv_id")
                if not isinstance(arxiv_id, str) or not arxiv_id.strip():
                    raise ValueError(
                        "Evidence arxiv_id must be a non-empty string."
                    )
    

    def _validate_claim_checks(
        self,
        claim_checks: list,
        draft: dict,
        comparison_input: dict,
    ) -> list:
        """Validate evidence references and ensure every claim is checked."""
        expected_claim_ids = {
            claim["claim_id"]
            for claim in draft["claims"]
        }

        returned_claim_ids = {
            check["claim_id"]
            for check in claim_checks
        }

        unexpected_claim_ids = returned_claim_ids - expected_claim_ids

        if unexpected_claim_ids:
            raise ValueError(
                "Evidence response contains unexpected claim_ids: "
                + ", ".join(sorted(unexpected_claim_ids))
            )

        comparisons = {
            row["comparison_id"]: row
            for row in comparison_input["comparison"]
        }

        returned_checks = {
            check.get("claim_id"): check
            for check in claim_checks
            if check.get("claim_id")
        }

        validated = []

        for claim in draft["claims"]:
            claim_id = claim["claim_id"]
            check = returned_checks.get(claim_id)

            # If Gemini forgot to check a claim, fail closed.
            if not check:
                validated.append(
                    {
                        "claim_id": claim_id,
                        "status": "unsupported",
                        "evidence": [],
                        "reason": (
                            "No evidence check was returned for this "
                            "synthesis claim."
                        ),
                    }
                )
                continue

            valid_evidence = []
            seen_evidence = set()

            for evidence_ref in check.get("evidence", []) or []:
                comparison_id = evidence_ref.get("comparison_id")
                arxiv_id = evidence_ref.get("arxiv_id")

                row = comparisons.get(comparison_id)

                if not row:
                    continue

                if not arxiv_id:
                    continue

                row_arxiv_ids = {
                    evidence.get("arxiv_id")
                    for evidence in (row.get("evidence") or [])
                    if evidence.get("arxiv_id")
                }

                if arxiv_id not in row_arxiv_ids:
                    continue

                evidence_key = (comparison_id, arxiv_id)

                if evidence_key in seen_evidence:
                    continue

                seen_evidence.add(evidence_key)
                valid_evidence.append(evidence_ref)

            check["evidence"] = valid_evidence

            claim_text = claim.get("claim", "").lower()
            disagreement_claim = any(
                term in claim_text
                for term in (
                    "disagreement",
                    "disagreements",
                    "disagree",
                    "conflict",
                    "conflicts",
                    "contradict",
                    "contradicts",
                    "contradiction",
                )
            )

            if disagreement_claim:
                disagreement_marked_evidence = []
                invalid_disagreement_evidence = []

                for evidence_ref in valid_evidence:
                    comparison_id = evidence_ref.get("comparison_id")
                    row = comparisons.get(comparison_id)

                    if not row:
                        continue

                    disagreement = row.get("disagreement") or {}

                    if not disagreement.get("present", False):
                        continue

                    disagreement_marked_evidence.append(comparison_id)

                    row_arxiv_ids = {
                        evidence.get("arxiv_id")
                        for evidence in (row.get("evidence") or [])
                        if evidence.get("arxiv_id")
                    }

                    if len(row_arxiv_ids) < 2:
                        invalid_disagreement_evidence.append(comparison_id)

                if not disagreement_marked_evidence:
                    check["status"] = "unsupported"
                    check["evidence"] = []
                    check["reason"] = (
                        "The claim asserts a published disagreement, but none of its "
                        "validated comparison evidence is marked as a disagreement."
                    )
                    validated.append(check)
                    continue

                if invalid_disagreement_evidence:
                    check["status"] = "unsupported"
                    check["evidence"] = []
                    check["reason"] = (
                        "The claim asserts a published disagreement, but at least one "
                        "disagreement-marked comparison finding is supported by fewer "
                        "than two distinct arXiv sources: "
                        + ", ".join(invalid_disagreement_evidence)
                    )
                    validated.append(check)
                    continue

            if is_explicit_comparison(claim.get("claim", "")):
                claim_text = claim.get("claim", "")

                if is_explicit_comparison(claim_text):
                    required_families = extract_model_families(claim_text)

                    cited_families = set()
                    has_comparative_evidence = False

                    for evidence_ref in valid_evidence:
                        row = comparisons.get(
                            evidence_ref["comparison_id"]
                        )

                        if not row:
                            continue

                        row_text = " ".join(
                            str(row.get(field) or "")
                            for field in ("claim", "approach", "architecture")
                        )

                        cited_families.update(
                            extract_model_families(row_text)
                        )

                        if is_explicit_comparison(row.get("claim", "")):
                            has_comparative_evidence = True

                    missing_families = required_families - cited_families

                    if not has_comparative_evidence or missing_families:
                        check["status"] = "unsupported"
                        check["evidence"] = []

                        if missing_families:
                            missing = ", ".join(sorted(missing_families))
                            check["reason"] = (
                                "The comparative claim mentions model families "
                                "that are absent from its cited comparison evidence: "
                                f"{missing}."
                            )
                        else:
                            check["reason"] = (
                                "The claim makes an explicit comparative assertion, "
                                "but none of its validated comparison evidence states "
                                "a comparative relationship."
                            )

                        validated.append(check)
                        continue

            if not valid_evidence:
                check["status"] = "unsupported"
                check["reason"] = (
                    "The cited evidence failed validation against the original "
                    "comparison data, so the claim cannot be treated as supported."
                )

            validated.append(check)

        return validated

    def check(self, draft: dict, comparison_input: dict) -> dict:
        """Verify each synthesis claim against comparison data."""

        prompt = f"""
You are the evidence verification agent in a multi-agent research pipeline.

Your job is to independently check whether each claim in the synthesis draft
is supported by the original comparison data.

Research question:
{comparison_input["research_question"]}

Synthesis draft:
{json.dumps(draft, indent=2)}

Original comparison data:
{json.dumps(comparison_input["comparison"], indent=2)}

Rules:
1. Use ONLY the original comparison data as evidence.
2. Do not use outside knowledge.
3. Do not invent evidence.
4. A claim is "supported" only when the comparison data clearly supports it
   AND valid source evidence exists for that comparison row.
5. A claim is "partially_supported" when only part of the claim is supported.
6. A claim is "unsupported" when the comparison data does not support it or
   when valid source evidence is missing.
7. Only cite comparison IDs and arxiv IDs that actually exist in the
   comparison data.
8. Never use an empty arxiv_id as evidence.
9. If a claim has no supporting evidence, return an empty evidence list.
10. Explain the verification decision briefly in "reason".
11. Return one claim_check for every claim in the synthesis draft.
12. Return ONLY valid JSON.

Return exactly this structure:
{{
  "draft_id": "{draft.get("draft_id", "")}",
  "claim_checks": [
    {{
      "claim_id": "string",
      "status": "supported|unsupported|partially_supported",
      "evidence": [
        {{
          "comparison_id": "string",
          "arxiv_id": "string"
        }}
      ],
      "reason": "string"
    }}
  ]
}}
"""

        response = self.llm.complete(
            system="You are a conservative research evidence verification agent.",
            user=prompt,
        )

        result = parse_json_response(response)
        self._validate_response_structure(result)

        result["draft_id"] = draft["draft_id"]

        result["claim_checks"] = self._validate_claim_checks(
            result.get("claim_checks", []),
            draft,
            comparison_input,
        )

        return result