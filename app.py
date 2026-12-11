# -*- coding: utf-8 -*-
"""
Solico Group - Organization Development (OD) Intelligence Dashboard
Standard Implementation matching Power BI Architecture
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

def resolve_file_path(filename: str) -> Path:
    """Find file in current script dir or /mnt/data fallback."""
    local_path = APP_DIR / filename
    if local_path.is_file():
        return local_path
    data_dir_path = APP_DIR / "data" / filename
    if data_dir_path.is_file():
        return data_dir_path
    mnt_path = Path("/mnt/data") / filename
    if mnt_path.is_file():
        return mnt_path
    return local_path

def get_base64_encoded_file(filepath: Path) -> str:
    """Safely read and encode file to base64."""
    if filepath.is_file():
        try:
            return base64.b64encode(filepath.read_bytes()).decode("ascii")
        except Exception:
            return ""
    return ""

logo_path = resolve_file_path("solico_group_logo.png")
logo_base64 = get_base64_encoded_file(logo_path)

font_path = resolve_file_path("B Nazanin.TTF")
if not font_path.is_file():
    font_path = resolve_file_path("B-Nazanin.ttf")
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
    
    .main {{
        background-color: {SOLICO_BG};
    }}
    
    .block-container {{
        padding-top: 1.2rem;
        padding-bottom: 2rem;
        padding-left: 2rem;
        padding-right: 2rem;
    }}
    
    /* Executive Header */
    .solico-header {{
        background: linear-gradient(135deg, {SOLICO_NAVY} 0%, {SOLICO_BLUE} 100%);
        color: #FFFFFF;
        padding: 22px 28px;
        border-radius: 12px;
        box-shadow: 0 4px 15px rgba(0, 43, 73, 0.15);
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 20px;
    }}
    .solico-header-title {{
        font-size: 24px;
        font-weight: 700;
        margin: 0;
        color: #FFFFFF;
    }}
    .solico-header-sub {{
        font-size: 13px;
        margin-top: 5px;
        color: #E2E8F0;
    }}
    
    /* KPI Card */
    .kpi-card {{
        background-color: {SOLICO_CARD};
        border-radius: 10px;
        padding: 16px 18px;
        border: 1px solid #E2E8F0;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
        border-top: 4px solid {SOLICO_BLUE};
        text-align: center;
        height: 100%;
        transition: transform 0.2s ease;
    }}
    .kpi-card:hover {{
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0, 43, 73, 0.08);
    }}
    .kpi-title {{
        font-size: 12px;
        font-weight: 600;
        color: #64748B;
        margin-bottom: 6px;
    }}
    .kpi-val {{
        font-size: 24px;
        font-weight: 700;
        color: {SOLICO_NAVY};
    }}
    .kpi-foot {{
        font-size: 11px;
        color: #94A3B8;
        margin-top: 5px;
    }}
    
    /* Sidebar */
    [data-testid="stSidebar"] {{
        background-color: #EEF2F6;
        border-left: 1px solid #CBD5E1;
        direction: rtl;
    }}
    
    /* Tabs Header */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 8px;
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 8px 8px 0px 0px;
        padding: 10px 16px;
        background-color: #E2E8F0;
        color: {SOLICO_NAVY};
        font-weight: 600;
    }}
    .stTabs [aria-selected="true"] {{
        background-color: {SOLICO_BLUE} !important;
        color: #FFFFFF !important;
    }}
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)

# ==========================================
# 3. Data Ingestion & Logic Engine
# ==========================================
@st.cache_data(show_spinner="در حال فراخوانی و پردازش ساختار سازمانی گروه سولیکو...")
def load_and_process_od_data():
    csv_file = resolve_file_path("2026.11.03.csv")
    xlsx_units_file = resolve_file_path("2026.11.03.XLSX")
    xlsx_dim_file = resolve_file_path("2026.10.19.xlsx")

    # 1. Read Positions / Personnel Detailed Table
    df_pos = pd.read_csv(csv_file, low_memory=False)
    df_pos['Org.Unit'] = pd.to_numeric(df_pos['Org.Unit'], errors='coerce').fillna(0).astype(np.int64)
    df_pos['Position'] = pd.to_numeric(df_pos['Position'], errors='coerce').fillna(0).astype(np.int64)
    df_pos['Personnel No.'] = pd.to_numeric(df_pos['Personnel No.'], errors='coerce').fillna(0).astype(np.int64)
    
    # Vacancy strict rule: Personnel No. == 0
    df_pos['Is_Vacant'] = df_pos['Personnel No.'] == 0
    df_pos['Is_Active_Emp'] = df_pos['Personnel No.'] > 0
    
    if 'Position Level Text' not in df_pos.columns:
        df_pos['Position Level Text'] = "نامشخص"
    else:
        df_pos['Position Level Text'] = df_pos['Position Level Text'].fillna("نامشخص").astype(str)

    if 'Job' not in df_pos.columns:
        df_pos['Job'] = "سایر مشاغل"
    else:
        df_pos['Job'] = df_pos['Job'].fillna("سایر مشاغل").astype(str)

    # 2. Read Organizational Units Summary Table
    df_units = pd.read_excel(xlsx_units_file)
    df_units['Organizational unit'] = pd.to_numeric(df_units['Organizational unit'], errors='coerce').fillna(0).astype(np.int64)
    
    # Check Parent Org Unit Column
    parent_candidates = ['Parent Org Unit', 'Higher Org.Unit', 'Higher Org Unit']
    p_col = next((c for c in parent_candidates if c in df_units.columns), None)
    if p_col:
        df_units['Parent_Org_Code'] = pd.to_numeric(df_units[p_col], errors='coerce').fillna(0).astype(np.int64)
    else:
        df_units['Parent_Org_Code'] = 0

    if 'Head Position' in df_units.columns:
        df_units['Direct_Head_Pos'] = pd.to_numeric(df_units['Head Position'], errors='coerce').fillna(0).astype(np.int64)
    else:
        df_units['Direct_Head_Pos'] = 0

    if 'Org Unit Long Text' not in df_units.columns:
        df_units['Org Unit Long Text'] = df_units['Organizational unit'].astype(str)
    else:
        df_units['Org Unit Long Text'] = df_units['Org Unit Long Text'].fillna(df_units['Organizational unit'].astype(str))

    # 3. Read Dimensions (Dim 1, Dim 2, Dim 3)
    excel_dim = pd.ExcelFile(xlsx_dim_file)
    sheet_name = 'HRMS' if 'HRMS' in excel_dim.sheet_names else ('HCM' if 'HCM' in excel_dim.sheet_names else excel_dim.sheet_names[0])
    df_dim = pd.read_excel(xlsx_dim_file, sheet_name=sheet_name)
    key_col = 'MD_HR_ORGANIZATION_CODE' if 'MD_HR_ORGANIZATION_CODE' in df_dim.columns else ('Org.Unit' if 'Org.Unit' in df_dim.columns else df_dim.columns[0])
    df_dim['Org_Key'] = pd.to_numeric(df_dim[key_col], errors='coerce').fillna(0).astype(np.int64)
    
    for c in ['Dim 1', 'Dim 2', 'Dim 3']:
        if c not in df_dim.columns:
            df_dim[c] = 'نامشخص'
    df_dim = df_dim[['Org_Key', 'Dim 1', 'Dim 2', 'Dim 3']].drop_duplicates(subset=['Org_Key'])

    # Merge Dimensions with Units
    df_units = df_units.merge(df_dim, left_on='Organizational unit', right_on='Org_Key', how='left')
    df_units['Dim 1'] = df_units['Dim 1'].fillna('تعریف‌نشده').astype(str)
    df_units['Dim 2'] = df_units['Dim 2'].fillna('تعریف‌نشده').astype(str)
    df_units['Dim 3'] = df_units['Dim 3'].fillna('تعریف‌نشده').astype(str)

    # 4. Recursive Power Query Logic: FindFinalHead
    parent_lookup = dict(zip(df_units['Organizational unit'], df_units['Parent_Org_Code']))
    head_pos_lookup = dict(zip(df_units['Organizational unit'], df_units['Direct_Head_Pos']))
    pos_personnel_lookup = dict(zip(df_pos['Position'], df_pos['Personnel No.']))

    final_head_map = {}
    for org_code, d_head in head_pos_lookup.items():
        curr_org = org_code
        curr_head = d_head
        visited = set()
        final_head = curr_head

        while curr_org and curr_org not in visited:
            visited.add(curr_org)
            p_no = pos_personnel_lookup.get(curr_head, 0)
            if p_no > 0:
                final_head = curr_head
                break
            p_org = parent_lookup.get(curr_org, 0)
            if p_org == 0 or p_org == curr_org:
                final_head = curr_head
                break
            curr_org = p_org
            curr_head = head_pos_lookup.get(curr_org, 0)
            final_head = curr_head

        final_head_map[org_code] = final_head

    df_units['Final Head Position'] = df_units['Organizational unit'].map(final_head_map).fillna(0).astype(np.int64)

    # 5. Calculate Direct Span of Control per Unit
    active_emp_counts = df_pos[df_pos['Is_Active_Emp']].groupby('Org.Unit')['Position'].count().to_dict()
    total_pos_counts = df_pos.groupby('Org.Unit')['Position'].count().to_dict()

    df_units['Span_Employee'] = df_units['Organizational unit'].map(active_emp_counts).fillna(0).astype(int)
    df_units['Span_Position'] = df_units['Organizational unit'].map(total_pos_counts).fillna(0).astype(int)

    return df_pos, df_units

df_pos, df_units = load_and_process_od_data()

# ==========================================
# 4. Sidebar Cascading Dimension Filters
# ==========================================
with st.sidebar:
    if logo_base64:
        st.markdown(
            f'<div style="text-align:center; padding-bottom:12px;">'
            f'<img src="data:image/png;base64,{logo_base64}" width="150" alt="Solico Group">'
            f'</div>', unsafe_allow_html=True
        )
    else:
        st.markdown(f"<h3 style='text-align:center; color:{SOLICO_NAVY};'>SOLICO GROUP</h3>", unsafe_allow_html=True)

    st.markdown("### 🎛️ فیلترهای ابعاد سازمانی (Dimensions)")

    # Dim 1
    d1_unique = sorted([x for x in df_units['Dim 1'].unique() if x != "تعریف‌نشده"])
    d1_options = ["همه ابعاد (Dim 1)"] + d1_unique
    sel_dim1 = st.selectbox("بعد سازمانی سطح ۱ (Dim 1):", d1_options)

    # Dim 2
    if sel_dim1 != "همه ابعاد (Dim 1)":
        d2_pool = df_units[df_units['Dim 1'] == sel_dim1]['Dim 2'].unique()
    else:
        d2_pool = df_units['Dim 2'].unique()
    d2_unique = sorted([x for x in d2_pool if x != "تعریف‌نشده"])
    d2_options = ["همه ابعاد (Dim 2)"] + d2_unique
    sel_dim2 = st.selectbox("بعد سازمانی سطح ۲ (Dim 2):", d2_options)

    # Dim 3
    if sel_dim2 != "همه ابعاد (Dim 2)":
        d3_pool = df_units[df_units['Dim 2'] == sel_dim2]['Dim 3'].unique()
    elif sel_dim1 != "همه ابعاد (Dim 1)":
        d3_pool = df_units[df_units['Dim 1'] == sel_dim1]['Dim 3'].unique()
    else:
        d3_pool = df_units['Dim 3'].unique()
    d3_unique = sorted([x for x in d3_pool if x != "تعریف‌نشده"])
    d3_options = ["همه ابعاد (Dim 3)"] + d3_unique
    sel_dim3 = st.selectbox("بعد سازمانی سطح ۳ (Dim 3):", d3_options)

    st.markdown("---")
    st.markdown("##### ⚙️ روش پیش‌فرض محاسبه")
    global_calc_method = st.radio(
        "روش مبنای حیطه نظارت:",
        ["شاغلین فعال (Employee)", "پست‌های مصوب (Position)"]
    )
    span_metric_col = 'Span_Employee' if "Employee" in global_calc_method else 'Span_Position'

    st.caption("Solico OD Analytics Engine | Live Sync")

# Apply Dimension Slicers
filtered_units = df_units.copy()
if sel_dim1 != "همه ابعاد (Dim 1)":
    filtered_units = filtered_units[filtered_units['Dim 1'] == sel_dim1]
if sel_dim2 != "همه ابعاد (Dim 2)":
    filtered_units = filtered_units[filtered_units['Dim 2'] == sel_dim2]
if sel_dim3 != "همه ابعاد (Dim 3)":
    filtered_units = filtered_units[filtered_units['Dim 3'] == sel_dim3]

valid_org_codes = set(filtered_units['Organizational unit'])
filtered_pos = df_pos[df_pos['Org.Unit'].isin(valid_org_codes)].copy()

# ==========================================
# 5. Header Banner
# ==========================================
st.markdown(
    f"""
    <div class="solico-header">
        <div>
            <div class="solico-header-title">داشبورد جامع تحلیل ساختار سازمانی و حیطه نظارت</div>
            <div class="solico-header-sub">Solico Group – Organizational Structure Analysis & OD Intelligence</div>
        </div>
        <div style="text-align: left;">
            <span style="background: rgba(255,255,255,0.2); padding: 6px 14px; border-radius: 20px; font-size: 13px;">
                واحدهای انتخابی: {len(filtered_units):,} | پست‌ها: {len(filtered_pos):,}
            </span>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# ==========================================
# 6. Exactly 5 Dedicated Dashboard Tabs
# ==========================================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📊 ۱. خلاصه مدیریتی (Executive Summary)",
    "🏢 ۲. سنجه‌های ابعادی و رهبری (DIM Metrics)",
    "⚖️ ۳. حیطه نظارت و انطباق (Span of Control)",
    "👥 ۴. نسبت رهبری به کارکنان (Leadership Ratio)",
    "🌳 ۵. کاوشگر ساختار سلسله‌مراتب (Hierarchy Explorer)"
])

# ----------------------------------------------------
# TAB 1: Executive Summary
# ----------------------------------------------------
with tab1:
    st.markdown("#### 🎯 کارت‌های شاخص کلیدی عملکرد (Executive KPIs)")

    total_positions_kpi = len(filtered_pos)
    total_active_emp_kpi = int(filtered_pos['Is_Active_Emp'].sum())
    total_vacant_pos_kpi = int(filtered_pos['Is_Vacant'].sum())

    # Units with supervisory span (> 0)
    supervising_units = filtered_units[filtered_units['Span_Position'] > 0]
    command_units_count = len(supervising_units)

    command_pos_ratio = (command_units_count / total_positions_kpi * 100) if total_positions_kpi > 0 else 0.0
    command_emp_ratio = (command_units_count / total_active_emp_kpi * 100) if total_active_emp_kpi > 0 else 0.0

    # Strict DAX rule: Filter out zero span
    emp_spans_positive = filtered_units[filtered_units['Span_Employee'] > 0]['Span_Employee']
    pos_spans_positive = filtered_units[filtered_units['Span_Position'] > 0]['Span_Position']

    med_span_emp = emp_spans_positive.median() if len(emp_spans_positive) > 0 else 0.0
    med_span_pos = pos_spans_positive.median() if len(pos_spans_positive) > 0 else 0.0

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">کل پست‌های سازمانی</div>
            <div class="kpi-val">{total_positions_kpi:,}</div>
            <div class="kpi-foot">شاغل: {total_active_emp_kpi:,} | بلاتصدی: {total_vacant_pos_kpi:,}</div>
        </div>
        """, unsafe_allow_html=True)
    with c2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">نسبت پست‌های فرماندهی</div>
            <div class="kpi-val">%{command_pos_ratio:.1f}</div>
            <div class="kpi-foot">Command Position Ratio</div>
        </div>
        """, unsafe_allow_html=True)
    with c3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">نسبت شاغلین فرماندهی</div>
            <div class="kpi-val">%{command_emp_ratio:.1f}</div>
            <div class="kpi-foot">Command Personnel Ratio</div>
        </div>
        """, unsafe_allow_html=True)
    with c4:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">میانه حیطه نظارت (شاغلین)</div>
            <div class="kpi-val">{med_span_emp:.1f}</div>
            <div class="kpi-foot">Median Span - Employee (بدون صفر)</div>
        </div>
        """, unsafe_allow_html=True)
    with c5:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">میانه حیطه نظارت (پستی)</div>
            <div class="kpi-val">{med_span_pos:.1f}</div>
            <div class="kpi-foot">Median Span - Position (بدون صفر)</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("##### 📈 مقایسه شاغلین فعال در برابر ظرفیت پست‌های مصوب بر حسب رده سازمانی (Position Level)")

    level_summary = filtered_pos.groupby('Position Level Text').agg(
        Active_Employees=('Is_Active_Emp', 'sum'),
        Total_Positions=('Position', 'count')
    ).reset_index()

    # Sort levels by volume
    level_summary = level_summary.sort_values(by='Total_Positions', ascending=False)

    fig_level = go.Figure()
    fig_level.add_trace(go.Bar(
        x=level_summary['Position Level Text'],
        y=level_summary['Active_Employees'],
        name='پرسنل شاغل فعال',
        marker_color=SOLICO_BLUE
    ))
    fig_level.add_trace(go.Bar(
        x=level_summary['Position Level Text'],
        y=level_summary['Total_Positions'],
        name='ظرفیت کل پست‌های مصوب',
        marker_color=SOLICO_CYAN
    ))
    fig_level.update_layout(
        barmode='group',
        template='plotly_white',
        height=380,
        margin=dict(l=20, r=20, t=25, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_level, use_container_width=True)

# ----------------------------------------------------
# TAB 2: DIM Metrics Matrix
# ----------------------------------------------------
with tab2:
    st.markdown("#### 🏢 ماتریس تحلیلی سنجه‌های ابعاد سازمانی (Dim 1 / Dim 2 / Dim 3)")
    st.caption("نمایش سنجه‌های نسبت فرماندهی، مجموع و میانه حیطه نظارت بر اساس تفکیک ابعاد گروه سولیکو")

    dim_matrix = filtered_units.groupby(['Dim 1', 'Dim 2']).agg(
        Units_Count=('Organizational unit', 'count'),
        Total_Positions=('Span_Position', 'sum'),
        Total_Employees=('Span_Employee', 'sum'),
        Med_Span_Pos=('Span_Position', lambda x: x[x > 0].median() if len(x[x > 0]) > 0 else 0.0),
        Med_Span_Emp=('Span_Employee', lambda x: x[x > 0].median() if len(x[x > 0]) > 0 else 0.0)
    ).reset_index()

    dim_matrix['Command_Pos_Ratio_%'] = (dim_matrix['Units_Count'] / dim_matrix['Total_Positions'] * 100).replace([np.inf, -np.inf], 0).fillna(0).round(1)
    dim_matrix['Command_Emp_Ratio_%'] = (dim_matrix['Units_Count'] / dim_matrix['Total_Employees'] * 100).replace([np.inf, -np.inf], 0).fillna(0).round(1)

    dim_matrix = dim_matrix.rename(columns={
        'Dim 1': 'بعد سطح ۱',
        'Dim 2': 'بعد سطح ۲',
        'Units_Count': 'تعداد واحدها',
        'Total_Positions': 'کل پست‌ها',
        'Total_Employees': 'کل شاغلین',
        'Med_Span_Pos': 'میانه حیطه پستی',
        'Med_Span_Emp': 'میانه حیطه شاغلین',
        'Command_Pos_Ratio_%': 'نسبت فرماندهی پستی (٪)',
        'Command_Emp_Ratio_%': 'نسبت فرماندهی پرسنلی (٪)'
    })

    st.dataframe(
        dim_matrix.style.background_gradient(subset=['میانه حیطه پستی', 'میانه حیطه شاغلین'], cmap='Blues'),
        use_container_width=True,
        height=450
    )

    csv_data = dim_matrix.to_csv(index=False).encode('utf-8-sig')
    st.download_button(
        label="📥 دانلود جدول سنجه‌های ابعادی (CSV)",
        data=csv_data,
        file_name="solico_dim_leadership_metrics.csv",
        mime="text/csv"
    )

# ----------------------------------------------------
# TAB 3: Span of Control Overview & Status
# ----------------------------------------------------
with tab3:
    st.markdown("#### ⚖️ تحلیل وضعیت و انطباق حیطه نظارت (Span of Control Compliance)")

    # Compliance logic
    def evaluate_span_status(span):
        if span == 0:
            return "بدون زیردست مستقیم (0)"
        elif span < 4:
            return "پایین‌تر از استاندارد (Below Standard)"
        elif 4 <= span <= 8:
            return "در حد استاندارد (Within Standard)"
        else:
            return "فراتر از استاندارد (Above Standard)"

    filtered_units['Span_Status'] = filtered_units[span_metric_col].apply(evaluate_span_status)
    status_summary = filtered_units['Span_Status'].value_counts().reset_index()
    status_summary.columns = ['وضعیت انطباق', 'تعداد واحدها']

    c_left, c_right = st.columns([1, 1])
    with c_left:
        st.markdown(f"##### توزیع وضعیت انطباق بر مبنای: **{global_calc_method}**")
        fig_donut = px.pie(
            status_summary,
            values='تعداد واحدها',
            names='وضعیت انطباق',
            hole=0.45,
            color_discrete_sequence=[SOLICO_BLUE, SOLICO_CYAN, SOLICO_AMBER, "#94A3B8"]
        )
        fig_donut.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=350)
        st.plotly_chart(fig_donut, use_container_width=True)

    with c_right:
        st.markdown("##### توزیع درصد انطباق به تفکیک ابعاد سازمانی (Dim 1)")
        dim1_status = filtered_units.groupby(['Dim 1', 'Span_Status']).size().unstack(fill_value=0)
        dim1_status_pct = dim1_status.div(dim1_status.sum(axis=1), axis=0) * 100

        fig_status_bar = px.bar(
            dim1_status_pct.reset_index(),
            x='Dim 1',
            y=list(dim1_status_pct.columns),
            title="توزیع ۱۰۰٪ انطباق حیطه نظارت",
            color_discrete_sequence=[SOLICO_AMBER, "#94A3B8", SOLICO_BLUE, SOLICO_CYAN]
        )
        fig_status_bar.update_layout(
            barmode='stack',
            template='plotly_white',
            height=350,
            margin=dict(t=35, b=20, l=20, r=20),
            yaxis_title="درصد",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_status_bar, use_container_width=True)

# ----------------------------------------------------
# TAB 4: Leadership-to-Staff Ratio
# ----------------------------------------------------
with tab4:
    st.markdown("#### 👥 نسبت رهبری و فرماندهی به کارکنان (Leadership-to-Staff Ratio)")
    st.caption("مقایسه حجم شاغلین در برابر پست‌ها در ابعاد سازمانی سطح ۲ (Dim 2)")

    dim2_lead = filtered_units.groupby('Dim 2').agg(
        Active_Employees=('Span_Employee', 'sum'),
        Total_Positions=('Span_Position', 'sum')
    ).reset_index()

    # Filter top 15 by positions
    dim2_lead = dim2_lead[dim2_lead['Total_Positions'] > 0].sort_values(by='Total_Positions', ascending=True).tail(15)

    fig_lead = go.Figure()
    fig_lead.add_trace(go.Bar(
        y=dim2_lead['Dim 2'],
        x=dim2_lead['Active_Employees'],
        name='پرسنل شاغل فعال',
        orientation='h',
        marker_color=SOLICO_BLUE
    ))
    fig_lead.add_trace(go.Bar(
        y=dim2_lead['Dim 2'],
        x=dim2_lead['Total_Positions'],
        name='ظرفیت پست‌های مصوب',
        orientation='h',
        marker_color=SOLICO_CYAN
    ))
    fig_lead.update_layout(
        barmode='group',
        template='plotly_white',
        height=480,
        margin=dict(l=20, r=20, t=20, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_lead, use_container_width=True)

# ----------------------------------------------------
# TAB 5: Hierarchy Explorer
# ----------------------------------------------------
with tab5:
    st.markdown("#### 🌳 کاوشگر سلسله‌مراتب و ردیابی سرپرست نهایی (Hierarchy Explorer)")
    st.caption("پیمایش ساختار سلسله‌مراتبی از ابعاد سازمانی تا واحدهای اجرایی و رؤسای قطعی (Final Head Position)")

    # Sunburst visual
    tree_source = filtered_units[filtered_units[span_metric_col] > 0].head(250)

    fig_tree = px.sunburst(
        tree_source,
        path=['Dim 1', 'Dim 2', 'Org Unit Long Text'],
        values=span_metric_col,
        color=span_metric_col,
        color_continuous_scale='Blues',
        title="نمای خورشیدی سلسله‌مراتب واحدهای سازمانی"
    )
    fig_tree.update_layout(height=520, margin=dict(t=40, b=20, l=20, r=20))
    st.plotly_chart(fig_tree, use_container_width=True)

    st.markdown("##### 📋 جزئیات واحدهای سازمانی و پست سرپرست نهایی (Recursive Final Head)")
    display_units = filtered_units[['Organizational unit', 'Org Unit Long Text', 'Dim 1', 'Dim 2', 'Direct_Head_Pos', 'Final Head Position', 'Span_Employee', 'Span_Position']].copy()
    display_units = display_units.rename(columns={
        'Organizational unit': 'کد واحد',
        'Org Unit Long Text': 'عنوان واحد سازمانی',
        'Dim 1': 'بعد ۱',
        'Dim 2': 'بعد ۲',
        'Direct_Head_Pos': 'پست مستقیم سرپرست',
        'Final Head Position': 'پست سرپرست نهایی',
        'Span_Employee': 'حیطه شاغلین',
        'Span_Position': 'حیطه پستی'
    })
    st.dataframe(display_units.head(100), use_container_width=True, height=300)
