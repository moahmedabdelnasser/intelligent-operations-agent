import json
import os
import re
import time
import pandas as pd
import plotly.graph_objects as go
import pyodbc
import streamlit as st
from google import genai
from google.genai import types

# =========================================================
# 1. إعداد الصفحة والهوية البصرية (Dark Glassmorphism SaaS)
# =========================================================
st.set_page_config(
    page_title="Intelligent Operations Agent",
    page_icon="💠",
    layout="wide",
    initial_sidebar_state="collapsed",
)

CUSTOM_CSS = """
<style>
/* الخلفية المتدرجة المطابقة للموكاب */
.stApp {
    background:
        radial-gradient(circle at 78% 12%, rgba(20, 72, 140, 0.45) 0%, rgba(6, 19, 37, 0) 48%),
        radial-gradient(circle at 22% 85%, rgba(0, 229, 176, 0.08) 0%, rgba(6, 19, 37, 0) 45%),
        #051122;
    color: #F8FAFC;
}
#MainMenu, footer, header {visibility: hidden;}
.block-container {
    padding-top: 1.1rem !important;
    padding-bottom: 1.0rem !important;
    max-width: 1380px;
}

/* كروت الأعمدة الرئيسية بتأثير زجاجي ناعم */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: linear-gradient(160deg, rgba(13, 34, 62, 0.92) 0%, rgba(7, 21, 41, 0.95) 100%) !important;
    border: 1px solid rgba(56, 189, 248, 0.20) !important;
    border-radius: 18px !important;
    padding: 0.9rem 1.1rem !important;
    box-shadow: 0 12px 35px rgba(0, 0, 0, 0.45), inset 0 1px 0 rgba(255, 255, 255, 0.05);
}

/* الشريط العلوي */
.top-brand {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 4px 0;
}
.brand-title {
    font-size: 1.15rem;
    font-weight: 700;
    color: #F8FAFC;
}
.nav-divider {
    color: #1E3A5F;
    font-size: 1.25rem;
}
.nav-tab-active {
    color: #F8FAFC;
    font-weight: 600;
    font-size: 0.96rem;
    border-bottom: 2.5px solid #00E5B0;
    padding-bottom: 5px;
    text-shadow: 0 0 12px rgba(0, 229, 176, 0.45);
}
.nav-tab-muted {
    color: #94A3B8;
    font-weight: 500;
    font-size: 0.96rem;
    padding-bottom: 5px;
    margin-left: 14px;
}

/* هيدر اللوحتين */
.panel-header {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 10px;
}
.panel-title {
    font-size: 1.28rem;
    font-weight: 700;
    color: #F8FAFC;
    margin: 0;
    line-height: 1.2;
}
.panel-subtitle {
    font-size: 0.82rem;
    color: #7DD3FC;
    opacity: 0.85;
    margin: 2px 0 0 0;
}
.sparkle-icon {
    font-size: 1.6rem;
    color: #00E5B0;
    text-shadow: 0 0 16px rgba(0, 229, 176, 0.7);
    line-height: 1;
}
.icon-badge-blue {
    width: 42px;
    height: 42px;
    border-radius: 50%;
    background: rgba(56, 189, 248, 0.14);
    border: 1px solid rgba(56, 189, 248, 0.45);
    box-shadow: 0 0 16px rgba(56, 189, 248, 0.2);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.15rem;
    color: #38BDF8;
}

/* الأزرار العادية (Secondary) */
.stButton > button[kind="secondary"], .stDownloadButton > button {
    background: rgba(12, 33, 61, 0.85) !important;
    color: #E2E8F0 !important;
    border: 1px solid rgba(56, 189, 248, 0.24) !important;
    border-radius: 10px !important;
    font-size: 0.85rem !important;
    transition: all 0.2s ease;
}
.stButton > button[kind="secondary"]:hover, .stDownloadButton > button:hover {
    border-color: #00E5B0 !important;
    color: #00E5B0 !important;
    box-shadow: 0 0 12px rgba(0, 229, 176, 0.2);
}

/* الأزرار المميزة (Primary: New chat الأزرق + التبويب النشط الفيروزي) */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
    color: #FFFFFF !important;
    border: 1px solid rgba(96, 165, 250, 0.65) !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    box-shadow: 0 0 18px rgba(37, 99, 235, 0.45);
}
/* تمييز زر Chart / Table النشط داخل العمود اليمين */
div[data-testid="stHorizontalBlock"] .stButton > button[kind="primary"] {
    background: rgba(0, 229, 176, 0.14) !important;
    color: #F8FAFC !important;
    border: 1.5px solid #00E5B0 !important;
    box-shadow: 0 0 14px rgba(0, 229, 176, 0.28);
}

/* صندوق إدخال الشات + زر الإرسال الفيروزي المضيء */
div[data-testid="stChatInput"] > div {
    background-color: #081A32 !important;
    border: 1px solid rgba(56, 189, 248, 0.28) !important;
    border-radius: 14px !important;
    box-shadow: inset 0 1px 4px rgba(0,0,0,0.4);
}
div[data-testid="stChatInput"] textarea {
    color: #F8FAFC !important;
}
div[data-testid="stChatInput"] button {
    background: linear-gradient(135deg, #2DD4BF 0%, #00E5B0 100%) !important;
    color: #051122 !important;
    border-radius: 10px !important;
    box-shadow: 0 0 14px rgba(0, 229, 176, 0.50);
}

/* فقاعات الشات */
div[data-testid="stChatMessage"] {
    background: rgba(11, 30, 56, 0.85) !important;
    border: 1px solid rgba(56, 189, 248, 0.20) !important;
    border-radius: 14px !important;
    padding: 0.7rem 0.95rem !important;
    margin-bottom: 0.6rem !important;
}
div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
    border: 1px solid rgba(96, 165, 250, 0.55) !important;
    box-shadow: 0 4px 16px rgba(37, 99, 235, 0.35);
}

/* توهج خلف الدونات */
div[data-testid="stPlotlyChart"] {
    background: radial-gradient(circle at center, rgba(255, 107, 107, 0.10) 0%, rgba(250, 204, 21, 0.06) 42%, transparent 68%);
}

/* صفوف الإحصائيات جنب الدونات */
.stat-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 13px 4px;
    border-bottom: 1px solid rgba(56, 189, 248, 0.14);
}
.stat-row:last-child {
    border-bottom: none;
}
.stat-label {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 0.96rem;
    color: #E2E8F0;
}
.dot {
    width: 11px;
    height: 11px;
    border-radius: 50%;
    display: inline-block;
    box-shadow: 0 0 8px currentColor;
}
.stat-nums {
    text-align: right;
}
.stat-count {
    font-size: 1.08rem;
    font-weight: 700;
    color: #F8FAFC;
}
.stat-pct {
    font-size: 0.82rem;
    color: #60A5FA;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# =========================================================
# 2. الاتصال الآمن بـ SQL Server (Read-Only بدون تحذيرات)
# =========================================================
SQL_SERVER = "localhost"
SQL_DATABASE = "InvoiceOperationsDB"
SQL_USER = "invoice_app_user"
SQL_PASSWORD = os.getenv("SQL_PASSWORD")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")


def get_sql_connection():
    if not SQL_PASSWORD:
        raise ValueError("متغير البيئة SQL_PASSWORD غير موجود! تأكد من ضبطه وإعادة تشغيل التيرمينال.")
    conn_str = (
        "DRIVER={ODBC Driver 17 for SQL Server};"
        f"SERVER={SQL_SERVER};"
        f"DATABASE={SQL_DATABASE};"
        f"UID={SQL_USER};"
        f"PWD={SQL_PASSWORD};"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, timeout=10)


def fetch_df(query: str) -> pd.DataFrame:
    with get_sql_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(query)
        cols = [col[0] for col in cursor.description]
        rows = [tuple(r) for r in cursor.fetchall()]
    return pd.DataFrame(rows, columns=cols)


@st.cache_data(ttl=60)
def load_audit_data() -> pd.DataFrame:
    query = """
        SELECT id, file_name, file_type, status, confidence_score,
               issues_found, reasoning, processed_at
        FROM dbo.InvoiceAuditLog
        ORDER BY processed_at DESC
    """
    df = fetch_df(query)
    if not df.empty:
        df["processed_at"] = pd.to_datetime(df["processed_at"], errors="coerce")
        df["data_source"] = df["file_name"].astype(str).apply(
            lambda x: "Demo" if x.startswith("demo_") else "Live"
        )
    return df


# =========================================================
# 3. بوابة الأمان الصارمة لاستعلامات القراءة فقط (Read-Only SQL Guardrail)
# =========================================================
FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|EXEC|EXECUTE|MERGE|CREATE|GRANT|REVOKE|INTO|XP_|SP_)\b",
    re.IGNORECASE,
)


def is_safe_readonly_sql(sql_text: str) -> tuple[bool, str]:
    if not sql_text or not sql_text.strip():
        return False, "Empty SQL query."
    cleaned = re.sub(r"```(?:sql)?|```", "", sql_text, flags=re.IGNORECASE).strip()
    cleaned_no_end_semi = cleaned.rstrip(";").strip()
    if ";" in cleaned_no_end_semi:
        return False, "Blocked: multiple SQL statements are not allowed."
    if not re.match(r"^(SELECT|WITH)\b", cleaned_no_end_semi, re.IGNORECASE):
        return False, "Blocked: only SELECT / WITH read-only queries are allowed."
    match = FORBIDDEN_SQL_PATTERN.search(cleaned_no_end_semi)
    if match:
        return False, f"Blocked dangerous SQL keyword: {match.group(1).upper()}"
    return True, cleaned_no_end_semi


def run_readonly_sql(sql_query: str) -> pd.DataFrame:
    is_ok, clean_or_err = is_safe_readonly_sql(sql_query)
    if not is_ok:
        raise PermissionError(clean_or_err)
    return fetch_df(clean_or_err)


# =========================================================
# 4. محرك الذكاء الاصطناعي Gemini (بدون هلوسة + عربي/إنجليزي)
# =========================================================
def build_verified_context(df: pd.DataFrame, data_mode: str) -> str:
    if df.empty:
        return f"Active Filter: {data_mode}. Total rows: 0."

    total = len(df)
    status_counts = df["status"].value_counts().to_dict()
    type_counts = df["file_type"].value_counts().to_dict()
    cross_tab = pd.crosstab(df["file_type"], df["status"]).to_dict()

    flagged = df[df["status"] != "Valid"].head(80)
    flagged_records = flagged[
        ["id", "file_name", "file_type", "status", "confidence_score", "issues_found", "processed_at"]
    ].copy()
    flagged_records["processed_at"] = flagged_records["processed_at"].astype(str)

    summary = {
        "active_filter": data_mode,
        "total_events": int(total),
        "counts_by_status": {k: int(v) for k, v in status_counts.items()},
        "counts_by_file_type": {k: int(v) for k, v in type_counts.items()},
        "breakdown_by_file_type_and_status": cross_tab,
        "flagged_events_sample_up_to_80": flagged_records.to_dict(orient="records"),
    }
    return json.dumps(summary, ensure_ascii=False, default=str)


def call_gemini_with_retry(client: genai.Client, contents: str, config: types.GenerateContentConfig, max_retries: int = 3):
    for attempt in range(max_retries):
        try:
            return client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=contents,
                config=config,
            )
        except Exception as e:
            err_msg = str(e)
            if any(code in err_msg for code in ["503", "429", "UNAVAILABLE"]) and attempt < max_retries - 1:
                time.sleep(2 ** (attempt + 1))
                continue
            raise


def ask_gemini_analyst(question: str, df: pd.DataFrame, data_mode: str) -> tuple[str, str | None]:
    if not GEMINI_API_KEY:
        return "⚠️ مفتاح `GEMINI_API_KEY` غير موجود في متغيرات البيئة.", None

    if FORBIDDEN_SQL_PATTERN.search(question) and any(
        w in question.lower() for w in ["table", "database", "row", "الجدول", "احذف", "امسح", "عدّل", "ضيف", "drop", "delete", "update", "insert"]
    ):
        return (
            "🔒 **وضع القراءة فقط (Read-Only):** عذراً، هذا المساعد مخصص للاستعلام والتحليل فقط ولا يسمح بتنفيذ أي أوامر حذف أو تعديل أو إضافة على قاعدة البيانات.",
            None,
        )

    client = genai.Client(api_key=GEMINI_API_KEY)
    verified_json = build_verified_context(df, data_mode)

    mode_where = ""
    if data_mode == "Demo data":
        mode_where = "AND file_name LIKE 'demo_%'"
    elif data_mode == "Live data":
        mode_where = "AND file_name NOT LIKE 'demo_%'"

    router_prompt = f"""
You are a strictly READ-ONLY AI Operations Analyst for an invoice validation system connected to SQL Server (`dbo.InvoiceAuditLog`).
Table schema:
dbo.InvoiceAuditLog(id INT, file_name NVARCHAR, file_type NVARCHAR ['pdf'|'xlsx'], status NVARCHAR ['Valid'|'Invalid'|'Needs Review'|'Error'], confidence_score FLOAT, issues_found NVARCHAR, reasoning NVARCHAR, processed_at DATETIME2).

Active UI filter: {data_mode} (SQL filter if querying: `WHERE 1=1 {mode_where}`).

Verified Ground-Truth Data Summary:
{verified_json}

User Question:
{question}

Instructions:
1. Reply in the SAME language as the user (Arabic or English).
2. NEVER invent or hallucinate numbers or filenames. Use ONLY the verified data or a live T-SQL SELECT query.
3. If the verified summary already answers the question accurately, set "needs_sql": false and give a concise, well-formatted "answer" with bullet points and exact numbers/percentages.
4. If the user asks for specific rows or filters not fully in the summary, set "needs_sql": true and provide a valid Microsoft T-SQL `SELECT` query (use `TOP`, not `LIMIT`) respecting `WHERE 1=1 {mode_where}`.
5. NEVER generate INSERT, UPDATE, DELETE, DROP, ALTER, or TRUNCATE.

Return valid JSON only:
{{"needs_sql": boolean, "sql": "string or empty", "answer": "string or empty"}}
"""

    plan_resp = call_gemini_with_retry(
        client,
        router_prompt,
        types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json",
        ),
    )

    try:
        plan = json.loads(plan_resp.text)
    except Exception:
        return plan_resp.text, None

    if not plan.get("needs_sql"):
        return plan.get("answer") or "لم أتمكن من صياغة إجابة.", None

    sql_query = plan.get("sql", "")
    try:
        sql_df = run_readonly_sql(sql_query)
        sql_preview = sql_df.head(40).to_dict(orient="records")

        final_prompt = f"""
Answer the user's question accurately in the same language (Arabic or English) using ONLY this real SQL Server query result.
Never hallucinate anything outside the result.

User Question: {question}
Executed Read-Only SQL: {sql_query}
Row count returned: {len(sql_df)}
Data (up to 40 rows): {json.dumps(sql_preview, ensure_ascii=False, default=str)}
"""
        final_resp = call_gemini_with_retry(
            client,
            final_prompt,
            types.GenerateContentConfig(temperature=0.1),
        )
        return final_resp.text, sql_query
    except Exception:
        fallback_prompt = f"""
Answer the user's question in the same language using ONLY this verified ground-truth summary. Be clear and accurate.
Summary: {verified_json}
Question: {question}
"""
        fb_resp = call_gemini_with_retry(
            client,
            fallback_prompt,
            types.GenerateContentConfig(temperature=0.1),
        )
        return fb_resp.text, None


# =========================================================
# 5. إدارة الحالة (Session State) + تحميل البيانات
# =========================================================
if "messages" not in st.session_state:
    st.session_state.messages = []
if "right_view" not in st.session_state:
    st.session_state.right_view = "Chart"

try:
    raw_df = load_audit_data()
    sql_error = None
except Exception as exc:
    raw_df = pd.DataFrame()
    sql_error = str(exc)

# =========================================================
# 6. الشريط العلوي (Top Header Bar مطابق للموكاب)
# =========================================================
logo_svg = ""
logo_path = os.path.join("icons", "logo_agent.svg")
if os.path.exists(logo_path):
    with open(logo_path, "r", encoding="utf-8") as lf:
        logo_svg = lf.read().replace('width="48"', 'width="28"').replace('height="48"', 'height="28"')
    assistant_avatar = logo_path
else:
    logo_svg = "💠"
    assistant_avatar = "💠"

h_left, h_filter, h_refresh, h_new = st.columns([5.5, 1.8, 1.1, 1.1], vertical_alignment="center")

with h_left:
    st.markdown(
        f"""
        <div class="top-brand">
            <div>{logo_svg}</div>
            <span class="brand-title">Intelligent Operations Agent</span>
            <span class="nav-divider">|</span>
            <span class="nav-tab-active">Assistant</span>
            <span class="nav-tab-muted">Analytics</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

with h_filter:
    data_mode = st.selectbox(
        "Dataset",
        ["All data", "Demo data", "Live data"],
        label_visibility="collapsed",
    )

with h_refresh:
    if st.button("🔄 Refresh Data", width="stretch"):
        st.cache_data.clear()
        st.rerun()

with h_new:
    if st.button("＋ New chat", width="stretch", type="primary"):
        st.session_state.messages = []
        st.rerun()

st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

if sql_error:
    st.error(f"❌ تعذر الاتصال بقاعدة البيانات: {sql_error}")
    st.stop()

if data_mode == "Demo data":
    active_df = raw_df[raw_df["data_source"] == "Demo"].copy()
elif data_mode == "Live data":
    active_df = raw_df[raw_df["data_source"] == "Live"].copy()
else:
    active_df = raw_df.copy()

flagged_df = active_df[active_df["status"].isin(["Invalid", "Needs Review", "Error"])].copy()

if not st.session_state.messages:
    total_cnt = len(active_df)
    flg_cnt = len(flagged_df)
    flg_pct = round((flg_cnt / total_cnt * 100), 1) if total_cnt else 0
    err_cnt = int((active_df["status"] == "Error").sum()) if total_cnt else 0
    inv_cnt = int((active_df["status"] == "Invalid").sum()) if total_cnt else 0
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": (
                f"**{flg_cnt:,}** of **{total_cnt:,}** events were flagged (**{flg_pct}%**).\n\n"
                f"Start with the **{err_cnt}** processing errors, then review the **{inv_cnt:,}** invalid results."
            ),
            "sql": None,
        }
    )

# =========================================================
# 7. تقسيم الشاشة إلى عمودين (مطابق للصورة الأولى المرجعية)
# =========================================================
left_col, right_col = st.columns([1.1, 1.0], gap="large")

# ----------------------- العمود الشمال: AI Operations Assistant -----------------------
with left_col:
    with st.container(border=True):
        st.markdown(
            """
            <div class="panel-header">
                <div class="sparkle-icon">✦</div>
                <div>
                    <p class="panel-title">AI Operations Assistant</p>
                    <p class="panel-subtitle">SQL Server · Read-only</p>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        chat_container = st.container(height=360, border=False)

        q1, q2, q3 = st.columns([1.0, 1.25, 1.0])
        pending_prompt = None
        if q1.button("📊 Show errors  →", width="stretch"):
            pending_prompt = "Show all processing errors and invalid summary with counts."
        if q2.button("⚖️ Compare PDF and Excel  →", width="stretch"):
            pending_prompt = "Compare PDF and Excel invoices in terms of total count, valid rate, and flagged issues."
        if q3.button("📋 ملخص المرفوضة  →", width="stretch"):
            pending_prompt = "لخصلي الفواتير المرفوضة (Invalid) وأشهر أسباب الرفض بالأرقام."

        typed_prompt = st.chat_input("Ask about your data...")
        if typed_prompt:
            pending_prompt = typed_prompt

        with chat_container:
            for msg in st.session_state.messages:
                av = "👤" if msg["role"] == "user" else assistant_avatar
                with st.chat_message(msg["role"], avatar=av):
                    st.markdown(msg["content"])
                    if msg.get("sql"):
                        with st.expander("🔍 Executed SQL (Read-Only)"):
                            st.code(msg["sql"], language="sql")

            if pending_prompt:
                st.session_state.messages.append({"role": "user", "content": pending_prompt, "sql": None})
                with st.chat_message("user", avatar="👤"):
                    st.markdown(pending_prompt)

                with st.chat_message("assistant", avatar=assistant_avatar):
                    with st.spinner("Analyzing SQL Server data..."):
                        answer_text, used_sql = ask_gemini_analyst(pending_prompt, active_df, data_mode)
                    st.markdown(answer_text)
                    if used_sql:
                        with st.expander("🔍 Executed SQL (Read-Only)"):
                            st.code(used_sql, language="sql")

                st.session_state.messages.append(
                    {"role": "assistant", "content": answer_text, "sql": used_sql}
                )

# ----------------------- العمود اليمين: Flagged events (Chart | Table) -----------------------
with right_col:
    with st.container(border=True):
        rh_left, rh_c, rh_t = st.columns([2.6, 1.0, 1.0], vertical_alignment="center")
        with rh_left:
            date_subtitle = data_mode
            if not active_df.empty and active_df["processed_at"].notna().any():
                min_d = active_df["processed_at"].min().strftime("%b %d")
                max_d = active_df["processed_at"].max().strftime("%b %d, %Y")
                date_subtitle = f"{min_d} – {max_d}"

            st.markdown(
                f"""
                <div class="panel-header">
                    <div class="icon-badge-blue">📄</div>
                    <div>
                        <p class="panel-title">Flagged events</p>
                        <p class="panel-subtitle">{date_subtitle}</p>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with rh_c:
            chart_type = "primary" if st.session_state.right_view == "Chart" else "secondary"
            if st.button("📊 Chart", width="stretch", key="btn_chart", type=chart_type):
                st.session_state.right_view = "Chart"
                st.rerun()
        with rh_t:
            table_type = "primary" if st.session_state.right_view == "Table" else "secondary"
            if st.button("📋 Table", width="stretch", key="btn_table", type=table_type):
                st.session_state.right_view = "Table"
                st.rerun()

        total_flagged = len(flagged_df)

        if st.session_state.right_view == "Chart":
            if total_flagged == 0:
                st.info("🎉 لا توجد فواتير بها مشاكل (Flagged events) في هذا الفلتر حالياً!")
            else:
                inv_c = int((flagged_df["status"] == "Invalid").sum())
                rev_c = int((flagged_df["status"] == "Needs Review").sum())
                err_c = int((flagged_df["status"] == "Error").sum())

                labels = ["Invalid", "Needs Review", "Error"]
                values = [inv_c, rev_c, err_c]
                colors = ["#FF6B6B", "#FACC15", "#A855F7"]

                fig = go.Figure(
                    data=[
                        go.Pie(
                            labels=labels,
                            values=values,
                            hole=0.60,
                            sort=False,
                            marker=dict(colors=colors, line=dict(color="rgba(0,0,0,0)", width=0)),
                            textinfo="none",
                            hovertemplate="<b>%{label}</b><br>Count: %{value}<br>Share: %{percent}<extra></extra>",
                        )
                    ]
                )
                fig.update_layout(
                    showlegend=False,
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    margin=dict(t=10, b=10, l=10, r=10),
                    height=330,
                    annotations=[
                        dict(
                            text=f"<b>{total_flagged:,}</b><br><span style='font-size:14px;color:#94A3B8;'>Events</span>",
                            x=0.5,
                            y=0.5,
                            font=dict(size=36, color="#F8FAFC"),
                            showarrow=False,
                        )
                    ],
                )

                donut_col, legend_col = st.columns([1.3, 1.0], vertical_alignment="center")
                with donut_col:
                    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

                with legend_col:
                    inv_p = round(inv_c / total_flagged * 100, 1)
                    rev_p = round(rev_c / total_flagged * 100, 1)
                    err_p = round(err_c / total_flagged * 100, 1)
                    st.markdown(
                        f"""
                        <div>
                            <div class="stat-row">
                                <div class="stat-label"><span class="dot" style="background:#FF6B6B; color:#FF6B6B;"></span>Invalid</div>
                                <div class="stat-nums">
                                    <div class="stat-count">{inv_c:,}</div>
                                    <div class="stat-pct">{inv_p}%</div>
                                </div>
                            </div>
                            <div class="stat-row">
                                <div class="stat-label"><span class="dot" style="background:#FACC15; color:#FACC15;"></span>Needs Review</div>
                                <div class="stat-nums">
                                    <div class="stat-count">{rev_c:,}</div>
                                    <div class="stat-pct">{rev_p}%</div>
                                </div>
                            </div>
                            <div class="stat-row">
                                <div class="stat-label"><span class="dot" style="background:#A855F7; color:#A855F7;"></span>Error</div>
                                <div class="stat-nums">
                                    <div class="stat-count">{err_c:,}</div>
                                    <div class="stat-pct">{err_p}%</div>
                                </div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
        else:
            display_cols = ["file_name", "file_type", "status", "issues_found", "processed_at"]
            st.dataframe(
                flagged_df[display_cols],
                width="stretch",
                height=340,
                hide_index=True,
            )

        st.markdown("<hr style='border-color:rgba(56,189,248,0.16); margin: 12px 0;'>", unsafe_allow_html=True)

        f_left, f_right = st.columns([2.2, 1.0], vertical_alignment="center")
        with f_left:
            st.markdown(
                "<span style='color:#94A3B8; font-size:0.85rem;'>🗄️ Source: dbo.InvoiceAuditLog</span>",
                unsafe_allow_html=True,
            )
        with f_right:
            csv_bytes = flagged_df.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                label="⬇️ Export CSV",
                data=csv_bytes,
                file_name="flagged_invoices_export.csv",
                mime="text/csv",
                width="stretch",
            )