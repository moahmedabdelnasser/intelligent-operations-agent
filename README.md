# Intelligent Operations Agent

An end-to-end **AI-powered Invoice Auditing, Human-in-the-Loop Orchestration, and BI Analytics** platform. The system ingests Excel (`.xlsx`) and PDF (`.pdf`) invoices automatically, applies hybrid deterministic + multimodal AI validation, logs audit trails to both Excel and SQL Server, routes exceptions for interactive human approval in Microsoft Teams & SharePoint, and surfaces live insights via Power BI and a bilingual (Arabic/English) Read-Only AI SQL Assistant.

---

## Architecture Overview

```mermaid
flowchart LR
    A["inbox/ (.xlsx, .pdf)"] --> B["n8n Local File Trigger"]
    B --> C{"If Pre-Check Gate\nregex: .(xlsx|pdf)$"}
    C -- "Temp / Invalid Ext" --> X["Stop (0 Tokens)"]
    C -- "Valid File" --> D["Execute Command\nvalidate_invoice.py"]

    D --> E{File Type}
    E -- ".xlsx" --> F["Deterministic Python Audit\n(0 AI Tokens)"]
    E -- ".pdf" --> G["Gemini 3.5 Flash Lite\nMultimodal Extraction + Retry"] --> F

    F --> H["Dual Logging\nExcel + SQL Server (pyodbc)"]
    F --> I["Auto-Archive\narchive/{valid,invalid,needs_review,error}/"]

    D -- "Pure JSON (stdout)" --> J["n8n Code (JSON.parse)"]
    J --> K{"Switch Router"}
    K -- "Valid" --> L["Silent Stop (No Alert Fatigue)"]
    K -- "Invalid / Needs Review / Error" --> M["HTTP POST (202 Async)\nPower Automate Standard Flow"]

    M --> N["SharePoint List\nInvoice_Human_Reviews (Pending)"]
    M --> O["Teams Channel Alert\nUrgent / Human Review"]
    M --> P["Teams Approvals Card\nApprove / Reject + Comments"]
    P --> Q["Update SharePoint + Teams Closure"]

    H --> R["Power BI Desktop\nExecutive Dashboard"]
    N --> R
    H --> S["Streamlit AI Assistant\nRead-Only T-SQL + Plotly"]
```

---

## Key Engineering Decisions & Highlights

- **Hybrid Validation Engine (0-Token Excel + Multimodal PDF):**
  - **Excel invoices** are audited deterministically in Python (`0` AI tokens) across multi-row sheets, checking mandatory fields, negative amounts, and arithmetic reconciliation (`Rental + Bundle + Device ≈ Total`).
  - **PDF invoices** are parsed via `gemini-3.5-flash-lite` (`temperature=0.0`, strict `response_schema`) purely for extraction—then Python performs the deterministic math verification (*"AI extracts, Python verifies"*).
- **Resilience & Clean Inter-Process Communication:**
  - Strict separation of **`stdout`** (pure JSON for `n8n` `JSON.parse()`) and **`sys.stderr`** (operational, retry, SQL, and archive logs).
  - Exponential backoff auto-retry (`2s -> 4s -> 8s`) for transient `503 UNAVAILABLE` and `429 RESOURCE_EXHAUSTED` API errors.
- **Solving Concurrency Race Conditions:**
  - Migrated primary persistence from single-file `openpyxl` writes to parameterized **SQL Server (`dbo.InvoiceAuditLog`)** queries (`?`), eliminating row loss during concurrent multi-file bursts while preserving isolated Excel fallback logging.
- **100% Standard Licensing Workarounds (Zero Premium Add-ons):**
  - Designed specifically around real-world Microsoft 365 constraints (no SQL Premium Connector, no On-premises Data Gateway, no Copilot Studio credits):
    - Replaced the paid HTTP Trigger with **`When a Teams webhook request is received`** (Standard).
    - Used **SharePoint List (`Invoice_Human_Reviews`)** + **Teams Approvals** for cloud-native Human-in-the-Loop state tracking.
    - Built a local **Power BI Desktop** hybrid model (SQL Server + SharePoint Online) and a **Streamlit + Gemini Read-Only SQL Chatbot** (`is_safe_readonly_sql()` guardrail blocking `DROP/DELETE/UPDATE/INSERT/ALTER`).

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Orchestration** | `n8n` (Local `v2.50.11`), `Power Automate` (100% Standard Connectors) |
| **Validation & AI** | `Python 3.13`, `google-genai 3.12.0` (`gemini-3.5-flash-lite`), `pandas 3.1.2`, `openpyxl 3.1.5`, `fpdf2 2.9.0` |
| **Data & Persistence** | `SQL Server 2022` (`InvoiceOperationsDB`), `pyodbc 5.5.0` (`ODBC Driver 17`), `SharePoint List`, `Excel Audit Log` |
| **Human-in-the-Loop** | `Microsoft Teams` (Channel Alerts & Approvals App) |
| **BI & Conversational AI** | `Power BI Desktop` (Custom Dark JSON Theme + SVGs), `Streamlit 1.68.0`, `Plotly 7.3.0` |

---

## Visual Walkthrough

### 1. n8n Orchestration Workflow
*Watches `inbox/`, filters unsupported/temp files before consuming AI tokens, invokes `validate_invoice.py`, parses JSON output, and routes exceptions.*
![n8n Workflow](docs/screenshots/01_n8n_workflow.png)

### 2. Power Automate Standard Flow & Microsoft Teams Approval
*100% Standard Microsoft 365 flow handling async alerts, Teams Approvals cards, and closure notifications.*

| Power Automate Flow (Standard) | Microsoft Teams Approval Card |
| :---: | :---: |
| ![Power Automate Flow](docs/screenshots/02c_power_automate_flow.png) | ![Teams Approval Card](docs/screenshots/02_teams_sharepoint_hitl.png) |

### 3. SharePoint Human Review Queue
*Cloud-native audit log tracking AI status, issues found, reviewer decision (`Approved`/`Rejected`), and comments.*
![SharePoint Reviews](docs/screenshots/02b_sharepoint_reviews.png)

### 4. Power BI Executive Dashboard
*Custom Midnight Navy & Glowing Teal theme combining local SQL Server telemetry (`253+` events) with live SharePoint Pending Reviews.*
![Power BI Dashboard](docs/screenshots/03_powerbi_dashboard.png)

### 5. Streamlit Read-Only AI Operations Assistant
*Bilingual (Arabic/English) natural-language-to-SQL assistant with strict read-only guardrails, live query inspection, and interactive Plotly charts.*
![Streamlit AI Assistant](docs/screenshots/04_streamlit_ai_assistant.png)

---

## Project Structure

```text
├── validate_invoice.py           # Hybrid validation engine (Excel 0-token + Gemini PDF + retry + archive)
├── append_to_sql.py              # Parameterized SQL Server logger (dbo.InvoiceAuditLog)
├── append_to_log.py              # Excel audit log writer (invoice_audit_log.xlsx)
├── create_log_file.py            # Initializes the Excel audit log workbook
├── create_tables.sql             # SQL Server DB, table, and least-privilege user setup script
├── seed_demo_data.py             # Generates 250 realistic demo records (isolated via demo_ prefix)
├── create_v2_samples.py          # Generates sample PDF and multi-row Excel test invoices
├── app_chatbot.py                # Streamlit Read-Only AI SQL Assistant & Plotly analytics UI
├── create_icons.py               # Generates glowing SVG icons & background for Power BI
├── invoice_dark_theme.json       # Power BI Midnight Navy custom theme
├── n8n_workflow_sanitized.json   # Sanitized n8n workflow export (ready to import)
├── .streamlit/config.toml        # Streamlit dark theme configuration
├── icons/                        # Generated SVG visual assets
├── docs/screenshots/             # End-to-end UI & workflow screenshots
├── .env.example                  # Required environment variables template
└── requirements.txt              # Pinned Python dependencies
```

---

## Setup & Quick Start

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/moahmedabdelnasser/intelligent-operations-agent.git
cd intelligent-operations-agent
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` and set the variables in your OS environment (recommended on Windows for `n8n` + Python sharing):
- `GEMINI_API_KEY` — Google Gemini API key (only needed for PDF extraction and the AI Chatbot)
- `SQL_SERVER` — Default: `localhost`
- `SQL_DATABASE` — Default: `InvoiceOperationsDB`
- `SQL_USER` — Default: `invoice_app_user`
- `SQL_PASSWORD` — Password for your SQL login
- `SQL_ODBC_DRIVER` — Default: `ODBC Driver 17 for SQL Server`

### 3. Initialize SQL Server
1. Open `create_tables.sql` in SSMS, replace `CHANGE_ME_STRONG_PASSWORD` with your `SQL_PASSWORD`, and execute it.
2. *(Optional)* Seed 250 realistic demo rows for BI/Chatbot exploration:
   ```bash
   python seed_demo_data.py
   ```

### 4. Run Validation & AI Assistant
```bash
# Generate sample Excel & PDF test invoices
python create_v2_samples.py

# Run CLI invoice validation
python validate_invoice.py invoice_pdf_invalid_amount.pdf

# Launch the Streamlit AI Operations Assistant
streamlit run app_chatbot.py
```

### 5. Import the n8n Workflow (Optional)
1. Start n8n locally with `Execute Command` & `Local File Trigger` enabled (`NODES_EXCLUDE="[]"`).
2. Import `n8n_workflow_sanitized.json`.
3. Update the `Local File Trigger` path, `Execute Command` script path, and `HTTP Request` URL with your own Power Automate Standard Webhook URL.
