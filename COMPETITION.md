# AuditIQ competition submission

**AI-assisted three-way purchase verification**

The eight stages below cover the project selection, submission, application, demonstration, and judge preparation. The runnable Streamlit app and five synthetic cases are included in this project. The Gemini request and response path was exercised with a simulated endpoint. A live run with the presenter’s API key remains the final rehearsal check.

## Stage 1 · Identify 15 practical CA problems

Cadence and workload describe when each task would arise and what a reviewer would have to do. They are qualitative estimates for idea selection based on the proposed workflows.

| # | Problem and why review takes work | Who and when | AI approach, tools, and demo |
|---|---|---|---|
| 1 | **Three-way purchase verification.** Orders, receipts, and invoices use different product names, codes, and units. A reviewer must locate corresponding rows and resolve conversions before comparing quantities. | Purchase auditors, internal audit, accounts payable. Per sampled purchase or invoice-processing batch. | Use Gemini to propose links with source quotes and Python to validate the evidence and quantities. Demo 18 cartons received and 240 rolls billed. |
| 2 | **Near-duplicate bookings.** Slight reference edits can hide a second posting. Search and sort produce many plausible pairs when a supplier repeats an amount. | Accounts payable and internal audit. At batch review or period close. | Use a trained pair ranker with reference, amount, and date signals. Demo a true formatting variant alongside a genuine same-amount invoice. |
| 3 | **Contract-to-invoice charge checks.** Charges often refer to contract terms indirectly. Reviewing one claim can require reading multiple sections and amendments. | Internal auditors and contract owners. On recurring vendor bills or milestone claims. | Use a document model to retrieve applicable clause evidence, then compare the stated billing basis. Demo a fee above a clearly stated contract cap. |
| 4 | **Bank narration matching.** Bank statements and cash ledgers may lack a shared transaction reference, so reviewers inspect each unresolved group manually. | CA firms, controllers, and bookkeepers. During bank reconciliation. | Use text similarity and candidate ranking based on amount, date, and narration. Demo one clear link and two ambiguous candidates. |
| 5 | **Journal entry risk triage.** Large journals contain many legitimate uncommon entries. A reviewer must distinguish unusual posting patterns from business exceptions. | Audit teams and controllers. During audit testing and period close. | Use anomaly scoring and show the feature behind each alert. Demo a late manual adjustment alongside a comparable recurring journal. |
| 6 | **GST reconciliation exceptions.** Purchase-register rows and GSTR-2B records can have inconsistent references. Unmatched rows require provenance checks and follow-up. | GST teams and CA firms. During the applicable return or review cycle. | Rank candidate matches with a model and generate evidence-based reason categories. Demo mismatched references on synthetic exports and keep eligibility decisions for human review. |
| 7 | **TDS reconciliation triage.** Books, challans, and filing exports may group transactions differently. The reviewer traces amounts across several sources. | Tax and finance teams. During deduction, payment, or filing reconciliation. | Suggest likely groupings and compare totals with exact arithmetic. Demo one unallocated challan using synthetic data. |
| 8 | **Supporting-document gaps.** Evidence may be spread across inboxes and folders. Reviewer time goes into finding files and identifying what is still missing. | Articleship teams and audit coordinators. During evidence collection. | Classify documents by transaction and checklist item. Demo a missing receipt and a misfiled invoice. |
| 9 | **Duplicate expense claims.** Different photos or filenames can conceal reused receipts, while similar legitimate claims create false alarms. | Expense reviewers and internal audit. Per claim batch. | Combine visual similarity and extracted fields. Demo two crops of one receipt alongside a separate legitimate receipt. |
| 10 | **Revenue cut-off support.** Invoices, dispatch notes, and delivery dates may disagree. A reviewer checks each item around period end against multiple dates and conditions. | Financial reporting and audit teams. At period close and audit testing. | Extract dated events with citations and surface mismatches for review. Demo shipment before period close with delivery recorded after it. |
| 11 | **Capital versus expense screening.** Similar vendor descriptions can appear across repairs and asset additions. Reviewers need supporting documents and the entity’s own policy. | Controllers and auditors. During close or fixed-asset review. | Use document retrieval and a classifier to suggest policy clauses for human review. Demo different treatment for replacement and routine services. |
| 12 | **Financial statement variance triage.** Large movements may be predictable while small lines can hide irregular changes. Reviewers trace account movements manually. | Controllers and audit teams. During analytical review. | Rank variance drivers using account features and trace them to schedules. Demo an unusual account movement with contributing entries. |
| 13 | **Cash collection and shortfall warnings.** Aged balances alone may not show which payments are likely to arrive soon. Forecast preparation requires customer-level history. | MSME finance teams and outsourced CFOs. During rolling cash planning. | Train a forecasting model and validate on later periods. Demo a shortfall scenario and show a range of possible outcomes. |
| 14 | **Control evidence for approvals.** Approvals may appear in exports or messages with inconsistent naming. Testers must map proof to sampled transactions. | Internal financial controls and internal audit teams. Per controls testing cycle. | Classify approval evidence and extract referenced IDs and timestamps. Demo a late approval routed for review. |
| 15 | **Working-paper drafting.** Teams repeatedly condense notes, evidence, and exceptions into a standard format. Verification becomes harder if sources are detached. | CA firms and audit teams. Throughout an engagement. | Generate a source-linked draft from supplied evidence. Demo a reviewer tracing each observation to its origin. |

## Stage 2 · Score and select the idea

Scores reflect project judgment for a student competition. Each dimension is scored from 1 to 5. The weighted total is calculated as the sum of each rating divided by 5 and multiplied by its weight.

| # | Idea | CA relevance 20% | Originality 20% | Usefulness 20% | Feasibility 15% | AI depth 15% | Demo 10% | /100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Three-way purchase verification | 5 | 4 | 5 | 4 | 5 | 5 | 93 |
| 2 | Near-duplicate bookings | 4 | 4 | 5 | 5 | 4 | 5 | 89 |
| 3 | Contract-to-invoice charges | 5 | 4 | 5 | 3 | 5 | 4 | 88 |
| 4 | Bank narration matching | 5 | 3 | 5 | 5 | 3 | 5 | 86 |
| 5 | Journal entry risk triage | 5 | 4 | 4 | 3 | 4 | 5 | 83 |
| 6 | GST reconciliation exceptions | 5 | 3 | 5 | 4 | 4 | 5 | 86 |
| 7 | TDS reconciliation | 5 | 3 | 5 | 3 | 3 | 4 | 78 |
| 8 | Supporting-document gaps | 4 | 3 | 5 | 4 | 3 | 4 | 77 |
| 9 | Duplicate expense claims | 4 | 4 | 4 | 4 | 4 | 5 | 82 |
| 10 | Revenue cut-off support | 5 | 3 | 4 | 4 | 4 | 4 | 80 |
| 11 | Capital versus expense screening | 5 | 4 | 4 | 3 | 4 | 4 | 81 |
| 12 | Financial statement variance triage | 5 | 3 | 4 | 5 | 3 | 4 | 80 |
| 13 | Cash collection and shortfall warnings | 4 | 4 | 5 | 3 | 4 | 4 | 81 |
| 14 | Approval evidence checks | 5 | 3 | 4 | 4 | 3 | 4 | 77 |
| 15 | Working-paper drafting | 4 | 3 | 4 | 5 | 3 | 4 | 76 |

**Shortlist**

- **Three-way verification.** Strong audit relevance, a visible AI task, and a concrete quantity exception. Requires document inputs, Gemini access, and clear limits on units and matching.
- **Near-duplicate bookings.** Easy to run locally and demonstrate with hard negatives. A simple normalisation rule is a strong alternative, so it needs a fair baseline.
- **Contract-to-invoice charges.** Strong document reasoning. Contract versioning and clause interpretation make a credible demo harder. It needs source citations and well-defined synthetic contracts.
- **Bank narration matching.** The fastest practical build. Competition differentiation is harder and split payments increase complexity. Start with one-to-one matches and ambiguous candidates.
- **GST reconciliation exceptions.** Strong Indian practice relevance. A credible demo should improve the existing workflow, and any eligibility feature would require separately verified, period-specific rules. The build needs structured exports and labelled discrepancies.

**Selection.** Lead with three-way purchase verification. An auditor can see the model link inconsistent documents, inspect the evidence, and independently reproduce the quantity difference. Near-duplicate booking review remains a supporting feature already in the app.

## Stage 3 · Write the submission

### 1. Use case title

AuditIQ · AI-assisted three-way purchase verification

### 2. Executive summary

AuditIQ helps an auditor or accounts payable reviewer compare invoice quantities against what was ordered and received. Gemini proposes line-item matches across differently worded documents. The application shows the quoted evidence and uses deterministic checks to calculate differences, with uncertain cases routed to the reviewer.

### 3. Problem statement

Purchase documents may use inconsistent product names, warehouse codes, packaging levels, and units. Quantity checks depend on establishing that the three rows describe the same product. A false link can create an exception against the wrong item or conceal a real difference.

### 4. Existing process and its limitations

The reviewer opens the order, goods receipt, and invoice, locates the rows, confirms any case or carton conversions, and records the difference. Text lookup helps when descriptions align. Abbreviations, aliases, and look-alike products require extra evidence inspection.

### 5. Proposed AI-based solution

Take one purchase order, one goods receipt, and one invoice. Extract line items and ask Gemini to propose one-to-one matches with source quotes. Verify the quotes against available PDF text and compute comparable quantities in Python. Show the original inputs, link rationale, and any exception in Streamlit.

### 6. Technology and tools used

Python 3.12, Streamlit, Gemini with document input and structured JSON output, JSON Schema validation, PDFium for preview and text extraction, Decimal quantity comparisons, and CSV reporting. The original register workflow also uses RapidOCR and a local logistic regression model. [Gemini document processing](https://aistudio.google.com/docs/document-processing) · [Gemini structured outputs](https://aistudio.google.com/docs/structured-output)

### 7. Detailed working of the AI system

The model reads the three labelled documents, returns item rows with IDs, descriptions, quantities, units, and quotes, and proposes the order and receipt item corresponding to each invoice line. The validation layer checks identifiers, duplicate allocations, quoted descriptions, quantity and unit evidence, conflicting widths in the demonstrated item family, and explicitly documented pack sizes. Python then compares the invoice quantity against the purchase order and receipt in the same unit.

### 8. Step-by-step implementation

Set up Python and dependencies, launch Streamlit, choose the three-way workflow, and run the included sample in offline practice. Use the same documents in live Gemini mode to rehearse model behaviour. Inspect each line and export the report. See the [setup guide](README.md) for commands and key configuration.

### 9. Expected benefits and measurable outcomes

Potential benefits include faster evidence lookup and clearer handover of exceptions. Measure complete link accuracy, false links, appropriate abstentions, exception precision and recall where the sample permits, and review time. Compare AI and lexical matching on the same unseen labelled cases with the same extracted text. The included offline practice demonstrates verification and arithmetic on five known cases. It provides no live Gemini accuracy or time-saving estimate.

### 10. Innovation and uniqueness

The task combines semantic linking across source documents with independently checked quantities. The demonstration makes the link inspectable by showing the model proposal, the quoted evidence, and the calculation. This is a design distinction for the competition and makes no claim of market novelty.

### 11. Limitations and risk management

The prototype handles one document of each type, one-to-one item matching, and documented packs. Ambiguity, unsupported conversions, and image-only evidence require review. Use synthetic records in the competition cloud demo and keep the key in environment or hosting secrets. In an audit engagement, the responsible auditor evaluates the relevance and reliability of the evidence and resolves inconsistencies. [ICAI SA 500, paragraphs 6–11](https://kb.icai.org/pdfs/PDFFile5b3b56cb154046.31830553.pdf#page=4)

### 12. Future scope

Support multiple receipts and allocations, supplier catalogues, price checks, richer alias evidence, a larger held-out evaluation set, persistent audit decisions, and authenticated access appropriate to a firm pilot.

## Stage 4 · Application design

```mermaid
flowchart LR
    A["Purchase order, goods receipt and invoice"] --> B["Gemini extracts fields and proposes links"]
    B --> C["Validate JSON, quotes, IDs and pack sizes"]
    C --> D["Python calculates comparable quantities"]
    D --> E["Streamlit evidence review and CSV"]
    B --> F["Text-overlap baseline using the same extracted descriptions"]
    F --> E
```

| Layer | What the application does |
|---|---|
| Inputs | Accepts one single-page PDF, PNG, or JPEG per role, up to 3 MiB each. Practice mode loads three synthetic PDFs. |
| Multimodal generative AI | Copies document evidence into structured item rows, proposes semantic links, gives a short reason, and can leave a link uncertain or unmatched. |
| Traditional programming | Validates the response schema, checks the evidence and conversions, compares Decimal quantities, renders UI, and writes CSV. |
| Comparison baseline | Uses token overlap on the same extracted descriptions so the comparison focuses on the reported matching rather than PDF extraction. |
| Human decision | Inspect the displayed documents and exception. Correct or follow up outside the prototype. The legacy duplicate workflow keeps session decisions and exports a review log. |

## Stage 5 · Working MVP and handoff

- `app.py` launches the app. `three_way_ui.py` handles uploads, mode selection, review, and download.
- `three_way.py` calls Gemini and verifies links and quantities. `audit.py` and `duplicate_review.py` support the original invoice and duplicate review.
- `requirements.txt` lists dependencies. `sample_data/three_way/` contains the competition PDFs and the prepared offline response. The [setup guide](README.md) includes installation, run commands, supported inputs, and key handling.
- **Troubleshooting.** If the live button is disabled, launch Streamlit from the terminal with `GEMINI_API_KEY`. If the model is unavailable, check `GEMINI_MODEL` and the available models for your API project. If there is a quota or internet error, switch to the labelled offline practice mode during the rehearsal.
- **Self-deployment.** Use the app and dependency files with your chosen Streamlit host, select Python 3.12, set the key server-side, and start by publishing the synthetic demo. [Streamlit deployment docs](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) · [Streamlit secrets management](https://docs.streamlit.io/deploy/concepts/secrets)

## Stage 6 · Five cases and a four-minute demo

All five rows below are bundled. Their outcomes are verified in offline practice. The live model run is a separate check.

| Case | Evidence in the sample | Expected app output |
|---|---|---|
| I1 · Alias and quantity difference | PO P1 names 48 mm tape and code PT-48, with 12 rolls/carton. Receipt G1 shows 18 cartons. Invoice I1 bills 240 rolls. | Quantity exception. **24 rolls billed above receipt.** |
| I2 · Genuine nearby item | The separate 72 mm tape line appears on all three documents at 100 rolls. | Within order and receipt quantities. |
| I3 · Ambiguous item | Invoice says medium blue gloves. Two candidates differ by material. | Needs review. |
| I4 · Invoice-only item | Shipping labels are listed on the invoice without a supported source match. | No supported match. |
| I5 · Receipt and invoice exceed order | A4 copy paper has 50 reams ordered and 55 received and billed. | Quantity exception. **5 reams billed above order.** |

**Live run of show**

1. **0:00–0:30** — Open the three synthetic documents. Explain the difference between identifying the item and checking the quantity.
2. **0:30–1:30** — Run live Gemini on the sample. Select I1 and show the three quotes. Point to the warehouse code and pack size.
3. **1:30–2:25** — Show the 216 received and 240 billed. Confirm that I2, the 72 mm tape, is a separate item. Open I3 to show an appropriate abstention.
4. **2:25–3:20** — Open the description-matching comparison. Show the weaker text match on I1, then I5 to demonstrate the distinct order-limit check.
5. **3:20–4:00** — Download the CSV and open the result with the quotes. Close with what a reviewer can verify and what still requires judgment.

Before judging, time at least one run on the presentation network and verify all five output lines. If Gemini diverges or is unavailable, use the labelled offline practice response to demonstrate the workflow. Describe the case as an offline demonstration.

## Stage 7 · Eight-slide PowerPoint outline

| Slide | On screen | Presenter line |
|---|---|---|
| 1 | **AuditIQ** with three source documents | “Would you approve an invoice for 240 rolls if the goods receipt says 18 cartons?” |
| 2 | **The evidence problem** with sample invoice and receipt labels | “Before we can compare quantities, we have to establish that the records describe the same item.” |
| 3 | **The purchase verification workflow** with the order, receipt, and invoice | “Gemini proposes the line links. AuditIQ checks the arithmetic on the linked evidence.” |
| 4 | **How the system works** with the Stage 4 diagram | “The model provides structured quotes and matches. Python validates them and computes differences.” |
| 5 | **Live demo** with the 48 mm tape and the 24-roll exception | “The item code bridges the receipt to the order. The pack size comes directly from the order.” |
| 6 | **Uncertainty and baseline** with the gloves and description comparison | “When two products can match, the reviewer sees the ambiguity. The baseline shows what simple text overlap can link.” |
| 7 | **Validation and scope** with the five synthetic cases and measured-versus-pending status | “These are verified offline outcomes. Live model repeatability and unseen-layout accuracy are separate measurements.” |
| 8 | **Closing** with the evidence review and CSV | “AuditIQ gives the auditor an evidence trail they can check, one line item at a time.” |

## Stage 8 · Judge questions and answers

1. **Why is AI needed?** The hard step is matching descriptions and item aliases across different layouts. The app uses conventional code for compatible units and quantities.
2. **Could Excel solve it?** Excel can match shared identifiers and check quantities. The proposed advantage is finding evidence when a consistent ID is absent. Compare both methods on the same evidence.
3. **What exactly does Gemini do?** It extracts item fields, proposes links, and surfaces source quotes and a brief match rationale.
4. **What do you program yourself?** Input validation, output schema checks, evidence verification, unit conversion, discrepancy arithmetic, reporting, and the reviewer interface.
5. **Why is this more than OCR?** OCR reads separate documents. This workflow proposes which independently worded rows represent the same item across three documents.
6. **How do you avoid hallucinated quotes?** For text-layer PDFs, the app checks the quote against the source and confirms the extracted quantity and unit appear in that quote. Image-only evidence is provisional.
7. **Why trust 24 rolls?** The order explicitly says 12 rolls per carton. The receipt shows 18 cartons, which is 216 rolls. The invoice bills 240 rolls. The calculation is observable.
8. **What if the pack size is missing?** Differing units without a verified conversion go to review.
9. **What if two products look alike?** The model can abstain. The demo includes a different tape width and ambiguous glove materials. The code also rejects conflicting tape widths where the evidence contains them.
10. **What if one receipt line is matched twice?** The application blocks calculations for contested allocations and sends them for review.
11. **How accurate is it?** Five bundled scenarios verify offline calculation and routing. Live model accuracy on unseen documents requires a labelled evaluation. Avoid reporting the practice run as a model accuracy percentage.
12. **How would you evaluate it properly?** Label expected links and outcomes before running the model. Separate document sets used for development and evaluation. Count false links, abstentions, misses, and reviewer time.
13. **How strong is your baseline?** The current baseline is description token overlap. A more rigorous evaluation would include item codes, supplier aliases, and common reference normalisation rules.
14. **What about confidentiality?** The competition uses synthetic files. Live mode sends selected documents to Gemini. Using actual client documents would require the firm’s approval, data-handling review, and suitable deployment settings.
15. **Where is the key stored?** The application reads the key from the server environment or secrets configuration. The key is never needed in the sample files.
16. **What if the API is down or exhausts its quota?** The app shows the error and has a clearly labelled offline practice example. A production pilot would also need a manual review path.
17. **How much does it cost?** Provider usage depends on the model, quota, and document inputs. Check the project’s actual API usage before estimating costs at scale. [Gemini API pricing](https://aistudio.google.com/docs/pricing)
18. **Can a CA firm use this today?** A firm can evaluate the workflow with synthetic material now. A real-data pilot needs broader validation, approvals, and persistent access-controlled review.
19. **Does it detect fraud or approve payments?** It identifies quantity differences and unsupported matches for a reviewer. Supporting evidence and professional judgment determine the next action.
20. **Can it handle multiple receipts or split orders?** The prototype checks one document of each type and one-to-one links. Split allocations would need additional logic and a separate test set.
21. **How would you scale it?** Process document sets in controlled batches, narrow model candidates with exact identifiers, add rate and cost controls, and maintain reviewer and model-run records.
22. **Where does it relate to the audit evidence standard?** The workflow supports inspecting source evidence and investigating differences. The auditor remains responsible for assessing its relevance and reliability. [ICAI SA 500](https://kb.icai.org/pdfs/PDFFile5b3b56cb154046.31830553.pdf#page=3)

## Readiness status

- **Available:** 15 ideas, scorecard and shortlist, 12-part use case, architecture, Streamlit source and setup guide, five labelled demo cases, timed demo, PowerPoint outline, and 22 judge answers.
- **Locally verified:** Offline sample, deterministic quantity checks, case routing, Gemini transport and UI with a simulated API response, and the original invoice review.
- **Pending:** One real Gemini run in the presenter’s environment. The demo guide identifies each expected live result. Broader benchmarking and production deployment are separate activities.
