"""Streamlit frontend for AuditIQ."""
from hashlib import sha256
from pathlib import Path

import pandas as pd
import streamlit as st

from audit import COLUMNS, compare, extract_invoice, match_key, read_register
from duplicate_review import REVIEW_THRESHOLD, WINDOW_DAYS, compare_methods, ranked_candidates, read_cases, train_model
from three_way_ui import render_three_way

SAMPLES = Path(__file__).with_name("sample_data")
LABELS = dict(zip(COLUMNS, ("Supplier", "Invoice number", "Invoice date", "Grand total")))


@st.cache_resource
def ocr_engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)


@st.cache_resource
def duplicate_model():
    return train_model(read_cases(SAMPLES / "training_pairs.csv"))


def rupees(value):
    return "—" if value is None else f"₹{value:,.2f}"


def summary_row(finding):
    row = finding.rows[0] if finding.rows else None
    doc = finding.invoices[0] if finding.invoices else None
    fields = doc.fields if doc else {}
    return {
        "Status": finding.status,
        "Supplier": row.supplier if row else fields.get("supplier", ""),
        "Invoice number": row.invoice_number if row else fields.get("invoice_number", ""),
        "Register rows": ", ".join(str(row.number) for row in finding.rows),
        "Invoice files": ", ".join(doc.filename for doc in finding.invoices),
        "Reason": finding.detail,
    }


def csv_cell(text):
    if isinstance(text, str) and text.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def render_duplicate_review(candidates, invoices, register_name):
    st.header("Possible duplicate bookings", anchor=False)
    st.caption(
        f"Reviews pairs from the same supplier within {WINDOW_DAYS} days. "
        "Exact duplicates appear in Audit findings. Review scores are ranking signals."
    )
    if not candidates:
        st.info("No reference variants met the review threshold in this batch.")
        return

    decisions = st.session_state.setdefault("duplicate_decisions", {})
    labels = [
        f"{pair.left.supplier} · {pair.left.invoice_number} ↔ {pair.right.invoice_number}"
        for pair, _ in candidates
    ]
    selected = st.selectbox("Booking pair", range(len(candidates)), format_func=labels.__getitem__)
    pair, score = candidates[selected]
    pair_id = (pair.left.number, pair.right.number)
    st.metric("Review score", f"{score:.0%}")
    st.info(pair.evidence())
    st.dataframe(
        [
            {"Register row": row.number, "Reference": row.invoice_number,
             "Invoice date": row.invoice_date, "Total": rupees(row.gross_total)}
            for row in (pair.left, pair.right)
        ],
        hide_index=True,
    )
    matched_keys = set(pair.keys)
    evidence = [
        doc for doc in invoices
        if match_key(doc.fields.get("supplier", ""), doc.fields.get("invoice_number", "")) in matched_keys
    ]
    for doc in evidence:
        with st.expander(f"View evidence · {doc.filename}", expanded=len(evidence) == 1):
            st.image(doc.image, width=550)
            if doc.ocr_text:
                st.text(doc.ocr_text)
    if not evidence:
        st.caption("No uploaded invoice has an exact reference for either booking.")
    options = ("Needs review", "Confirmed duplicate", "Dismissed")
    previous = decisions.get(pair_id, options[0])
    decisions[pair_id] = st.radio(
        "Reviewer decision",
        options,
        index=options.index(previous),
        key=f"duplicate-decision-{pair_id}",
        horizontal=True,
    )
    report = []
    for item, item_score in candidates:
        left, right = item.left, item.right
        report.append({
            "Register": csv_cell(register_name),
            "Supplier": csv_cell(left.supplier),
            "First row": left.number,
            "First reference": csv_cell(left.invoice_number),
            "First total (INR)": str(left.gross_total),
            "Second row": right.number,
            "Second reference": csv_cell(right.invoice_number),
            "Second total (INR)": str(right.gross_total),
            "Review score": round(item_score, 3),
            "Evidence": item.evidence(),
            "Decision": decisions.get((left.number, right.number), options[0]),
        })
    st.download_button(
        "Download duplicate review",
        pd.DataFrame(report).to_csv(index=False).encode("utf-8-sig"),
        file_name="auditiq-duplicate-review.csv",
        mime="text/csv",
    )


def render_evaluation():
    st.header("Exact matching vs AI-assisted review", anchor=False)
    st.caption(
        f"Separate synthetic test pairs. The AI-assisted method keeps exact matches and adds model "
        f"suggestions at a {REVIEW_THRESHOLD:.0%} review threshold."
    )
    cases = read_cases(SAMPLES / "evaluation_pairs.csv")
    results = list(compare_methods(cases, duplicate_model()))
    summary = []
    for name, predictions in (
        ("Exact matching", [exact for _, exact, _, _ in results]),
        ("AI-assisted review", [ranked for _, _, ranked, _ in results]),
    ):
        summary.append({
            "Method": name,
            "Duplicates caught": sum(case.duplicate and predicted for case, predicted in zip(cases, predictions)),
            "Duplicates missed": sum(case.duplicate and not predicted for case, predicted in zip(cases, predictions)),
            "Valid pairs flagged": sum(not case.duplicate and predicted for case, predicted in zip(cases, predictions)),
        })
    st.dataframe(summary, hide_index=True, width="stretch")
    st.dataframe(
        [
            {"Test case": case.name, "Actual duplicate": "Yes" if case.duplicate else "No",
             "Exact flagged": "Yes" if exact else "No", "AI-assisted flagged": "Yes" if ranked else "No",
             "Model score": f"{score:.0%}" if score is not None else "—"}
            for case, exact, ranked, score in results
        ],
        hide_index=True,
        width="stretch",
    )
    st.caption("These results describe this synthetic test set. Performance on client records is unmeasured.")


def render_results(findings, register, invoices, register_name):
    st.header("Audit results", anchor=False)
    st.caption(f"Register: {register_name}")
    matches = [finding for finding in findings if finding.status == "Matched"]
    exceptions = [finding for finding in findings if finding.status != "Matched"]
    for column, label, value in zip(
        st.columns(4),
        ("Register rows", "Invoice files", "Clean matches", "Review findings"),
        (len(register), len(invoices), len(matches), len(exceptions)),
    ):
        column.metric(label, value, border=True)

    statuses = list(dict.fromkeys(finding.status for finding in findings))
    filters = ["All findings", *statuses]
    selection = st.selectbox("Filter by status", filters)
    shown = [item for item in findings if selection in ("All findings", item.status)]
    frame = pd.DataFrame(summary_row(finding) for finding in shown)
    st.dataframe(frame.drop(columns="Reason"), hide_index=True, width="stretch")

    report_rows = []
    for finding in exceptions:
        report = summary_row(finding)
        report["Source register"] = register_name
        report["Register dates"] = " | ".join(row.invoice_date for row in finding.rows)
        report["Register totals (INR)"] = " | ".join(str(row.gross_total) for row in finding.rows)
        report["Invoice dates"] = " | ".join(
            str(doc.fields.get("invoice_date", "")) for doc in finding.invoices
        )
        report["Invoice totals (INR)"] = " | ".join(
            str(doc.fields.get("gross_total", "")) for doc in finding.invoices
        )
        report_rows.append({name: csv_cell(value) for name, value in report.items()})
    if report_rows:
        st.download_button(
            "Download exception report",
            pd.DataFrame(report_rows).to_csv(index=False).encode("utf-8-sig"),
            file_name="auditiq-exceptions.csv",
            mime="text/csv",
        )

    st.subheader("Inspect the evidence", anchor=False)
    labels = []
    for index, finding in enumerate(shown, 1):
        info = summary_row(finding)
        reference = info["Invoice number"] or info["Invoice files"]
        labels.append(f"{index}. {finding.status} · {reference}")
    selected = st.selectbox("Finding", range(len(shown)), format_func=labels.__getitem__)
    finding = shown[selected]
    st.info(finding.detail)

    register_col, invoice_col = st.columns([1, 1.25], gap="medium")
    with register_col:
        st.markdown("**Purchase register**")
        if finding.rows:
            st.dataframe(
                [
                    {
                        "Row": row.number,
                        "Supplier": row.supplier,
                        "Invoice": row.invoice_number,
                        "Date": row.invoice_date,
                        "Total": rupees(row.gross_total),
                    }
                    for row in finding.rows
                ],
                hide_index=True,
            )
        else:
            st.caption("No linked register row.")
    with invoice_col:
        st.markdown("**Source invoice and AI extraction**")
        if not finding.invoices:
            st.caption("No invoice linked to this finding.")
        for doc in finding.invoices:
            st.caption(doc.filename)
            if doc.image:
                st.image(doc.image, width="stretch")
            if doc.error:
                st.warning(doc.error)
            fields = []
            for field, label in LABELS.items():
                value = doc.fields.get(field)
                fields.append(
                    {"Field": label, "Extracted value": rupees(value) if field == "gross_total" else value or "—",
                     "Recognised source text": doc.evidence.get(field, "—")}
                )
            st.dataframe(fields, hide_index=True, width="stretch")
            if doc.ocr_text:
                with st.expander("Show full OCR text"):
                    st.text(doc.ocr_text)


def render_invoice_review():
    st.markdown("**Purchase invoice review**")
    st.write("Read invoices, compare them with the purchase register, and inspect the evidence behind each result.")

    with st.container(border=True):
        mode = st.radio("Data source", ("Practice with sample data", "Upload your files"), horizontal=True)
        if mode == "Practice with sample data":
            register_file = SAMPLES / "purchase_register.csv"
            register_input = register_file.name, register_file.read_bytes()
            sources = [(path.name, path.read_bytes()) for path in sorted((SAMPLES / "invoices").glob("*.png"))]
            st.caption(f"One synthetic purchase register and {len(sources)} invoice images are ready.")
        else:
            register_file = st.file_uploader("Purchase register", type=["csv", "xlsx"])
            invoice_files = st.file_uploader("Invoices", type=["pdf", "png", "jpg", "jpeg"], accept_multiple_files=True)
            register_input = (register_file.name, register_file.getvalue()) if register_file else None
            sources = [(file.name, file.getvalue()) for file in invoice_files]
            st.caption("Use one invoice per file. The first sheet should contain supplier, invoice_number, invoice_date, and gross_total.")
        run = st.button("Run invoice review", type="primary", disabled=not (register_input and sources))

    inputs = (register_input, *sources) if register_input else tuple(sources)
    signature = (mode, tuple((name, sha256(data).digest()) for name, data in inputs))
    if st.session_state.get("input_signature") != signature:
        for key in list(st.session_state.keys()):
            if key.startswith("duplicate-decision-"):
                del st.session_state[key]
        st.session_state.pop("duplicate_decisions", None)
        st.session_state.pop("result", None)
        st.session_state.input_signature = signature

    if run:
        st.session_state.pop("result", None)
        try:
            register = read_register(*register_input)
        except (ValueError, OSError, KeyError) as exc:
            st.error(f"Check the purchase register. {exc}")
            return

        with st.status("Reading invoice images…", expanded=True) as status:
            invoices = []
            engine = ocr_engine()
            for index, (name, data) in enumerate(sources, 1):
                status.update(label=f"Reading invoice {index} of {len(sources)}")
                invoices.append(extract_invoice(name, data, engine))
            findings = compare(register, invoices)
            candidates = ranked_candidates(register, duplicate_model())
            status.update(label="Invoice review complete", state="complete", expanded=False)
        st.session_state.result = findings, register, invoices, register_input[0], candidates

    if result := st.session_state.get("result"):
        findings, register, invoices, name, candidates = result
        audit_tab, review_tab, evaluation_tab = st.tabs(
            ("Audit findings", "Duplicate review", "Model evaluation")
        )
        with audit_tab:
            render_results(findings, register, invoices, name)
        with review_tab:
            render_duplicate_review(candidates, invoices, name)
        with evaluation_tab:
            render_evaluation()


def main():
    st.set_page_config(page_title="AuditIQ | Purchase verification", layout="wide")
    st.title("AuditIQ")
    workflow = st.radio(
        "Workflow", ("Three-way verification", "Invoice and duplicate review"), horizontal=True,
    )
    if workflow == "Three-way verification":
        render_three_way()
    else:
        render_invoice_review()


if __name__ == "__main__":
    main()
