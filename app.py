# -*- coding: utf-8 -*-
"""
داشبورد توسعه سازمان (OD) - گروه سولیکو
محاسبات دقیق DAX: Parent Org Unit, Org Path (PATH/PATHCONTAINS), Org Unit Summary
"""
import base64
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ----------------- تنظیمات صفحه -----------------
st.set_page_config(
    page_title="توسعه سازمان (OD) - گروه سولیکو",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------- بارگذاری فونت استاندارد B Nazanin به صورت Base64 -----------------
def get_font_css():
    for font_path in ["B Nazanin.TTF", "static/B-Nazanin.ttf", "B-Nazanin.ttf"]:
        try:
            with open(font_path, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            return f"""
            @font-face {{
                font-family: 'BNazaninCustom';
                src: url(data:font/truetype;charset=utf-8;base64,{b64}) format('truetype');
                font-weight: normal;
                font-style: normal;
            }}
            """
        except Exception:
            continue
    return ""

font_css = get_font_css()

# رنگ‌های رسمی برند سولیکو
SOLICO_NAVY = "#0B2545"
SOLICO_BLUE = "#133A6B"
SOLICO_LIGHT = "#2563EB"
SOLICO_TEAL = "#0D9488"
SOLICO_RED = "#DC2626"
SIDEBAR_BG = "#EEF2F6"      # رنگ پس‌زمینه متمایز و شیک برای سایدبار
MAIN_BG = "#F8FAFC"

# ----------------- استایل CSS بدون شکستن رفتار استریم‌لیت -----------------
st.markdown(f"""
<style>
{font_css}

/* تنظیم فونت و راست‌به‌چپ برای متن‌ها بدون شکستن آیکون‌ها و انیمیشن‌های سیستم */
html, body, [data-testid="stAppViewContainer"], .stMarkdown, p, span, h1, h2, h3, h4, h5, h6, label, input, select {{
    font-family: 'BNazaninCustom', 'B Nazanin', 'Vazirmatn', Tahoma, sans-serif !important;
    direction: rtl !important;
    text-align: right !important;
}}

/* تفکیک رنگ و استایل بدنه اصلی و سایدبار */
[data-testid="stAppViewContainer"] {{
    background-color: {MAIN_BG};
}}

[data-testid="stSidebar"] {{
    background-color: {SIDEBAR_BG} !important;
    border-left: 2px solid #CBD5E1 !important;
    box-shadow: -2px 0 10px rgba(0,0,0,0.03);
}}

/* اصلاح جهت سایدبار بدون تداخل با دکمه باز و بسته شدن (Collapse Toggle) */
[data-testid="stSidebarContent"] {{
    direction: rtl !important;
    text-align: right !important;
    padding: 1.5rem 1rem !important;
}}

/* راست‌چین کردن لیبل‌های اینپوت و سلکتورها */
.stSelectbox label, .stFileUploader label, .stMultiSelect label {{
    font-weight: bold !important;
    color: {SOLICO_NAVY} !important;
    font-size: 15px !important;
    margin-bottom: 5px !important;
}}

/* کارت‌های KPI شرکتی */
.kpi-card {{
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-right: 5px solid {SOLICO_BLUE};
    border-radius: 8px;
    padding: 14px 18px;
    box-shadow: 0 2px 6px rgba(11, 37, 69, 0.05);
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
    font-size: 13px;
    color: #64748B;
    margin-top: 4px;
}}

/* هدر صفحه */
.main-header {{
    background: linear-gradient(90deg, {SOLICO_NAVY} 0%, {SOLICO_BLUE} 100%);
    color: #FFFFFF !important;
    padding: 16px 24px;
    border-radius: 10px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}}
.main-header h2 {{
    color: #FFFFFF !important;
    margin: 0;
    font-size: 22px;
}}
</style>
""", unsafe_allow_html=True)

# ----------------- کدهای پست‌های فرماندهی بر اساس DAX ارائه‌شده -----------------
COMMAND_LEVEL_CODES = {
    "69000035", "69000032", "69000025", "69000030",
    "69000033", "69000028", "69000039", "69000026"
}

# ----------------- سایدبار: آپلود و فیلترها -----------------
with st.sidebar:
    # هدر برند سایدبار
    st.markdown(f"""
    <div style="background:{SOLICO_NAVY}; padding:12px; border-radius:8px; text-align:center; margin-bottom:15px;">
        <span style="color:#FFFFFF; font-size:18px; font-weight:bold;">گروه سولیکو | SOLICO</span><br>
        <span style="color:#94A3B8; font-size:13px;">توسعه سازمان (OD)</span>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("#### ۱. بارگذاری فایل‌های مدل")
    m01_file = st.file_uploader("فایل M01 (CSV یا Excel)", type=["csv", "xlsx", "xls"], key="m01_file")
    org_file = st.file_uploader("فایل واحدهای سازمانی (Excel)", type=["xlsx", "xls"], key="org_file")
    dim_file = st.file_uploader("فایل ابعاد Dim 1-3 (اختیاری)", type=["xlsx", "xls"], key="dim_file")

@st.cache_data(show_spinner="در حال بارگذاری و تحلیل داده‌ها...")
def load_data(file):
    if file.name.lower().endswith(".csv"):
        try:
            return pd.read_csv(file, low_memory=False, encoding="utf-8-sig")
        except Exception:
            file.seek(0)
            return pd.read_csv(file, low_memory=False, encoding="latin1")
    else:
        return pd.read_excel(file)

if m01_file is None:
    st.info("👈 لطفاً از منوی سمت راست، **فایل تفصیلی M01** را بارگذاری کنید.")
    st.stop()

# خواندن M01
m01 = load_data(m01_file)
m01.columns = [str(c).strip() for c in m01.columns]

# پاکسازی و آماده‌سازی کلیدها
m01["Org.Unit_str"] = m01["Org.Unit"].astype(str).str.strip().str.replace(".0", "", regex=False)
m01["Position Level_str"] = m01["Position Level"].astype(str).str.strip().str.replace(".0", "", regex=False)

# قاعده پست خالی منحصراً Personnel No. == 0
pers_cleaned = m01["Personnel No."].astype(str).str.strip().str.replace(".0", "", regex=False)
m01["Is_Vacant"] = pers_cleaned == "0"
m01["Has_Personnel"] = (pers_cleaned != "0") & (pers_cleaned != "") & (pers_cleaned != "nan")

# پرچم پست فرماندهی
m01["Is_Head"] = m01["Position Level_str"].isin(COMMAND_LEVEL_CODES)

# ----------------- پردازش جدول Organizational Unit و ساخت دقیق DAX PATH -----------------
org_hierarchy = {}
org_names_map = {}
all_units_set = set(m01["Org.Unit_str"].unique())

if org_file is not None:
    org_df = load_data(org_file)
    org_df.columns = [str(c).strip() for c in org_df.columns]
    
    col_u = "Organizational unit" if "Organizational unit" in org_df.columns else "Org.Unit"
    col_p = "Higher Org.Unit" if "Higher Org.Unit" in org_df.columns else None
    col_t = "Org Unit Long Text" if "Org Unit Long Text" in org_df.columns else ("Org.Unit Short Text" if "Org.Unit Short Text" in org_df.columns else col_u)
    
    if col_u in org_df.columns and col_p in org_df.columns:
        # پیاده‌سازی فرمول Parent Org Unit
        # IF('Organizational Unit'[Higher Org.Unit] = 0 || ISBLANK(...), BLANK(), Higher Org.Unit)
        parent_map = {}
        for _, row in org_df.iterrows():
            u = str(row[col_u]).strip().replace(".0", "")
            p_val = row[col_p]
            p_str = str(p_val).strip().replace(".0", "")
            
            if pd.isna(p_val) or p_str in ["0", "", "nan"]:
                parent_map[u] = None
            else:
                parent_map[u] = p_str
            
            org_names_map[u] = str(row[col_t]).strip() if pd.notna(row[col_t]) else u

        # پیاده‌سازی دقیق تابع PATH در DAX
        # Org Path = PATH('Organizational Unit'[Organizational unit], 'Organizational Unit'[Parent Org Unit])
        def build_path(unit):
            path = [unit]
            curr = unit
            visited = {curr}
            while True:
                parent = parent_map.get(curr)
                if not parent or parent in visited:
                    break
                path.append(parent)
                visited.add(parent)
                curr = parent
            return "|".join(reversed(path)) # فرمت استاندارد DAX Path مانند 100|102|105

        path_dict = {u: build_path(u) for u in parent_map.keys()}
        
        # پیاده‌سازی تابع PATHCONTAINS برای استخراج زیرمجموعه‌ها
        # هر واحدی که در Org Path آن، کد SelectedOrg وجود داشته باشد زیرمجموعه آن است
        for parent_cand in parent_map.keys():
            descendants = [u for u, p in path_dict.items() if parent_cand in p.split("|")]
            org_hierarchy[parent_cand] = set(descendants)

# اتصال ابعاد در صورت آپلود
if dim_file is not None:
    try:
        dim_df = load_data(dim_file)
        dim_df.columns = [str(c).strip() for c in dim_df.columns]
        dim_u = "Org.Unit" if "Org.Unit" in dim_df.columns else dim_df.columns[0]
        dim_df["Org.Unit_str"] = dim_df[dim_u].astype(str).str.strip().str.replace(".0", "", regex=False)
        m01 = m01.merge(dim_df.drop_duplicates(subset=["Org.Unit_str"]), on="Org.Unit_str", how="left")
    except Exception:
        pass

# ----------------- انتخاب فیلتر واحد سازمانی در سایدبار -----------------
with st.sidebar:
    st.markdown("---")
    st.markdown("#### ۲. فیلتر سلسله‌مراتب سازمانی")
    
    unit_choices = sorted(list(all_units_set))
    unit_labels = {}
    for u in unit_choices:
        t = org_names_map.get(u, "")
        if not t:
            match = m01[m01["Org.Unit_str"] == u]["Org.Unit Text"].dropna()
            t = match.iloc[0] if len(match) > 0 else ""
        unit_labels[u] = f"{u} - {t}" if t else u

    selected_org = st.selectbox(
        "واحد سازمانی (برای محاسبه نسبت‌های سلسله‌مراتب):",
        options=["کل سازمان"] + unit_choices,
        format_func=lambda x: "کل سازمان (بدون فیلتر والد)" if x == "کل سازمان" else unit_labels.get(x, x)
    )

# ----------------- فیلتر داده‌ها بر اساس PATHCONTAINS -----------------
if selected_org == "کل سازمان":
    scoped_m01 = m01.copy()
else:
    descendant_set = org_hierarchy.get(selected_org, {selected_org})
    scoped_m01 = m01[m01["Org.Unit_str"].isin(descendant_set)].copy()

# ----------------- محاسبات دقیق بر اساس فرمول‌های ارائه‌شده شما -----------------
head_pos_h = int(scoped_m01["Is_Head"].sum())
total_pos_h = len(scoped_m01)
non_command_pos_h = total_pos_h - head_pos_h

# Command Position Ratio - Hierarchy = DIVIDE([Head Positions - Hierarchy], [Head Positions] + [Non-Command Positions], 0)
cmd_pos_ratio_h = (head_pos_h / (head_pos_h + non_command_pos_h) * 100) if (head_pos_h + non_command_pos_h) > 0 else 0.0

head_pers_h = int((scoped_m01["Is_Head"] & scoped_m01["Has_Personnel"]).sum())
total_pers_h = int(scoped_m01["Has_Personnel"].sum())
non_command_pers_h = total_pers_h - head_pers_h

# Command Personnel Ratio - Hierarchy = DIVIDE([Head Personnel - Hierarchy], [Head Personnel] + [Non-Command Personnel], 0)
cmd_pers_ratio_h = (head_pers_h / (head_pers_h + non_command_pers_h) * 100) if (head_pers_h + non_command_pers_h) > 0 else 0.0

# ----------------- نمایش صفحه اصلی -----------------
st.markdown("""
<div class="main-header">
    <div>
        <h2>داشبورد تحلیل ساختار و نسبت‌های فرماندهی (Command Ratios)</h2>
        <span style="font-size:13px; color:#E2E8F0;">پیاده‌سازی متناظر با مدل Power BI و منطق DAX (Path & Hierarchy)</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ردیف KPIها
k1, k2, k3, k4 = st.columns(4)

with k1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">پست‌های فرماندهی (سلسله‌مراتب)</div>
        <div class="kpi-value">{head_pos_h:,}</div>
        <div class="kpi-sub">غیرفرماندهی: {non_command_pos_h:,}</div>
    </div>
    """, unsafe_allow_html=True)

with k2:
    st.markdown(f"""
    <div class="kpi-card" style="border-right-color:{SOLICO_TEAL};">
        <div class="kpi-title">پرسنل فرماندهی (شاغلین فعال)</div>
        <div class="kpi-value">{head_pers_h:,}</div>
        <div class="kpi-sub">پرسنل غیرفرماندهی: {non_command_pers_h:,}</div>
    </div>
    """, unsafe_allow_html=True)

with k3:
    st.markdown(f"""
    <div class="kpi-card" style="border-right-color:{SOLICO_LIGHT};">
        <div class="kpi-title">Command Position Ratio (Hierarchy)</div>
        <div class="kpi-value">{cmd_pos_ratio_h:.1f}%</div>
        <div class="kpi-sub">نسبت پست‌های فرماندهی از کل {total_pos_h:,}</div>
    </div>
    """, unsafe_allow_html=True)

with k4:
    st.markdown(f"""
    <div class="kpi-card" style="border-right-color:{SOLICO_RED if cmd_pers_ratio_h > 20 else SOLICO_NAVY};">
        <div class="kpi-title">Command Personnel Ratio (Hierarchy)</div>
        <div class="kpi-value">{cmd_pers_ratio_h:.1f}%</div>
        <div class="kpi-sub">نسبت شاغلین فرماندهی از کل {total_pers_h:,}</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ----------------- نمودارهای تعاملی -----------------
c1, c2 = st.columns(2)

with c1:
    st.markdown("#### ترکیب ساختار فرماندهی (پست‌ها در برابر شاغلین)")
    fig_comp = go.Figure()
    fig_comp.add_trace(go.Bar(
        name="پست‌های سازمانی",
        x=["فرماندهی (Head)", "غیرفرماندهی (Non-Command)"],
        y=[head_pos_h, non_command_pos_h],
        marker_color=SOLICO_BLUE,
        text=[f"{head_pos_h:,}", f"{non_command_pos_h:,}"],
        textposition="auto"
    ))
    fig_comp.add_trace(go.Bar(
        name="پرسنل شاغل",
        x=["فرماندهی (Head)", "غیرفرماندهی (Non-Command)"],
        y=[head_pers_h, non_command_pers_h],
        marker_color=SOLICO_TEAL,
        text=[f"{head_pers_h:,}", f"{non_command_pers_h:,}"],
        textposition="auto"
    ))
    fig_comp.update_layout(
        barmode="group",
        font=dict(family="BNazaninCustom, Tahoma", size=13),
        height=350,
        margin=dict(l=20, r=20, t=30, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_comp, use_container_width=True)

with c2:
    st.markdown("#### پراکندگی رده‌های شغلی فرماندهی")
    cmd_levels = scoped_m01[scoped_m01["Is_Head"]]
    lvl_name_col = "Position Level Text" if "Position Level Text" in cmd_levels.columns else "Position Level_str"
    cmd_dist = cmd_levels.groupby(lvl_name_col).agg(
        پست_خالی=("Is_Vacant", "sum"),
        پست_شاغل=("Has_Personnel", "sum")
    ).reset_index().sort_values(by="پست_شاغل", ascending=True)

    fig_levels = go.Figure()
    fig_levels.add_trace(go.Bar(
        y=cmd_dist[lvl_name_col],
        x=cmd_dist["پست_شاغل"],
        name="دارای متصدی",
        orientation="h",
        marker_color=SOLICO_NAVY
    ))
    fig_levels.add_trace(go.Bar(
        y=cmd_dist[lvl_name_col],
        x=cmd_dist["پست_خالی"],
        name="بلاتصدی (خالی)",
        orientation="h",
        marker_color=SOLICO_RED
    ))
    fig_levels.update_layout(
        barmode="stack",
        font=dict(family="BNazaninCustom, Tahoma", size=13),
        height=350,
        margin=dict(l=20, r=20, t=30, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_levels, use_container_width=True)

# ----------------- جدول Org Unit Summary -----------------
st.markdown("---")
st.markdown("#### جدول تجمیعی واحدها (Org Unit Summary)")

# محاسبه ستون‌ها بر مبنای جدول DAX ارائه‌شده
unit_summary = scoped_m01.groupby(["Org.Unit_str", "Org.Unit Text"]).agg(
    Total_Pos=("Org.Unit_str", "count"),
    Count_Head_Pos=("Is_Head", "sum"),
    Total_Pers=("Has_Personnel", "sum"),
    Count_Head_Pers=("Is_Head", lambda s: (s & scoped_m01.loc[s.index, "Has_Personnel"]).sum())
).reset_index()

unit_summary["Non_Command_Pos"] = unit_summary["Total_Pos"] - unit_summary["Count_Head_Pos"]
unit_summary["Non_Command_Pers"] = unit_summary["Total_Pers"] - unit_summary["Count_Head_Pers"]

unit_summary["Command_Pos_Ratio"] = (unit_summary["Count_Head_Pos"] / unit_summary["Total_Pos"] * 100).round(1).astype(str) + "%"
unit_summary["Command_Pers_Ratio"] = np.where(
    unit_summary["Total_Pers"] > 0,
    (unit_summary["Count_Head_Pers"] / unit_summary["Total_Pers"] * 100).round(1).astype(str) + "%",
    "-"
)

display_table = unit_summary.rename(columns={
    "Org.Unit_str": "کد واحد",
    "Org.Unit Text": "عنوان واحد سازمانی",
    "Total_Pos": "کل پست‌ها",
    "Count_Head_Pos": "پست فرماندهی",
    "Non_Command_Pos": "پست غیرفرماندهی",
    "Command_Pos_Ratio": "نسبت پست فرماندهی",
    "Total_Pers": "کل شاغلین",
    "Count_Head_Pers": "شاغل فرماندهی",
    "Non_Command_Pers": "شاغل غیرفرماندهی",
    "Command_Pers_Ratio": "نسبت شاغل فرماندهی"
}).sort_values(by="کل پست‌ها", ascending=False)

st.dataframe(display_table, use_container_width=True, height=360)

# دکمه خروجی اکسل/CSV
csv_buf = display_table.to_csv(index=False).encode("utf-8-sig")
st.download_button(
    "📥 دانلود گزارش تجمیعی واحدها (CSV)",
    data=csv_buf,
    file_name="Org_Unit_Summary_Report.csv",
    mime="text/csv"
)
