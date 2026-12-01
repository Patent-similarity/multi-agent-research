import json
from pathlib import Path
from datetime import datetime

import streamlit as st

from run_loader import load_run, validate_run


ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Evidentia",
    page_icon="🔬",
    layout="wide",
)


# --------------------------------------------------
# Theme: deep black with shaded cobalt (no glow)
# --------------------------------------------------

THEME_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --black-0: #000000;
    --black-1: #06070a;
    --black-2: #0c0e12;
    --black-3: #13161c;
    --line: #232832;
    --line-soft: #171a20;
    --text: #e8ebf1;
    --text-dim: #8f98a8;
    --cobalt-hi: #3a78ea;
    --cobalt: #1f57c9;
    --cobalt-lo: #0d3a97;
    --radius: 12px;
}

/* ---------- Base ---------- */
html, body, .stMarkdown, p, li, label, button, input {
    font-family: "Inter", -apple-system, "Segoe UI", Roboto, sans-serif !important;
    -webkit-font-smoothing: antialiased;
}

.stApp {
    background:
        linear-gradient(180deg, #0b0d12 0%, #000000 360px),
        #000000;
    color: var(--text);
}

header[data-testid="stHeader"] { background: transparent; }

.block-container {
    padding-top: 2.2rem;
    padding-bottom: 4rem;
    max-width: 1240px;
}

/* ---------- Brand header ---------- */
.ev-header {
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 6px 0 22px 0;
    margin-bottom: 8px;
    border-bottom: 1px solid transparent;
    border-image: linear-gradient(90deg, var(--cobalt) 0%, var(--line) 28%, transparent 100%) 1;
}

.ev-title {
    font-size: 2rem;
    font-weight: 700;
    letter-spacing: -0.03em;
    line-height: 1.1;
    background: linear-gradient(180deg, #ffffff 0%, #b4bccb 100%);
    -webkit-background-clip: text;
    background-clip: text;
    -webkit-text-fill-color: transparent;
}

.ev-sub {
    color: var(--text-dim);
    font-size: 0.92rem;
    margin-top: 4px;
}

/* ---------- Keep Streamlit icon font intact ---------- */
[data-testid="stIconMaterial"],
[data-testid="stIconMaterial"] *,
span[class*="material-symbols"],
span[class*="material-icons"],
.material-icons,
.material-symbols-rounded,
.material-symbols-outlined {
    font-family: "Material Symbols Rounded", "Material Symbols Outlined", "Material Icons" !important;
    font-feature-settings: "liga" 1 !important;
    -webkit-font-feature-settings: "liga" 1 !important;
}

/* ---------- Headings ---------- */
h2, h3 {
    font-weight: 600 !important;
    letter-spacing: -0.015em !important;
    color: var(--text) !important;
}

h2 { font-size: 1.35rem !important; }

[data-testid="stCaptionContainer"], .stCaption, small {
    color: var(--text-dim) !important;
}

hr {
    border: none !important;
    height: 1px !important;
    background: linear-gradient(90deg, transparent, var(--line) 12%, var(--line) 88%, transparent) !important;
    margin: 1.6rem 0 !important;
}

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0c0e12 0%, #000000 70%);
    border-right: 1px solid var(--line-soft);
}

[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { font-size: 1.02rem !important; }

/* ---------- Metric cards ---------- */
[data-testid="stMetric"] {
    position: relative;
    overflow: hidden;
    background: linear-gradient(165deg, #181b22 0%, #0a0b0e 100%);
    border: 1px solid var(--line);
    border-radius: var(--radius);
    padding: 18px 20px 16px 20px;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.04);
}

/* cobalt hairline along the top edge, fully contained in the card */
[data-testid="stMetric"]::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 2px;
    background: linear-gradient(90deg, var(--cobalt-hi) 0%, var(--cobalt-lo) 55%, transparent 100%);
}

[data-testid="stMetricLabel"] p {
    color: var(--text-dim) !important;
    font-size: 0.8rem !important;
    font-weight: 500 !important;
}

[data-testid="stMetricValue"] {
    color: #ffffff !important;
    font-weight: 650 !important;
    letter-spacing: -0.02em;
    font-variant-numeric: tabular-nums;
}

/* ---------- Tabs ---------- */
[data-baseweb="tab-list"] {
    gap: 6px;
    border-bottom: 1px solid var(--line);
    background: transparent;
}

button[data-baseweb="tab"] {
    background: transparent !important;
    color: var(--text-dim) !important;
    font-weight: 500;
    padding: 11px 18px;
    border-radius: 10px 10px 0 0;
    transition: color .15s ease, background .15s ease;
}

button[data-baseweb="tab"]:hover {
    color: var(--text) !important;
    background: linear-gradient(180deg, rgba(255,255,255,0.045), transparent) !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: #ffffff !important;
    background: linear-gradient(180deg, rgba(58,120,234,0.18) 0%, rgba(13,58,151,0.02) 100%) !important;
}

[data-baseweb="tab-highlight"] {
    background: linear-gradient(90deg, var(--cobalt-hi), var(--cobalt-lo)) !important;
    height: 2px !important;
    box-shadow: none !important;
}

[data-baseweb="tab-border"] { background: transparent !important; }

/* ---------- Expanders ---------- */
[data-testid="stExpander"] {
    border: 1px solid var(--line) !important;
    border-radius: var(--radius) !important;
    background: linear-gradient(170deg, #13161c 0%, #08090b 100%);
    overflow: hidden;
    margin-bottom: 12px;
    transition: border-color .15s ease;
}

[data-testid="stExpander"]:hover { border-color: #2e3542 !important; }

[data-testid="stExpander"] details {
    border: none !important;
    background: transparent !important;
}

[data-testid="stExpander"] details[open] {
    border-left: 2px solid var(--cobalt) !important;
}

[data-testid="stExpander"] summary {
    padding: 14px 18px;
    color: var(--text);
    font-weight: 500;
}

[data-testid="stExpander"] summary:hover {
    background: linear-gradient(90deg, rgba(58,120,234,0.10), transparent);
    color: #ffffff;
}

[data-testid="stExpander"] summary svg { color: var(--cobalt-hi); }

[data-testid="stExpander"] [data-testid="stExpanderDetails"] {
    padding: 4px 18px 18px 18px;
}

/* ---------- Inputs / selectbox ---------- */
[data-baseweb="select"] > div {
    background: linear-gradient(180deg, #151820 0%, #0a0b0e 100%) !important;
    border: 1px solid var(--line) !important;
    border-radius: 10px !important;
    box-shadow: none !important;
}

[data-baseweb="select"] > div:hover,
[data-baseweb="select"] > div:focus-within {
    border-color: var(--cobalt) !important;
    box-shadow: none !important;
}

[data-baseweb="popover"] ul {
    background: #0c0e12 !important;
    border: 1px solid var(--line);
}

[data-baseweb="popover"] li:hover {
    background: linear-gradient(90deg, rgba(58,120,234,0.24), rgba(13,58,151,0.06)) !important;
}

*:focus, *:focus-visible { outline: none !important; }

/* ---------- Alerts ---------- */
[data-testid="stAlert"] {
    background: linear-gradient(170deg, #14171d 0%, #0a0b0e 100%) !important;
    border: 1px solid var(--line) !important;
    border-left: 3px solid var(--cobalt) !important;
    border-radius: 10px !important;
    color: var(--text) !important;
    box-shadow: none !important;
}

[data-testid="stAlert"][kind="warning"],
div[data-baseweb="notification"][kind="warning"] { border-left-color: #94792f !important; }

[data-testid="stAlert"][kind="error"],
div[data-baseweb="notification"][kind="negative"] { border-left-color: #9a4342 !important; }

[data-testid="stAlert"][kind="success"],
div[data-baseweb="notification"][kind="positive"] { border-left-color: #2f7357 !important; }

/* ---------- Reading comfort ---------- */
[data-testid="stTabsContent"] p,
[data-testid="stTabsContent"] li {
    line-height: 1.7;
    max-width: 84ch;
}

[data-testid="stTabsContent"] strong { color: #ffffff; font-weight: 600; }

/* ---------- Code and links ---------- */
code {
    font-family: "JetBrains Mono", ui-monospace, Menlo, monospace !important;
    font-size: 0.85em;
    background: linear-gradient(180deg, #1a1e26, #12151b) !important;
    color: #cdd7ec !important;
    border: 1px solid var(--line);
    border-radius: 6px;
    padding: 1px 7px;
}

a, a:visited {
    color: #6a9bf2 !important;
    text-decoration: none !important;
    border-bottom: 1px solid rgba(106,155,242,0.3);
    transition: color .15s ease, border-color .15s ease;
}

a:hover {
    color: #9bbcf7 !important;
    border-bottom-color: rgba(155,188,247,0.7);
}

/* ---------- Scrollbars ---------- */
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: #000; }
::-webkit-scrollbar-thumb {
    background: linear-gradient(180deg, #2b313c, #1a1e25);
    border-radius: 6px;
}
</style>
"""

st.markdown(THEME_CSS, unsafe_allow_html=True)

st.markdown(
    """
    <div class="ev-header">
        <div>
            <div class="ev-title">Evidentia</div>
            <div class="ev-sub">Evidence-grounded research synthesis and review dashboard</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------
# Find saved run files
# --------------------------------------------------

def discover_runs():
    paths = []

    for folder in ("sample_runs", "phase1/output", "runs"):
        directory = ROOT / folder

        if directory.exists():
            paths.extend(directory.rglob("*.json"))

    return sorted(set(paths), key=lambda p: p.stat().st_mtime, reverse=True)


run_files = discover_runs()

if not run_files:
    st.error("No saved pipeline runs were found.")
    st.stop()


# Prefer the historical sample as the initial selection.
sample_path = ROOT / "sample_runs" / "eeg_pre_guard_2026-09-21.json"

default_index = (
    run_files.index(sample_path)
    if sample_path in run_files
    else 0
)


# --------------------------------------------------
# Sidebar: select run
# --------------------------------------------------

st.sidebar.header("Research run")

selected_path = st.sidebar.selectbox(
    "Select a saved run",
    run_files,
    index=default_index,
    format_func=lambda path: str(path.relative_to(ROOT)),
)

modified = datetime.fromtimestamp(
    selected_path.stat().st_mtime
).strftime("%d %b %Y, %I:%M %p")

st.sidebar.caption(f"File modified: {modified}")


# --------------------------------------------------
# Load and validate run
# --------------------------------------------------

try:
    run = load_run(selected_path)
except ValueError as exc:
    st.error(f"Could not load selected run: {exc}")
    st.stop()

errors, warnings = validate_run(run)

if errors:
    st.error("This run failed validation.")
    for error in errors:
        st.write(f"- {error}")
    st.stop()

for warning in warnings:
    st.warning(warning)


# --------------------------------------------------
# Load comparison baseline
# --------------------------------------------------

baseline_path = (
    ROOT / "phase1" / "results" / "baseline" / "comparison_output.json"
)

baseline = {}

if baseline_path.exists():
    try:
        with baseline_path.open("r", encoding="utf-8") as file:
            baseline = json.load(file)
    except (OSError, json.JSONDecodeError):
        st.warning("The comparison baseline could not be loaded.")


# Build a lookup by comparison ID.
comparison_lookup = {
    item["comparison_id"]: item
    for item in baseline.get("comparison", [])
    if isinstance(item, dict) and item.get("comparison_id")
}


# --------------------------------------------------
# Historical sample notice
# --------------------------------------------------

if selected_path == sample_path:
    st.info(
        "Historical sample: generated 21 September 2026, "
        "before the current Evidence guard changes. "
        "Displayed for demonstration; not a fresh pipeline run."
    )


# --------------------------------------------------
# Run metadata and metrics
# --------------------------------------------------

draft = run["draft"]
claims = draft.get("claims", [])
evidence_checks = run["evidence"].get("claim_checks", [])
critic_flags = run["critic"].get("flags", [])
revision_log = run.get("revision_log", [])
outcome = run["outcome"]

removed_ids = {
    entry.get("claim_id")
    for entry in revision_log
    if entry.get("after_claim") is None
    and entry.get("claim_id")
}

kept_count = len(claims)
removed_count = len(removed_ids)

st.subheader("Run overview")

st.caption(f"Run ID: `{run.get('run_id', 'Unknown')}`")

metrics = st.columns(5)

metrics[0].metric(
    "Final status",
    str(outcome.get("final_status", "Unknown")),
)

metrics[1].metric(
    "Revisions",
    outcome.get("revision_count", 0),
)

metrics[2].metric(
    "Claims kept",
    kept_count,
)

metrics[3].metric(
    "Claims removed",
    removed_count,
)

metrics[4].metric(
    "Flags remaining",
    outcome.get("flags_remaining", len(critic_flags)),
)

st.divider()


# --------------------------------------------------
# Main dashboard tabs
# --------------------------------------------------

report_tab, claims_tab, critic_tab, revision_tab, evidence_tab = st.tabs(
    [
        "Report",
        "Claims & Evidence",
        "Critic & Flags",
        "Revision Log",
        "Evidence Base",
    ]
)


# --------------------------------------------------
# 1. Report
# --------------------------------------------------

with report_tab:
    st.subheader("Research synthesis report")

    st.markdown(
        draft.get("report", "No report is available for this run.")
    )


# --------------------------------------------------
# 2. Claims and evidence
# --------------------------------------------------

with claims_tab:
    st.subheader("Final claims")

    checks_by_id = {
        check.get("claim_id"): check
        for check in evidence_checks
        if isinstance(check, dict)
    }

    if not claims:
        st.info("No final claims are available.")

    for claim in claims:
        claim_id = claim.get("claim_id", "Unknown")
        check = checks_by_id.get(claim_id, {})

        with st.expander(
            f"{claim_id}: {claim.get('claim', 'No claim text')}",
            expanded=False,
        ):
            st.write("**Evidence status:**", check.get("status", "No check"))
            st.write("**Evidence review:**", check.get("reason", "No reason provided."))

            citations = check.get("evidence", [])

            if citations:
                st.write("**Supporting sources:**")

                for citation in citations:
                    comparison_id = citation.get("comparison_id", "Unknown")
                    arxiv_id = citation.get("arxiv_id", "Unknown")

                    st.markdown(
                        f"- `{comparison_id}` · "
                        f"[arXiv:{arxiv_id}](https://arxiv.org/abs/{arxiv_id})"
                    )

                    comparison = comparison_lookup.get(comparison_id)

                    if comparison:
                        for source in comparison.get("evidence", []):
                            if source.get("arxiv_id") == arxiv_id:
                                st.caption(source.get("title", ""))
                                break
            else:
                st.info("No evidence citations recorded for this claim.")


# --------------------------------------------------
# 3. Critic and flags
# --------------------------------------------------

with critic_tab:
    st.subheader("Final Critic review")

    st.caption(
        "This tab shows the final review pass. Earlier flags and their "
        "resolution history are available in the Revision Log."
    )

    st.write(
        "**Final decision:**",
        run["critic"].get("decision", "Unknown"),
    )

    if not critic_flags:
        st.success("No remaining Critic flags.")
    else:
        for index, flag in enumerate(critic_flags, start=1):
            with st.expander(
                f"Flag {index} · {flag.get('claim_id', 'Unknown')}"
            ):
                st.write("**Reason:**", flag.get("reason", "Not provided"))
                st.write("**Severity:**", flag.get("severity", "Unknown"))
                st.write(
                    "**Revision instruction:**",
                    flag.get("revision_instruction", "Not provided"),
                )
                st.write(
                    "**Allowed action:**",
                    flag.get("allowed_action", "Unknown"),
                )


# --------------------------------------------------
# 4. Revision history
# --------------------------------------------------

with revision_tab:
    st.subheader("Revision history")

    if not revision_log:
        st.info("No revisions were recorded.")
    else:
        for index, entry in enumerate(revision_log, start=1):
            claim_id = entry.get("claim_id", "Unknown")

            with st.expander(f"Revision {index} · {claim_id}", expanded=True):
                st.write("**Original claim:**")
                st.write(entry.get("before_claim", "Not available"))

                st.write("**Revised claim:**")
                after_claim = entry.get("after_claim")

                if after_claim is None:
                    st.warning("Removed")
                else:
                    st.write(after_claim)

                st.write("**Flag reason:**")
                st.write(entry.get("flag_reason", "Not available"))

                st.write(
                    "**Severity:**",
                    entry.get("flag_severity", "Unknown"),
                )

                st.write(
                    "**Action:**",
                    entry.get("revision_action", "Unknown"),
                )

                if entry.get("timestamp"):
                    st.caption(f"Timestamp: {entry['timestamp']}")


# --------------------------------------------------
# 5. Evidence base
# --------------------------------------------------

with evidence_tab:
    st.subheader("Underlying comparison evidence")

    if not baseline:
        st.warning("The comparison baseline is unavailable.")
    else:
        st.write("**Research question:**")
        st.write(baseline.get("research_question", "Not available"))

        comparisons = baseline.get("comparison", [])

        st.caption(f"{len(comparisons)} comparison records loaded.")

        comparison_ids = [
            item.get("comparison_id")
            for item in comparisons
            if item.get("comparison_id")
        ]

        if comparison_ids:
            selected_comparison = st.selectbox(
                "Find a comparison record",
                comparison_ids,
            )

            item = comparison_lookup.get(selected_comparison)

            if item:
                st.markdown(f"### {item.get('comparison_id')}")

                st.write("**Claim:**", item.get("claim", "Not available"))
                st.write("**Approach:**", item.get("approach", "Not available"))
                st.write("**Dataset:**", item.get("dataset") or "Not specified")
                st.write("**Architecture:**", item.get("architecture") or "Not specified")
                st.write("**Metrics:**", ", ".join(item.get("metrics", [])) or "Not specified")
                st.write(
                    "**Reported performance:**",
                    item.get("reported_performance") or "Not specified",
                )
                st.write("**Confidence:**", item.get("confidence", "Unknown"))

                disagreement = item.get("disagreement", {})

                st.write(
                    "**Disagreement present:**",
                    disagreement.get("present", "Unknown"),
                )

                if disagreement.get("description"):
                    st.write(disagreement["description"])

                st.divider()
                st.write("**Source papers:**")

                for source in item.get("evidence", []):
                    arxiv_id = source.get("arxiv_id", "Unknown")

                    st.markdown(
                        f"**{source.get('title', 'Untitled source')}**"
                    )

                    st.markdown(
                        f"[Open arXiv paper](https://arxiv.org/abs/{arxiv_id})"
                    )

                    st.caption(source.get("source_text", ""))