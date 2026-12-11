# -*- coding: utf-8 -*-
"""
توسعه سازمان (OD) - گروه سولیکو
"""
import io
import base64
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ----------------- تنظیمات پایه صفحه -----------------
st.set_page_config(
    page_title="توسعه سازمان (OD) - گروه سولیکو",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------- تابع بارگذاری فونت محلی به Base64 -----------------
def get_font_css(font_path="B Nazanin.TTF"):
    try:
        with open(font_path, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        return f"""
        @font-face {{
            font-family: 'BNazaninCustom';
            src: url(data:font/truetype;charset=utf-8;base64,{data}) format('truetype');
            font-weight: normal;
            font-style: normal;
        }}
        """
    except Exception:
        return ""

font_face_rule = get_font_css("B Nazanin.TTF") or get_font_css("static/B-Nazanin.ttf")

# ----------------- استایل RTL و رنگ‌های برند سولیکو -----------------
SOLICO_NAVY = "#0B2545"
SOLICO_BLUE = "#133A6B"
SOLICO_LIGHT = "#3B82F6"
SOLICO_RED = "#DC2626"

st.markdown(f"""
<style>
{font_face_rule}
html, body, [class*="css"], .stApp, div, span, p, h1, h2, h3, h4, h5, h6, input, select, button {{
    font-family: 'BNazaninCustom', 'B Nazanin', 'Vazirmatn', Tahoma, sans-serif !important;
    direction: rtl !important;
    text-align: right !important;
}}
section[data-testid="stSidebar"] {{
    direction: rtl !important;
    text-align: right !important;
    background-color: #F4F6F9;
    border-left: 2px solid #E2E8F0;
}}
/* کارت‌های شاخص کلیدی KPI */
.kpi-card {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-right: 5px solid {SOLICO_BLUE};
    border-radius: 8px;
    padding: 18px 20px;
    box-shadow: 0 2px 6px rgba(11, 37, 69, 0.06);
}}
.kpi-title {{
    font-size: 16px;
    color: #475569;
    margin-bottom: 6px;
}}
.kpi-value {{
    font-size: 30px;
    font-weight: bold;
    color: {SOLICO_NAVY};
}}
.kpi-sub {{
    font-size: 15px;
    font-weight: normal;
    margin-right: 6px;
}}
.main-header {{
    background: linear-gradient(90deg, {SOLICO_NAVY} 0%, {SOLICO_BLUE} 100%);
    color: #FFFFFF !important;
    padding: 18px 24px;
    border-radius: 10px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}}
.main-header h2 {{
    color: #FFFFFF !important;
    margin: 0;
    font-size: 26px;
}}
</style>
""", unsafe_allow_html=True)

# ----------------- هدر اصلی صفحه -----------------
st.markdown("""
<div class="main-header">
    <h2>توسعه سازمان (OD) - گروه سولیکو</h2>
    <span style="font-size:15px; color:#CBD5E1 !important;">داشبورد تحلیل ساختار و حیطه نظارت</span>
</div>
""", unsafe_allow_html=True)

# ----------------- سایدبار: آپلود داده‌ها -----------------
with st.sidebar:
    # نمایش لوگو در صورت وجود فایل آن در ریپازیتوری
    try:
        st.image("solico_group_logo.png", width=150)
    except Exception:
        st.markdown(f"<h3 style='color:{SOLICO_NAVY}; text-align:center;'>SOLICO GROUP</h3>", unsafe_allow_html=True)
    
    st.markdown("---")
    st.markdown("### ۱. بارگذاری فایل‌های داده")
    
    m01_file = st.file_uploader("فایل تفصیلی پست‌ها و پرسنل (M01 - CSV یا Excel)", type=["csv", "xlsx", "xls"], key="m01")
    org_file = st.file_uploader("فایل خلاصه واحدهای سازمانی (اختیاری - Excel)", type=["xlsx", "xls"], key="org")
    dim_file = st.file_uploader("فایل نگاشت ابعاد سازمانی Dim 1-3 (اختیاری - Excel)", type=["xlsx", "xls"], key="dim")
    std_file = st.file_uploader("جدول استاندارد حیطه نظارت (اختیاری - CSV)", type=["csv"], key="std")

# ----------------- توابع خواندن و پردازش -----------------
@st.cache_data(show_spinner="در حال بارگذاری و پردازش داده‌ها...")
def read_uploaded_file(file):
    if file.name.lower().endswith(".csv"):
        try:
            return pd.read_csv(file, low_memory=False, encoding="utf-8-sig")
        except Exception:
            file.seek(0)
            return pd.read_csv(file, low_memory=False, encoding="latin1")
    else:
        return pd.read_excel(file)

if m01_file is None:
    st.info("برای مشاهده گزارش، لطفاً از منوی سمت راست، **فایل تفصیلی پست‌ها (2026.11.03.csv)** را بارگذاری کنید.")
    st.stop()

# خواندن فایل اصلی
df = read_uploaded_file(m01_file)
df.columns = [str(c).strip() for c in df.columns]

# اعمال دقیق قاعده پست خالی: منحصراً Personnel No. == 0
if "Personnel No." not in df.columns:
    st.error("ستون `Personnel No.` در فایل بارگذاری‌شده یافت نشد.")
    st.stop()

pers_num = pd.to_numeric(df["Personnel No."].astype(str).str.strip(), errors="coerce")
df["Is_Vacant"] = pers_num == 0
df["Is_Unknown"] = pers_num.isna()

# اتصال به فایل ابعاد (Dim 1, Dim 2, Dim 3) در صورت آپلود
dim_cols_available = []
if dim_file is not None:
    try:
        xl = pd.ExcelFile(dim_file)
        sheet_name = "HCM" if "HCM" in xl.sheet_names else xl.sheet_names[0]
        df_dim = pd.read_excel(dim_file, sheet_name=sheet_name)
        df_dim.columns = [str(c).strip() for c in df_dim.columns]
        if "Org.Unit" in df_dim.columns and "Org.Unit" in df.columns:
            df["Org.Unit_key"] = df["Org.Unit"].astype(str).str.strip()
            df_dim["Org.Unit_key"] = df_dim["Org.Unit"].astype(str).str.strip()
            target_dims = [c for c in ["Dim 1", "Dim 2", "Dim 3"] if c in df_dim.columns]
            if target_dims:
                df_dim_clean = df_dim[["Org.Unit_key"] + target_dims].drop_duplicates(subset=["Org.Unit_key"])
                df = df.merge(df_dim_clean, on="Org.Unit_key", how="left")
                dim_cols_available = target_dims
    except Exception as e:
        st.sidebar.warning(f"خطا در اتصال فایل ابعاد: {e}")

# اتصال به لایه و واحد بالاتر از فایل خلاصه واحدها در صورت آپلود
if org_file is not None:
    try:
        df_org = read_uploaded_file(org_file)
        df_org.columns = [str(c).strip() for c in df_org.columns]
        org_key_col = "Organizational unit" if "Organizational unit" in df_org.columns else ("Org.Unit" if "Org.Unit" in df_org.columns else None)
        if org_key_col and "Org.Unit" in df.columns:
            df["Org.Unit_key"] = df["Org.Unit"].astype(str).str.strip()
            df_org["Org.Unit_key"] = df_org[org_key_col].astype(str).str.strip()
            extra_cols = [c for c in ["Org. Unit Layer", "Higher Org.Unit"] if c in df_org.columns and c not in df.columns]
            if extra_cols:
                df = df.merge(df_org[["Org.Unit_key"] + extra_cols].drop_duplicates(subset=["Org.Unit_key"]), on="Org.Unit_key", how="left")
    except Exception:
        pass

# ----------------- سایدبار: فیلترهای دائم و آبشاری -----------------
filtered_df = df.copy()

with st.sidebar:
    st.markdown("---")
    st.markdown("### ۲. فیلترهای سازمانی")
    
    # فیلترهای آبشاری Dim 1 تا Dim 3
    for d_col in dim_cols_available:
        vals = ["همه"] + sorted(filtered_df[d_col].dropna().astype(str).unique().tolist())
        sel = st.selectbox(f"{d_col}:", vals, key=f"f_{d_col}")
        if sel != "همه":
            filtered_df = filtered_df[filtered_df[d_col].astype(str) == sel]

    # فیلتر ترکیبی کد و نام واحد سازمانی
    if "Org.Unit" in filtered_df.columns:
        org_txt = filtered_df["Org.Unit Text"].astype(str) if "Org.Unit Text" in filtered_df.columns else ""
        filtered_df["Org_Display"] = filtered_df["Org.Unit"].astype(str) + " - " + org_txt
        org_opts = ["همه واحدها"] + sorted(filtered_df["Org_Display"].dropna().unique().tolist())
        sel_org = st.selectbox("کد و عنوان واحد سازمانی:", org_opts)
        if sel_org != "همه واحدها":
            filtered_df = filtered_df[filtered_df["Org_Display"] == sel_org]

    # فیلتر لایه سازمانی
    if "Org. Unit Layer" in filtered_df.columns:
        layer_opts = ["همه لایه‌ها"] + sorted(filtered_df["Org. Unit Layer"].dropna().astype(str).unique().tolist())
        sel_layer = st.selectbox("لایه سازمانی:", layer_opts)
        if sel_layer != "همه لایه‌ها":
            filtered_df = filtered_df[filtered_df["Org. Unit Layer"].astype(str) == sel_layer]

    # فیلتر سطح پست
    if "Position Level" in filtered_df.columns:
        lvl_opts = ["همه سطوح"] + sorted(filtered_df["Position Level"].dropna().astype(str).unique().tolist())
        sel_lvl = st.selectbox("سطح پست (Position Level):", lvl_opts)
        if sel_lvl != "همه سطوح":
            filtered_df = filtered_df[filtered_df["Position Level"].astype(str) == sel_lvl]

# یکتاسازی در سطح پست (Unique Position Grain)
pos_df = filtered_df.drop_duplicates(subset=["Position"]) if "Position" in filtered_df.columns else filtered_df

# ----------------- محاسبات و نمایش ردیف KPI -----------------
total_pos = len(pos_df)
vacant_pos = int(pos_df["Is_Vacant"].sum())
occupied_pos = total_pos - vacant_pos - int(pos_df["Is_Unknown"].sum())
vac_rate = (vacant_pos / total_pos * 100) if total_pos > 0 else 0

span_col = "Higher Org.Unit" if "Higher Org.Unit" in pos_df.columns else "Org.Unit"
avg_span = pos_df.groupby(span_col)["Position"].count().mean() if span_col in pos_df.columns and total_pos > 0 else 0

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(f'<div class="kpi-card"><div class="kpi-title">کل پست‌های سازمانی</div><div class="kpi-value">{total_pos:,}</div></div>', unsafe_allow_html=True)
with k2:
    st.markdown(f'<div class="kpi-card"><div class="kpi-title">پست‌های متصدی‌دار</div><div class="kpi-value">{occupied_pos:,}</div></div>', unsafe_allow_html=True)
with k3:
    st.markdown(f'<div class="kpi-card" style="border-right-color:{SOLICO_RED};"><div class="kpi-title">پست‌های بلاتصدی (خالی)</div><div class="kpi-value">{vacant_pos:,}<span class="kpi-sub" style="color:{SOLICO_RED};">({vac_rate:.1f}%)</span></div></div>', unsafe_allow_html=True)
with k4:
    st.markdown(f'<div class="kpi-card" style="border-right-color:{SOLICO_LIGHT};"><div class="kpi-title">میانگین حیطه نظارت</div><div class="kpi-value">{avg_span:.1f}</div></div>', unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ----------------- نمودارهای اصلی -----------------
c1, c2 = st.columns(2)

with c1:
    if "Position Level" in pos_df.columns:
        st.markdown("#### وضعیت تصدی و بلاتصدی بر حسب سطح پست")
        lvl_agg = pos_df.groupby(pos_df["Position Level"].astype(str)).agg(
            متصدی=("Is_Vacant", lambda x: (~x).sum()),
            خالی=("Is_Vacant", "sum")
        ).reset_index().sort_values(by="متصدی", ascending=False)

        fig1 = go.Figure(data=[
            go.Bar(name="متصدی‌دار", x=lvl_agg["Position Level"], y=lvl_agg["متصدی"], marker_color=SOLICO_BLUE),
            go.Bar(name="بلاتصدی", x=lvl_agg["Position Level"], y=lvl_agg["خالی"], marker_color=SOLICO_RED),
        ])
        fig1.update_layout(
            barmode="stack",
            font=dict(family="BNazaninCustom, B Nazanin, Tahoma", size=14),
            height=380,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=15, r=15, t=40, b=20),
            xaxis_title="سطح پست",
            yaxis_title="تعداد پست"
        )
        st.plotly_chart(fig1, use_container_width=True)

with c2:
    if "Org.Unit Text" in pos_df.columns:
        st.markdown("#### ۱۰ واحد با بیشترین پست بلاتصدی")
        top_vac = pos_df[pos_df["Is_Vacant"]].groupby("Org.Unit Text")["Position"].count().nlargest(10).reset_index()
        top_vac = top_vac.sort_values(by="Position", ascending=True)
        fig2 = px.bar(
            top_vac,
            x="Position",
            y="Org.Unit Text",
            orientation="h",
            color_discrete_sequence=[SOLICO_NAVY],
            text="Position"
        )
        fig2.update_layout(
            font=dict(family="BNazaninCustom, B Nazanin, Tahoma", size=14),
            height=380,
            margin=dict(l=15, r=15, t=40, b=20),
            xaxis_title="تعداد پست خالی",
            yaxis_title=""
        )
        st.plotly_chart(fig2, use_container_width=True)

# ----------------- تحلیل حیطه نظارت -----------------
st.markdown("---")
st.markdown("#### تحلیل حیطه نظارت واحدها")

if "Org.Unit" in pos_df.columns:
    span_tbl = pos_df.groupby(["Org.Unit", "Org.Unit Text"] if "Org.Unit Text" in pos_df.columns else ["Org.Unit"]).agg(
        کل_پست=("Position", "count"),
        بلاتصدی=("Is_Vacant", "sum")
    ).reset_index()
    span_tbl["متصدی"] = span_tbl["کل_پست"] - span_tbl["بلاتصدی"]
    span_tbl = span_tbl.sort_values(by="کل_پست", ascending=False)

    tab1, tab2 = st.tabs(["فهرست حیطه نظارت واحدها", "خروجی اکسل / جزئیات پست‌ها"])
    with tab1:
        st.dataframe(span_tbl, use_container_width=True, height=340)
    with tab2:
        show_cols = [c for c in ["Org.Unit", "Org.Unit Text", "Position", "Position Text", "Position Level", "Is_Vacant"] + dim_cols_available if c in pos_df.columns]
        st.dataframe(pos_df[show_cols].rename(columns={"Is_Vacant": "بلاتصدی"}), use_container_width=True, height=340)
        csv_bytes = pos_df[show_cols].to_csv(index=False).encode("utf-8-sig")
        st.download_button("دانلود خروجی فیلترشده (CSV)", data=csv_bytes, file_name="solico_od_export.csv", mime="text/csv")
