from io import BytesIO
import re
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont, ImageOps


_OCR_ENGINE = None


def _get_ocr_engine():
    """Lazy-initialize RapidOCR so app startup remains fast."""
    global _OCR_ENGINE
    if _OCR_ENGINE is None:
        from rapidocr_onnxruntime import RapidOCR

        _OCR_ENGINE = RapidOCR()
    return _OCR_ENGINE


def _normalize_lines(raw_result: Any) -> List[Tuple[str, float]]:
    """Extract (text, confidence) pairs from RapidOCR output."""
    lines: List[Tuple[str, float]] = []
    if not raw_result:
        return lines
    for item in raw_result:
        if len(item) >= 3:
            text = str(item[1]).strip()
            conf = float(item[2])
            if text:
                lines.append((text, round(conf, 4)))
    return lines


def _extract_value_after_label(lines: List[Tuple[str, float]], patterns: List[str]) -> Tuple[str | None, float]:
    """Find label match on same line (`LABEL: VALUE`) or next line, tolerating collapsed spaces."""
    for idx, (text, conf) in enumerate(lines):
        for pat in patterns:
            flexible_pat = r"\s*".join(pat.split())
            regex = re.compile(rf"(?i)(?:^|\b){flexible_pat}\s*[:#\-]?\s*(.+)$")
            match = regex.search(text)
            if match:
                candidate = match.group(1).strip(" :-#")
                if candidate and len(candidate) >= 1:
                    return candidate, conf
            exact_label = re.compile(rf"(?i)^\s*{flexible_pat}\s*[:#\-]?\s*$")
            if exact_label.match(text) and idx + 1 < len(lines):
                next_text, next_conf = lines[idx + 1]
                return next_text.strip(), round((conf + next_conf) / 2, 4)
    return None, 0.0


def _find_date(text: str) -> str | None:
    patterns = [
        r"\b(\d{4}-\d{2}-\d{2})\b",
        r"\b(\d{2}/\d{2}/\d{4})\b",
        r"\b(\d{2}-\d{2}-\d{4})\b",
    ]
    for pat in patterns:
        m = re.search(pat, text)
        if m:
            return m.group(1)
    return None


def parse_photo_id(lines: List[Tuple[str, float]]) -> Tuple[Dict[str, Any], Dict[str, float]]:
    """Parse structured demographic fields from OCR text of a photo ID."""
    full_text = "\n".join(text for text, _ in lines)
    fields: Dict[str, Any] = {}
    confs: Dict[str, float] = {}

    full_name, name_conf = _extract_value_after_label(lines, ["FULL NAME", "NAME", "LN/FN"])
    first_name, fn_conf = _extract_value_after_label(lines, ["FIRST NAME", "FN", "GIVEN NAME"])
    last_name, ln_conf = _extract_value_after_label(lines, ["LAST NAME", "LN", "SURNAME"])

    if full_name and (not first_name or not last_name):
        parts = full_name.split()
        if len(parts) >= 2:
            first_name = first_name or parts[0]
            last_name = last_name or " ".join(parts[1:])
            fn_conf = fn_conf or name_conf
            ln_conf = ln_conf or name_conf

    if first_name:
        fields["first_name"] = first_name.title()
        confs["first_name"] = fn_conf
    if last_name:
        fields["last_name"] = last_name.title()
        confs["last_name"] = ln_conf
    if full_name or (first_name and last_name):
        fields["full_name"] = (full_name or f"{first_name} {last_name}").title()
        confs["full_name"] = name_conf or round((fn_conf + ln_conf) / 2, 4)

    dob_val, dob_conf = _extract_value_after_label(lines, ["DOB", "DATE OF BIRTH", "BIRTH DATE"])
    if dob_val:
        parsed_dob = _find_date(dob_val) or dob_val
        fields["date_of_birth"] = parsed_dob
        confs["date_of_birth"] = dob_conf
    else:
        any_dob = _find_date(full_text)
        if any_dob:
            fields["date_of_birth"] = any_dob
            confs["date_of_birth"] = 0.72

    doc_num, doc_conf = _extract_value_after_label(
        lines, ["DL NO", "DL#", "ID NO", "ID#", "LICENSE NO", "DOCUMENT NO", "PASSPORT NO"]
    )
    if not doc_num:
        m = re.search(r"\b([A-Z]{1,2}\d{6,9}|\d{8,12})\b", full_text)
        if m:
            doc_num = m.group(1)
            doc_conf = 0.75
    if doc_num:
        fields["document_number"] = doc_num.upper()
        confs["document_number"] = doc_conf

    exp_val, exp_conf = _extract_value_after_label(lines, ["EXP", "EXPIRES", "EXPIRATION"])
    if exp_val:
        fields["expiration_date"] = _find_date(exp_val) or exp_val
        confs["expiration_date"] = exp_conf

    addr_val, addr_conf = _extract_value_after_label(lines, ["ADDRESS", "ADDR"])
    if addr_val:
        fields["address"] = addr_val
        confs["address"] = addr_conf

    sex_val, sex_conf = _extract_value_after_label(lines, ["SEX", "GENDER"])
    if sex_val:
        fields["gender"] = sex_val.upper()[:1]
        confs["gender"] = sex_conf

    return fields, confs


def parse_insurance_card(lines: List[Tuple[str, float]]) -> Tuple[Dict[str, Any], Dict[str, float]]:
    """Parse structured payer and coverage fields from OCR text of an insurance card."""
    full_text = "\n".join(text for text, _ in lines)
    fields: Dict[str, Any] = {}
    confs: Dict[str, float] = {}

    payer, payer_conf = _extract_value_after_label(lines, ["INSURER", "PAYER", "CARRIER", "HEALTH PLAN"])
    if not payer and lines:
        for text, conf in lines[:3]:
            if any(
                kw in text.upper()
                for kw in ["BLUE", "AETNA", "CIGNA", "UNITED", "HUMANA", "KAISER", "ANTHEM", "CARE", "HEALTH"]
            ):
                payer, payer_conf = text, conf
                break
    if payer:
        fields["payer_name"] = payer
        confs["payer_name"] = payer_conf

    member_id, mid_conf = _extract_value_after_label(
        lines, ["MEMBER ID", "SUBSCRIBER ID", "POLICY NO", "ID NUMBER", "MEMBER#"]
    )
    if member_id:
        fields["member_id"] = member_id.upper()
        confs["member_id"] = mid_conf

    group_num, grp_conf = _extract_value_after_label(lines, ["GROUP NO", "GROUP#", "GRP", "GROUP"])
    if group_num:
        fields["group_number"] = group_num.upper()
        confs["group_number"] = grp_conf

    plan_type, plan_conf = _extract_value_after_label(lines, ["PLAN TYPE", "PLAN"])
    if not plan_type:
        m = re.search(r"\b(PPO|HMO|EPO|POS|HDHP|MEDICARE|MEDICAID)\b", full_text, re.IGNORECASE)
        if m:
            plan_type, plan_conf = m.group(1).upper(), 0.85
    if plan_type:
        fields["plan_type"] = plan_type.upper()
        confs["plan_type"] = plan_conf

    holder, holder_conf = _extract_value_after_label(lines, ["MEMBER NAME", "SUBSCRIBER", "NAME"])
    if holder:
        fields["policy_holder_name"] = holder.title()
        confs["policy_holder_name"] = holder_conf

    rx_bin, bin_conf = _extract_value_after_label(lines, ["RXBIN", "RX BIN", "BIN"])
    if rx_bin:
        fields["rx_bin"] = rx_bin
        confs["rx_bin"] = bin_conf

    rx_pcn, pcn_conf = _extract_value_after_label(lines, ["RXPCN", "RX PCN", "PCN"])
    if rx_pcn:
        fields["rx_pcn"] = rx_pcn
        confs["rx_pcn"] = pcn_conf

    copay_pcp, pcp_conf = _extract_value_after_label(lines, ["PCP COPAY", "PRIMARY COPAY", "PCP"])
    if copay_pcp:
        fields["copay_primary"] = copay_pcp
        confs["copay_primary"] = pcp_conf

    copay_spec, spec_conf = _extract_value_after_label(lines, ["SPEC COPAY", "SPECIALIST COPAY", "SPECIALIST"])
    if copay_spec:
        fields["copay_specialist"] = copay_spec
        confs["copay_specialist"] = spec_conf

    eff_date, eff_conf = _extract_value_after_label(lines, ["EFFECTIVE DATE", "EFF DATE", "EFFECTIVE"])
    if eff_date:
        fields["effective_date"] = _find_date(eff_date) or eff_date
        confs["effective_date"] = eff_conf

    return fields, confs


def run_document_ocr(image_bytes: bytes, document_type: str) -> Dict[str, Any]:
    """Run RapidOCR on an uploaded ID or insurance card image and extract structured fields."""
    img = Image.open(BytesIO(image_bytes))
    img = ImageOps.exif_transpose(img).convert("RGB")
    if max(img.size) < 900:
        scale = 900 / max(img.size)
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.Resampling.LANCZOS)

    buf = BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    engine = _get_ocr_engine()
    raw_result, _ = engine(png_bytes)
    lines = _normalize_lines(raw_result)
    raw_text = "\n".join(text for text, _ in lines)

    if document_type in {"drivers_license", "national_id", "passport"}:
        extracted, field_confs = parse_photo_id(lines)
        required_keys = {"first_name", "last_name", "date_of_birth", "document_number"}
    else:
        extracted, field_confs = parse_insurance_card(lines)
        required_keys = {"payer_name", "member_id"}

    if field_confs:
        avg_conf = round(sum(field_confs.values()) / len(field_confs), 4)
    elif lines:
        avg_conf = round(sum(c for _, c in lines) / len(lines), 4)
    else:
        avg_conf = 0.0

    missing_required = not required_keys.issubset(set(extracted.keys()))
    needs_review = missing_required or avg_conf < 0.80

    return {
        "ocr_engine": "rapidocr-onnxruntime",
        "raw_text": raw_text,
        "extracted_fields": extracted,
        "field_confidences": field_confs,
        "average_confidence": avg_conf,
        "needs_manual_review": needs_review,
    }


def _load_card_font(size: int):
    for candidate in ["arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(candidate, size=size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def generate_sample_card_png(document_type: str) -> bytes:
    """Generate a crisp synthetic ID or insurance card PNG for live OCR demonstration & testing."""
    img = Image.new("RGB", (960, 560), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)
    font_title = _load_card_font(26)
    font_body = _load_card_font(22)

    if document_type in {"drivers_license", "national_id", "passport"}:
        draw.rectangle([0, 0, 960, 88], fill=(15, 118, 110))
        draw.text((32, 26), "STATE DEPARTMENT OF MOTOR VEHICLES - DRIVER LICENSE", fill=(255, 255, 255), font=font_title)
        draw.rectangle([32, 120, 250, 380], fill=(226, 232, 240), outline=(148, 163, 184), width=2)
        draw.text((88, 235), "PHOTO", fill=(71, 85, 105), font=font_body)

        lines = [
            "DL NO: TX94820175",
            "FIRST NAME: JORDAN",
            "LAST NAME: TAYLOR",
            "DOB: 1989-04-18",
            "SEX: F",
            "EXP: 2029-04-18",
            "ADDRESS: 420 OAKRIDGE AVE AUSTIN TX 78701",
        ]
        y = 125
        for line in lines:
            draw.text((285, y), line, fill=(15, 23, 42), font=font_body)
            y += 46
    else:
        draw.rectangle([0, 0, 960, 88], fill=(30, 64, 175))
        draw.text((32, 26), "BLUECROSS BLUESHIELD HEALTH PLAN", fill=(255, 255, 255), font=font_title)

        lines = [
            "INSURER: BlueCross BlueShield of Texas",
            "MEMBER NAME: JORDAN TAYLOR",
            "MEMBER ID: BCB99482710",
            "GROUP NO: GRP-77412",
            "PLAN TYPE: PPO",
            "RXBIN: 003858",
            "RXPCN: A4",
            "PCP COPAY: $25",
            "SPECIALIST COPAY: $50",
            "EFFECTIVE DATE: 2026-01-01",
        ]
        y = 115
        for line in lines:
            draw.text((40, y), line, fill=(15, 23, 42), font=font_body)
            y += 41

    out = BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()
