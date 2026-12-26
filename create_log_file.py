import os
from openpyxl import Workbook

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "invoice_audit_log.xlsx")

def create_log_file():
    if os.path.exists(LOG_FILE):
        print(f"{LOG_FILE} already exists. Skipping creation.")
        return

    wb = Workbook()
    ws = wb.active
    ws.title = "Log"

    headers = [
        "file_name",
        "status",
        "confidence_score",
        "issues_found",
        "reasoning",
        "processed_at",
    ]
    ws.append(headers)

    wb.save(LOG_FILE)
    print(f"{LOG_FILE} created successfully.")

if __name__ == "__main__":
    create_log_file()