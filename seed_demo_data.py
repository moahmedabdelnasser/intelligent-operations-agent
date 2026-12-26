import os
import random
from datetime import datetime, timedelta, timezone
import pyodbc

# ==========================================
# 1. إعدادات الاتصال بـ SQL Server المحلي
# ==========================================
SERVER = os.getenv("SQL_SERVER", "localhost")
DATABASE = os.getenv("SQL_DATABASE", "InvoiceOperationsDB")
USERNAME = os.getenv("SQL_USER", "invoice_app_user")
PASSWORD = os.getenv("SQL_PASSWORD")
ODBC_DRIVER = os.getenv("SQL_ODBC_DRIVER", "ODBC Driver 17 for SQL Server")

# ==========================================
# 2. قوالب البيانات الواقعية (~250 صف)
# ==========================================
# ملاحظة: اتأكد من SSMS هل file_type عندك "pdf" ولا ".pdf" وعدّل هنا لو محتاج
FILE_TYPES = ["pdf", "xlsx"]

INVALID_SCENARIOS = [
    ("Row 1 (INV-2026-041): Negative amount found in Bundle_Amount (-50.00)",
     "Deterministic validation failed due to negative monetary amount."),
    ("Row 1 (INV-2026-088): Missing mandatory Customer_ID",
     "Customer_ID field was empty or missing in the invoice record."),
    ("Row 2 (INV-2026-103): Total_Amount mismatch (expected 620.00, got 999.00)",
     "Sum of Rental, Bundle, and Device amounts does not match Total_Amount."),
    ("Row 1 (INV-2026-119): Negative amount found in Device_Amount (-120.00)",
     "Deterministic validation failed due to negative device charge."),
    ("Row 3 (INV-2026-205): Missing mandatory Invoice_ID",
     "Invoice_ID field is required and cannot be blank."),
]

NEEDS_REVIEW_SCENARIOS = [
    ("Row 1 (INV-2026-301): Minor rounding discrepancy of 0.45 in Total_Amount",
     "Small difference (between 0.01 and 1.00) detected; flagged for human verification."),
    ("Row 2 (INV-2026-318): Minor rounding discrepancy of 0.75 in Total_Amount",
     "Total amount slightly differs from component sum; requires human review."),
]

ERROR_SCENARIOS = [
    ("503 UNAVAILABLE: Gemini API temporary overload after 3 retries",
     "An error occurred during automated PDF extraction after maximum retry attempts."),
    ("429 RESOURCE_EXHAUSTED: Rate limit exceeded during batch processing",
     "Temporary API rate limit reached; file routed to Error queue."),
]

def generate_demo_records(total_rows: int = 250):
    random.seed(42)  # عشان الأرقام تطلع ثابتة ومنظمة في كل تشغيل
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    # توزيع الـ 250 صف بالنسب المطلوبة: ~85% Valid, ~10% Invalid, ~4% Needs Review, ~1% Error
    statuses = (
        ["Valid"] * 212 +
        ["Invalid"] * 25 +
        ["Needs Review"] * 10 +
        ["Error"] * 3
    )
    random.shuffle(statuses)

    records = []
    for idx, status in enumerate(statuses, start=1):
        # توزيع عشوائي على آخر 30 يوم (من 29 يوم فاتوا لحد النهاردة)
        days_ago = random.randint(0, 29)
        random_hour = random.randint(8, 22)
        random_min = random.randint(0, 59)
        random_sec = random.randint(0, 59)

        dt = (now_utc - timedelta(days=days_ago)).replace(
            hour=random_hour, minute=random_min, second=random_sec, microsecond=0
        )

        # لو الحالة Error نخلي الغالبية PDF لأن أخطاء Gemini بتحصل في قراءة الـ PDF
        if status == "Error":
            ftype = "pdf"
        else:
            ftype = random.choices(FILE_TYPES, weights=[60, 40])[0]

        ext = ftype.lstrip(".")
        date_tag = dt.strftime("%Y%m%d")
        file_name = f"demo_INV_{date_tag}_{idx:03d}.{ext}"

        if status == "Valid":
            confidence = 1.0
            issues = "None"
            reasoning = "All deterministic validation checks passed with zero discrepancies."
        elif status == "Invalid":
            confidence = 1.0
            issues, reasoning = random.choice(INVALID_SCENARIOS)
        elif status == "Needs Review":
            confidence = 0.75
            issues, reasoning = random.choice(NEEDS_REVIEW_SCENARIOS)
        else:  # Error
            confidence = 0.0
            issues, reasoning = random.choice(ERROR_SCENARIOS)

        records.append((file_name, ftype, status, confidence, issues, reasoning, dt))

    return records

def main():
    print(f"Connecting to SQL Server ({SERVER} / {DATABASE})...")
    try:
        if not PASSWORD:
            raise ValueError("متغير البيئة SQL_PASSWORD غير موجود! تأكد من ضبطه وإعادة تشغيل التيرمينال.")

        conn_str = (
            f"DRIVER={{{ODBC_DRIVER}}};"
            f"SERVER={SERVER};"
            f"DATABASE={DATABASE};"
            f"UID={USERNAME};"
            f"PWD={PASSWORD};"
            "TrustServerCertificate=yes;"
        )
        conn = pyodbc.connect(conn_str, timeout=10)
        cursor = conn.cursor()

        # حماية من التكرار: مسح صفوف الـ demo القديمة فقط (الصفوف الحقيقية لا تُمس)
        cursor.execute("DELETE FROM dbo.InvoiceAuditLog WHERE file_name LIKE 'demo_%'")
        deleted_count = cursor.rowcount
        if deleted_count > 0:
            print(f"Cleaned up {deleted_count} previous demo rows (Live rows untouched).")

        records = generate_demo_records(250)

        insert_sql = """
            INSERT INTO dbo.InvoiceAuditLog
                (file_name, file_type, status, confidence_score, issues_found, reasoning, processed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        cursor.executemany(insert_sql, records)
        conn.commit()

        print(f"SUCCESS: Inserted {len(records)} demo rows into dbo.InvoiceAuditLog!")
        cursor.close()
        conn.close()

    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    main()