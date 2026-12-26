import os
import pandas as pd
from fpdf import FPDF

# تحديد مسار مجلد المشروع الحالي أوتوماتيك عشان العينات تتولد فيه بالضبط
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def create_invoice_pdf(filename: str, lines: list[str]):
    """دالة مساعدة بتنشئ ملف PDF بسيط جواه سطور الفاتورة."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("helvetica", size=12)

    for line in lines:
        # كتابة كل سطر والنزول للسطر اللي بعده
        pdf.cell(0, 10, text=line, new_x="LMARGIN", new_y="NEXT")

    output_path = os.path.join(BASE_DIR, filename)
    pdf.output(output_path)
    print(f"Created PDF: {output_path}")


# 1. عينة PDF سليمة بالكامل (Valid)
create_invoice_pdf(
    "invoice_pdf_valid.pdf",
    [
        "TELECOM INVOICE STATEMENT",
        "------------------------------",
        "Invoice_ID: INV-PDF-101",
        "Customer_ID: CUST-501",
        "Invoice_Date: 2026-12-15",
        "Rental_Amount: 200.00",
        "Bundle_Amount: 150.00",
        "Device_Amount: 100.00",
        "Total_Amount: 450.00",
        "Payment_Status: Paid",
    ],
)

# 2. عينة PDF فيها مبلغ سالب ومجموع غلط (Invalid)
create_invoice_pdf(
    "invoice_pdf_invalid_amount.pdf",
    [
        "TELECOM INVOICE STATEMENT",
        "------------------------------",
        "Invoice_ID: INV-PDF-102",
        "Customer_ID: CUST-502",
        "Invoice_Date: 2026-12-15",
        "Rental_Amount: 200.00",
        "Bundle_Amount: -50.00",
        "Device_Amount: 100.00",
        "Total_Amount: 999.00",
        "Payment_Status: Pending",
    ],
)

# 3. عينة PDF ناقص فيها رقم العميل Customer_ID (Invalid)
create_invoice_pdf(
    "invoice_pdf_missing_customer.pdf",
    [
        "TELECOM INVOICE STATEMENT",
        "------------------------------",
        "Invoice_ID: INV-PDF-103",
        "Customer_ID: ",
        "Invoice_Date: 2026-12-15",
        "Rental_Amount: 300.00",
        "Bundle_Amount: 100.00",
        "Device_Amount: 0.00",
        "Total_Amount: 400.00",
        "Payment_Status: Paid",
    ],
)

# 4. عينة Excel متعددة الصفوف (3 صفوف: سليم، مجموع غلط، وCustomer_ID فاضي)
multi_rows = [
    {
        "Invoice_ID": "INV-201",
        "Customer_ID": "CUST-601",
        "Invoice_Date": "2026-12-15",
        "Rental_Amount": 100.0,
        "Bundle_Amount": 50.0,
        "Device_Amount": 50.0,
        "Total_Amount": 200.0,
        "Payment_Status": "Paid",
    },
    {
        "Invoice_ID": "INV-202",
        "Customer_ID": "CUST-602",
        "Invoice_Date": "2026-12-15",
        "Rental_Amount": 100.0,
        "Bundle_Amount": 50.0,
        "Device_Amount": 50.0,
        "Total_Amount": 999.0,  # خطأ: المجموع المفروض 200 مش 999
        "Payment_Status": "Paid",
    },
    {
        "Invoice_ID": "INV-203",
        "Customer_ID": "",  # خطأ: Customer_ID فاضي
        "Invoice_Date": "2026-12-15",
        "Rental_Amount": 150.0,
        "Bundle_Amount": 50.0,
        "Device_Amount": 0.0,
        "Total_Amount": 200.0,
        "Payment_Status": "Pending",
    },
]

excel_path = os.path.join(BASE_DIR, "invoice_multi_row_sample.xlsx")
pd.DataFrame(multi_rows).to_excel(excel_path, index=False)
print(f"Created Excel: {excel_path}")