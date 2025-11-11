from __future__ import annotations

import re
from datetime import datetime
from io import BytesIO
from typing import Tuple, List

import pdfplumber  # type: ignore
import pytesseract  # type: ignore
from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile, status
from PIL import Image  # type: ignore

from app.core.deps import get_current_user, get_db  # noqa: F401
from app.services.llm import llm_client, LLMUnavailable
from .schemas import InvoiceOCRResponse, InvoiceStructured, InvoiceItem

router = APIRouter(prefix="/ai", tags=["AI"])


def _extract_text_from_pdf(raw: bytes) -> str:
    with pdfplumber.open(BytesIO(raw)) as pdf:
        pages = [page.extract_text() or "" for page in pdf.pages]
    return "\n".join(pages)


def _extract_text_from_image(raw: bytes) -> str:
    image = Image.open(BytesIO(raw))
    return pytesseract.image_to_string(image, lang="spa+eng")


def _normalise_total(value: str) -> float | None:
    clean = value.upper()
    clean = re.sub(r'[^\d,.-]', '', clean)  # keep digits, separators and minus
    clean = clean.replace('.', '')  # remove thousand separators
    clean = clean.replace(',', '.')  # convert decimal comma
    try:
        return float(clean)
    except ValueError:
        return None


def _guess_currency(text: str) -> str | None:
    text_upper = text.upper()
    if "USD" in text_upper or "DÓLAR" in text_upper:
        return "USD"
    if "EUR" in text_upper or "EURO" in text_upper:
        return "EUR"
    if "CLP" in text_upper or "PESOS" in text_upper or "$" in text_upper:
        return "CLP"
    return None


def _extract_dates(text: str) -> Tuple[str | None, str | None]:
    patterns = [
        r"(\d{2}[/-]\d{2}[/-]\d{4})",
        r"(\d{4}[/-]\d{2}[/-]\d{2})",
    ]
    dates: List[datetime] = []
    for pattern in patterns:
        for match in re.findall(pattern, text):
            for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
                try:
                    dates.append(datetime.strptime(match, fmt))
                    break
                except ValueError:
                    continue
    if not dates:
        return None, None
    dates_sorted = sorted(dates)
    issue = dates_sorted[0].strftime("%Y-%m-%d")
    due = dates_sorted[-1].strftime("%Y-%m-%d") if len(dates_sorted) > 1 else None
    return issue, due


def _parse_invoice_text(text: str) -> Tuple[InvoiceStructured, List[str]]:
    warnings: List[str] = []
    structured = InvoiceStructured()

    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]

    supplier_pattern = re.compile(r"Señores:\s*(.+)", re.IGNORECASE)
    supplier_match = supplier_pattern.search(text)
    if supplier_match:
        supplier = supplier_match.group(1).strip()
        if supplier:
            structured.supplier_name = supplier
        else:
            idx = supplier_match.end()
            remainder = text[idx:].strip().splitlines()
            if remainder:
                structured.supplier_name = remainder[0].strip()
    elif lines:
        structured.supplier_name = lines[0]

    tax_pattern = re.compile(r"(\d{1,3}(?:\.\d{3}){2}-[\dkK])")
    tax_match = tax_pattern.search(text)
    if tax_match:
        structured.tax_id = tax_match.group(1)

    invoice_pattern = re.compile(r"(?:Factura|Invoice)\s*(?:N°|No|Number)?\s*[:#]?\s*([A-Z0-9-]+)", re.IGNORECASE)
    invoice_match = invoice_pattern.search(text)
    if invoice_match:
        structured.invoice_number = invoice_match.group(1)
    else:
        quote_pattern = re.compile(r"(?:Cotizaci[oó]n)\s*(?:N°|No|Number|#)?\s*[:#]?\s*([A-Z0-9-]+)", re.IGNORECASE)
        quote_match = quote_pattern.search(text)
        if quote_match:
            structured.invoice_number = quote_match.group(1)

    structured.currency = _guess_currency(text)

    monetary_pattern = re.compile(r"(total\s*(?:bruto|neto)?\s*[:$]?\s*([\d\.,]+))", re.IGNORECASE)
    totals_found = []
    for match in monetary_pattern.findall(text):
        value = _normalise_total(match[1])
        if value is not None:
            totals_found.append(value)
    totals_found = list(dict.fromkeys(totals_found))
    if totals_found:
        structured.total = totals_found[-1]
        if len(totals_found) >= 2:
            structured.subtotal = totals_found[0]
        if len(totals_found) >= 3:
            structured.tax = totals_found[-2]

    issue_label_pattern = re.compile(r"FECHA\s+DE\s+EMISI[ÓO]N\s*[:\-]?\s*([A-Za-z0-9\-/\.]+)", re.IGNORECASE)
    issue_label_match = issue_label_pattern.search(text)
    explicit_issue = None
    if issue_label_match:
        explicit_issue = issue_label_match.group(1)
    issue_date, due_date = _extract_dates(text)
    if explicit_issue:
        for fmt in ("%d-%b-%y", "%d-%b-%Y", "%d/%m/%Y", "%Y-%m-%d"):
            try:
                issue_date = datetime.strptime(explicit_issue, fmt).strftime("%Y-%m-%d")
                break
            except ValueError:
                continue
    structured.issue_date = issue_date
    structured.due_date = due_date

    items: List[InvoiceItem] = []
    for line in lines:
        if any(keyword in line.upper() for keyword in ("SUBTOTAL", "TOTAL", "MONTO NETO", "IVA", "DESPACHO")):
            continue
        parts = [p for p in re.split(r'\s{2,}', line) if p.strip()]
        if len(parts) < 3:
            continue
        numbers = [p for p in parts if re.search(r"\d", p)]
        text_parts = [p for p in parts if p not in numbers]
        if len(numbers) >= 3:
            qty = _normalise_total(numbers[0])
            price = _normalise_total(numbers[1])
            line_total = _normalise_total(numbers[2])
            if qty is None or qty <= 0:
                continue
            description = " ".join(text_parts).strip() or None
            items.append(InvoiceItem(description=description, quantity=qty, unit_price=price, total=line_total))

    if items:
        structured.items = items
    else:
        warnings.append("No se pudieron deducir líneas de detalle; revise manualmente.")

    subtotal_pattern = re.compile(r"(?:MONTO NETO|Sub[Tt]otal(?:\s+\w+)?)\s*\$?\s*([\d\.,]+)")
    subtotal_match = subtotal_pattern.findall(text)
    if subtotal_match:
        structured.subtotal = _normalise_total(subtotal_match[-1])
    tax_line = re.search(r"(?:IVA|I\.V\.A\.)\s*\$?\s*([\d\.,]+)", text, re.IGNORECASE)
    if tax_line:
        structured.tax = _normalise_total(tax_line.group(1))
    total_line = re.search(r"(?:TOTAL|TOTAL\s+PAGAR)\s*\$?\s*([\d\.,]+)", text, re.IGNORECASE)
    if total_line:
        structured.total = _normalise_total(total_line.group(1))

    structured.raw_fields = {
        "currency_detected": structured.currency or "",
        "items_detected": str(len(structured.items)),
        "supplier_detected": structured.supplier_name or "",
    }

    return structured, warnings


def _merge_with_ai(base: InvoiceStructured, ai_data: dict, warnings: List[str]) -> InvoiceStructured:
    def pick(field: str, transform=lambda x: x):
        value = ai_data.get(field)
        if value in (None, ""):
            return getattr(base, field)
        try:
            return transform(value)
        except Exception as exc:  # pragma: no cover - defensivo
            warnings.append(f"No se pudo interpretar el campo IA '{field}': {exc}")
            return getattr(base, field)

    base.supplier_name = pick("supplier_name", lambda v: str(v).strip())
    base.tax_id = pick("tax_id", lambda v: str(v).strip())
    base.invoice_number = pick("invoice_number", lambda v: str(v).strip())
    base.issue_date = pick("issue_date", lambda v: str(v))
    base.due_date = pick("due_date", lambda v: str(v))
    base.currency = pick("currency", lambda v: str(v).strip() if v else base.currency)
    base.subtotal = pick("subtotal", float)
    base.tax = pick("tax", float)
    base.total = pick("total", float)

    items = ai_data.get("items")
    if isinstance(items, list) and items:
        parsed_items: List[InvoiceItem] = []
        for raw in items:
            try:
                parsed_items.append(
                    InvoiceItem(
                        description=str(raw.get("description") or "").strip() or None,
                        quantity=float(raw["quantity"]) if raw.get("quantity") is not None else None,
                        unit_price=float(raw["unit_price"]) if raw.get("unit_price") is not None else None,
                        total=float(raw["total"]) if raw.get("total") is not None else None,
                    )
                )
            except Exception as exc:  # pragma: no cover
                warnings.append(f"No se pudo interpretar un ítem IA: {exc}")
        if parsed_items:
            base.items = parsed_items
    return base


@router.post("/ocr/invoices", response_model=InvoiceOCRResponse)
async def ocr_invoice(
    file: UploadFile = File(...),
    current=Depends(get_current_user),  # noqa: B008
    x_org_id: str | None = Header(default=None),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="El archivo está vacío.")

    filename = file.filename or ""
    content_type = file.content_type or ""
    try:
        if filename.lower().endswith(".pdf") or content_type == "application/pdf":
            text = _extract_text_from_pdf(content)
        else:
            text = _extract_text_from_image(content)
    except Exception as exc:  # pragma: no cover - depende de binarios externos
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"No fue posible leer el documento: {exc}") from exc

    if not text.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No se pudo extraer texto del archivo.")

    structured, warnings = _parse_invoice_text(text)
    structured.raw_fields["organization_id"] = x_org_id or str(getattr(current, "organization_id", ""))
    structured.raw_fields["filename"] = filename

    try:
        client = llm_client()
    except LLMUnavailable:
        client = None
    if client:
        try:
            ai_data = await client.extract_invoice(text)
            if ai_data:
                structured = _merge_with_ai(structured, ai_data, warnings)
        except RuntimeError as exc:
            warnings.append(f"IA: {exc}")
        except Exception as exc:  # pragma: no cover - defensa extra
            warnings.append(f"IA desconocida: {exc}")

    return InvoiceOCRResponse(text=text, structured=structured, warnings=warnings)

