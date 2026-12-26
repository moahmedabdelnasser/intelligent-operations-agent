import os
import sys
from openpyxl import load_workbook, Workbook

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "invoice_audit_log.xlsx")
HEADERS = ["file_name", "status", "confidence_score", "issues_found", "reasoning", "processed_at"]

def append_log_entry(record: dict):
    """تضيف صف جديد لملف invoice_audit_log.xlsx، وتنشئه لو مش موجود."""
    if os.path.exists(LOG_FILE):
        wb = load_workbook(LOG_FILE)
        ws = wb["Log"] if "Log" in wb.sheetnames else wb.active
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Log"
        ws.append(HEADERS)

    issues = record.get("issues_found", [])
    if isinstance(issues, list):
        issues_str = ", ".join(str(i) for i in issues)
    else:
        issues_str = str(issues)

    row = [
        record.get("file_name", ""),
        record.get("status", ""),
        record.get("confidence_score", ""),
        issues_str,
        record.get("reasoning", ""),
        record.get("processed_at", ""),
    ]
    ws.append(row)
    wb.save(LOG_FILE)
    # الطباعة في stderr عشان متبوظش مخرجات JSON بتاعة n8n
    print(f"Logged: {record.get('file_name', 'unknown')} -> {record.get('status', 'unknown')}", file=sys.stderr)

if __name__ == "__main__":
    sample = {
        "file_name": "test_sample.xlsx",
        "status": "Valid",
        "confidence_score": 1.0,
        "issues_found": [],
        "reasoning": "Test entry",
        "processed_at": "2026-12-14T00:00:00",
    }
    append_log_entry(sample)