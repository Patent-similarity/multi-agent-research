import json
from pathlib import Path


def load_run(path):
    """Load a saved pipeline run from a JSON file."""
    path = Path(path)

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load run file '{path}': {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError("Run file must contain a JSON object.")

    return data


def validate_run(data):
    """Return (errors, warnings) for a saved pipeline run."""
    errors = []
    warnings = []

    def require_object(value, location):
        if not isinstance(value, dict):
            errors.append(f"{location} must be an object.")
            return False
        return True

    def require_list(value, location):
        if not isinstance(value, list):
            errors.append(f"{location} must be a list.")
            return False
        return True

    def require_fields(obj, fields, location):
        for field in fields:
            if field not in obj:
                errors.append(
                    f"{location} is missing required field '{field}'."
                )

    if not require_object(data, "Run"):
        return errors, warnings

    top_fields = (
        "run_id", "draft", "evidence", "critic",
        "revision_number", "revision_log", "outcome",
    )
    require_fields(data, top_fields, "Run")

    if any(field not in data for field in top_fields):
        return errors, warnings

    # Draft claims
    draft = data["draft"]
    claims = None
    claim_ids = []

    if require_object(draft, "draft"):
        if "claims" not in draft:
            errors.append("draft is missing required field 'claims'.")
        elif require_list(draft["claims"], "draft.claims"):
            claims = draft["claims"]

            for index, claim in enumerate(claims):
                location = f"draft.claims[{index}]"
                if not require_object(claim, location):
                    continue

                require_fields(claim, ("claim_id", "claim"), location)

                if "claim_id" in claim:
                    if isinstance(claim["claim_id"], str):
                        claim_ids.append(claim["claim_id"])
                    else:
                        errors.append(f"{location}.claim_id must be a string.")

                if "claim" in claim and not isinstance(claim["claim"], str):
                    errors.append(f"{location}.claim must be a string.")

    # Evidence checks and citations
    evidence_ids = []

    if require_object(data["evidence"], "evidence"):
        evidence = data["evidence"]

        if "claim_checks" not in evidence:
            errors.append("evidence is missing required field 'claim_checks'.")
        elif require_list(evidence["claim_checks"], "evidence.claim_checks"):
            for index, check in enumerate(evidence["claim_checks"]):
                location = f"evidence.claim_checks[{index}]"
                if not require_object(check, location):
                    continue

                require_fields(
                    check,
                    ("claim_id", "status", "evidence", "reason"),
                    location,
                )

                if "claim_id" in check:
                    if isinstance(check["claim_id"], str):
                        evidence_ids.append(check["claim_id"])
                    else:
                        errors.append(f"{location}.claim_id must be a string.")

                if "status" in check and not isinstance(check["status"], str):
                    errors.append(f"{location}.status must be a string.")

                if "reason" in check and not isinstance(check["reason"], str):
                    errors.append(f"{location}.reason must be a string.")

                if "evidence" in check:
                    if require_list(check["evidence"], f"{location}.evidence"):
                        for citation_index, citation in enumerate(check["evidence"]):
                            citation_location = (
                                f"{location}.evidence[{citation_index}]"
                            )
                            if require_object(citation, citation_location):
                                require_fields(
                                    citation,
                                    ("comparison_id", "arxiv_id"),
                                    citation_location,
                                )

    # Critic flags
    if require_object(data["critic"], "critic"):
        critic = data["critic"]

        if "flags" not in critic:
            errors.append("critic is missing required field 'flags'.")
        elif require_list(critic["flags"], "critic.flags"):
            flag_fields = (
                "claim_id", "reason", "severity",
                "revision_instruction", "allowed_action",
            )

            for index, flag in enumerate(critic["flags"]):
                location = f"critic.flags[{index}]"
                if require_object(flag, location):
                    require_fields(flag, flag_fields, location)

    # Revision log. Empty lists and after_claim=null are valid.
    revision_log = data["revision_log"]
    removed_claim_ids = []

    if require_list(revision_log, "revision_log"):
        revision_fields = (
            "claim_id", "before_claim", "after_claim",
            "flag_reason", "flag_severity", "revision_action",
        )

        for index, entry in enumerate(revision_log):
            location = f"revision_log[{index}]"
            if not require_object(entry, location):
                continue

            require_fields(entry, revision_fields, location)

            if "claim_id" in entry and not isinstance(entry["claim_id"], str):
                errors.append(f"{location}.claim_id must be a string.")

            if "before_claim" in entry and not isinstance(entry["before_claim"], str):
                errors.append(f"{location}.before_claim must be a string.")

            if "after_claim" in entry:
                after_claim = entry["after_claim"]

                if after_claim is not None and not isinstance(after_claim, str):
                    errors.append(
                        f"{location}.after_claim must be a string or null."
                    )

                if after_claim is None and isinstance(entry.get("claim_id"), str):
                    removed_claim_ids.append(entry["claim_id"])

    # Outcome
    outcome = data["outcome"]

    if require_object(outcome, "outcome"):
        outcome_fields = (
            "final_status", "revision_count", "claims_total",
            "claims_revised", "flags_remaining",
        )
        require_fields(outcome, outcome_fields, "outcome")

    # Consistency warnings
    if isinstance(claims, list) and isinstance(outcome, dict):
        claims_total = outcome.get("claims_total")

        if isinstance(claims_total, int) and not isinstance(claims_total, bool):
            if claims_total != len(claims):
                warnings.append(
                    "outcome.claims_total does not match "
                    "the number of final draft claims."
                )

        revision_count = outcome.get("revision_count")
        revision_number = data.get("revision_number")

        if (
            isinstance(revision_count, int)
            and not isinstance(revision_count, bool)
            and isinstance(revision_number, int)
            and not isinstance(revision_number, bool)
            and revision_count != revision_number
        ):
            warnings.append(
                "revision_number does not match outcome.revision_count."
            )

        claims_still_present = [
            claim_id for claim_id in removed_claim_ids
            if claim_id in claim_ids
        ]

        if claims_still_present:
            warnings.append(
                "Claims marked as removed still appear in the final draft: "
                + ", ".join(claims_still_present)
            )

    if isinstance(claims, list):
        missing_checks = [
            claim_id for claim_id in claim_ids
            if claim_id not in evidence_ids
        ]

        if missing_checks:
            warnings.append(
                "Some final draft claims have no Evidence check: "
                + ", ".join(missing_checks)
            )

    return errors, warnings
