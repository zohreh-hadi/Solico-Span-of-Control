# -*- coding: utf-8 -*-
"""
داشبورد توسعه سازمان (OD) - گروه سولیکو
پیاده‌سازی دقیق منطق DAX و نسبت‌های فرماندهی (Command Ratios) و ساختار سلسله‌مراتبی
"""
import io
import base64
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ----------------- تنظیمات پایه استریم‌لیت -----------------
st.set_page_config(
    page_title="توسعه سازمان (OD) - گروه سولیکو",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------- بارگذاری فونت محلی B Nazanin به Base64 -----------------
def get_font_css(font_paths=("B Nazanin.TTF", "static/B-Nazanin.ttf", "B-Nazanin.ttf")):
    for path in font_paths:
        try:
            with open(path, "rb") as f:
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
            continue
    return ""

font_css = get_font_css()

# رنگ‌های برند سولیکو
SOLICO_NAVY = "#0B2545"
SOLICO_BLUE = "#133A6B"
SOLICO_LIGHT = "#3B82F6"
SOLICO_TEAL = "#0D9488"
SOLICO_RED = "#DC2626"
SOLICO_GRAY = "#64748B"

st.markdown(f"""
<style>
{font_css}
html, body, [class*="css"], .stApp, div, span, p, h1, h2, h3, h4, h5, h6, input, select, button, label {{
    font-family: 'BNazaninCustom', 'B Nazanin', 'Vazirmatn', Tahoma, sans-serif !important;
    direction: rtl !important;
    text-align: right !important;
}}
section[data-testid="stSidebar"] {{
    direction: rtl !important;
    text-align: right !important;
    background-color: #F8FAFC;
    border-left: 2px solid #E2E8F0;
}}
.kpi-card {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-right: 5px solid {SOLICO_BLUE};
    border-radius: 8px;
    padding: 14px 16px;
    box-shadow: 0 2px 5px rgba(11, 37, 69, 0.05);
    margin-bottom: 12px;
}}
.kpi-title {{
    font-size: 14px;
    color: #475569;
    margin-bottom: 4px;
}}
.kpi-value {{
    font-size: 26px;
    font-weight: bold;
    color: {SOLICO_NAVY};
}}
.kpi-sub {{
    font-size: 14px;
    font-weight: normal;
    margin-right: 6px;
}}
.main-header {{
    background: linear-gradient(90deg, {SOLICO_NAVY} 0%, {SOLICO_BLUE} 100%);
    color: #FFFFFF !important;
    padding: 16px 22px;
    border-radius: 10px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}}
.main-header h2 {{
    color: #FFFFFF !important;
    margin: 0;
    font-size: 24px;
}}
</style>
""", unsafe_allow_html=True)

# ----------------- کدهای پست‌های فرماندهی (دقیقاً بر اساس فرمول شما) -----------------
COMMAND_LEVEL_CODES = {
    "69000035", "69000032", "69000025", "69000030",
    "69000033", "69000028", "69000039", "69000026"
}

# ----------------- سایدبار: آپلود داده‌ها -----------------
with st.sidebar:
    st.markdown(f"<h3 style='color:{SOLICO_NAVY}; text-align:center; margin-bottom:15px;'>SOLICO GROUP | OD</h3>", unsafe_allow_html=True)
    st.markdown("### ۱. بارگذاری فایل‌های مدل")
    m01_file = st.file_uploader("فایل M01 (CSV یا Excel)", type=["csv", "xlsx", "xls"], key="m01_upload")
    org_file = st.file_uploader("فایل واحدهای سازمانی (2026.11.03.XLSX)", type=["xlsx", "xls", "csv"], key="org_upload")
    dim_file = st.file_uploader("فایل نگاشت ابعاد Dim 1-3 (اختیاری)", type=["xlsx", "xls"], key="dim_upload")

@st.cache_data(show_spinner="در حال خواندن فایل‌ها...")
def load_data(file):
    if file.name.lower().endswith(".csv"):
        try:
            return pd.read_csv(file, low_memory=False, encoding="utf-8-sig")
        except Exception:
            file.seek(0)
            return pd.read_csv(file, low_memory=False, encoding="latin1")
    else:
        return pd.read_excel(file)

# بررسی فایل اصلی
if m01_file is None:
    st.info("👈 لطفاً از سایدبار سمت راست، **فایل M01 (2026.11.03.csv)** را بارگذاری کنید.")
    st.stop()

m01_df = load_data(m01_file)
m01_df.columns = [str(c).strip() for c in m01_df.columns]

# اعتبارسنجی قاعده پست خالی و پرسنل فعال
# قاعده قطعی: Vacant منحصراً Personnel No. == 0 است
m01_df["Personnel_Clean"] = m01_df["Personnel No."].astype(str).str.strip().str.replace(".0", "", regex=False)
m01_df["Is_Vacant"] = m01_df["Personnel_Clean"] == "0"
m01_df["Has_Personnel"] = ~m01_df["Is_Vacant"] & (m01_df["Personnel_Clean"] != "") & (m01_df["Personnel_Clean"] != "nan")

# بررسی کدهای رده پست فرماندهی
m01_df["Pos_Lvl_Str"] = m01_df["Position Level"].astype(str).str.strip().str.replace(".0", "", regex=False)
m01_df["Is_Command"] = m01_df["Pos_Lvl_Str"].isin(COMMAND_LEVEL_CODES)
m01_df["Org_Unit_Str"] = m01_df["Org.Unit"].astype(str).str.strip().str.replace(".0", "", regex=False)

# ساختار سلسله‌مراتب واحدها (Hierarchy)
org_tree = {}
org_names = {}

if org_file is not None:
    org_df = load_data(org_file)
    org_df.columns = [str(c).strip() for c in org_df.columns]
    unit_col = "Organizational unit" if "Organizational unit" in org_df.columns else "Org.Unit"
    parent_col = "Higher Org.Unit" if "Higher Org.Unit" in org_df.columns else None
    name_col = "Org Unit Long Text" if "Org Unit Long Text" in org_df.columns else ("Org.Unit Short Text" if "Org.Unit Short Text" in org_df.columns else unit_col)
    
    if unit_col in org_df.columns and parent_col:
        for _, row in org_df.iterrows():
            u = str(row[unit_col]).strip().replace(".0", "")
            p = str(row[parent_col]).strip().replace(".0", "")
            org_names[u] = str(row[name_col]).strip() if pd.notna(row[name_col]) else u
            if p not in org_tree:
                org_tree[p] = []
            org_tree[p].append(u)

# تابع بازگشتی استخراج تمام زیرمجموعه‌ها (معادل PATHCONTAINS در DAX)
def get_all_descendants(parent_unit):
    descendants = {parent_unit}
    stack = [parent_unit]
    while stack:
        curr = stack.pop()
        children = org_tree.get(curr, [])
        for ch in children:
            if ch not in descendants:
                descendants.add(ch)
                stack.append(ch)
    return descendants

# ----------------- فیلترهای سایدبار -----------------
with st.sidebar:
    st.markdown("---")
    st.markdown("### ۲. انتخاب واحد سازمانی")
    
    # ساخت لیست واحدها برای سلکتور
    available_units = sorted(m01_df["Org_Unit_Str"].unique().tolist())
    unit_display_map = {}
    for u in available_units:
        name = org_names.get(u, "")
        if not name:
            match = m01_df[m01_df["Org_Unit_Str"] == u]["Org.Unit Text"].dropna()
            name = match.iloc[0] if len(match) > 0 else ""
        unit_display_map[u] = f"{u} - {name}" if name else u

    selected_unit = st.selectbox(
        "واحد سازمانی مورد نظر (محاسبه کل سلسله‌مراتب):",
        options=["همه واحدهای سازمان"] + available_units,
        format_func=lambda x: "کل سازمان (بدون فیلتر والد)" if x == "همه واحدهای سازمان" else unit_display_map.get(x, x)
    )

# ----------------- اعمال محاسبات DAX -----------------
if selected_unit == "همه واحدهای سازمان":
    scoped_m01 = m01_df
else:
    descendant_units = get_all_descendants(selected_unit)
    scoped_m01 = m01_df[m01_df["Org_Unit_Str"].isin(descendant_units)]

# محاسبات دقیق بر اساس فرمول‌های ارائه‌شده
head_pos_hierarchy = int(scoped_m01["Is_Command"].sum())
total_pos_hierarchy = len(scoped_m01)
non_command_pos_hierarchy = total_pos_hierarchy - head_pos_hierarchy
command_pos_ratio_hierarchy = (head_pos_hierarchy / total_pos_hierarchy * 100) if total_pos_hierarchy > 0 else 0.0

head_pers_hierarchy = int((scoped_m01["Is_Command"] & scoped_m01["Has_Personnel"]).sum())
total_pers_hierarchy = int(scoped_m01["Has_Personnel"].sum())
non_command_pers_hierarchy = total_pers_hierarchy - head_pers_hierarchy
command_pers_ratio_hierarchy = (head_pers_hierarchy / total_pers_hierarchy * 100) if total_pers_hierarchy > 0 else 0.0

# ----------------- رندرر هدر و KPIها -----------------
st.markdown("""
<div class="main-header">
    <h2>توسعه سازمان (OD) - تحلیل نسبت‌های فرماندهی و سلسله‌مراتب</h2>
    <span style="font-size:14px; color:#E2E8F0;">منطق محاسباتی DAX / Power BI</span>
</div>
""", unsafe_allow_html=True)

st.markdown("#### شاخص‌های کلیدی سلسله‌مراتب (Hierarchy KPIs)")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">پست‌های فرماندهی (Head Positions)</div>
        <div class="kpi-value">{head_pos_hierarchy:,}</div>
        <div class="kpi-title" style="margin-top:8px;">غیرفرماندهی: {non_command_pos_hierarchy:,}</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="kpi-card" style="border-right-color:{SOLICO_TEAL};">
        <div class="kpi-title">پرسنل شاغل در فرماندهی (Head Personnel)</div>
        <div class="kpi-value">{head_pers_hierarchy:,}</div>
        <div class="kpi-title" style="margin-top:8px;">پرسنل غیرفرماندهی: {non_command_pers_hierarchy:,}</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="kpi-card" style="border-right-color:{SOLICO_NAVY};">
        <div class="kpi-title">نسبت پست‌های فرماندهی (Position Ratio)</div>
        <div class="kpi-value">{command_pos_ratio_hierarchy:.1f}%</div>
        <div class="kpi-title" style="margin-top:8px;">از مجموع {total_pos_hierarchy:,} کل پست‌ها</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="kpi-card" style="border-right-color:{SOLICO_RED if command_pers_ratio_hierarchy > 20 else SOLICO_LIGHT};">
        <div class="kpi-title">نسبت پرسنل فرماندهی (Personnel Ratio)</div>
        <div class="kpi-value">{command_pers_ratio_hierarchy:.1f}%</div>
        <div class="kpi-title" style="margin-top:8px;">از مجموع {total_pers_hierarchy:,} کل پرسنل فعال</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ----------------- نمودارهای Power BI پیاده‌سازی‌شده -----------------
ch1, ch2 = st.columns(2)

with ch1:
    st.markdown("#### ترکیب پست‌ها و پرسنل (فرماندهی در برابر غیرفرماندهی)")
    fig_donut = go.Figure()
    fig_donut.add_trace(go.Pie(
        labels=["فرماندهی (Command)", "غیرفرماندهی (Non-Command)"],
        values=[head_pos_hierarchy, non_command_pos_hierarchy],
        hole=0.55,
        marker=dict(colors=[SOLICO_BLUE, "#94A3B8"]),
        textinfo="label+percent+value",
        name="پست‌ها"
    ))
    fig_donut.update_layout(
        font=dict(family="BNazaninCustom, Tahoma", size=13),
        height=350,
        margin=dict(l=20, r=20, t=30, b=20),
        legend=dict(orientation="h", y=-0.1)
    )
    st.plotly_chart(fig_donut, use_container_width=True)

with ch2:
    st.markdown("#### تفکیک رده‌های پست در واحد انتخابی")
    lvl_col = "Position Level Text" if "Position Level Text" in scoped_m01.columns else "Pos_Lvl_Str"
    top_lvls = scoped_m01.groupby(lvl_col).agg(
        تعداد_پست=("Org_Unit_Str", "count"),
        تعداد_شاغل=("Has_Personnel", "sum")
    ).reset_index().sort_values(by="تعداد_پست", ascending=True).tail(8)

    fig_bar = go.Figure()
    fig_bar.add_trace(go.Bar(
        y=top_lvls[lvl_col],
        x=top_lvls["تعداد_پست"],
        name="کل پست‌ها",
        orientation="h",
        marker_color=SOLICO_NAVY
    ))
    fig_bar.add_trace(go.Bar(
        y=top_lvls[lvl_col],
        x=top_lvls["تعداد_شاغل"],
        name="پست‌های دارای متصدی",
        orientation="h",
        marker_color=SOLICO_LIGHT
    ))
    fig_bar.update_layout(
        barmode="group",
        font=dict(family="BNazaninCustom, Tahoma", size=13),
        height=350,
        margin=dict(l=20, r=20, t=30, b=20),
        legend=dict(orientation="h", y=-0.1)
    )
    st.plotly_chart(fig_bar, use_container_width=True)

# ----------------- جدول جزئیات واحدها (معادل دقیق Org Unit Summary در DAX) -----------------
st.markdown("---")
st.markdown("#### جدول خلاصه واحدها (Org Unit Summary Table)")

# گروه‌بندی مستقیم داده‌ها بر اساس هر واحد سازمانی
summary_df = scoped_m01.groupby(["Org_Unit_Str", "Org.Unit Text"]).agg(
    Total_Positions=("Org_Unit_Str", "count"),
    Count_of_Head_positions=("Is_Command", "sum"),
    Total_Personnel=("Has_Personnel", "sum"),
    Count_of_Head_Personnel=("Is_Command", lambda x: (x & scoped_m01.loc[x.index, "Has_Personnel"]).sum())
).reset_index()

summary_df["Non-Command Positions"] = summary_df["Total_Positions"] - summary_df["Count_of_Head_positions"]
summary_df["Non-Command Personnel"] = summary_df["Total_Personnel"] - summary_df["Count_of_Head_Personnel"]
summary_df["Command Position Ratio"] = (summary_df["Count_of_Head_positions"] / summary_df["Total_Positions"] * 100).round(1).astype(str) + "%"
summary_df["Command Personnel Ratio"] = np.where(
    summary_df["Total_Personnel"] > 0,
    (summary_df["Count_of_Head_Personnel"] / summary_df["Total_Personnel"] * 100).round(1).astype(str) + "%",
    "-"
)

# تغییر نام برای نمایش شکیل
display_cols = {
    "Org_Unit_Str": "کد واحد",
    "Org.Unit Text": "عنوان واحد سازمانی",
    "Total_Positions": "کل پست‌ها",
    "Count_of_Head_positions": "پست‌های فرماندهی",
    "Non-Command Positions": "پست‌های غیرفرماندهی",
    "Command Position Ratio": "نسبت پست فرماندهی",
    "Total_Personnel": "کل پرسنل شاغل",
    "Count_of_Head_Personnel": "پرسنل فرماندهی",
    "Non-Command Personnel": "پرسنل غیرفرماندهی",
    "Command Personnel Ratio": "نسبت پرسنل فرماندهی"
}

summary_display = summary_df.rename(columns=display_cols).sort_values(by="کل پست‌ها", ascending=False)
st.dataframe(summary_display, use_container_width=True, height=380)

# دکمه دانلود خروجی
csv_data = summary_display.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    label="دانلود جدول خلاصه واحدها (Org Unit Summary CSV)",
    data=csv_data,
    file_name="Org_Unit_Summary_Solico.csv",
    mime="text/csv"
)
