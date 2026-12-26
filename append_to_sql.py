import os
import sys
from datetime import datetime, timezone
import pyodbc

SQL_SERVER = os.getenv("SQL_SERVER", "localhost")
SQL_DATABASE = os.getenv("SQL_DATABASE", "InvoiceOperationsDB")
SQL_USER = os.getenv("SQL_USER", "invoice_app_user")
SQL_PASSWORD = os.getenv("SQL_PASSWORD")
ODBC_DRIVER = os.getenv("SQL_ODBC_DRIVER", "ODBC Driver 17 for SQL Server")


def get_connection():
    if not SQL_PASSWORD:
        raise ValueError("متغير البيئة SQL_PASSWORD غير موجود! تأكد من ضبطه وإعادة تشغيل التيرمينال.")

    conn_str = (
        f"DRIVER={{{ODBC_DRIVER}}};"
        f"SERVER={SQL_SERVER};"
        f"DATABASE={SQL_DATABASE};"
        f"UID={SQL_USER};"
        f"PWD={SQL_PASSWORD};"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, timeout=10)


def append_log_entry_sql(record: dict):
    """تضيف صف جديد لجدول InvoiceAuditLog في SQL Server المحلي."""
    file_name = str(record.get("file_name", "unknown"))
    ext = os.path.splitext(file_name)[1].lstrip(".").lower()
    file_type = record.get("file_type") or (ext if ext else "unknown")

    status = str(record.get("status", "Error"))
    confidence_score = float(record.get("confidence_score", 0.0))

    issues = record.get("issues_found", [])
    if isinstance(issues, list):
        issues_str = ", ".join(str(i) for i in issues)
    else:
        issues_str = str(issues)

    reasoning = str(record.get("reasoning", ""))

    # تنظيف التاريخ وإزالة Z أو فرق التوقيت عشان يتوافق مع DATETIME2 في SQL Server
    raw_ts = record.get("processed_at")
    if raw_ts:
        dt_val = datetime.fromisoformat(str(raw_ts).replace("Z", "+00:00")).replace(tzinfo=None)
    else:
        dt_val = datetime.now(timezone.utc).replace(tzinfo=None)

    insert_query = """
        INSERT INTO InvoiceAuditLog
            (file_name, file_type, status, confidence_score, issues_found, reasoning, processed_at)
        VALUES
            (?, ?, ?, ?, ?, ?, ?)
    """

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            insert_query,
            (file_name, file_type, status, confidence_score, issues_str, reasoning, dt_val),
        )
        conn.commit()
    finally:
        conn.close()

    # القاعدة المقدسة: أي رسالة تأكيد تروح stderr فقط عشان متكسرش JSON بتاع n8n
    print(f"[SQL] Logged: {file_name} -> {status}", file=sys.stderr)


if __name__ == "__main__":
    sample = {
        "file_name": "test_sql_sample.xlsx",
        "status": "Valid",
        "confidence_score": 1.0,
        "issues_found": [],
        "reasoning": "Test SQL entry",
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }
    append_log_entry_sql(sample)