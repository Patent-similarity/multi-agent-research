# Research Decisions

This document records architectural and implementation decisions made during development. It distinguishes explicit design choices from behavior that was implemented and validated later.

## PHASE 1 — Architecture and Agent Responsibilities

---

### Decision 1 — Keep synthesis and verification separate

Synthesis generates the research draft, while Evidence independently checks claims against the Comparison data and Critic evaluates the verification results.

**Reason:** The initial Synthesis test showed that prompt instructions alone do not guarantee factual grounding. Independent verification is necessary before accepting generated claims.

---

### Decision 2 — Use a shared Gemini client

Synthesis, Evidence, and Critic use the shared `LLMClient` abstraction rather than creating separate API clients.

**Reason:** The agents have separate responsibilities but do not require separate LLM clients or API keys. A shared abstraction also provides a common place for API handling and response parsing.

---

### Decision 3 — Preserve a frozen Phase 1 baseline

The canonical retrieval, analysis, and comparison outputs are preserved as a fixed 22-paper / 34-row baseline under `phase1/results/baseline/`.

Experimental retrieval or analysis changes must be stored separately rather than silently replacing the baseline.

**Reason:** Downstream verification changes need to be evaluated against consistent input data. Otherwise, a changed result could be caused by a different evidence corpus rather than by a change to the verification logic.

---

## PHASE 2/3 — Evidence Verification and Revision

---

### Decision 4 — Validate claims against structured comparison evidence

Evidence must validate cited comparison entries against the original Comparison data instead of relying exclusively on the generated claim text or the LLM's assessment.

**Reason:** A claim can sound plausible while citing invalid, missing, or irrelevant evidence. Deterministic reference and provenance checks reduce the chance of accepting such claims.

---

### Decision 5 — Require evidence for the relationship asserted by a comparative claim

A comparative claim must be supported by a cited comparison row that itself states the relevant comparative relationship. Separate rows describing individual model results are not sufficient on their own.

The implementation was later extended to detect both explicit comparative language and implicit quantitative comparisons.

**Reason:** Combining two individually valid results does not automatically establish that one approach outperforms another. The verification layer must check the asserted relationship, not just the validity of the individual values.

---

### Decision 6 — Require cross-paper provenance for disagreement findings

A disagreement finding must represent an explicit conflict between at least two distinct arXiv sources.

A single paper's claim or a disagreement marker without independent cross-paper provenance is insufficient.

**Reason:** The original frozen disagreement rows contained only single-paper provenance. The stricter rule prevents a single-source observation from being presented as a disagreement between published studies.

**Observed consequence:** Applying the stricter extraction rule produced zero disagreement findings in the experimental output. This is not evidence that the literature contains no disagreements; it means the available evidence did not satisfy the implemented requirement.

---

### Decision 7 — Recheck the full draft after each revision

After Synthesis revises a draft, the complete revised draft is passed through Evidence and Critic again.

The pipeline does not automatically trust a revised claim or verify only the previously flagged sentence.

**Reason:** A revision can change wording or relationships beyond the original flagged passage. The revised draft must pass the same verification process as the initial draft.

**Decision status:** This is documented as implemented pipeline behavior. It should not be represented as a separately recorded joint Phase 0 agreement.

---

### Decision 8 — Bound the revision loop and preserve unresolved flags

The pipeline permits a maximum of two revisions. If issues remain after the cap, the run terminates with `shipped_with_flags`.

**Reason:** An automated revision process must have a defined stopping condition. Repeated LLM revisions cannot be assumed to resolve every unsupported claim.

The revision log preserves the changes and resolution status of individual claims.

---

## PHASE 4 — Robustness and Failure Handling

---

### Decision 9 — Validate agent responses at their boundaries

Synthesis, Evidence, and Critic validate the structure of their LLM responses before returning them to the pipeline.

The implementation checks required fields, types, permitted values, and relevant cross-field constraints. Critic also validates whether its selected action is consistent with the Evidence verdict.

**Reason:** Malformed or internally inconsistent responses should be rejected at the agent boundary rather than allowed to propagate into later pipeline stages.

---

### Decision 10 — Distinguish transient API failures from non-retryable failures

The shared LLM client uses bounded retry/backoff for transient failures. Non-retryable failures are raised without repeatedly retrying the same request.

Malformed JSON is represented by a dedicated `LLMResponseParseError`.

**Reason:** Network failures and rate limits may be temporary, while invalid credentials or malformed requests generally require intervention. Distinguishing these cases avoids unnecessary retries and makes failures easier to diagnose.

---

### Decision 11 — Track revision resolution per claim

Revision-log resolution is tracked by claim rather than applying a blanket final status to every row in a run.

Claims resolved in an earlier revision must remain resolved even if another claim remains unsupported when the retry cap is reached.

**Reason:** Different claims can have different outcomes within the same run. Per-claim tracking prevents resolved claims from being incorrectly counted as unresolved.

---

### Decision 12 — Preserve the original draft when applying a revision

`SynthesisAgent.revise()` must produce a revised draft without mutating the original draft object. The revised draft must preserve the original `draft_id` and `research_question`.

**Reason:** Keeping the original state intact makes revisions easier to audit and prevents earlier draft data from being unintentionally overwritten.

---

## PHASE 5 — Dashboard and Saved-Run Inspection

---

### Decision 13 — Keep Evidentia read-only

The Streamlit dashboard loads and displays saved pipeline runs. It does not execute Agents 1–7 or make Gemini API calls.

Saved-run loading and validation are handled by `run_loader.py`, separately from the Streamlit presentation layer.

**Reason:** Separating inspection from pipeline execution avoids accidental API usage and keeps the dashboard focused on presenting existing results.

---

### Decision 14 — Label historical sample runs clearly

The sample run at `sample_runs/eeg_pre_guard_2026-09-21.json` is retained as a historical demonstration and identified as predating the current Evidence guard changes.

**Reason:** A dashboard can display historical output without that output representing the current implementation. The run's validation context must remain clear.

---

## PHASE 6 — Evaluation and Documentation

---

### Decision 15 — Distinguish engineering validation from scientific conclusions

Deterministic tests, experimental outputs, live end-to-end runs, and historical saved runs must be described according to what each actually demonstrates.

The current validation establishes specific pipeline and verification behaviors. It does not establish scientific superiority of Transformers over CNN/RNN approaches or universal correctness of generated research reports.

**Reason:** Successful software tests do not replace external or human-verified scientific evaluation. Project documentation must not overstate what the available evidence supports.

---

## Implementation Notes

The decisions above describe the design and engineering principles reflected in the current implementation. They do not imply that every decision was made at the beginning of the project or jointly agreed by all contributors.

Implementation findings, test results, historical observations, and known limitations are recorded separately in `findings.md`.