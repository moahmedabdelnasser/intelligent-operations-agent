import json
import math
import os
import shutil
import sys
import time
from datetime import datetime, timezone
import pandas as pd
from google import genai
from google.genai import types

from append_to_log import append_log_entry
from append_to_sql import append_log_entry_sql

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ARCHIVE_ROOT = os.path.join(BASE_DIR, "archive")

STATUS_TO_ARCHIVE_FOLDER = {
    "Valid": "valid",
    "Invalid": "invalid",
    "Needs Review": "needs_review",
    "Error": "error",
}

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None

GEMINI_MODEL = "gemini-3.5-flash-lite"

REQUIRED_TEXT_FIELDS = ["Invoice_ID", "Customer_ID"]
AMOUNT_FIELDS = ["Rental_Amount", "Bundle_Amount", "Device_Amount", "Total_Amount"]

# Schema استخراج البيانات من الـ PDF (بدون إصدار حكم، فقط نقل البيانات)
extraction_schema = {
    "type": "object",
    "properties": {
        "invoices": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "Invoice_ID": {"type": "string"},
                    "Customer_ID": {"type": "string"},
                    "Invoice_Date": {"type": "string"},
                    "Rental_Amount": {"type": "number"},
                    "Bundle_Amount": {"type": "number"},
                    "Device_Amount": {"type": "number"},
                    "Total_Amount": {"type": "number"},
                    "Payment_Status": {"type": "string"},
                },
                "required": [
                    "Invoice_ID",
                    "Customer_ID",
                    "Invoice_Date",
                    "Rental_Amount",
                    "Bundle_Amount",
                    "Device_Amount",
                    "Total_Amount",
                    "Payment_Status",
                ],
            },
        }
    },
    "required": ["invoices"],
}


def is_missing(value) -> bool:
    """ترجع True لو الخانة فاضية أو None أو NaN من pandas."""
    if value is None:
        return True
    try:
        if pd.isna(value):
            return True
    except Exception:
        pass
    text = str(value).strip()
    return text == "" or text.lower() in {"nan", "none", "nat"}


def parse_amount(value):
    """تحاول تحويل القيمة لرقم عشري. لو فشلت أو القيمة فاضية ترجع None."""
    if is_missing(value):
        return None
    try:
        num = float(value)
        if math.isnan(num) or math.isinf(num):
            return None
        return num
    except (ValueError, TypeError):
        return None


def audit_rows_deterministically(rows: list[dict], source_label: str = "Excel") -> dict:
    """
    تفحص كل صفوف الفواتير بالقواعد الحسابية في بايثون (0 AI Tokens للتحقق الحسابي).
    """
    if not rows:
        return {
            "status": "Invalid",
            "confidence_score": 1.0,
            "issues_found": ["File contains no invoice rows to validate."],
            "reasoning": f"Deterministic Python audit ({source_label}) failed: no rows found.",
        }

    issues_found = []
    has_critical_issue = False
    has_minor_diff = False

    for idx, row in enumerate(rows, start=1):
        raw_inv_id = row.get("Invoice_ID")
        inv_label = "MISSING_ID" if is_missing(raw_inv_id) else str(raw_inv_id).strip()
        prefix = f"Row {idx} (Invoice_ID: {inv_label})"

        # 1. فحص الحقول النصية الإلزامية
        for field in REQUIRED_TEXT_FIELDS:
            if is_missing(row.get(field)):
                has_critical_issue = True
                issues_found.append(f"{prefix}: {field} is empty or missing.")

        # 2. فحص الأعمدة المالية (موجودة + أرقام صحيحة + غير سالبة)
        parsed_amounts = {}
        row_amounts_valid = True

        for field in AMOUNT_FIELDS:
            raw_val = row.get(field)
            num_val = parse_amount(raw_val)
            if num_val is None:
                has_critical_issue = True
                row_amounts_valid = False
                issues_found.append(f"{prefix}: {field} is missing or not a valid number ({raw_val}).")
            elif num_val < 0:
                has_critical_issue = True
                row_amounts_valid = False
                issues_found.append(f"{prefix}: {field} cannot be negative ({num_val}).")
            else:
                parsed_amounts[field] = num_val

        # 3. فحص معادلة المجموع لو كل الأرقام سليمة وموجودة
        if row_amounts_valid:
            expected_total = (
                parsed_amounts["Rental_Amount"]
                + parsed_amounts["Bundle_Amount"]
                + parsed_amounts["Device_Amount"]
            )
            actual_total = parsed_amounts["Total_Amount"]
            diff = abs(expected_total - actual_total)

            if diff > 1.0:
                has_critical_issue = True
                issues_found.append(
                    f"{prefix}: Total_Amount mismatch (Expected {expected_total:.2f}, got {actual_total:.2f})."
                )
            elif diff > 0.01:
                has_minor_diff = True
                issues_found.append(
                    f"{prefix}: Minor Total_Amount discrepancy of {diff:.2f} (Expected {expected_total:.2f}, got {actual_total:.2f})."
                )

    # تحديد القرار النهائي بناءً على أخطر حالة ظهرت في كل الصفوف
    if has_critical_issue:
        status = "Invalid"
        confidence = 1.0
        reasoning = (
            f"Deterministic Python audit ({source_label}) checked {len(rows)} row(s) "
            f"and found {len(issues_found)} critical validation issue(s)."
        )
    elif has_minor_diff:
        status = "Needs Review"
        confidence = 0.75
        reasoning = (
            f"Deterministic Python audit ({source_label}) checked {len(rows)} row(s) "
            f"and detected minor rounding discrepancy requiring human review."
        )
    else:
        status = "Valid"
        confidence = 1.0
        reasoning = (
            f"Deterministic Python audit ({source_label}) passed all rules for {len(rows)} row(s)."
        )

    return {
        "status": status,
        "confidence_score": confidence,
        "issues_found": issues_found,
        "reasoning": reasoning,
    }


def call_gemini_with_retry(contents, config, model: str = GEMINI_MODEL, max_retries: int = 3):
    """
    تتصل بـ Gemini وتعيد المحاولة تلقائياً بانتظار تصاعدي (2s -> 4s -> 8s)
    لو ظهر خطأ مؤقت مثل 503 UNAVAILABLE أو 429.
    """
    if client is None:
        raise ValueError("GEMINI_API_KEY environment variable is not set.")

    for attempt in range(max_retries + 1):
        try:
            return client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
        except Exception as e:
            err_msg = str(e)
            is_transient = any(
                keyword in err_msg.upper()
                for keyword in ["503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED"]
            )
            if is_transient and attempt < max_retries:
                wait_seconds = 2 ** (attempt + 1)
                print(
                    f"[RETRY] Gemini temporary error. Waiting {wait_seconds}s before retry {attempt + 1}/{max_retries}...",
                    file=sys.stderr,
                )
                time.sleep(wait_seconds)
            else:
                raise


def extract_rows_from_pdf(file_path: str) -> list[dict]:
    """تقرأ ملف PDF كـ bytes وترسله لـ Gemini لاستخراج جدول الفواتير فقط."""
    with open(file_path, "rb") as f:
        pdf_bytes = f.read()

    pdf_part = types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf")

    extraction_prompt = """
    Extract all invoice records from this PDF document strictly as written.
    Rules:
    - Do NOT fix, recalculate, or modify any numbers (keep negative numbers and mismatched totals exactly as shown).
    - If a text field such as Customer_ID or Invoice_ID is blank or missing in the PDF, return an empty string "".
    - Return every invoice found inside the "invoices" array.
    """

    config = types.GenerateContentConfig(
        temperature=0.0,
        response_mime_type="application/json",
        response_schema=extraction_schema,
    )

    response = call_gemini_with_retry(contents=[pdf_part, extraction_prompt], config=config)
    extracted = json.loads(response.text)
    return extracted.get("invoices", [])


def archive_if_in_inbox(file_path: str, status: str):
    """
    تنقل الملف المفحوص من inbox/ إلى archive/{valid,invalid,needs_review,error}/
    فقط لو كان المجلد الأب المباشر للملف هو inbox.
    """
    abs_file_path = os.path.abspath(file_path)
    if not os.path.exists(abs_file_path):
        return

    parent_dir = os.path.dirname(abs_file_path)
    parent_folder_name = os.path.basename(parent_dir).lower()

    # قاعدة الحماية: لا تنقل ملفات الاختبار اللي بره inbox
    if parent_folder_name != "inbox":
        print(f"[ARCHIVE] Skipped (not inside inbox): {os.path.basename(abs_file_path)}", file=sys.stderr)
        return

    target_subfolder = STATUS_TO_ARCHIVE_FOLDER.get(status, "error")
    target_dir = os.path.join(ARCHIVE_ROOT, target_subfolder)
    os.makedirs(target_dir, exist_ok=True)

    filename = os.path.basename(abs_file_path)
    dest_path = os.path.join(target_dir, filename)

    # منع مسح ملف قديم بنفس الاسم في الأرشيف
    if os.path.exists(dest_path):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest_path = os.path.join(target_dir, f"{ts}_{filename}")

    shutil.move(abs_file_path, dest_path)
    print(f"[ARCHIVE] Moved '{filename}' -> archive/{target_subfolder}/{os.path.basename(dest_path)}", file=sys.stderr)


def validate_invoice(file_path: str) -> dict:
    try:
        ext = os.path.splitext(file_path)[1].lower()

        if ext in {".xlsx", ".xls"}:
            df = pd.read_excel(file_path)
            rows = df.to_dict(orient="records")
            result = audit_rows_deterministically(rows, source_label="Excel - 0 AI tokens")
        elif ext == ".pdf":
            rows = extract_rows_from_pdf(file_path)
            result = audit_rows_deterministically(rows, source_label="Gemini PDF Extraction")
        else:
            raise ValueError(f"Unsupported file type: {ext}")

        result["file_name"] = os.path.basename(file_path)

    except Exception as e:
        result = {
            "file_name": os.path.basename(file_path),
            "status": "Error",
            "confidence_score": 0,
            "issues_found": [str(e)],
            "reasoning": "An exception occurred during processing.",
        }

    result["processed_at"] = datetime.now(timezone.utc).isoformat()

    try:
        append_log_entry(result)
    except Exception as log_error:
        print(f"Warning: logging failed - {log_error}", file=sys.stderr)

    try:
        append_log_entry_sql(result)
    except Exception as sql_error:
        print(f"[SQL ERROR] Could not log to SQL Server - {sql_error}", file=sys.stderr)

    try:
        archive_if_in_inbox(file_path, result.get("status", "Error"))
    except Exception as archive_error:
        print(f"[ARCHIVE ERROR] Could not archive file - {archive_error}", file=sys.stderr)

    return result


if __name__ == "__main__":
    file_to_check = sys.argv[1] if len(sys.argv) > 1 else "invoice_valid_sample.xlsx"
    final_result = validate_invoice(file_to_check)
    # القاعدة المقدسة: stdout يطبع JSON نقي فقط عشان n8n
    print(json.dumps(final_result, ensure_ascii=False, indent=2))