# -*- coding: utf-8 -*-
"""
توسعه سازمان (OD) - گروه سولیکو
پیاده‌سازی یکپارچه DAX و Power Query:
- فیلترهای آبشاری Dim 1 / Dim 2 / Dim 3
- ردیابی بازگشتی Head Position و Final Head
- محاسبات دقیق حیطه نظارت بر اساس Employee و Position
- شاخص‌های میانه (Median Span) و سنجش وضعیت استاندارد (Span Status)
"""
import base64
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="توسعه سازمان (OD) - گروه سولیکو",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------- بارگذاری فونت محلی B Nazanin -----------------
def get_font_css():
    for p in ["B Nazanin.TTF", "static/B-Nazanin.ttf", "B-Nazanin.ttf"]:
        try:
            with open(p, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            return f"""
            @font-face {{
                font-family: 'BNazaninCustom';
                src: url(data:font/truetype;charset=utf-8;base64,{b64}) format('truetype');
            }}
            """
        except Exception:
            continue
    return ""

font_css = get_font_css()

SOLICO_NAVY = "#0B2545"
SOLICO_BLUE = "#133A6B"
SOLICO_LIGHT = "#2563EB"
SOLICO_TEAL = "#0D9488"
SOLICO_RED = "#DC2626"
SIDEBAR_BG = "#EEF2F6"
MAIN_BG = "#F8FAFC"

st.markdown(f"""
<style>
{font_css}
html, body, [data-testid="stAppViewContainer"], .stMarkdown, p, span, h1, h2, h3, h4, h5, h6, label, input, select {{
    font-family: 'BNazaninCustom', 'B Nazanin', 'Vazirmatn', Tahoma, sans-serif !important;
    direction: rtl !important;
    text-align: right !important;
}}
[data-testid="stAppViewContainer"] {{
    background-color: {MAIN_BG};
}}
[data-testid="stSidebar"] {{
    background-color: {SIDEBAR_BG} !important;
    border-left: 2px solid #CBD5E1 !important;
}}
[data-testid="stSidebarContent"] {{
    direction: rtl !important;
    text-align: right !important;
    padding: 1.5rem 1rem !important;
}}
.stSelectbox label, .stFileUploader label {{
    font-weight: bold !important;
    color: {SOLICO_NAVY} !important;
    font-size: 14px !important;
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
    font-size: 13px;
    color: #475569;
    margin-bottom: 4px;
}}
.kpi-value {{
    font-size: 24px;
    font-weight: bold;
    color: {SOLICO_NAVY};
}}
.kpi-sub {{
    font-size: 12px;
    color: #64748B;
    margin-top: 4px;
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
    font-size: 22px;
}}
</style>
""", unsafe_allow_html=True)

COMMAND_LEVEL_CODES = {
    "69000035", "69000032", "69000025", "69000030",
    "69000033", "69000028", "69000039", "69000026"
}

# ----------------- سایدبار -----------------
with st.sidebar:
    st.markdown(f"""
    <div style="background:{SOLICO_NAVY}; padding:10px; border-radius:8px; text-align:center; margin-bottom:12px;">
        <span style="color:#FFFFFF; font-size:16px; font-weight:bold;">گروه سولیکو | SOLICO</span><br>
        <span style="color:#94A3B8; font-size:12px;">توسعه سازمان (OD)</span>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("#### ۱. بارگذاری فایل‌های مدل")
    m01_file = st.file_uploader("فایل تفصیلی M01 (CSV یا Excel)", type=["csv", "xlsx", "xls"], key="m01_u")
    org_file = st.file_uploader("فایل واحدهای سازمانی (Excel)", type=["xlsx", "xls"], key="org_u")
    dim_file = st.file_uploader("فایل ابعاد Dim 1-3 (Excel)", type=["xlsx", "xls"], key="dim_u")
    std_file = st.file_uploader("فایل استاندارد حیطه نظارت (اختیاری)", type=["xlsx", "xls", "csv"], key="std_u")

@st.cache_data(show_spinner="در حال بارگذاری داده‌ها...")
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
    st.info("👈 لطفاً از سایدبار سمت راست، **فایل تفصیلی M01** را بارگذاری کنید.")
    st.stop()

m01 = load_data(m01_file)
m01.columns = [str(c).strip() for c in m01.columns]

# پاکسازی کلیدها
m01["Org.Unit_str"] = m01["Org.Unit"].astype(str).str.strip().str.replace(".0", "", regex=False)
m01["Position_str"] = m01["Position"].astype(str).str.strip().str.replace(".0", "", regex=False)
m01["Position Level_str"] = m01["Position Level"].astype(str).str.strip().str.replace(".0", "", regex=False)

# قاعده قطعی پست خالی: Personnel No. == 0
pers_clean = m01["Personnel No."].astype(str).str.strip().str.replace(".0", "", regex=False)
m01["Is_Vacant"] = pers_clean == "0"
m01["Has_Personnel"] = (pers_clean != "0") & (pers_clean != "") & (pers_clean != "nan")
m01["Personnel_No_str"] = pers_clean
m01["Is_Command"] = m01["Position Level_str"].isin(COMMAND_LEVEL_CODES)

# ----------------- بارگذاری و پردازش ساختار سازمانی -----------------
org_data = {}
parent_map = {}
org_names_map = {}
pos_occupied_map = {}
pos_count_map = {}
head_pos_map = {}

if org_file is not None:
    org_df = load_data(org_file)
    org_df.columns = [str(c).strip() for c in org_df.columns]
    
    col_u = "Organizational unit" if "Organizational unit" in org_df.columns else "Org.Unit"
    col_p = "Higher Org.Unit" if "Higher Org.Unit" in org_df.columns else None
    col_t = "Org Unit Long Text" if "Org Unit Long Text" in org_df.columns else ("Org.Unit Short Text" if "Org.Unit Short Text" in org_df.columns else col_u)
    col_head = "Head Position" if "Head Position" in org_df.columns else None

    for _, row in org_df.iterrows():
        u = str(row[col_u]).strip().replace(".0", "")
        p_val = row[col_p] if col_p else None
        p_str = str(p_val).strip().replace(".0", "") if pd.notna(p_val) else ""
        parent_map[u] = p_str if p_str not in ["0", "", "nan"] else None
        org_names_map[u] = str(row[col_t]).strip() if pd.notna(row[col_t]) else u
        
        if col_head and pd.notna(row[col_head]):
            h_str = str(row[col_head]).strip().replace(".0", "")
            head_pos_map[u] = h_str if h_str not in ["0", "", "nan"] else None
        else:
            head_pos_map[u] = None

        if "Positions Occupied" in org_df.columns:
            pos_occupied_map[u] = pd.to_numeric(row["Positions Occupied"], errors="coerce") or 0
        if "Position Count" in org_df.columns:
            pos_count_map[u] = pd.to_numeric(row["Position Count"], errors="coerce") or 0

# اگر ستون‌ها در فایل سازمان نبودند، از M01 استخراج شوند
if not pos_occupied_map:
    occ_counts = m01[m01["Has_Personnel"]].groupby("Org.Unit_str")["Position_str"].nunique().to_dict()
    pos_occupied_map = occ_counts
if not pos_count_map:
    tot_counts = m01.groupby("Org.Unit_str")["Position_str"].nunique().to_dict()
    pos_count_map = tot_counts

# نگاشت پست به پرسنل و مشخصات از M01
m01_pos_grouped = m01.drop_duplicates(subset=["Position_str"]).set_index("Position_str")
m01_pos_to_pers = m01_pos_grouped["Personnel_No_str"].to_dict()
m01_pos_to_job = m01_pos_grouped["Job"].to_dict() if "Job" in m01_pos_grouped.columns else {}
m01_pos_to_lvl = m01_pos_grouped["Position Level Text"].to_dict() if "Position Level Text" in m01_pos_grouped.columns else {}

# ساخت Org Path و نگاشت فرزندان مستقیم
child_map = {}
for u, p in parent_map.items():
    if p:
        child_map.setdefault(p, []).append(u)

def build_org_path(unit):
    path = [unit]
    curr = unit
    visited = {curr}
    while True:
        p = parent_map.get(curr)
        if not p or p in visited:
            break
        path.append(p)
        visited.add(p)
        curr = p
    return "|".join(reversed(path))

all_org_keys = set(parent_map.keys()) | set(m01["Org.Unit_str"].unique())
path_lookup = {u: build_org_path(u) for u in all_org_keys}

# پیاده‌سازی الگوریتم صعودی بازگشتی FindFinalHead (دقیقاً مطابق Power Query)
@st.cache_data
def run_power_query_span_logic(_head_pos_dict, _parent_dict, _m01_pers_dict, _pos_occupied_dict, _pos_count_dict, _child_dict):
    # 1. محاسبه Final Head برای هر واحد
    final_head_emp = {}
    final_pers_emp = {}
    for u in all_org_keys:
        curr = u
        visited = set()
        f_head, f_pers = None, None
        while curr and curr not in visited:
            visited.add(curr)
            hp = _head_pos_dict.get(curr)
            if hp:
                p_no = _m01_pers_dict.get(hp, "")
                if p_no and p_no not in ["0", "nan", ""]:
                    f_head = hp
                    f_pers = p_no
                    break
            curr = _parent_dict.get(curr)
        final_head_emp[u] = f_head
        final_pers_emp[u] = f_pers

    final_head_pos = {}
    for u in all_org_keys:
        curr = u
        visited = set()
        f_head = None
        while curr and curr not in visited:
            visited.add(curr)
            hp = _head_pos_dict.get(curr)
            if hp and hp not in ["0", "nan", ""]:
                f_head = hp
                break
            curr = _parent_dict.get(curr)
        final_head_pos[u] = f_head

    # تابع بازگشتی زیرمجموعه‌ها (CalculateSubordinates)
    def calc_subs(current_unit, current_head, count_lookup, head_lookup, visited_units):
        if not current_unit or current_unit in visited_units:
            return 0, 0
        direct_children = _child_dict.get(current_unit, [])
        t_heads, t_posts = 0, 0
        for ch in direct_children:
            ch_count = count_lookup.get(ch, 0)
            ch_fhead = head_lookup.get(ch)
            if ch_count == 0:
                h_sub, p_sub = calc_subs(ch, current_head, count_lookup, head_lookup, visited_units | {current_unit})
                t_heads += h_sub
                t_posts += p_sub
            elif ch_fhead and ch_fhead != current_head:
                t_heads += 1
            else:
                h_sub, p_sub = calc_subs(ch, current_head, count_lookup, head_lookup, visited_units | {current_unit})
                t_heads += h_sub
                t_posts += (ch_count + p_sub)
        return t_heads, t_posts

    # جدول Span Employee
    rows_emp = []
    unique_heads_emp = {h for h in final_head_emp.values() if h}
    for h in unique_heads_emp:
        # واحد مرتبط با Head
        u_match = [u for u, fh in final_head_emp.items() if fh == h]
        own_unit = u_match[0] if u_match else None
        own_c = _pos_occupied_dict.get(own_unit, 0)
        own_emp = max(own_c - 1, 0)
        
        other_posts = sum(_pos_occupied_dict.get(u, 0) for u, fh in final_head_emp.items() if fh == h and u != own_unit)
        sub_heads, _ = calc_subs(own_unit, h, _pos_occupied_dict, final_head_emp, set())
        span = own_emp + other_posts + sub_heads
        
        rows_emp.append({
            "OrgUnit": own_unit,
            "Final Head Position": h,
            "Span of Control": span,
            "Calculation Method": "Span of Control (Employee)"
        })

    # جدول Span Position
    rows_pos = []
    unique_heads_pos = {h for h in final_head_pos.values() if h}
    for h in unique_heads_pos:
        u_match = [u for u, fh in final_head_pos.items() if fh == h]
        own_unit = u_match[0] if u_match else None
        own_c = _pos_count_dict.get(own_unit, 0)
        own_posts = max(own_c - 1, 0)
        
        sub_heads, headless_posts = calc_subs(own_unit, h, _pos_count_dict, final_head_pos, set())
        span = own_posts + sub_heads + headless_posts
        
        rows_pos.append({
            "OrgUnit": own_unit,
            "Final Head Position": h,
            "Span of Control": span,
            "Calculation Method": "Span Of Control (Position)"
        })

    span_combined = pd.DataFrame(rows_emp + rows_pos)
    return span_combined

span_df = run_power_query_span_logic(head_pos_map, parent_map, m01_pos_to_pers, pos_occupied_map, pos_count_map, child_map)

# اتصال عناوین به جدول Span
if not span_df.empty:
    span_df["Job"] = span_df["Final Head Position"].map(m01_pos_to_job)
    span_df["Position Level Text"] = span_df["Final Head Position"].map(m01_pos_to_lvl)

# ----------------- بارگذاری و اعمال ابعاد (Dim 1, Dim 2, Dim 3) -----------------
dim_df = None
dim_cols = []
if dim_file is not None:
    try:
        xl = pd.ExcelFile(dim_file)
        sh = "HCM" if "HCM" in xl.sheet_names else ("HRMS" if "HRMS" in xl.sheet_names else xl.sheet_names[0])
        dim_df = pd.read_excel(dim_file, sheet_name=sh)
        dim_df.columns = [str(c).strip() for c in dim_df.columns]
        u_col = "Org.Unit" if "Org.Unit" in dim_df.columns else ("MD_HR_ORGANIZATION_CODE" if "MD_HR_ORGANIZATION_CODE" in dim_df.columns else dim_df.columns[0])
        dim_df["Org.Unit_str"] = dim_df[u_col].astype(str).str.strip().str.replace(".0", "", regex=False)
        dim_cols = [c for c in ["Dim 1", "Dim 2", "Dim 3"] if c in dim_df.columns]
        m01 = m01.merge(dim_df[["Org.Unit_str"] + dim_cols].drop_duplicates(subset=["Org.Unit_str"]), on="Org.Unit_str", how="left")
    except Exception as e:
        st.sidebar.warning(f"خطا در پردازش فایل ابعاد: {e}")

# ----------------- سایدبار: فیلترهای پایدار و آبشاری Dim 1-3 -----------------
with st.sidebar:
    st.markdown("---")
    st.markdown("#### ۲. فیلترهای ابعاد سازمانی (آبشاری)")
    
    filtered_m01 = m01.copy()
    
    if dim_cols:
        for d in dim_cols:
            available_vals = ["همه"] + sorted([str(x) for x in filtered_m01[d].dropna().unique() if str(x).strip() != ""])
            selected_d = st.selectbox(f"فیلتر {d}:", available_vals, key=f"filter_{d}")
            if selected_d != "همه":
                filtered_m01 = filtered_m01[filtered_m01[d].astype(str) == selected_d]
    else:
        st.caption("فایل ابعاد بارگذاری نشده است (اختیاری).")

    st.markdown("---")
    st.markdown("#### ۳. انتخاب واحد در سلسله‌مراتب")
    active_units = sorted(filtered_m01["Org.Unit_str"].unique())
    unit_labels = {}
    for u in active_units:
        t = org_names_map.get(u, "")
        if not t:
            match = filtered_m01[filtered_m01["Org.Unit_str"] == u]["Org.Unit Text"].dropna()
            t = match.iloc[0] if len(match) > 0 else ""
        unit_labels[u] = f"{u} - {t}" if t else u

    selected_org = st.selectbox(
        "واحد سازمانی مبدا (سلسله‌مراتب):",
        options=["کل سازمان"] + active_units,
        format_func=lambda x: "کل سازمان" if x == "کل سازمان" else unit_labels.get(x, x)
    )

# ----------------- اعمال فیلتر سلسله‌مراتب (PATHCONTAINS) -----------------
if selected_org == "کل سازمان":
    scoped_m01 = filtered_m01
    scoped_units = set(filtered_m01["Org.Unit_str"].unique())
else:
    scoped_units = {u for u, p in path_lookup.items() if selected_org in p.split("|")}
    scoped_m01 = filtered_m01[filtered_m01["Org.Unit_str"].isin(scoped_units)]

# فیلتر جدول Span متناسب با واحدهای در کانتکست (TREATAS)
if not span_df.empty:
    scoped_span = span_df[span_df["OrgUnit"].isin(scoped_units)]
else:
    scoped_span = pd.DataFrame()

# ----------------- محاسبات DAX و شاخص‌های میانه -----------------
# 1. شاخص‌های فرماندهی
head_pos_h = int(scoped_m01["Is_Command"].sum())
total_pos_h = len(scoped_m01)
non_command_pos_h = total_pos_h - head_pos_h
cmd_pos_ratio_h = (head_pos_h / total_pos_h * 100) if total_pos_h > 0 else 0.0

head_pers_h = int((scoped_m01["Is_Command"] & scoped_m01["Has_Personnel"]).sum())
total_pers_h = int(scoped_m01["Has_Personnel"].sum())
non_command_pers_h = total_pers_h - head_pers_h
cmd_pers_ratio_h = (head_pers_h / total_pers_h * 100) if total_pers_h > 0 else 0.0

# 2. میانه‌ها (Median Span)
emp_spans = scoped_span[scoped_span["Calculation Method"] == "Span of Control (Employee)"]["Span of Control"] if not scoped_span.empty else pd.Series(dtype=float)
pos_spans = scoped_span[scoped_span["Calculation Method"] == "Span Of Control (Position)"]["Span of Control"] if not scoped_span.empty else pd.Series(dtype=float)

median_span_emp = float(emp_spans.median()) if len(emp_spans) > 0 else 0.0
median_span_pos = float(pos_spans.median()) if len(pos_spans) > 0 else 0.0

# ----------------- رابط کاربری و KPIها -----------------
st.markdown("""
<div class="main-header">
    <h2>توسعه سازمان (OD) - داشبورد حیطه نظارت و نسبت‌های فرماندهی</h2>
    <span style="font-size:13px; color:#E2E8F0;">محاسبات یکپارچه Power Query و DAX</span>
</div>
""", unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4)

with k1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-title">میانه حیطه نظارت - شاغلین (Employee)</div>
        <div class="kpi-value">{median_span_emp:.1f}</div>
        <div class="kpi-sub">بر مبنای مسئولین با شاغل فعال</div>
    </div>
    """, unsafe_allow_html=True)

with k2:
    st.markdown(f"""
    <div class="kpi-card" style="border-right-color:{SOLICO_TEAL};">
        <div class="kpi-title">میانه حیطه نظارت - پست‌ها (Position)</div>
        <div class="kpi-value">{median_span_pos:.1f}</div>
        <div class="kpi-sub">بر مبنای کل ظرفیت پست‌ها</div>
    </div>
    """, unsafe_allow_html=True)

with k3:
    st.markdown(f"""
    <div class="kpi-card" style="border-right-color:{SOLICO_LIGHT};">
        <div class="kpi-title">نسبت پست‌های فرماندهی (Hierarchy)</div>
        <div class="kpi-value">{cmd_pos_ratio_h:.1f}%</div>
        <div class="kpi-sub">{head_pos_h:,} از {total_pos_h:,} کل پست‌ها</div>
    </div>
    """, unsafe_allow_html=True)

with k4:
    st.markdown(f"""
    <div class="kpi-card" style="border-right-color:{SOLICO_RED if cmd_pers_ratio_h > 20 else SOLICO_NAVY};">
        <div class="kpi-title">نسبت پرسنل فرماندهی (Hierarchy)</div>
        <div class="kpi-value">{cmd_pers_ratio_h:.1f}%</div>
        <div class="kpi-sub">{head_pers_h:,} از {total_pers_h:,} شاغلین فعال</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ----------------- نمودارها -----------------
c1, c2 = st.columns(2)

with c1:
    st.markdown("#### توزیع حیطه نظارت (شاغلین در برابر پست‌ها)")
    if not scoped_span.empty:
        fig_box = px.box(
            scoped_span,
            x="Calculation Method",
            y="Span of Control",
            color="Calculation Method",
            color_discrete_map={
                "Span of Control (Employee)": SOLICO_BLUE,
                "Span Of Control (Position)": SOLICO_TEAL
            },
            points="all"
        )
        fig_box.update_layout(
            font=dict(family="BNazaninCustom, Tahoma", size=13),
            height=350,
            showlegend=False,
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis_title="",
            yaxis_title="مقدار حیطه نظارت"
        )
        st.plotly_chart(fig_box, use_container_width=True)
    else:
        st.info("داده‌ای برای حیطه نظارت در این فیلتر یافت نشد.")

with c2:
    st.markdown("#### وضعیت پست‌های فرماندهی و غیرفرماندهی")
    fig_bar = go.Figure()
    fig_bar.add_trace(go.Bar(
        name="پست‌ها",
        x=["فرماندهی (Head)", "غیرفرماندهی (Non-Command)"],
        y=[head_pos_h, non_command_pos_h],
        marker_color=SOLICO_BLUE
    ))
    fig_bar.add_trace(go.Bar(
        name="شاغلین فعال",
        x=["فرماندهی (Head)", "غیرفرماندهی (Non-Command)"],
        y=[head_pers_h, non_command_pers_h],
        marker_color=SOLICO_TEAL
    ))
    fig_bar.update_layout(
        barmode="group",
        font=dict(family="BNazaninCustom, Tahoma", size=13),
        height=350,
        margin=dict(l=20, r=20, t=20, b=20),
        legend=dict(orientation="h", y=-0.1)
    )
    st.plotly_chart(fig_bar, use_container_width=True)

# ----------------- جدول تفصیلی حیطه نظارت و خروجی -----------------
st.markdown("---")
st.markdown("#### جدول تفصیلی حیطه نظارت (Span of Control Details)")

if not scoped_span.empty:
    span_display = scoped_span.copy()
    span_display["Org Name"] = span_display["OrgUnit"].map(org_names_map)
    st.dataframe(span_display, use_container_width=True, height=360)
    
    csv_bytes = span_display.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "📥 دانلود جدول حیطه نظارت (CSV)",
        data=csv_bytes,
        file_name="Span_Of_Control_Calculated.csv",
        mime="text/csv"
    )
