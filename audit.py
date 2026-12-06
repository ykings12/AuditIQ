"""Purchase-register validation, invoice OCR, and reproducible audit checks."""
from collections import defaultdict
from contextlib import closing
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import Path
import re
import unicodedata
from zipfile import BadZipFile

import pandas as pd
from PIL import Image, ImageOps

COLUMNS = ("supplier", "invoice_number", "invoice_date", "gross_total")
FIELDS = {
    "supplier": r"(?:supplier(?:\s*name)?|vendor(?:\s*name)?)",
    "invoice_number": r"(?:invoice\s*(?:no\.?|number|ref\.?)|document\s*reference)",
    # OCR can read the capital I in “Issued on” as a lowercase l.
    "invoice_date": r"(?:invoice\s*date|[il]ssued\s*on|issue\s*date)",
    "gross_total": r"(?:grand\s*total|total\s*payable|total\s*due|invoice\s*total|amount\s*due)",
}
PAISE = Decimal("0.01")


@dataclass(frozen=True)
class RegisterRow:
    number: int
    supplier: str
    invoice_number: str
    invoice_date: str
    gross_total: Decimal


@dataclass
class Invoice:
    filename: str
    image: Image.Image | None = None
    fields: dict = field(default_factory=dict)
    evidence: dict = field(default_factory=dict)
    ocr_text: str = ""
    error: str = ""

    @property
    def complete(self):
        return all(self.fields.get(name) is not None for name in COLUMNS)


@dataclass(frozen=True)
class Finding:
    status: str
    detail: str
    rows: tuple[RegisterRow, ...] = ()
    invoices: tuple[Invoice, ...] = ()


def money(value):
    cleaned = re.sub(r"(?i)^(?:INR|₹)\s*", "", str(value).strip())
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d{1,2})?", cleaned):
        raise ValueError("Expected a non-negative INR amount with at most two decimals.")
    try:
        return Decimal(cleaned.replace(",", "")).quantize(PAISE)
    except InvalidOperation as exc:
        raise ValueError("INR amount exceeds the supported size.") from exc


def invoice_date(value):
    if isinstance(value, date):
        return value.strftime("%Y-%m-%d")
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y"):
        try:
            return datetime.strptime(str(value).strip(), pattern).date().isoformat()
        except ValueError:
            continue
    raise ValueError("Expected an invoice date such as 2026-11-04 or 04/11/2026.")


def read_register(filename, content):
    source = BytesIO(content)
    if Path(filename).suffix.lower() == ".xlsx":
        try:
            table = pd.read_excel(source, dtype=str, keep_default_na=False, engine="openpyxl")
        except BadZipFile as exc:
            raise ValueError("The Excel file is invalid or damaged.") from exc
    else:
        table = pd.read_csv(source, dtype=str, keep_default_na=False, skip_blank_lines=False)
    table.columns = [str(column).strip().lower() for column in table.columns]
    missing = [column for column in COLUMNS if column not in table.columns]
    if missing:
        raise ValueError("Register needs these columns: " + ", ".join(missing))
    register = []
    for number, values in enumerate(table.loc[:, list(COLUMNS)].itertuples(index=False, name=None), 2):
        supplier, invoice_number, raw_date, total = (str(value).strip() for value in values)
        if not any((supplier, invoice_number, raw_date, total)):
            continue
        if not supplier or not invoice_number:
            raise ValueError(f"Register row {number} needs a supplier and invoice number.")
        try:
            parsed_date = invoice_date(raw_date[:10] if raw_date.endswith(" 00:00:00") else raw_date)
            register.append(RegisterRow(number, supplier, invoice_number, parsed_date, money(total)))
        except ValueError as exc:
            raise ValueError(f"Register row {number}. {exc}") from exc
    if not register:
        raise ValueError("The register needs at least one transaction.")
    return register


def document_image(filename, content):
    if Path(filename).suffix.lower() == ".pdf":
        import pypdfium2 as pdfium

        try:
            with pdfium.PdfDocument(content) as document:
                if len(document) != 1:
                    raise ValueError("Upload one single-page invoice per file.")
                with closing(document[0]) as page:
                    largest_side = max(page.get_size())
                    with closing(page.render(scale=min(2.5, 2400 / largest_side))) as bitmap:
                        return bitmap.to_pil().convert("RGB")
        except pdfium.PdfiumError as exc:
            raise ValueError("The PDF is unreadable or password protected.") from exc
    with Image.open(BytesIO(content)) as image:
        result = ImageOps.exif_transpose(image).convert("RGB")
    result.thumbnail((2400, 2400))
    return result


def text_lines(detections):
    """Join nearby text boxes, preserving separate columns on the same row."""
    boxes = []
    for corners, text, score in detections:
        left = min(point[0] for point in corners)
        right = max(point[0] for point in corners)
        top = min(point[1] for point in corners)
        bottom = max(point[1] for point in corners)
        boxes.append(((top + bottom) / 2, bottom - top, left, right, text, float(score)))
    groups = []
    for center, height, left, right, text, score in sorted(boxes):
        if not groups or abs(groups[-1][0] - center) > 0.5 * min(height, groups[-1][1]):
            groups.append((center, height, []))
        groups[-1][2].append((left, right, text, score))
    for _, height, group in groups:
        segment = []
        previous_right = None
        for left, right, text, score in sorted(group):
            if previous_right is not None and left - previous_right > 2.5 * height:
                yield " ".join(text for text, _ in segment), min(score for _, score in segment)
                segment = []
            segment.append((text, score))
            previous_right = right
        yield " ".join(text for text, _ in segment), min(score for _, score in segment)


def extract_invoice(filename, content, engine):
    invoice = Invoice(filename)
    try:
        invoice.image = document_image(filename, content)
    except (OSError, ValueError, RuntimeError) as exc:
        invoice.error = f"The file couldn’t be opened. {exc}"
        return invoice
    import numpy as np

    detections, _ = engine(np.array(invoice.image)[:, :, ::-1].copy())
    lines = list(text_lines(detections or []))
    invoice.ocr_text = "\n".join(line for line, _ in lines)
    for name, label in FIELDS.items():
        pattern = re.compile(rf"^\s*{label}\s*(?::\s*|\s+)(.+?)\s*$", re.IGNORECASE)
        candidates = {}
        for line, score in lines:
            match = pattern.fullmatch(line)
            if not match or score < 0.65:
                continue
            value = match[1].strip()
            try:
                if name == "gross_total":
                    value = money(value)
                elif name == "invoice_date":
                    value = invoice_date(value)
                elif name == "invoice_number" and not re.fullmatch(r"[\w./-]+", value):
                    continue
                elif name == "supplier" and not any(char.isalpha() for char in value):
                    continue
            except ValueError:
                continue
            candidates[value] = line
        if len(candidates) == 1:
            value, line = next(iter(candidates.items()))
            invoice.fields[name] = value
            invoice.evidence[name] = line
    if not invoice.complete:
        missing = [name.replace("_", " ") for name in COLUMNS if name not in invoice.fields]
        invoice.error = "Verify these fields on the invoice: " + ", ".join(missing) + "."
    return invoice


def match_key(supplier, number):
    seller = "".join(unicodedata.normalize("NFKC", supplier).casefold().split())
    reference = "".join(unicodedata.normalize("NFKC", number).casefold().split())
    return seller, reference


def compare(register, invoices):
    rows_by_key = defaultdict(list)
    invoices_by_key = defaultdict(list)
    findings = []
    for row in register:
        rows_by_key[match_key(row.supplier, row.invoice_number)].append(row)
    for invoice in invoices:
        supplier = invoice.fields.get("supplier")
        number = invoice.fields.get("invoice_number")
        if supplier and number:
            invoices_by_key[match_key(supplier, number)].append(invoice)
        else:
            findings.append(Finding("Manual review", invoice.error, invoices=(invoice,)))

    for key in dict.fromkeys((*rows_by_key, *invoices_by_key)):
        rows = tuple(rows_by_key.get(key, ()))
        docs = tuple(invoices_by_key.get(key, ()))
        if len(rows) > 1:
            findings.append(Finding("Duplicate booking", "The supplier and invoice number repeat in the register.", rows, docs))
        if not docs:
            findings.append(Finding("No matched invoice", "No readable supplier and reference in this batch matched the register entry. Check unreadable uploads as well.", rows))
        elif len(docs) > 1:
            findings.append(Finding("Manual review", "Multiple uploads share this supplier and invoice number.", rows, docs))
        elif not docs[0].complete:
            findings.append(Finding("Manual review", docs[0].error, rows, docs))
        elif not rows:
            findings.append(Finding("Invoice without booking", "The invoice has no matching register row in this batch.", (), docs))
        elif len(rows) == 1:
            row, doc = rows[0], docs[0]
            delta = row.gross_total - doc.fields["gross_total"]
            date_differs = row.invoice_date != doc.fields["invoice_date"]
            if delta:
                detail = f"Register total minus invoice total is INR {delta:,.2f}."
                if date_differs:
                    detail += " Invoice dates also differ."
                findings.append(Finding("Amount mismatch", detail, rows, docs))
            elif date_differs:
                findings.append(Finding("Date mismatch", "The register and invoice show different invoice dates.", rows, docs))
            else:
                findings.append(Finding("Matched", "Supplier, reference, date, and grand total agree.", rows, docs))
    return findings
