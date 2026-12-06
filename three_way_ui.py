"""Streamlit interface for the three-way review."""
import csv
from hashlib import sha256
from io import StringIO
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from three_way import MODEL, ROLES, ThreeWayError, call_gemini, load_document, review

SAMPLE = Path(__file__).with_name("sample_data") / "three_way"
PRACTICE = "Offline practice"
LIVE_SAMPLE = "Live Gemini with sample documents"
LIVE_UPLOAD = "Live Gemini with uploaded documents"


def key_available():
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        return key
    try:
        return str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except FileNotFoundError:
        return ""


def result_rows(findings):
    return [
        {
            "Invoice line": item["invoice_id"],
            "Invoice item": item["rows"]["invoice"]["description"],
            "Order line": item["rows"]["order"]["id"] if item["rows"]["order"] else "",
            "Receipt line": item["rows"]["receipt"]["id"] if item["rows"]["receipt"] else "",
            "Ordered": str(item["values"][0]) if item["values"] else "",
            "Received": str(item["values"][1]) if item["values"] else "",
            "Billed": str(item["values"][2]) if item["values"] else "",
            "Unit": item["unit"],
            "Result": item["status"],
            "Details": item["detail"],
        }
        for item in findings
    ]


def render_results(findings, documents, provider):
    st.header("Three-way results", anchor=False)
    st.caption(provider)
    st.dataframe(result_rows(findings), hide_index=True, width="stretch")
    index = st.selectbox(
        "Inspect invoice line", range(len(findings)),
        format_func=lambda idx: f"{findings[idx]['invoice_id']} · {findings[idx]['rows']['invoice']['description']}",
    )
    item = findings[index]
    st.info(item["detail"])
    if item["reason"]:
        st.caption("Proposed match rationale")
        st.text(item["reason"])
    for column, (role, label) in zip(st.columns(3), ROLES.items()):
        with column:
            st.markdown(f"**{label}**")
            document = documents[role]
            line = item["rows"][role]
            if line:
                st.text(line["quote"])
            else:
                st.caption("No linked line")
            with st.expander("View source", expanded=False):
                st.caption(document.filename)
                st.image(document.image, width="stretch")
    if item["pack"]:
        st.caption("Pack-size evidence from the purchase order")
        st.text(item["pack"]["quote"])

    with st.expander("Compare with description matching", expanded=True):
        st.caption("The baseline uses token overlap on the same extracted descriptions. Compare its line IDs with the proposed links.")
        st.dataframe(pd.DataFrame([
            {
                "Invoice line": result["invoice_id"],
                "Baseline order": result["baseline_order"] or "—",
                "Baseline receipt": result["baseline_receipt"] or "—",
                "Proposed order": result["rows"]["order"]["id"] if result["rows"]["order"] else "—",
                "Proposed receipt": result["rows"]["receipt"]["id"] if result["rows"]["receipt"] else "—",
            }
            for result in findings
        ]), hide_index=True, width="stretch")

    report = result_rows(findings)
    for row, item in zip(report, findings):
        row["Run mode"] = provider
        row["Match rationale"] = item["reason"]
        for role, label in ROLES.items():
            row[f"{label} file"] = documents[role].filename
            row[f"{label} quote"] = item["rows"][role]["quote"] if item["rows"][role] else ""
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=report[0].keys())
    writer.writeheader()
    for row in report:
        writer.writerow({
            key: "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value
            for key, value in row.items()
        })
    st.download_button(
        "Download three-way review", output.getvalue().encode("utf-8-sig"),
        file_name="auditiq-three-way-review.csv", mime="text/csv",
    )


def render_three_way():
    st.subheader("Three-way purchase verification", anchor=False)
    st.write("Connect invoice items to an order and a goods receipt, then check quantities in the same unit.")
    mode = st.radio("Three-way data source", (PRACTICE, LIVE_SAMPLE, LIVE_UPLOAD), horizontal=True)
    if mode == LIVE_UPLOAD:
        sources = {}
        for role, label in ROLES.items():
            file = st.file_uploader(label, type=["pdf", "png", "jpg", "jpeg"], key=f"three-way-{role}")
            if file:
                sources[role] = (file.name, file.getvalue())
        st.caption("Use one single-page file of up to 3 MiB per document and use synthetic examples.")
    else:
        sources = {role: (f"{role}.pdf", (SAMPLE / f"{role}.pdf").read_bytes()) for role in ROLES}

    live = mode != PRACTICE
    key = key_available() if live else ""
    if live:
        st.caption("Running sends the three selected documents to the Google Gemini API.")
    else:
        st.caption("Offline practice uses a prepared response to demonstrate the workflow. It makes zero API requests.")
    if live and not key:
        st.info("Gemini key unavailable. Launch Streamlit from the terminal where GEMINI_API_KEY is set, or use offline practice.")

    button = "Run live Gemini review" if live else "Run offline practice"
    signature = (mode, tuple((name, sha256(data).digest()) for name, data in sources.values()))
    if st.session_state.get("three_way_signature") != signature:
        st.session_state.pop("three_way_result", None)
        st.session_state.three_way_signature = signature
    if st.button(button, type="primary", disabled=len(sources) != 3 or (live and not key)):
        st.session_state.pop("three_way_result", None)
        try:
            documents = {role: load_document(*sources[role]) for role in ROLES}
            message = "Sending documents to Gemini and checking the returned evidence…" if live else "Checking the practice evidence…"
            with st.spinner(message):
                model = os.environ.get("GEMINI_MODEL", MODEL).strip()
                raw = call_gemini(documents, key, model) if live else json.loads((SAMPLE / "practice_response.json").read_text())
                findings = review(raw, documents)
            provider = f"Live Gemini model · {model}" if live else "Offline practice · Prepared response"
            st.session_state.three_way_result = findings, documents, provider
        except ThreeWayError as exc:
            st.error(str(exc))
    if result := st.session_state.get("three_way_result"):
        render_results(*result)
