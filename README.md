# AuditIQ

**AI-assisted purchase invoice review for a CA competition**

During purchase testing, an auditor compares recorded transactions with their supporting invoices. AuditIQ reads invoices, checks bookings, and ranks possible duplicates that an exact reference lookup can miss. Each finding leads back to the source evidence.

**Competition materials:** [Eight-stage submission, slide outline, and judge Q&A](COMPETITION.md).

## Gemini three-way verification

This is the main competition workflow. It links invoice lines to the purchase order and goods receipt when they use different item descriptions or codes. Gemini reads the documents and proposes the links. Python checks the source quotations against text-layer PDFs where available, verifies the units and an explicit pack size on the linked order line, and calculates the ordered, received, and billed quantities. Image-only files produce provisional quantities for the auditor to confirm.

### Run the live demo

1. Start the app in the **same terminal session** where you set `GEMINI_API_KEY`, using the Python 3.12 instructions below. A shell `export` applies to processes started from that shell. The directory where you entered it does not affect its scope.
2. Choose **Three-way verification → Live Gemini with sample documents → Run live Gemini review**.
3. Open **I1**. Compare **48 mm packing tape**, warehouse code **PT-48**, and **48 mm BOPP tape**. The known quantities are 20 cartons ordered, 18 cartons received, and 240 rolls billed. The order shows 12 rolls per carton, so the expected result is 216 rolls received and 24 rolls billed above receipt.
4. Open **I2** for the genuine 72 mm item. Then show **I3**, where the invoice omits the glove material, and **I4**, where the invoice contains a product absent from the order. Check **I5** for a bill of 55 reams against 50 ordered and 55 received. Use the description-matching baseline to show which links a simple word-overlap method can make.
5. Download the three-way review CSV with the document quotes and the proposed match rationale.

**Offline practice** reads a prepared response and uses the real verification and calculation logic. The app labels this mode separately from live Gemini. The sample set is designed for demonstration. Provider output can vary, and its behaviour on client records is unmeasured.

Supported uploads are one single-page PDF, PNG, or JPEG up to 3 MiB for each document. The app sends those selected documents to Google when you run a live review. Use synthetic documents for the competition. The MVP handles one-to-one item links and explicitly documented pack conversions. Split deliveries, partial allocations across receipts, tax and price checks, and approval decisions are outside this scope.

The default model is `gemini-3.5-flash-lite`. Set `GEMINI_MODEL` if your API project uses a different Gemini model with image/PDF inputs and structured outputs. Locally, use an environment variable in the launch shell or a private `.streamlit/secrets.toml` entry named `GEMINI_API_KEY`. For a Streamlit Cloud deployment, set the key in the app’s Secrets settings. The project ignores local secrets files.

## MVP scope

| Area | Included in this prototype | Later scope |
| --- | --- | --- |
| Inputs | One CSV or XLSX purchase register. One English-language, INR invoice per single-page PDF, PNG, or JPEG. | Multi-page invoices, different register templates, multilingual invoices, other currencies. |
| Document AI | Local RapidOCR neural text detection and recognition. Rules select the labelled supplier, reference, date, and grand total. The UI shows the recognised text beside the document. | Evaluate a layout-aware document model on diverse invoices, particularly documents with unusual labels or dense layouts. |
| Matching | Exact supplier/reference matching for invoice checks. A logistic regression model ranks likely duplicates within the same supplier and a seven-day window. | Supplier alias mapping, expanded date window, and many-to-one matching. |
| Review | Clean matches, duplicate bookings, missing batch evidence, invoice-only records, date or amount differences, and manual review. The duplicate queue shows both register rows and linked invoice evidence, with session-based reviewer decisions. | Persistent reviewer decisions, assignments, and a tamper-evident audit log. |
| Reports | Download audit exceptions and a duplicate review log with decisions. The Model evaluation tab compares exact matching with AI-assisted review on 14 labelled synthetic test pairs. | Bank statements, GST Portal or accounting software connections, and multi-user review. |

The prototype compares invoice evidence with purchase bookings. A finding asks an auditor to verify a discrepancy. Fraud adjudication, tax eligibility decisions, audit opinions, and changes to the books sit outside this workflow. Use synthetic data for the competition.

## What the AI does

1. PDF pages are rendered to images. Images are handed to RapidOCR running locally on the CPU.
2. The pretrained models find text regions and recognise characters, including on scans with no text layer. The OCR output contains text, bounding boxes, and recognition scores.
3. Python groups nearby boxes into lines and looks for labels such as **Grand total** or **Total payable**. It keeps the exact recognised line for each extracted field. A field with competing values or weak OCR evidence is left unresolved. The recognition score is a heuristic for routing, rather than a measured probability that an invoice field is correct.
4. Python matches an extracted invoice to the register and compares parsed dates and fixed-decimal INR amounts. There is no LLM or API key in this implementation.
5. A logistic regression model learns from 144 labelled synthetic booking pairs. It scores same-supplier, non-exact pairs within seven days using reference patterns, amount agreement, and date proximity. AuditIQ sends scores of 70% or more to the queue. This score is a ranking signal from a synthetic-data model. It is not calibrated as a real-world fraud or duplicate probability.

```mermaid
flowchart LR
    A["Invoice image or PDF"] --> B["Neural OCR detects and reads text"]
    B --> C["Parse labelled fields and keep source lines"]
    D["Excel or CSV purchase register"] --> E["Match supplier and invoice reference"]
    D --> H["ML ranks non-exact booking pairs"]
    C --> E
    E --> F["Check dates, totals and duplicates"]
    F --> G["Review source evidence and export exceptions"]
    H --> G
```

## Build plan and acceptance criteria

| Milestone | Work | Done when |
| --- | --- | --- |
| 1. Baseline and fixtures | Choose the four-column register schema and define expected outcomes for each synthetic case. | Every demo transaction has a known expected result and traceable source. |
| 2. Document ingestion and AI | Render single-page PDFs, run local OCR, extract labelled fields, and preserve the recognition text. | Two layouts can be read from image pixels, and an obscured total routes to manual review. |
| 3. Audit checks | Match supplier and invoice reference, compare dates and totals, and flag duplicates or unresolved evidence. | The ₹500 mismatch is reproducible from the displayed amounts, and each register finding can point to its source row or group. |
| 4. Streamlit review | Build sample and upload entry points, results dashboard, status filtering, source preview, and CSV export. Add a duplicate review queue and reviewer decisions. | A judge can inspect a finding, review a suggested pair, and download the reports. |
| 5. Competition validation | Compare exact matching and AI-assisted review on separate labelled synthetic pairs. For broader validation, collect held-out invoice layouts, blurred scans, and clean inputs. | Present the duplicate test results with the missed cases and false alerts. Measure OCR performance separately before quoting extraction accuracy. |

The prototype includes the synthetic duplicate evaluation. Broader document testing and field accuracy or time-saving measurements remain to be done.

## Run locally

Use **Python 3.12**. On macOS or Linux, open Terminal in this project folder and run:

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

On Windows, create the environment with `py -3.12 -m venv .venv`, then run the last two commands using `.venv\Scripts\python.exe` in place of `python`. Open the URL printed by Streamlit. Installation downloads Python packages and the bundled OCR models. Document analysis runs locally after installation.

For the original workflow, choose **Invoice and duplicate review → Practice with sample data → Run invoice review**. To bring your own files, use a CSV or the first worksheet of an XLSX with these headers:

```csv
supplier,invoice_number,invoice_date,gross_total
Sharma Traders,INV-104,2026-11-04,12500.00
```

Keep invoice numbers as text in Excel to preserve leading zeroes. Use one invoice per file. Supported labels include `Supplier` or `Vendor`, `Invoice no` or `Document reference`, `Invoice date` or `Issued on`, and `Grand total` or `Total payable`. In this version, put the label and its value on the same line. Use dates such as `2026-11-04` or `04/11/2026`.

## Included demonstration data

| Case | Expected outcome |
| --- | --- |
| Sharma Traders, INV-101 | Clean match at ₹6,800. |
| Sharma Traders, INV-104 | Invoice ₹12,000 and register ₹12,500. Flag a ₹500 difference. |
| Kaveri Tools, KT-309 | Two purchase-register rows have the same supplier and invoice number. Flag the booking group. |
| Riverbend Stationery, RS-033 | The supplied batch has no invoice with a readable matching reference. |
| Nandi Services, NS-018 | Supplier and reference are readable, but the invoice total is obscured. Route to manual review. |
| Sahyadri Office, SO-204 | The invoice has no booking in the supplied register. |
| Aster Engineering, AE/104-A and AE-104A | Both bookings are for ₹12,000 with the same supplier and date. The model flags the reference variant for review. |
| Aster Engineering, AE-104B | A genuine invoice for the same amount and on the same date stays out of the duplicate queue. |

### Four-minute competition walkthrough

1. **0:00–0:30.** Show a source invoice and its register entry. Introduce the harder problem: a second entry can carry a slightly different reference.
2. **0:30–1:20.** Select **Practice with sample data → Run invoice review**. In **Audit findings**, choose **INV-104**. Point to “Total payable” in the OCR evidence and explain how the ₹12,500 booking and ₹12,000 invoice produce a ₹500 difference.
3. **1:20–2:25.** Open **Duplicate review**. Show why **AE/104-A** and **AE-104A** are suggested and why **AE-104B**, a separate invoice with the same total, stays out of the queue. Confirm the known sample duplicate and download the review log.
4. **2:25–3:20.** Open **Model evaluation**. Explain that exact matching finds 1 of 7 labelled duplicates and AI-assisted review finds 5 of 7 on these 14 synthetic pairs. The AI-assisted workflow also flags 1 genuine pair. Show the formatting collision behind that false alert.
5. **3:20–4:00.** Open **NS-018** to show what the app does when a critical field can’t be read. Close by saying that the reviewer uses the invoice and register evidence to make the decision.

### Questions the judges may ask

- **Why not Excel?** Excel can reproduce the exact comparison. The prototype adds image-to-text extraction and a trained ranker for combining imperfect reference, date, and amount signals. The evaluation tab shows the trade-off for this sample.
- **Does a high score prove a duplicate?** Two separate invoices can look similar. AuditIQ shows the fields and source evidence so a reviewer can confirm or dismiss a suggestion.
- **Where can it miss a duplicate?** The model may miss a miscoded reference, a vendor alias, or a booking beyond the seven-day window. Exact repeats are still checked separately across the supplied register.
- **What did you actually test?** Five of seven synthetic duplicate pairs were flagged by the combined workflow, with one false alert among seven genuine pairs. These counts are from the bundled test cases.

## Project files

- `app.py` runs the Streamlit app.
- `audit.py` contains OCR integration, register validation, matching, and audit checks.
- `duplicate_review.py` trains the local ranker, scores pairs, and compares methods.
- `three_way.py` handles Gemini requests, evidence validation, and quantity checks.
- `three_way_ui.py` provides the live and offline Streamlit workflows.
- `sample_data/three_way/` includes three synthetic PDFs and the prepared practice response.
- `sample_data/` also contains the synthetic purchase register, seven invoice images, 144 training pairs, and 14 separate test pairs.
- `requirements.txt` and `.streamlit/config.toml` define the environment and app settings.
