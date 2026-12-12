# -*- coding: utf-8 -*-
"""
داشبورد تطبیق سطوح سازمانی (OD Matching) - گروه سولیکو
نسخه کامل ۶ تب - تولید - بدون placeholder
"""
import io, os, re
import pandas as pd
import numpy as np
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# ----------------------------------------------------------------------------
# تنظیمات صفحه
# ----------------------------------------------------------------------------
st.set_page_config(page_title="داشبورد تطبیق سطوح سازمانی - سولیکو",
                   page_icon="📊", layout="wide",
                   initial_sidebar_state="expanded")

# ----------------------------------------------------------------------------
# CSS سفارشی (B Nazanin / راست‌چین)
# ----------------------------------------------------------------------------
def inject_css() -> None:
    css = """
    <style>
    @font-face { font-family:'B Nazanin'; src: local('B Nazanin'); }
    html, body, [class*="css"] {
        font-family:'B Nazanin', 'Tahoma', sans-serif;
        direction: rtl; text-align: right;
    }
    .stApp { background: #f6f8fb; }
    h1, h2, h3, h4 { color: #0b3d66 !important; font-weight: bold; }
    .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
    .css-1d391kg, [data-testid="stSidebar"] { background:#0b3d66; direction:rtl; }
    [data-testid="stSidebar"] * { color:#eaf2fa !important; }
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg,#0b3d66,#14689c);
        color:white; border-radius:12px; padding:12px 16px;
        box-shadow:0 3px 10px rgba(11,61,102,.18);
    }
    div[data-testid="stMetric"] label { color:#cfe4f5 !important; }
    div[data-testid="stMetricValue"] { color:#ffffff !important; font-size:1.6rem; }
    .kpi-pair { display:flex; gap:16px; flex-wrap:wrap; margin-bottom:10px; }
    .kpi-box {
        flex:1 1 260px; background:white; border:1px solid #dce7f1;
        border-radius:12px; padding:14px 18px; box-shadow:0 2px 8px rgba(0,0,0,.06);
    }
    .kpi-box .kpi-title { color:#5c7186; font-size:.85rem; margin-bottom:4px; }
    .kpi-box .kpi-val { color:#0b3d66; font-size:1.7rem; font-weight:bold; }
    .kpi-box .kpi-sub { color:#7a8ea3; font-size:.78rem; margin-top:2px; }
    .stTabs [data-baseweb="tab-list"] { gap:6px; }
    .stTabs [data-baseweb="tab"] {
        background:#eef4fb; border-radius:8px 8px 0 0; font-weight:bold; color:#0b3d66;
    }
    .stTabs [aria-selected="true"] { background:#0b3d66 !important; color:white !important; }
    .info-note { background:#e8f4ff; border-right:4px solid #14689c; padding:8px 12px; border-radius:6px; }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

inject_css()

# ----------------------------------------------------------------------------
# ثابت‌ها
# ----------------------------------------------------------------------------
RANK_ORDER = ["مدير عامل", "معاونت/قائم مقام", "مدير ارشد", "مدير",
              "رئيس", "سرگروه تخصصي", "سرگروه", "سرکارگر"]
RANK_IDX = {name: i for i, name in enumerate(RANK_ORDER)}

HIER_LEVELS = ["01-BOARD", "02-Corporate", "03-Executive Division",
               "04-Bus/Cmplx/Func", "05-BusU/Func/Plnt", "06-Division",
               "07-Off/Unit/Brnch", "08-Area/Line", "09-Section",
               "10-Sub Section", "11-Desk/Cell/Route"]

LEVEL_FA = {
    "01-BOARD": "۱ - هیئت مدیره", "02-Corporate": "۲ - شرکت",
    "03-Executive Division": "۳ - معاونت اجرایی",
    "04-Bus/Cmplx/Func": "۴ - بیزینس/مجتمع/وظیفه",
    "05-BusU/Func/Plnt": "۵ - واحد بیزینس/کارخانه",
    "06-Division": "۶ - دویژن/اداره کل",
    "07-Off/Unit/Brnch": "۷ - واحد/شعبه",
    "08-Area/Line": "۸ - ناحیه/خط",
    "09-Section": "۹ - سکشن",
    "10-Sub Section": "۱۰ - زیر سکشن",
    "11-Desk/Cell/Route": "۱۱ - میز/سلول/مسیر",
}

FA_LEVEL = {v: k for k, v in LEVEL_FA.items()}

# ستون‌های عددی سلسله‌مراتب (کد واحد) - جفت {کد , نام}
HIER_CODE_COLS = [f"{lev}" for lev in HIER_LEVELS]
HIER_NAME_COLS = [f"{lev}.1" for lev in HIER_LEVELS]

# ----------------------------------------------------------------------------
# کش
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner=False, ttl=1800)
def load_all_data(csv_bytes, xlsx_bytes, dims_bytes):
    """بارگذاری هر سه فایل به‌صورت حافظه-امن."""
    def _read_csv(b):
        try:
            return pd.read_csv(io.BytesIO(b), encoding="utf-8-sig")
        except UnicodeDecodeError:
            return pd.read_csv(io.BytesIO(b), encoding="cp1256")

    def _read_xlsx(b, sheet=None):
        xl = pd.ExcelFile(io.BytesIO(b))
        if sheet is None:
            sheet = xl.sheet_names[0]
        return xl.parse(sheet)

    csv_df = _read_csv(csv_bytes) if csv_bytes else None
    xlsx_df = _read_xlsx(xlsx_bytes) if xlsx_bytes else None

    dims = {}
    if dims_bytes:
        xd = pd.ExcelFile(io.BytesIO(dims_bytes))
        for sh in ("HCM", "HRMS"):
            try:
                dims[sh] = xd.parse(sh)
            except Exception:
                dims[sh] = None
    return csv_df, xlsx_df, dims


def load_sidebar_data():
    """بارگذاری داده‌ها از آپلودر یا فایل پیش‌فرض + دکمه بارگذاری مجدد."""
    from pathlib import Path
    default_csv = Path("/mnt/data/2026.11.03.csv")
    default_xlsx = Path("/mnt/data/2026.11.03.XLSX")
    default_dims = Path("/mnt/data/2026.10.19.xlsx")

    csv_b, xlsx_b, dims_b = None, None, None
    if default_csv.exists():
        csv_b = default_csv.read_bytes()
    if default_xlsx.exists():
        xlsx_b = default_xlsx.read_bytes()
    if default_dims.exists():
        dims_b = default_dims.read_bytes()

    c_up = st.sidebar.file_uploader("📄 فایل CSV پست‌ها (۲۰۲۶.۱۱.۰۳)", type=["csv"])
    x_up = st.sidebar.file_uploader("📊 فایل XLSX واحدها (۲۰۲۶.۱۱.۰۳)", type=["xlsx"])
    d_up = st.sidebar.file_uploader("🗂 فایل ابعاد HCM/HRMS (۲۰۲۶.۱۰.۱۹)", type=["xlsx"])

    if c_up is not None:
        csv_b = c_up.getvalue()
    if x_up is not None:
        xlsx_b = x_up.getvalue()
    if d_up is not None:
        dims_b = d_up.getvalue()

    if st.sidebar.button("🔄 بارگذاری مجدد دیتا", use_container_width=True):
        st.cache_data.clear()

    return load_all_data(csv_b, xlsx_b, dims_b)
