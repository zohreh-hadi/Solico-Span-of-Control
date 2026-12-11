# -*- coding: utf-8 -*-
"""
Solico Group - Organization Development (OD) Intelligence Dashboard
Robust Implementation with Auto-Fallback & File Upload Support
"""

import os
import base64
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ==========================================
# 1. Base Setup & Relative Paths
# ==========================================
st.set_page_config(
    page_title="Solico Group - تحلیل ساختار سازمانی و حیطه نظارت",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

APP_DIR = Path(__file__).resolve().parent

def resolve_file_path(filename: str):
    """Search for files across possible directories (local, data/, parent, mnt)."""
    candidates = [
        APP_DIR / filename,
        APP_DIR / "data" / filename,
        APP_DIR.parent / filename,
        Path("/mnt/data") / filename,
        Path(filename)
    ]
    for p in candidates:
        if p.is_file():
            return p
    return None

def get_base64_encoded_file(filepath: Path) -> str:
    if filepath and filepath.is_file():
        try:
            return base64.b64encode(filepath.read_bytes()).decode("ascii")
        except Exception:
            return ""
    return ""

logo_path = resolve_file_path("solico_group_logo.png")
logo_base64 = get_base64_encoded_file(logo_path)

font_path = resolve_file_path("B Nazanin.TTF") or resolve_file_path("B-Nazanin.ttf")
font_base64 = get_base64_encoded_file(font_path)

# ==========================================
# 2. Executive RTL & Corporate Styling
# ==========================================
SOLICO_NAVY = "#002B49"
SOLICO_BLUE = "#005F9E"
SOLICO_CYAN = "#00A3E0"
SOLICO_AMBER = "#F39200"
SOLICO_BG = "#F8FAFC"
SOLICO_CARD = "#FFFFFF"

font_face_css = ""
if font_base64:
    font_face_css = f"""
    @font-face {{
        font-family: 'B Nazanin';
        src: url(data:font/truetype;charset=utf-8;base64,{font_base64}) format('truetype');
        font-weight: normal;
        font-style: normal;
    }}
    """

custom_css = f"""
<style>
    {font_face_css}
    html, body, [class*="css"], .stMarkdown, .stSelectbox, .stRadio, .stButton, .stDataFrame {{
        font-family: 'B Nazanin', 'Segoe UI', Tahoma, Arial, sans-serif !important;
        direction: rtl;
        text-align: right;
    }}
    .main {{ background-color: {SOLICO_BG}; }}
    .block-container {{ padding-top: 1.2rem; padding-bottom: 2rem; padding-left: 2rem; padding-right: 2rem; }}
    
    .solico-header {{
        background: linear-gradient(135deg, {SOLICO_NAVY} 0%, {SOLICO_BLUE} 100%);
        color: #FFFFFF; padding: 22px 28px; border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0, 43, 73, 0.15);
        display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;
    }}
    .solico-header-title {{ font-size: 24px; font-weight: 700; margin: 0; color: #FFFFFF; }}
    .solico-header-sub {{ font-size: 13px; margin-top: 5px; color: #E2E8F0; }}
    
    .kpi-card {{
        background-color: {SOLICO_CARD}; border-radius: 10px; padding: 16px 18px;
        border: 1px solid #E2E8F0; box-shadow: 0 2px 8px rgba(0,0,0,0.04);
        border-top: 4px solid {SOLICO_BLUE}; text-align: center; height: 100%;
    }}
    .kpi-title {{ font-size: 12px; font-weight: 600; color: #64748B; margin-bottom: 6px; }}
    .kpi-val {{ font-size: 24px; font-weight: 700; color: {SOLICO_NAVY}; }}
    .kpi-foot {{ font-size: 11px; color: #94A3B8; margin-top: 5px; }}
    
    [data-testid="stSidebar"] {{ background-color: #EEF2F6; border-left: 1px solid #CBD5E1; direction: rtl; }}
    .stTabs [data-baseweb="tab-list"] {{ gap: 8px; }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 8px 8px 0px 0px; padding: 10px 16px; background-color: #E2E8F0; color: {SOLICO_NAVY}; font-weight: 600;
    }}
    .stTabs [aria-selected="true"] {{ background-color: {SOLICO_BLUE} !important; color: #FFFFFF !important; }}
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)

# ==========================================
# 3. Data Ingestion & Fallback Handling
# ==========================================
csv_path = resolve_file_path("2026.11.03.csv")
xlsx_units_path = resolve_file_path("2026.11.03.XLSX")
xlsx_dim_path = resolve_file_path("2026.10.19.xlsx")

missing_files = []
if not csv_path: missing_files.append("2026.11.03.csv")
if not xlsx_units_path: missing_files.append("2026.11.03.XLSX")
if not xlsx_dim_path: missing_files.append("2026.10.19.xlsx")

if missing_files:
    st.warning(f"⚠️ فایل‌های داده‌ی زیر در سرور یافت نشدند: {', '.join(missing_files)}")
    st.info("لطفاً فایل‌های اطلاعاتی را از طریق پنل زیر بارگذاری کنید تا داشبورد فعال شود:")
    
    up_csv = st.file_uploader("بارگذاری فایل موقعیت‌ها (2026.11.03.csv)", type=["csv"])
    up_units = st.file_uploader("بارگذاری فایل واحدهای سازمانی (2026.11.03.XLSX)", type=["xlsx", "XLSX"])
    up_dim = st.file_uploader("بارگذاری فایل ابعاد سازمانی (2026.10.19.xlsx)", type=["xlsx"])
    
    if up_csv and up_units and up_dim:
        csv_source = up_csv
        xlsx_units_source = up_units
        xlsx_dim_source = up_dim
    else:
        st.stop()
else:
    csv_source = csv_path
    xlsx_units_source = xlsx_units_path
    xlsx_dim_source = xlsx_dim_path

@st.cache_data(show_spinner="در حال پردازش داده‌های سازمانی گروه سولیکو...")
def load_and_process_od_data(c_src, u_src, d_src):
    df_pos = pd.read_csv(c_src, low_memory=False)
    df_pos['Org.Unit'] = pd.to_numeric(df_pos['Org.Unit'], errors='coerce').fillna(0).astype(np.int64)
    df_pos['Position'] = pd.to_numeric(df_pos['Position'], errors='coerce').fillna(0).astype(np.int64)
    df_pos['Personnel No.'] = pd.to_numeric(df_pos['Personnel No.'], errors='coerce').fillna(0).astype(np.int64)
    
    # Vacancy strict rule: Personnel No. == 0
    df_pos['Is_Vacant'] = df_pos['Personnel No.'] == 0
    df_pos['Is_Active_Emp'] = df_pos['Personnel No.'] > 0
    
    df_pos['Position Level Text'] = df_pos.get('Position Level Text', pd.Series(["نامشخص"] * len(df_pos))).fillna("نامشخص").astype(str)
    df_pos['Job'] = df_pos.get('Job', pd.Series(["سایر مشاغل"] * len(df_pos))).fillna("سایر مشاغل").astype(str)

    df_units = pd.read_excel(u_src)
    df_units['Organizational unit'] = pd.to_numeric(df_units['Organizational unit'], errors='coerce').fillna(0).astype(np.int64)
    
    p_col = next((c for c in ['Parent Org Unit', 'Higher Org.Unit', 'Higher Org Unit'] if c in df_units.columns), None)
    df_units['Parent_Org_Code'] = pd.to_numeric(df_units[p_col], errors='coerce').fillna(0).astype(np.int64) if p_col else 0
    df_units['Direct_Head_Pos'] = pd.to_numeric(df_units['Head Position'], errors='coerce').fillna(0).astype(np.int64) if 'Head Position' in df_units.columns else 0
    df_units['Org Unit Long Text'] = df_units.get('Org Unit Long Text', df_units['Organizational unit'].astype(str)).fillna(df_units['Organizational unit'].astype(str))

    excel_dim = pd.ExcelFile(d_src)
    sheet_name = 'HRMS' if 'HRMS' in excel_dim.sheet_names else ('HCM' if 'HCM' in excel_dim.sheet_names else excel_dim.sheet_names[0])
    df_dim = pd.read_excel(d_src, sheet_name=sheet_name)
    key_col = 'MD_HR_ORGANIZATION_CODE' if 'MD_HR_ORGANIZATION_CODE' in df_dim.columns else ('Org.Unit' if 'Org.Unit' in df_dim.columns else df_dim.columns[0])
    df_dim['Org_Key'] = pd.to_numeric(df_dim[key_col], errors='coerce').fillna(0).astype(np.int64)
    
    for c in ['Dim 1', 'Dim 2', 'Dim 3']:
        if c not in df_dim.columns: df_dim[c] = 'نامشخص'
    df_dim = df_dim[['Org_Key', 'Dim 1', 'Dim 2', 'Dim 3']].drop_duplicates(subset=['Org_Key'])

    df_units = df_units.merge(df_dim, left_on='Organizational unit', right_on='Org_Key', how='left')
    for c in ['Dim 1', 'Dim 2', 'Dim 3']:
        df_units[c] = df_units[c].fillna('تعریف‌نشده').astype(str)

    # Power Query Recursive FindFinalHead
    parent_lookup = dict(zip(df_units['Organizational unit'], df_units['Parent_Org_Code']))
    head_pos_lookup = dict(zip(df_units['Organizational unit'], df_units['Direct_Head_Pos']))
    pos_personnel_lookup = dict(zip(df_pos['Position'], df_pos['Personnel No.']))

    final_head_map = {}
    for org_code, d_head in head_pos_lookup.items():
        curr_org, curr_head, visited = org_code, d_head, set()
        final_head = curr_head
        while curr_org and curr_org not in visited:
            visited.add(curr_org)
            if pos_personnel_lookup.get(curr_head, 0) > 0:
                final_head = curr_head
                break
            p_org = parent_lookup.get(curr_org, 0)
            if p_org == 0 or p_org == curr_org:
                final_head = curr_head
                break
            curr_org, curr_head = p_org, head_pos_lookup.get(p_org, 0)
            final_head = curr_head
        final_head_map[org_code] = final_head

    df_units['Final Head Position'] = df_units['Organizational unit'].map(final_head_map).fillna(0).astype(np.int64)

    active_emp_counts = df_pos[df_pos['Is_Active_Emp']].groupby('Org.Unit')['Position'].count().to_dict()
    total_pos_counts = df_pos.groupby('Org.Unit')['Position'].count().to_dict()

    df_units['Span_Employee'] = df_units['Organizational unit'].map(active_emp_counts).fillna(0).astype(int)
    df_units['Span_Position'] = df_units['Organizational unit'].map(total_pos_counts).fillna(0).astype(int)

    return df_pos, df_units

df_pos, df_units = load_and_process_od_data(csv_source, xlsx_units_source, xlsx_dim_source)

# ==========================================
# 4. Sidebar Cascading Dimension Filters
# ==========================================
with st.sidebar:
    if logo_base64:
        st.markdown(f'<div style="text-align:center; padding-bottom:12px;"><img src="data:image/png;base64,{logo_base64}" width="150"></div>', unsafe_allow_html=True)
    else:
        st.markdown(f"<h3 style='text-align:center; color:{SOLICO_NAVY};'>SOLICO GROUP</h3>", unsafe_allow_html=True)

    st.markdown("### 🎛️ فیلترهای ابعاد سازمانی")
    d1_options = ["همه ابعاد (Dim 1)"] + sorted([x for x in df_units['Dim 1'].unique() if x != "تعریف‌نشده"])
    sel_dim1 = st.selectbox("بعد سازمانی سطح ۱ (Dim 1):", d1_options)

    d2_pool = df_units[df_units['Dim 1'] == sel_dim1]['Dim 2'].unique() if sel_dim1 != "همه ابعاد (Dim 1)" else df_units['Dim 2'].unique()
    d2_options = ["همه ابعاد (Dim 2)"] + sorted([x for x in d2_pool if x != "تعریف‌نشده"])
    sel_dim2 = st.selectbox("بعد سازمانی سطح ۲ (Dim 2):", d2_options)

    if sel_dim2 != "همه ابعاد (Dim 2)":
        d3_pool = df_units[df_units['Dim 2'] == sel_dim2]['Dim 3'].unique()
    elif sel_dim1 != "همه ابعاد (Dim 1)":
        d3_pool = df_units[df_units['Dim 1'] == sel_dim1]['Dim 3'].unique()
    else:
        d3_pool = df_units['Dim 3'].unique()
    d3_options = ["همه ابعاد (Dim 3)"] + sorted([x for x in d3_pool if x != "تعریف‌نشده"])
    sel_dim3 = st.selectbox("بعد سازمانی سطح ۳ (Dim 3):", d3_options)

    st.markdown("---")
    global_calc_method = st.radio("روش مبنای حیطه نظارت:", ["شاغلین فعال (Employee)", "پست‌های مصوب (Position)"])
    span_metric_col = 'Span_Employee' if "Employee" in global_calc_method else 'Span_Position'
    st.caption("Solico OD Analytics Engine")

# Apply Slicers
filtered_units = df_units.copy()
if sel_dim1 != "همه ابعاد (Dim 1)": filtered_units = filtered_units[filtered_units['Dim 1'] == sel_dim1]
if sel_dim2 != "همه ابعاد (Dim 2)": filtered_units = filtered_units[filtered_units['Dim 2'] == sel_dim2]
if sel_dim3 != "همه ابعاد (Dim 3)": filtered_units = filtered_units[filtered_units['Dim 3'] == sel_dim3]

valid_org_codes = set(filtered_units['Organizational unit'])
filtered_pos = df_pos[df_pos['Org.Unit'].isin(valid_org_codes)].copy()

# ==========================================
# 5. Header & Tabs
# ==========================================
st.markdown(
    f"""
    <div class="solico-header">
        <div>
            <div class="solico-header-title">داشبورد جامع تحلیل ساختار سازمانی و حیطه نظارت</div>
            <div class="solico-header-sub">Solico Group – Organizational Structure Analysis & OD Intelligence</div>
        </div>
        <div>
            <span style="background: rgba(255,255,255,0.2); padding: 6px 14px; border-radius: 20px; font-size: 13px;">
                واحدهای انتخابی: {len(filtered_units):,} | پست‌ها: {len(filtered_pos):,}
            </span>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 ۱. خلاصه مدیریتی (Executive Summary)",
    "🏢 ۲. سنجه‌های ابعادی و رهبری (DIM Metrics)",
    "⚖️ ۳. حیطه نظارت و انطباق (Span of Control)",
    "👥 ۴. نسبت رهبری به کارکنان (Leadership Ratio)",
    "🌳 ۵. کاوشگر ساختار سلسله‌مراتب (Hierarchy Explorer)"
])

with tab1:
    st.markdown("#### 🎯 کارت‌های شاخص کلیدی عملکرد (Executive KPIs)")
    tot_pos = len(filtered_pos)
    tot_emp = int(filtered_pos['Is_Active_Emp'].sum())
    tot_vac = int(filtered_pos['Is_Vacant'].sum())
    sup_units = len(filtered_units[filtered_units['Span_Position'] > 0])
    
    cmd_pos_ratio = (sup_units / tot_pos * 100) if tot_pos > 0 else 0.0
    cmd_emp_ratio = (sup_units / tot_emp * 100) if tot_emp > 0 else 0.0
    
    emp_spans_pos = filtered_units[filtered_units['Span_Employee'] > 0]['Span_Employee']
    pos_spans_pos = filtered_units[filtered_units['Span_Position'] > 0]['Span_Position']
    med_emp = emp_spans_pos.median() if len(emp_spans_pos) > 0 else 0.0
    med_pos = pos_spans_pos.median() if len(pos_spans_pos) > 0 else 0.0

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.markdown(f'<div class="kpi-card"><div class="kpi-title">کل پست‌های سازمانی</div><div class="kpi-val">{tot_pos:,}</div><div class="kpi-foot">شاغل: {tot_emp:,} | بلاتصدی: {tot_vac:,}</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="kpi-card"><div class="kpi-title">نسبت پست‌های فرماندهی</div><div class="kpi-val">%{cmd_pos_ratio:.1f}</div><div class="kpi-foot">Command Position Ratio</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="kpi-card"><div class="kpi-title">نسبت شاغلین فرماندهی</div><div class="kpi-val">%{cmd_emp_ratio:.1f}</div><div class="kpi-foot">Command Personnel Ratio</div></div>', unsafe_allow_html=True)
    c4.markdown(f'<div class="kpi-card"><div class="kpi-title">میانه حیطه نظارت (شاغلین)</div><div class="kpi-val">{med_emp:.1f}</div><div class="kpi-foot">Median Span - Employee</div></div>', unsafe_allow_html=True)
    c5.markdown(f'<div class="kpi-card"><div class="kpi-title">میانه حیطه نظارت (پستی)</div><div class="kpi-val">{med_pos:.1f}</div><div class="kpi-foot">Median Span - Position</div></div>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    level_summary = filtered_pos.groupby('Position Level Text').agg(Active_Employees=('Is_Active_Emp', 'sum'), Total_Positions=('Position', 'count')).reset_index()
    fig_level = go.Figure()
    fig_level.add_trace(go.Bar(x=level_summary['Position Level Text'], y=level_summary['Active_Employees'], name='پرسنل شاغل فعال', marker_color=SOLICO_BLUE))
    fig_level.add_trace(go.Bar(x=level_summary['Position Level Text'], y=level_summary['Total_Positions'], name='ظرفیت پست‌های مصوب', marker_color=SOLICO_CYAN))
    fig_level.update_layout(barmode='group', template='plotly_white', height=380, margin=dict(l=20, r=20, t=25, b=40), legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    st.plotly_chart(fig_level, use_container_width=True)

with tab2:
    st.markdown("#### 🏢 ماتریس تحلیلی سنجه‌های ابعاد سازمانی")
    dim_matrix = filtered_units.groupby(['Dim 1', 'Dim 2']).agg(
        Units_Count=('Organizational unit', 'count'),
        Total_Positions=('Span_Position', 'sum'),
        Total_Employees=('Span_Employee', 'sum'),
        Med_Span_Pos=('Span_Position', lambda x: x[x > 0].median() if len(x[x > 0]) > 0 else 0.0),
        Med_Span_Emp=('Span_Employee', lambda x: x[x > 0].median() if len(x[x > 0]) > 0 else 0.0)
    ).reset_index()
    st.dataframe(dim_matrix, use_container_width=True, height=450)
    st.download_button("📥 دانلود جدول سنجه‌های ابعادی (CSV)", dim_matrix.to_csv(index=False).encode('utf-8-sig'), "solico_dim_metrics.csv", "text/csv")

with tab3:
    st.markdown("#### ⚖️ تحلیل وضعیت و انطباق حیطه نظارت")
    def eval_span(s):
        return "بدون زیردست (0)" if s == 0 else ("پایین‌تر از استاندارد" if s < 4 else ("در حد استاندارد" if s <= 8 else "فراتر از استاندارد"))
    filtered_units['Span_Status'] = filtered_units[span_metric_col].apply(eval_span)
    status_summary = filtered_units['Span_Status'].value_counts().reset_index()
    status_summary.columns = ['وضعیت انطباق', 'تعداد واحدها']
    
    col_a, col_b = st.columns(2)
    with col_a:
        fig_donut = px.pie(status_summary, values='تعداد واحدها', names='وضعیت انطباق', hole=0.45, color_discrete_sequence=[SOLICO_BLUE, SOLICO_CYAN, SOLICO_AMBER, "#94A3B8"])
        st.plotly_chart(fig_donut, use_container_width=True)
    with col_b:
        dim1_status = filtered_units.groupby(['Dim 1', 'Span_Status']).size().unstack(fill_value=0)
        dim1_status_pct = dim1_status.div(dim1_status.sum(axis=1), axis=0) * 100
        fig_bar = px.bar(dim1_status_pct.reset_index(), x='Dim 1', y=list(dim1_status_pct.columns), barmode='stack', template='plotly_white', color_discrete_sequence=[SOLICO_AMBER, "#94A3B8", SOLICO_BLUE, SOLICO_CYAN])
        st.plotly_chart(fig_bar, use_container_width=True)

with tab4:
    st.markdown("#### 👥 نسبت رهبری و فرماندهی به کارکنان")
    dim2_lead = filtered_units.groupby('Dim 2').agg(Active_Employees=('Span_Employee', 'sum'), Total_Positions=('Span_Position', 'sum')).reset_index()
    dim2_lead = dim2_lead[dim2_lead['Total_Positions'] > 0].sort_values(by='Total_Positions', ascending=True).tail(15)
    fig_lead = go.Figure()
    fig_lead.add_trace(go.Bar(y=dim2_lead['Dim 2'], x=dim2_lead['Active_Employees'], name='پرسنل شاغل فعال', orientation='h', marker_color=SOLICO_BLUE))
    fig_lead.add_trace(go.Bar(y=dim2_lead['Dim 2'], x=dim2_lead['Total_Positions'], name='ظرفیت پست‌های مصوب', orientation='h', marker_color=SOLICO_CYAN))
    fig_lead.update_layout(barmode='group', template='plotly_white', height=480, margin=dict(l=20, r=20, t=20, b=30))
    st.plotly_chart(fig_lead, use_container_width=True)

with tab5:
    st.markdown("#### 🌳 کاوشگر سلسله‌مراتب و ردیابی سرپرست نهایی")
    tree_source = filtered_units[filtered_units[span_metric_col] > 0].head(250)
    fig_tree = px.sunburst(tree_source, path=['Dim 1', 'Dim 2', 'Org Unit Long Text'], values=span_metric_col, color=span_metric_col, color_continuous_scale='Blues')
    fig_tree.update_layout(height=520, margin=dict(t=40, b=20, l=20, r=20))
    st.plotly_chart(fig_tree, use_container_width=True)
    st.dataframe(filtered_units[['Organizational unit', 'Org Unit Long Text', 'Dim 1', 'Dim 2', 'Direct_Head_Pos', 'Final Head Position', 'Span_Employee', 'Span_Position']].head(100), use_container_width=True, height=300)
