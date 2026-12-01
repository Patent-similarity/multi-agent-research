# Research Agent

A multi-agent research pipeline that answers a research question by retrieving papers from arXiv, extracting and comparing findings, synthesizing a report, and running a verification loop (Evidence + Critic) that revises unsupported claims before shipping.

## Research Question

> How do transformer-based models compare with convolutional/recurrent deep-learning approaches for EEG-based emotion recognition, in terms of datasets, architectures, evaluation metrics, and reported performance — and where do published studies disagree?

See `phase0/research_question.md` for the full scope and boundaries.

## Pipeline

```text
Planner -> Retrieval -> Analysis -> Comparison -> Synthesis -> Evidence -> Critic
                                                        ^              |
                                                        |              |
                                                        +-- Revision --+
```

Agents 1–4 retrieve and structure arXiv evidence. Agents 5–7 synthesize the research report and run a bounded verification loop. Unsupported or partially supported claims are flagged by the Critic and passed back to Synthesis for revision. Evidence and Critic then re-check the revised draft.

The loop stops when the report is accepted or the revision cap is reached. If issues remain after the cap, the pipeline ships the report with remaining flags.

> **Validated on a live run:** Synthesis independently generated an overclaimed disagreement statement citing single-source evidence. Evidence flagged it, Critic requested revision, and Synthesis removed the claim. The revised report passed verification. See `findings.md` §16.

## Research Baseline

The retrieval, analysis, and comparison pipeline has a **frozen 22-paper baseline** used as the canonical input for downstream validation.

The frozen baseline contains:

- 22 canonical papers
- 34 comparison rows
- 20 unique cited papers
- 0 comparison citations outside the frozen 22-paper corpus
- Planner output
- 5 Retrieval outputs
- 5 Analysis outputs
- Comparison output
- Retrieval checkpoint

The frozen baseline is preserved under:

```text
phase1/results/baseline/
```

Experimental validation outputs are kept separate and do not replace the frozen baseline.

## Validation Findings

Development identified several failure modes that required deterministic safeguards:

- LLM grounding instructions alone were insufficient to prevent unsupported synthesis claims.
- Evidence must validate comparison references and arXiv provenance against the underlying data.
- Malformed comparison data can produce incorrect verification if structural checks are missing.
- Explicit and implicit comparative claims require evidence that states the claimed relationship, not merely separate results from different models.
- Disagreement claims require evidence marked as disagreement and provenance from at least two distinct arXiv sources.
- Agent 3 disagreement extraction was tightened to require an explicit cross-paper conflict.
- The revision loop is bounded and records each revision.
- Agent responses are checked for structural validity before being passed into pipeline logic.
- Transient LLM API failures are retried with bounded backoff; non-retryable failures are not repeatedly retried.

After tightening Agent 3's disagreement extraction, the experimental comparison output contained:

```text
29 comparison rows
0 disagreement rows
0 disagreement findings
```

This experimental output is **not a replacement for the frozen 34-row baseline**. It demonstrates the effect of the stricter disagreement rule.

## Revision Loop

The revision loop follows:

```text
Synthesis
   |
Evidence
   |
Critic
   |
   +---- accept ----> Report
   |
   +---- revise ----> Synthesis
```

The pipeline allows a maximum of two revisions.

After each revision, the **full revised draft** is passed through Evidence and Critic again. The pipeline does not check only the previously flagged claim.

Deterministic tests cover:

- Evidence and Critic being rerun after each revision.
- The revised draft being supplied to the next Evidence pass.
- Multiple revision cycles before acceptance.
- Revision count and revision-log updates.
- The `shipped_with_flags` outcome when issues remain after the retry cap.
- Correct per-claim resolution when different claims have different outcomes.

The full-draft retry behavior is implemented pipeline behavior, not a separately documented joint Phase 0 design decision.

## Ownership and Contributions

The table below records the project work by phase. The original division of work applies to the earlier phases; **the subsequent Phase 5 and Phase 6 work was completed by Swayam**.

| Phase | Swayam | Ayush |
|---|---|---|
| Phase 1 | Agents 5–7 against mocks | Agents 1–4 against arXiv |
| Phase 2 | Integrate real Comparison → Synthesis | Support integration/debugging |
| Phase 3 | Revision loop and logging | — |
| Phase 4 | Agents 5–7 robustness and shared LLM/pipeline hardening | Agents 1–4 robustness |
| Phase 5 | Evidentia dashboard, saved-run loading and validation, dashboard tests, deployment preparation | — |
| Phase 6 | Evaluation, verification-loop analysis, research findings and decisions, documentation and project write-up | — |

This table describes contribution ownership; it does not imply that every component in the overall repository was independently authored by one person.

## Evidentia Dashboard

The repository includes **Evidentia**, a Streamlit dashboard for inspecting saved pipeline runs.

It provides five views:

1. Report
2. Claims & Evidence
3. Critic & Flags
4. Revision Log
5. Evidence Base

The dashboard uses `run_loader.py` to load and validate saved JSON run output before displaying it.

**The dashboard is read-only.** It does not execute Agents 1–7, initiate a new pipeline run, or make Gemini API calls. It displays saved run data.

A historical sample is provided at:

```text
sample_runs/eeg_pre_guard_2026-09-21.json
```

This sample predates the current Evidence guard changes. It is retained as a historical demonstration and should not be interpreted as a fresh run validated by the current code.

## Repository Layout

```text
phase0/
  research_question.md      research question, scope, boundaries
  decomposition.json        locked 5-way Planner decomposition
  retrieval_spec.md         corpus, query strategy, dedup rule
  loop_contract.md          binary trigger, retry cap, ship-with-flags
  revision_log_schema.json  unified revision-log schema
  schemas/                  agent-to-agent JSON contracts
  mocks/                    hand-crafted Comparison table fixtures

phase1/
  results/
    baseline/               frozen 22-paper canonical baseline
  output/                   experimental/current pipeline outputs

agents/                     agent implementations
tests/                      deterministic validation tests
sample_runs/                saved runs for dashboard inspection
app.py                      Evidentia Streamlit dashboard
run_loader.py               saved-run loading and validation
```

## Status

### Phase 0 — Specification and Schema Lock

**Complete**

Research question, scope, decomposition, retrieval specification, loop contract, schemas, and revision-log schema were established.

### Phase 1 — Retrieval, Analysis and Comparison

**Baseline complete and frozen**

The canonical 22-paper / 34-row baseline is preserved under `phase1/results/baseline/`.

Additional validation identified provenance and disagreement-extraction issues. Experimental corrections were kept separate from the frozen baseline.

### Phase 2 — Synthesis, Evidence and Critic

**Implemented and validated**

Synthesis, Evidence and Critic are integrated with the real Comparison output.

Evidence validation includes checks for:

- Valid comparison references
- Valid arXiv provenance
- Missing evidence
- Explicit comparative claims
- Implicit comparative claims
- Disagreement claims requiring multiple distinct sources

### Phase 3 — Revision Loop

**Complete**

The bounded revision loop, revision logging, full-draft retry behavior, and ship-with-flags path are implemented and covered by deterministic tests.

A live end-to-end run against the frozen baseline demonstrated an organically generated disagreement overclaim being flagged and removed. The run finished as `revised_and_accepted`.

### Phase 4 — Robustness and Failure-Mode Hardening

**Complete for Agents 5–7 and shared pipeline infrastructure**

The work includes:

- Bounded retries for transient LLM API failures
- A dedicated `LLMResponseParseError`
- Structural response validation for Synthesis, Evidence and Critic
- Per-claim revision resolution
- Implicit comparative-claim detection
- Semantic validation of Critic `allowed_action`
- Synthesis revision non-mutation and identifier preservation

Agent 2 retrieval robustness is a separate part of the earlier Agents 1–4 work and is not included in the Agents 5–7 completion claim.

### Phase 5 — Evidentia Dashboard

**Implemented and pushed to GitHub**

The read-only Streamlit dashboard, saved-run loader, validation logic, sample run and loader tests are in the repository.

The dashboard is not an interactive pipeline runner and does not call Gemini.

**AWS deployment is not yet complete.** The current status is repository implementation and GitHub publication, not public hosting.

### Phase 6 — Evaluation and Documentation

**Project evaluation and documentation work completed**

The research findings, engineering decisions, validation results, limitations, and project documentation have been consolidated. The evaluation distinguishes controlled tests, experimental outputs and live end-to-end results.

This phase does not establish scientific superiority of one model family over another. External or human-verified benchmarking remains a limitation.

## Setup

```bash
pip install -r requirements.txt
```

## Running the Pipeline

The canonical pipeline reads from the frozen baseline:

```text
phase1/results/baseline/comparison_output.json
```

Run:

```bash
python run_pipeline.py
```

The pipeline writes the final output to:

```text
phase1/output/final_pipeline_output.json
```

Live end-to-end execution requires an available Gemini API quota.

## Running the Dashboard

Start Evidentia with:

```bash
streamlit run app.py
```

The dashboard loads saved run output. It does not start a new pipeline execution.

## Testing

The deterministic test suite covers:

- Evidence validation and coverage
- Malformed evidence references
- Comparative-claim validation
- Disagreement evidence and provenance validation
- Frozen-baseline disagreement regression
- Synthesis revision behavior
- Revision handoff and logging
- Full-draft revision retries
- Retry-cap and ship-with-flags behavior
- LLM retry and parsing behavior
- Structural and semantic agent-response validation
- Per-claim partial resolution
- Saved-run loading and validation

The latest recorded full-suite result is:

```text
35 passed, 4 skipped, 1 warning
```

The four skipped tests are live Gemini tests, skipped to avoid consuming API quota. The warning is a dependency deprecation warning from `google.genai`.

The deterministic tests do not require Gemini API calls.

## Current Limitations

- The frozen comparison baseline contains 34 rows.
- Retrieval is currently based on the arXiv API.
- The EEG domain filter is rule-based.
- The current experiments do not establish scientific superiority of Transformers over CNN/RNN approaches.
- The frozen baseline does not establish a genuine cross-publication disagreement.
- External or human-verified evaluation has not yet been completed.
- The Evidentia dashboard displays saved runs and does not execute the pipeline.
- AWS deployment remains pending.