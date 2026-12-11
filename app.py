# -*- coding: utf-8 -*-
"""
Solico Group - Organizational Development (OD) Dashboard
Streamlit Application matching Power BI OD Report Architecture
"""

import os
import base64
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# ==========================================
# 1. Page Configuration & Solico Styling
# ==========================================
st.set_page_config(
    page_title="Solico Group - OD Structure Analysis",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Colors
SOLICO_NAVY = "#002B49"
SOLICO_BLUE = "#005F9E"
SOLICO_CYAN = "#00A3E0"
SOLICO_AMBER = "#F39200"
SOLICO_BG = "#F8FAFC"
SOLICO_CARD = "#FFFFFF"

# Base64 Logo Loader
def get_base64_logo():
    logo_path = "[/mnt/data/solico_group_logo.png"](https://gapgpt.ir/api/v1/code_interpreter/v2.TEDN_-0jJ6Ms3W8TsLbXJLiOAKXO3XI_Zivkm7J_s-XnvZTv/c232ab7d-cfec-4265-b1f7-95cfc7723b9e/.eJwNzMEOgiAYAOB3-c_hClKqW1sdMsuLW8y1MfkDJU2cKJfWu-cDfN8XZq9HOECgUXE-3SVZv9Pk5tljV_hMiTSz-fEqciYusrSh_fBUeiL6UBYBVoBNNcnJtbpfCqSMVoq_CBqNZEuTmKiN4WQfo0HOKVN7vRhjOy2HamoW4l1n0cl6dPMgO1e7aOjrJ8DvD05GMN4:1xc5lT:AagHd2SupI_mgw401dDA5UM-XCxPTcdq4qPpFfEJHik/solico_group_logo.png%22)
    if os.path.exists(logo_path):
        with open(logo_path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    return ""

logo_base64 = get_base64_logo()

# CSS Styling with RTL support & clean typography
custom_css = f"""
<style>
    @font-face {{
        font-family: 'B Nazanin';
        src: local('B Nazanin');
    }}
    html, body, [class*="css"] {{
        font-family: 'B Nazanin', 'Segoe UI', Tahoma, sans-serif;
        direction: rtl;
        text-align: right;
    }}
    .main {{
        background-color: {SOLICO_BG};
    }}
    .block-container {{
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        padding-left: 2rem;
        padding-right: 2rem;
    }}
    /* Header Card */
    .header-card {{
        background: linear-gradient(135deg, {SOLICO_NAVY} 0%, {SOLICO_BLUE} 100%);
        color: white;
        padding: 22px 28px;
        border-radius: 14px;
        box-shadow: 0 4px 14px rgba(0, 43, 73, 0.12);
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 24px;
    }}
    .header-title {{
        font-size: 26px;
        font-weight: 700;
        margin: 0;
        color: #FFFFFF;
    }}
    .header-subtitle {{
        font-size: 14px;
        margin-top: 6px;
        color: #E2E8F0;
    }}
    /* Metric Card */
    .metric-card {{
        background-color: {SOLICO_CARD};
        border-radius: 12px;
        padding: 16px 20px;
        border: 1px solid #E2E8F0;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
        border-top: 4px solid {SOLICO_BLUE};
        text-align: center;
        height: 100%;
    }}
    .metric-label {{
        font-size: 13px;
        font-weight: 600;
        color: #64748B;
        margin-bottom: 6px;
    }}
    .metric-value {{
        font-size: 24px;
        font-weight: 700;
        color: {SOLICO_NAVY};
    }}
    .metric-subtext {{
        font-size: 11px;
        color: #94A3B8;
        margin-top: 4px;
    }}
    /* Sidebar */
    [data-testid="stSidebar"] {{
        background-color: #EEF2F6;
        border-left: 1px solid #CBD5E1;
    }}
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)


# ==========================================
# 2. Data Loading & Recursive Hierarchy Engine
# ==========================================
@st.cache_data(show_spinner=False)
def load_and_prepare_data():
    csv_file = "[/mnt/data/2026.11.03.csv"](https://gapgpt.ir/api/v1/code_interpreter/v2.TEDN_-0jJ6Ms3W8TsLbXJLiOAKXO3XI_Zivkm7J_s-XnvZTv/c232ab7d-cfec-4265-b1f7-95cfc7723b9e/eyJ1c2VyIjoidjIuVEVETl8tMGpKNk1zM1c4VHNMYlhKTGlPQUtYTzNYSV9aaXZrbTdKX3MtWG52WlR2IiwiY2hhdF90b2tlbiI6ImMyMzJhYjdkLWNmZWMtNDI2NS1iMWY3LTk1Y2ZjNzcyM2I5ZSIsImZpbGVfcGF0aCI6IjIwMjYuMTEuMDMuY3N2XCIifQ:1xc5lT:LGCGAifXquQblIK7X3pct0gvyuVQ916sCTACAT39VlM/2026.11.03.csv%22)
    xlsx_units_file = "[/mnt/data/2026.11.03.XLSX"](https://gapgpt.ir/api/v1/code_interpreter/v2.TEDN_-0jJ6Ms3W8TsLbXJLiOAKXO3XI_Zivkm7J_s-XnvZTv/c232ab7d-cfec-4265-b1f7-95cfc7723b9e/eyJ1c2VyIjoidjIuVEVETl8tMGpKNk1zM1c4VHNMYlhKTGlPQUtYTzNYSV9aaXZrbTdKX3MtWG52WlR2IiwiY2hhdF90b2tlbiI6ImMyMzJhYjdkLWNmZWMtNDI2NS1iMWY3LTk1Y2ZjNzcyM2I5ZSIsImZpbGVfcGF0aCI6IjIwMjYuMTEuMDMuWExTWFwiIn0:1xc5lT:n9VnDxOiTpf-qY0owXHHPEz5hQr6PBaS9MLSemixmWs/2026.11.03.XLSX%22)
    xlsx_dim_file = "[/mnt/data/2026.10.19.xlsx"](https://gapgpt.ir/api/v1/code_interpreter/v2.TEDN_-0jJ6Ms3W8TsLbXJLiOAKXO3XI_Zivkm7J_s-XnvZTv/c232ab7d-cfec-4265-b1f7-95cfc7723b9e/eyJ1c2VyIjoidjIuVEVETl8tMGpKNk1zM1c4VHNMYlhKTGlPQUtYTzNYSV9aaXZrbTdKX3MtWG52WlR2IiwiY2hhdF90b2tlbiI6ImMyMzJhYjdkLWNmZWMtNDI2NS1iMWY3LTk1Y2ZjNzcyM2I5ZSIsImZpbGVfcGF0aCI6IjIwMjYuMTAuMTkueGxzeFwiIn0:1xc5lT:u6P4riDWFn4NESI4K-UM3D79gjKcKXl5zpRo83ly5Mc/2026.10.19.xlsx%22)

    # 1. Positions / Employees Details (M01)
    df_pos = pd.read_csv(csv_file, low_memory=False)
    df_pos['Org.Unit'] = pd.to_numeric(df_pos['Org.Unit'], errors='coerce').fillna(0).astype(np.int64)
    df_pos['Position'] = pd.to_numeric(df_pos['Position'], errors='coerce').fillna(0).astype(np.int64)
    df_pos['Personnel No.'] = pd.to_numeric(df_pos['Personnel No.'], errors='coerce').fillna(0).astype(np.int64)
    
    # Vacancy strict rule: Personnel No. == 0
    df_pos['Is_Vacant'] = df_pos['Personnel No.'] == 0
    df_pos['Is_Active_Emp'] = df_pos['Personnel No.'] > 0

    # 2. Organizational Units Info
    df_units = pd.read_excel(xlsx_units_file)
    df_units['Organizational unit'] = pd.to_numeric(df_units['Organizational unit'], errors='coerce').fillna(0).astype(np.int64)
    if 'Parent Org Unit' in df_units.columns:
        df_units['Parent Org Unit'] = pd.to_numeric(df_units['Parent Org Unit'], errors='coerce').fillna(0).astype(np.int64)
    else:
        df_units['Parent Org Unit'] = 0

    # 3. Dimensions (Dim 1, Dim 2, Dim 3)
    excel_dim = pd.ExcelFile(xlsx_dim_file)
    sheet_name = 'HRMS' if 'HRMS' in excel_dim.sheet_names else excel_dim.sheet_names[0]
    df_dim = pd.read_excel(xlsx_dim_file, sheet_name=sheet_name)
    key_col = 'MD_HR_ORGANIZATION_CODE' if 'MD_HR_ORGANIZATION_CODE' in df_dim.columns else 'Org.Unit'
    df_dim['Org_Key'] = pd.to_numeric(df_dim[key_col], errors='coerce').fillna(0).astype(np.int64)
    
    cols_to_use = ['Org_Key', 'Dim 1', 'Dim 2', 'Dim 3']
    for c in ['Dim 1', 'Dim 2', 'Dim 3']:
        if c not in df_dim.columns:
            df_dim[c] = 'نامشخص'
    df_dim = df_dim[cols_to_use].drop_duplicates(subset=['Org_Key'])

    # Merge Dimensions
    df_units = df_units.merge(df_dim, left_on='Organizational unit', right_on='Org_Key', how='left')
    df_units['Dim 1'] = df_units['Dim 1'].fillna('سایر').astype(str)
    df_units['Dim 2'] = df_units['Dim 2'].fillna('سایر').astype(str)
    df_units['Dim 3'] = df_units['Dim 3'].fillna('سایر').astype(str)

    # Unit mapping dictionaries
    parent_map = dict(zip(df_units['Organizational unit'], df_units['Parent Org Unit']))
    name_map = dict(zip(df_units['Organizational unit'], df_units['Org Unit Long Text']))

    # Direct Head Position per Org Unit from df_units if available
    head_map = {}
    if 'Head Position' in df_units.columns:
        head_map = dict(zip(df_units['Organizational unit'], pd.to_numeric(df_units['Head Position'], errors='coerce').fillna(0).astype(np.int64)))

    # Position to Personnel mapping
    pos_personnel = dict(zip(df_pos['Position'], df_pos['Personnel No.']))

    # Recursive Upward Search for Final Head (Power Query FindFinalHead logic)
    final_head_map = {}
    for org_code, head_pos in head_map.items():
        curr_org = org_code
        curr_head = head_pos
        visited = set()
        final_head = curr_head

        while curr_org and curr_org not in visited:
            visited.add(curr_org)
            p_no = pos_personnel.get(curr_head, 0)
            if p_no > 0:
                final_head = curr_head
                break
            # Step up to parent unit
            p_org = parent_map.get(curr_org, 0)
            if p_org == 0 or p_org == curr_org:
                final_head = curr_head
                break
            curr_org = p_org
            curr_head = head_map.get(curr_org, 0)
            final_head = curr_head

        final_head_map[org_code] = final_head

    df_units['Final Head Position'] = df_units['Organizational unit'].map(final_head_map).fillna(0).astype(np.int64)

    # Calculate Span of Control per Unit (Direct descendants)
    emp_span = df_pos[df_pos['Is_Active_Emp']].groupby('Org.Unit')['Position'].count().to_dict()
    pos_span = df_pos.groupby('Org.Unit')['Position'].count().to_dict()

    df_units['Span_Employee'] = df_units['Organizational unit'].map(emp_span).fillna(0).astype(int)
    df_units['Span_Position'] = df_units['Organizational unit'].map(pos_span).fillna(0).astype(int)

    return df_pos, df_units, parent_map, name_map

df_pos, df_units, parent_map, name_map = load_and_prepare_data()


# ==========================================
# 3. Sidebar Filters (Cascading Dims)
# ==========================================
with st.sidebar:
    if logo_base64:
        st.markdown(
            f'<div style="text-align:center; padding-bottom:15px;">'
            f'<img src="data:image/png;base64,{logo_base64}" width="140">'
            f'</div>', unsafe_allow_html=True
        )
    st.markdown("### 🎛️ فیلترهای سلسله‌مراتبی (Dimensions)")

    # Dim 1
    dim1_options = ["همه"] + sorted(list(df_units['Dim 1'].unique()))
    sel_dim1 = st.selectbox("بعد سازمانی سطح ۱ (Dim 1):", dim1_options)

    # Dim 2
    if sel_dim1 != "همه":
        dim2_pool = df_units[df_units['Dim 1'] == sel_dim1]['Dim 2'].unique()
    else:
        dim2_pool = df_units['Dim 2'].unique()
    dim2_options = ["همه"] + sorted(list(dim2_pool))
    sel_dim2 = st.selectbox("بعد سازمانی سطح ۲ (Dim 2):", dim2_options)

    # Dim 3
    if sel_dim2 != "همه":
        dim3_pool = df_units[(df_units['Dim 1'] == sel_dim1) & (df_units['Dim 2'] == sel_dim2)]['Dim 3'].unique() if sel_dim1 != "همه" else df_units[df_units['Dim 2'] == sel_dim2]['Dim 3'].unique()
    else:
        dim3_pool = df_units['Dim 3'].unique() if sel_dim1 == "همه" else df_units[df_units['Dim 1'] == sel_dim1]['Dim 3'].unique()
    dim3_options = ["همه"] + sorted(list(dim3_pool))
    sel_dim3 = st.selectbox("بعد سازمانی سطح ۳ (Dim 3):", dim3_options)

    st.markdown("---")
    st.caption("Solico Group HR & OD Intelligence Engine v2.4")

# Filtering Data
filtered_units = df_units.copy()
if sel_dim1 != "همه":
    filtered_units = filtered_units[filtered_units['Dim 1'] == sel_dim1]
if sel_dim2 != "همه":
    filtered_units = filtered_units[filtered_units['Dim 2'] == sel_dim2]
if sel_dim3 != "همه":
    filtered_units = filtered_units[filtered_units['Dim 3'] == sel_dim3]

filtered_org_codes = set(filtered_units['Organizational unit'])
filtered_pos = df_pos[df_pos['Org.Unit'].isin(filtered_org_codes)].copy()


# ==========================================
# 4. Header Section
# ==========================================
st.markdown(
    f"""
    <div class="header-card">
        <div>
            <div class="header-title">تحلیل جامع ساختار سازمانی و حیطه نظارت</div>
            <div class="header-subtitle">Solico Group – Organizational Structure Analysis & OD Intelligence Dashboard</div>
        </div>
        <div>
            <span style="background: rgba(255,255,255,0.18); padding: 8px 16px; border-radius: 20px; font-size: 13px;">
                تعداد پست‌های تحت پوشش: {len(filtered_pos):,}
            </span>
        </div>
    </div>
    """,
    unsafe_allow_html=True
)


# ==========================================
# 5. Dashboard Tabs (Matching Power BI Pages)
# ==========================================
tab_exec, tab_dim_matrix, tab_span_overview, tab_leadership_ratio, tab_job_detail, tab_hierarchy = st.tabs([
    "📊 ۱. خلاصه مدیریتی (Executive Summary)",
    "🏢 ۲. ماتریس سنجه‌ها و رهبری (DIM Metrics)",
    "⚖️ ۳. حیطه نظارت و انطباق (Span of Control)",
    "👥 ۴. نسبت رهبری به کارکنان (Leadership Ratio)",
    "🔍 ۵. تحلیل تفصیلی رده‌ها و مشاغل (Span by Job)",
    "🌳 ۶. کاوشگر ساختار سلسله‌مراتب (Hierarchy Explorer)"
])


# ----------------------------------------------------
# TAB 1: Executive Summary
# ----------------------------------------------------
with tab_exec:
    st.markdown("#### کارت‌های شاخص کلیدی عملکرد (KPIs)")

    # Metrics calculation
    total_positions = len(filtered_pos)
    total_employees = (filtered_pos['Personnel No.'] > 0).sum()
    total_vacant = (filtered_pos['Personnel No.'] == 0).sum()

    # Management / Command count (Units with span > 0)
    lead_positions = filtered_units[filtered_units['Span_Position'] > 0]
    lead_count_pos = len(lead_positions)
    command_pos_ratio = (lead_count_pos / total_positions * 100) if total_positions > 0 else 0
    command_emp_ratio = (lead_count_pos / total_employees * 100) if total_employees > 0 else 0

    # Span Medians (excluding zero span records)
    med_span_emp = filtered_units[filtered_units['Span_Employee'] > 0]['Span_Employee'].median()
    med_span_pos = filtered_units[filtered_units['Span_Position'] > 0]['Span_Position'].median()

    kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
    with kpi1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">کل پست‌های سازمانی</div>
            <div class="metric-value">{total_positions:,}</div>
            <div class="metric-subtext">شاغل: {total_employees:,} | بلاتصدی: {total_vacant:,}</div>
        </div>
        """, unsafe_allow_html=True)
    with kpi2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">نسبت پست‌های فرماندهی</div>
            <div class="metric-value">%{command_pos_ratio:.1f}</div>
            <div class="metric-subtext">Command Position Ratio</div>
        </div>
        """, unsafe_allow_html=True)
    with kpi3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">نسبت شاغلین فرماندهی</div>
            <div class="metric-value">%{command_emp_ratio:.1f}</div>
            <div class="metric-subtext">Command Personnel Ratio</div>
        </div>
        """, unsafe_allow_html=True)
    with kpi4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">میانه حیطه نظارت (شاغلین)</div>
            <div class="metric-value">{med_span_emp if not np.isnan(med_span_emp) else 0:.1f}</div>
            <div class="metric-subtext">Median Span (Employee)</div>
        </div>
        """, unsafe_allow_html=True)
    with kpi5:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">میانه حیطه نظارت (پستی)</div>
            <div class="metric-value">{med_span_pos if not np.isnan(med_span_pos) else 0:.1f}</div>
            <div class="metric-subtext">Median Span (Position)</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    
    # Visual: Clustered Column Chart - Median Span by Position Level
    st.markdown("##### مقایسه میانه حیطه نظارت به تفکیک رده سازمانی (Position Level)")
    
    # Merge position levels with units
    pos_level_df = filtered_pos.groupby('Position Level Text').agg(
        Active_Employees=('Is_Active_Emp', 'sum'),
        Total_Positions=('Position', 'count')
    ).reset_index()

    fig_level = go.Figure()
    fig_level.add_trace(go.Bar(
        x=pos_level_df['Position Level Text'],
        y=pos_level_df['Active_Employees'],
        name='پرسنل فعال (شاغل)',
        marker_color=SOLICO_BLUE
    ))
    fig_level.add_trace(go.Bar(
        x=pos_level_df['Position Level Text'],
        y=pos_level_df['Total_Positions'],
        name='ظرفیت پست‌های مصوب',
        marker_color=SOLICO_CYAN
    ))
    fig_level.update_layout(
        barmode='group',
        template='plotly_white',
        height=380,
        margin=dict(l=20, r=20, t=30, b=50),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_level, use_container_width=True)


# ----------------------------------------------------
# TAB 2: Span & Leadership Metrics (DIM)
# ----------------------------------------------------
with tab_dim_matrix:
    st.markdown("#### ماتریس سلسله‌مراتبی ابعاد سازمانی (Dim 1 / Dim 2 / Dim 3)")
    
    dim_summary = filtered_units.groupby(['Dim 1', 'Dim 2']).agg(
        Unit_Count=('Organizational unit', 'count'),
        Total_Span_Emp=('Span_Employee', 'sum'),
        Total_Span_Pos=('Span_Position', 'sum'),
        Median_Span_Emp=('Span_Employee', lambda x: x[x > 0].median() if len(x[x > 0]) > 0 else 0),
        Median_Span_Pos=('Span_Position', lambda x: x[x > 0].median() if len(x[x > 0]) > 0 else 0)
    ).reset_index()

    dim_summary['Command Ratio'] = (dim_summary['Unit_Count'] / dim_summary['Total_Span_Pos'] * 100).replace([np.inf, -np.inf], 0).fillna(0).round(1)

    st.dataframe(
        dim_summary.style.background_gradient(subset=['Median_Span_Emp', 'Median_Span_Pos'], cmap='Blues'),
        use_container_width=True,
        height=400
    )


# ----------------------------------------------------
# TAB 3: Span of Control Overview & Status
# ----------------------------------------------------
with tab_span_overview:
    col_ctrl, col_donut = st.columns([1, 2])
    
    with col_ctrl:
        st.markdown("##### انتخاب روش محاسبه")
        calc_method = st.radio(
            "مبنای محاسبه حیطه نظارت:",
            ["بر مبنای شاغلین (Employee)", "بر مبنای پست‌ها (Position)"]
        )
        selected_span_col = 'Span_Employee' if "Employee" in calc_method else 'Span_Position'
        
        # Categorize span status
        def get_span_status(span):
            if span == 0:
                return "بدون زیردست (صفحه مستقیم)"
            elif span < 4:
                return "پایین‌تر از استاندارد (Below Standard)"
            elif 4 <= span <= 8:
                return "در حد استاندارد (Within Standard)"
            else:
                return "بالاتر از استاندارد (Above Standard)"

        filtered_units['Span_Status'] = filtered_units[selected_span_col].apply(get_span_status)
        status_counts = filtered_units['Span_Status'].value_counts().reset_index()
        status_counts.columns = ['وضعیت', 'تعداد']
        
    with col_donut:
        st.markdown(f"##### توزیع وضعیت انطباق حیطه نظارت ({calc_method})")
        fig_donut = px.pie(
            status_counts, 
            values='تعداد', 
            names='وضعیت', 
            hole=0.5,
            color_discrete_sequence=[SOLICO_BLUE, SOLICO_CYAN, SOLICO_AMBER, "#94A3B8"]
        )
        fig_donut.update_layout(margin=dict(t=20, b=20, l=20, r=20), height=340)
        st.plotly_chart(fig_donut, use_container_width=True)


# ----------------------------------------------------
# TAB 4: Leadership-to-Staff Ratio
# ----------------------------------------------------
with tab_leadership_ratio:
    st.markdown("#### مقایسه نسبت‌های رهبری و پرسنل به تفکیک ابعاد سازمانی (Dim 2)")
    
    dim2_stats = filtered_units.groupby('Dim 2').agg(
        Total_Units=('Organizational unit', 'count'),
        Total_Positions=('Span_Position', 'sum'),
        Total_Employees=('Span_Employee', 'sum')
    ).reset_index()
    
    dim2_stats = dim2_stats[dim2_stats['Total_Positions'] > 0].sort_values(by='Total_Positions', ascending=True).tail(15)
    
    fig_ratio = go.Figure()
    fig_ratio.add_trace(go.Bar(
        y=dim2_stats['Dim 2'],
        x=dim2_stats['Total_Employees'],
        name='تعداد شاغلین فعال',
        orientation='h',
        marker_color=SOLICO_BLUE
    ))
    fig_ratio.add_trace(go.Bar(
        y=dim2_stats['Dim 2'],
        x=dim2_stats['Total_Positions'],
        name='تعداد کل پست‌ها',
        orientation='h',
        marker_color=SOLICO_CYAN
    ))
    fig_ratio.update_layout(
        barmode='group',
        template='plotly_white',
        height=450,
        margin=dict(l=20, r=20, t=20, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    st.plotly_chart(fig_ratio, use_container_width=True)


# ----------------------------------------------------
# TAB 5: Span of Control (By Dim & Job)
# ----------------------------------------------------
with tab_job_detail:
    st.markdown("#### بررسی توزیع و پراکندگی حیطه نظارت")
    
    fig_box = px.box(
        filtered_units[filtered_units['Span_Employee'] > 0],
        x='Dim 1',
        y='Span_Employee',
        color='Dim 1',
        title="نمودار پراکندگی و جعبه‌ای حیطه نظارت شاغلین بر حسب بعد سطح ۱"
    )
    fig_box.update_layout(height=400, showlegend=False, template='plotly_white')
    st.plotly_chart(fig_box, use_container_width=True)


# ----------------------------------------------------
# TAB 6: Hierarchy Explorer
# ----------------------------------------------------
with tab_hierarchy:
    st.markdown("#### کاوشگر درختی واحدهای سازمانی (Sunburst View)")
    
    # Sunburst visual
    tree_data = filtered_units[filtered_units['Span_Position'] > 0].head(200)
    fig_sun = px.sunburst(
        tree_data,
        path=['Dim 1', 'Dim 2', 'Org Unit Long Text'],
        values='Span_Position',
        color='Span_Position',
        color_continuous_scale='Blues'
    )
    fig_sun.update_layout(height=520, margin=dict(t=20, b=20, l=20, r=20))
    st.plotly_chart(fig_sun, use_container_width=True)
