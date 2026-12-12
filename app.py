# -*- coding: utf-8 -*-
"""
Solico Group OD Analytics & Span of Control Dashboard
Full Enterprise Version - Replicating Power BI Specifications
"""

import base64
from io import BytesIO
from pathlib import Path
import re

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from PIL import Image, ImageDraw

APP_DIR = Path(__file__).resolve().parent
NAVY = '#002B49'
BLUE = '#005F9E'
CYAN = '#00A3E0'
AMBER = '#F39200'
GRAY = '#94A3B8'
RED = '#EF4444'
GREEN = '#10B981'
FONT = 'B Nazanin, Tahoma, Arial, sans-serif'
DIMS = ['Dim 1', 'Dim 2', 'Dim 3']
UNMAPPED = 'تعریف‌نشده'

# ==========================================
# 1. Page Configuration & Custom Icon
# ==========================================
icon = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
draw = ImageDraw.Draw(icon)
draw.rounded_rectangle((1, 1, 62, 62), radius=12, fill=NAVY)
draw.line((32, 24, 32, 41), fill='white', width=3)
draw.line((12, 34, 52, 34), fill='white', width=3)
for x in (12, 52):
    draw.line((x, 34, x, 41), fill='white', width=3)
draw.rounded_rectangle((22, 11, 42, 25), radius=3, fill='white')
for x in (12, 32, 52):
    draw.rounded_rectangle((x - 7, 41, x + 7, 53), radius=3, fill=CYAN)

st.set_page_config(
    page_title='SOLICO GROUP - OD & Span of Control',
    page_icon=icon,
    layout='wide',
    initial_sidebar_state='expanded',
)

# ==========================================
# 2. Asset Loader & RTL Styling
# ==========================================
def asset_base64(*filenames):
    for folder in (APP_DIR, APP_DIR / 'static', APP_DIR / 'data', Path('/mnt/data')):
        for filename in filenames:
            path = folder / filename
            if path.is_file():
                return base64.b64encode(path.read_bytes()).decode('ascii')
    return ''

font_base64 = asset_base64('B Nazanin.TTF', 'B-Nazanin.ttf')
logo_base64 = asset_base64('solico_group_logo.png', '15c8faadc2414982b0d3c59d8aca305d.webp')

font_face = ''
if font_base64:
    font_face = f"""
    @font-face {{
        font-family: 'B Nazanin';
        src: url(data:font/ttf;base64,{font_base64}) format('truetype');
        font-weight: normal;
        font-style: normal;
        font-display: swap;
    }}
    """

st.markdown(
    f"""
    <style>
    {font_face}
    [data-testid='stAppViewContainer'] {{
        direction: rtl;
    }}
    [data-testid='stMain'], [data-testid='stSidebar'] {{
        direction: rtl;
        text-align: right;
        font-family: {FONT};
    }}
    [data-testid='stSidebar'] {{
        background-color: #EEF2F6;
        border-left: 1px solid #CBD5E1;
    }}
    
    @media (max-width: 768px) {{
        [data-testid='stSidebar'] {{
            border-left: none !important;
            border-right: none !important;
            box-shadow: none !important;
        }}
        [data-testid='stSidebar'] > div:first-child {{
            border: none !important;
        }}
        .solico-header {{
            font-size: 19px !important;
            padding: 14px 10px !important;
        }}
        .kpi-card {{
            min-height: auto !important;
            margin-bottom: 8px !important;
        }}
        .kpi-value {{
            font-size: 22px !important;
        }}
    }}

    [data-testid='stMarkdownContainer'],
    [data-testid='stMarkdownContainer'] :is(h1, h2, h3, h4, h5, p, li),
    [data-testid='stWidgetLabel'] p,
    [data-testid='stMetricLabel'] p,
    [data-testid='stMetricValue'],
    [data-testid='stFileUploader'] :is(section, small, p),
    [data-testid='stSelectbox'] :is(input, [role='combobox']),
    [data-baseweb='select'] div,
    [data-baseweb='popover'] [role='option'],
    [data-baseweb='popover'] [role='option'] div,
    button p, [data-baseweb='tab'] p {{
        font-family: {FONT} !important;
    }}
    [data-baseweb='select'], [data-baseweb='popover'] [role='listbox'] {{
        direction: rtl;
        text-align: right;
    }}
    [data-baseweb='tab-list'] {{
        direction: rtl;
        gap: 8px;
    }}
    [data-baseweb='tab'] {{
        color: {NAVY};
        padding-inline: 14px;
        font-size: 16px;
    }}
    [data-baseweb='tab'][aria-selected='true'] {{
        color: {BLUE};
        font-weight: bold;
        border-bottom: 3px solid {BLUE};
    }}
    
    .solico-header {{
        background: linear-gradient(135deg, {NAVY}, {BLUE});
        color: white;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 22px;
        font-family: {FONT};
        font-size: 24px;
        text-align: center;
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
    }}
    .solico-header small {{
        display: block;
        font-size: 15px;
        margin-top: 5px;
        opacity: 0.88;
        letter-spacing: 1px;
    }}
    
    .kpi-card {{
        text-align: center;
        background: #FFFFFF;
        color: {NAVY};
        border: 1px solid #E2E8F0;
        border-top: 4px solid {BLUE};
        border-radius: 10px;
        min-height: 120px;
        padding: 14px;
        font-family: {FONT};
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        box-shadow: 0 2px 6px rgba(0,0,0,0.03);
    }}
    .kpi-value {{
        font-size: 26px;
        font-weight: bold;
        color: {NAVY};
        margin-top: 4px;
    }}
    .kpi-note {{
        color: #64748B;
        font-size: 13px;
        margin-top: 4px;
    }}
    
    .org-card-parent {{
        background: #F0F9FF;
        border: 2px solid {BLUE};
        border-radius: 12px;
        padding: 18px;
        text-align: center;
        color: {NAVY};
        font-family: {FONT};
        margin-bottom: 20px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }}
    .org-card-child {{
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 3px solid {CYAN};
        border-radius: 10px;
        padding: 14px;
        text-align: center;
        font-family: {FONT};
        min-height: 135px;
        margin-bottom: 12px;
        box-shadow: 0 2px 5px rgba(0,0,0,0.03);
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================
# 3. Numeric & Parsing Utilities
# ==========================================
def numeric(column):
    return pd.to_numeric(column.astype('string').str.strip(), errors='coerce')

def org_code(column):
    return numeric(column).fillna(0).astype('int64')

def positive_median(values):
    vals = pd.Series(values).dropna()
    vals = vals[vals > 0]
    return vals.median() if not vals.empty else 0.0

def median_label(value):
    return '—' if pd.isna(value) or value == 0 else f'{value:,.1f}'

def percent_label(numerator, denominator):
    return f'{numerator / denominator:.1%}' if denominator else '—'

def show_chart(fig, key, height=380, title_text=None, **layout):
    title_dict = dict(font=dict(size=16), x=0.5, xanchor='center')
    if title_text:
        title_dict['text'] = title_text
    elif 'title' in layout:
        val = layout.pop('title')
        if isinstance(val, str):
            title_dict['text'] = val
        elif isinstance(val, dict):
            title_dict.update(val)

    fig.update_layout(
        template='plotly_white',
        font=dict(family='B Nazanin, Tahoma', size=13, color=NAVY),
        title=title_dict,
        height=height,
        margin=dict(l=30, r=30, t=50, b=50),
        legend=dict(orientation='h', y=1.08, x=0.5, xanchor='center'),
        **layout,
    )
    st.plotly_chart(fig, use_container_width=True, key=key)

# ==========================================
# 4. Data Processing & Advanced SoC Engine
# ==========================================
COMMAND_RANKS = [
    'مدیر عامل',
    'معاونت/قائم مقام',
    'مدیر ارشد',
    'مدیر عالی',
    'مدیر',
    'رئیس',
    'سرگروه تخصصی',
    'سرگروه',
    'سرکارگر'
]

def normalize_text(text):
    if not isinstance(text, str):
        return ''
    t = text.replace('ي', 'ی').replace('ك', 'ک').replace('‌', ' ').strip()
    return re.sub(r'\s+', ' ', t)

def get_command_rank_weight(lvl_text):
    norm = normalize_text(lvl_text)
    for idx, rk in enumerate(reversed(COMMAND_RANKS)):
        if normalize_text(rk) in norm:
            return idx + 1
    return 0

def elect_unit_head(unit_positions, mode='position'):
    if unit_positions.empty:
        return None, 'No Positions', []
    
    if mode == 'personnel':
        candidates = unit_positions[unit_positions['Is_Active_Emp']].copy()
        if candidates.empty:
            return None, 'No Active Personnel', []
    else:
        candidates = unit_positions.copy()

    is_head_cands = candidates[candidates['Is_Head_Flag']]
    if not is_head_cands.empty:
        if len(is_head_cands) == 1:
            chosen = is_head_cands.iloc[0]
            return chosen['Position'], "Is Head ('X')", []
        cands_sorted = is_head_cands.sort_values(
            by=['Is_Active_Emp', 'Rank_Weight', 'Position'],
            ascending=[False, False, True]
        )
        chosen = cands_sorted.iloc[0]
        ties = cands_sorted.iloc[1:]['Position'].tolist()
        return chosen['Position'], "Is Head ('X') Tie-Break", ties

    command_cands = candidates[candidates['Rank_Weight'] > 0]
    if command_cands.empty:
        return None, 'No Command Post', []

    max_rank = command_cands['Rank_Weight'].max()
    top_cands = command_cands[command_cands['Rank_Weight'] == max_rank]

    if len(top_cands) == 1:
        chosen = top_cands.iloc[0]
        return chosen['Position'], f"Highest Rank ({chosen['Position Level Text']})", []

    top_sorted = top_cands.sort_values(
        by=['Is_Active_Emp', 'Position'],
        ascending=[False, True]
    )
    chosen = top_sorted.iloc[0]
    ties = top_sorted.iloc[1:]['Position'].tolist()
    rationale = f"Rank Tie ({chosen['Position Level Text']}) - Prefer Occupied/Smallest ID"
    return chosen['Position'], rationale, ties

def compute_hierarchical_spans(units_df, positions_df):
    children_map = {}
    for p, c in zip(units_df['Parent_Org_Code'], units_df['Organizational unit']):
        if p != 0 and p != c:
            children_map.setdefault(p, []).append(c)

    pos_by_unit = {}
    for uid, grp in positions_df.groupby('Org.Unit'):
        pos_by_unit[uid] = grp

    head_pos_dict = {}
    head_emp_dict = {}
    head_pos_info = {}
    head_emp_info = {}

    for uid in units_df['Organizational unit']:
        u_pos = pos_by_unit.get(uid, pd.DataFrame())
        hp, rat_p, ties_p = elect_unit_head(u_pos, mode='position')
        head_pos_dict[uid] = hp
        head_pos_info[uid] = {'head': hp, 'rationale': rat_p, 'ties': ties_p}
        
        he, rat_e, ties_e = elect_unit_head(u_pos, mode='personnel')
        head_emp_dict[uid] = he
        head_emp_info[uid] = {'head': he, 'rationale': rat_e, 'ties': ties_e}

    def get_span_for_unit(u_code, mode='position'):
        head_id = head_pos_dict.get(u_code) if mode == 'position' else head_emp_dict.get(u_code)
        if not head_id:
            return np.nan, []

        collected_items = set()
        visited_units = set([u_code])

        u_positions = pos_by_unit.get(u_code, pd.DataFrame())
        if not u_positions.empty:
            for _, r in u_positions.iterrows():
                if r['Position'] != head_id:
                    if mode == 'position':
                        collected_items.add(r['Position'])
                    elif r['Is_Active_Emp']:
                        collected_items.add(r['Personnel No.'])

        child_units = children_map.get(u_code, [])
        queue = list(child_units)

        while queue:
            curr_u = queue.pop(0)
            if curr_u in visited_units:
                continue
            visited_units.add(curr_u)

            curr_positions = pos_by_unit.get(curr_u, pd.DataFrame())
            curr_head = head_pos_dict.get(curr_u) if mode == 'position' else head_emp_dict.get(curr_u)

            if curr_positions.empty:
                queue.extend(children_map.get(curr_u, []))
                continue

            if curr_head:
                if mode == 'position':
                    collected_items.add(curr_head)
                else:
                    head_row = curr_positions[curr_positions['Position'] == curr_head]
                    if not head_row.empty and head_row.iloc[0]['Is_Active_Emp']:
                        collected_items.add(head_row.iloc[0]['Personnel No.'])
            else:
                for _, r in curr_positions.iterrows():
                    if mode == 'position':
                        collected_items.add(r['Position'])
                    elif r['Is_Active_Emp']:
                        collected_items.add(r['Personnel No.'])
                queue.extend(children_map.get(curr_u, []))

        return len(collected_items), list(collected_items)

    span_pos_list = []
    span_emp_list = []
    
    for uid in units_df['Organizational unit']:
        sp, _ = get_span_for_unit(uid, mode='position')
        se, _ = get_span_for_unit(uid, mode='personnel')
        span_pos_list.append(sp)
        span_emp_list.append(se)

    units_df['Span_Position'] = span_pos_list
    units_df['Span_Employee'] = span_emp_list
    units_df['Elected_Head_Pos'] = units_df['Organizational unit'].map(head_pos_dict)
    units_df['Elected_Head_Emp'] = units_df['Organizational unit'].map(head_emp_dict)
    units_df['Head_Pos_Rationale'] = units_df['Organizational unit'].map(lambda u: head_pos_info[u]['rationale'])
    units_df['Head_Emp_Rationale'] = units_df['Organizational unit'].map(lambda u: head_emp_info[u]['rationale'])
    units_df['Has_Tie_Pos'] = units_df['Organizational unit'].map(lambda u: len(head_pos_info[u]['ties']) > 0)
    units_df['Has_Tie_Emp'] = units_df['Organizational unit'].map(lambda u: len(head_emp_info[u]['ties']) > 0)
    
    return units_df

def load_and_process_od_data(csv_bytes, unit_bytes, dimension_bytes):
    positions = pd.read_csv(BytesIO(csv_bytes), low_memory=False)
    positions['Org.Unit'] = org_code(positions['Org.Unit'])
    positions['Position'] = org_code(positions['Position'])
    positions['Personnel No.'] = numeric(positions['Personnel No.'])

    personnel = positions['Personnel No.']
    positions['Is_Vacant'] = personnel.eq(0).fillna(False)
    positions['Is_Active_Emp'] = personnel.gt(0).fillna(False)
    
    positions['Position Level Text'] = positions.get('Position Level Text', pd.Series('نامشخص', index=positions.index)).fillna('نامشخص')
    positions['Position Text'] = positions.get('Position Text', pd.Series('نامشخص', index=positions.index)).fillna('نامشخص')
    positions['Is_Head_Flag'] = positions.get('Is Head', pd.Series('', index=positions.index)).astype(str).str.strip().str.upper() == 'X'
    positions['Rank_Weight'] = positions['Position Level Text'].apply(get_command_rank_weight)

    fn = positions.get('First Name', pd.Series('', index=positions.index)).fillna('')
    ln = positions.get('Last Name', pd.Series('', index=positions.index)).fillna('')
    positions['Employee_Name'] = (fn.astype(str) + ' ' + ln.astype(str)).str.strip().replace('', 'بلاتصدی')
    positions.loc[positions['Is_Vacant'], 'Employee_Name'] = 'بلاتصدی'

    units = pd.read_excel(BytesIO(unit_bytes), sheet_name='Sheet1')
    units['Organizational unit'] = org_code(units['Organizational unit'])
    units['Parent_Org_Code'] = org_code(units['Higher Org.Unit'])
    units['Org Unit Long Text'] = units['Org Unit Long Text'].fillna(units['Organizational unit'].astype(str))

    mapping_frames = []
    with pd.ExcelFile(BytesIO(dimension_bytes)) as workbook:
        for sheet, key in [('HRMS', 'MD_HR_ORGANIZATION_CODE'), ('HCM', 'Org.Unit')]:
            if sheet in workbook.sheet_names:
                mapping = workbook.parse(sheet, usecols=[key, *DIMS])
                mapping = mapping.rename(columns={key: 'Organizational unit'})
                mapping['Organizational unit'] = org_code(mapping['Organizational unit'])
                mapping = mapping.loc[mapping['Organizational unit'].ne(0)].copy()
                for dim in DIMS:
                    mapping[dim] = mapping[dim].astype('string').str.strip().replace('', pd.NA)
                mapping_frames.append(mapping)

    dimension_map = pd.concat(mapping_frames, ignore_index=True).drop_duplicates('Organizational unit', keep='first')
    units = units.merge(dimension_map, on='Organizational unit', how='left')
    units[DIMS] = units[DIMS].fillna(UNMAPPED)

    unit_lookup = units[['Organizational unit', 'Org Unit Long Text', *DIMS]]
    positions = positions.merge(unit_lookup, left_on='Org.Unit', right_on='Organizational unit', how='left', suffixes=('', '_unit'))

    units = compute_hierarchical_spans(units, positions)
    
    return positions, units

# ==========================================
# 5. Session State & Sidebar Flow
# ==========================================
if 'od_upload_generation' not in st.session_state:
    st.session_state['od_upload_generation'] = 0

def reopen_upload():
    st.session_state.pop('od_data', None)
    st.session_state['od_upload_generation'] += 1

with st.sidebar:
    if logo_base64:
        st.markdown(
            f'<div style="text-align:center; margin-bottom:15px;"><img src="data:image/png;base64,{logo_base64}" width="140"></div>', 
            unsafe_allow_html=True
        )
    if 'od_data' in st.session_state:
        st.button('بارگذاری مجدد دیتا', on_click=reopen_upload, use_container_width=True)

st.markdown('<div class="solico-header">داشبورد جامع تحلیل ساختار سازمانی و حیطه نظارت<small>SOLICO GROUP</small></div>', unsafe_allow_html=True)

if 'od_data' not in st.session_state:
    gen = st.session_state['od_upload_generation']
    with st.form(key=f'upload_form_{gen}'):
        c1 = st.file_uploader('2026.11.03.csv (پست‌های سازمانی)', type=['csv'], key=f'csv_{gen}')
        c2 = st.file_uploader('2026.11.03.XLSX (واحدهای سازمانی)', type=['xlsx'], key=f'units_{gen}')
        c3 = st.file_uploader('2026.10.19.xlsx (نگاشت ابعاد سازمانی)', type=['xlsx'], key=f'dims_{gen}')
        if st.form_submit_button('بارگذاری دیتا', type='primary', use_container_width=True):
            if c1 and c2 and c3:
                try:
                    with st.spinner('در حال پردازش داده‌ها و محاسبه گراف سلسله‌مراتب حیطه نظارت...'):
                        st.session_state['od_data'] = load_and_process_od_data(c1.getvalue(), c2.getvalue(), c3.getvalue())
                    st.rerun()
                except Exception as e:
                    st.error(f'خطا در بارگذاری و پردازش فایل‌ها: {e}')
    st.stop()

df_pos, df_units = st.session_state['od_data']
filtered_units = df_units.copy()

with st.sidebar:
    st.markdown('### DIMENSION')
    for dim in DIMS:
        opts = [None, *sorted([x for x in filtered_units[dim].dropna().unique() if x != UNMAPPED])]
        if UNMAPPED in filtered_units[dim].values:
            opts.append(UNMAPPED)
        sel = st.selectbox(dim, opts, format_func=lambda x: 'همه' if x is None else str(x), key=f'f_{dim}')
        if sel:
            filtered_units = filtered_units[filtered_units[dim] == sel]

filtered_pos = df_pos[df_pos['Org.Unit'].isin(filtered_units['Organizational unit'])].copy()

# ==========================================
# 6. Main Dashboard Tabs
# ==========================================
t1, t2, t3, t4, t5, t6 = st.tabs([
    'خلاصه مدیریتی',
    'DIM Metrics',
    'کاوشگر ساختار دولایه',
    'حیطه نظارت و انطباق',
    'نسبت رهبری',
    'سلسله‌مراتب'
])

# ------------------------------------------
# Tab 1: Executive Summary
# ------------------------------------------
with t1:
    c_exec = st.columns(5)
    elected_heads_pos = filtered_units['Elected_Head_Pos'].dropna().unique()
    elected_heads_emp = filtered_units['Elected_Head_Emp'].dropna().unique()
    
    metrics = [
        ('کل پست‌های سازمانی', f'{len(filtered_pos):,}', f"شاغل: {int(filtered_pos['Is_Active_Emp'].sum()):,} | بلاتصدی: {int(filtered_pos['Is_Vacant'].sum()):,}"),
        ('نسبت پست‌های فرماندهی', percent_label(len(elected_heads_pos), len(filtered_pos)), 'Command Position Ratio'),
        ('نسبت شاغلان فرماندهی', percent_label(len(elected_heads_emp), int(filtered_pos['Is_Active_Emp'].sum())), 'Command Personnel Ratio'),
        ('میانه حیطه (شاغل)', median_label(positive_median(filtered_units['Span_Employee'])), 'Median Span - Employee'),
        ('میانه حیطه (پست)', median_label(positive_median(filtered_units['Span_Position'])), 'Median Span - Position'),
    ]
    for col, (l, v, n) in zip(c_exec, metrics):
        col.markdown(f'<div class="kpi-card"><div>{l}</div><div class="kpi-value">{v}</div><div class="kpi-note">{n}</div></div>', unsafe_allow_html=True)
    
    st.write('')
    lv = filtered_pos.groupby('Position Level Text').agg(
        Active=('Is_Active_Emp', 'sum'),
        Total=('Position', 'size')
    ).reset_index().sort_values('Total', ascending=False)
    
    fig_lv = go.Figure([
        go.Bar(x=lv['Position Level Text'], y=lv['Active'], name='شاغلان فعال', marker_color=BLUE),
        go.Bar(x=lv['Position Level Text'], y=lv['Total'], name='کل پست‌ها (شامل بلاتصدی)', marker_color=CYAN)
    ])
    show_chart(fig_lv, 'lv_ch', barmode='group', title_text='توزیع پست‌های سازمانی و شاغلان در سطوح شغلی')

# ------------------------------------------
# Tab 2: DIM Metrics
# ------------------------------------------
with t2:
    st.markdown('#### ماتریس شاخص‌های ساختار بر اساس ابعاد سازمانی')
    
    def calc_dim_metrics(df_u, df_p):
        records = []
        for (d1, d2), grp in df_u.groupby(['Dim 1', 'Dim 2']):
            u_ids = grp['Organizational unit']
            p_sub = df_p[df_p['Org.Unit'].isin(u_ids)]
            total_pos = len(p_sub)
            active_emp = int(p_sub['Is_Active_Emp'].sum())
            cmd_heads = len(grp['Elected_Head_Pos'].dropna().unique())
            cmd_ratio = f"{(cmd_heads / total_pos):.1%}" if total_pos > 0 else '—'
            
            records.append({
                'بعد اول (Dim 1)': d1,
                'بعد دوم (Dim 2)': d2,
                'تعداد واحدها': len(grp),
                'کل پست‌ها': total_pos,
                'کل شاغلان': active_emp,
                'میانه حیطه پستی': median_label(positive_median(grp['Span_Position'])),
                'میانه حیطه پرسنلی': median_label(positive_median(grp['Span_Employee'])),
                'پست‌های فرماندهی': cmd_heads,
                'نسبت فرماندهی به کل': cmd_ratio
            })
        return pd.DataFrame(records)

    dim_summary = calc_dim_metrics(filtered_units, filtered_pos)
    st.dataframe(dim_summary, use_container_width=True, hide_index=True)

# ------------------------------------------
# Tab 3: Two-Level Hierarchy Drill-Down
# ------------------------------------------
with t3:
    st.markdown('#### کاوشگر تعاملی ساختار دو لایه و حیطه نظارت زیرمجموعه‌ها')
    
    root_id = 50003237 if 50003237 in df_units['Organizational unit'].values else df_units.iloc[0]['Organizational unit']
    if 'curr' not in st.session_state:
        st.session_state['curr'] = root_id
        
    curr = st.session_state['curr']
    if curr not in df_units['Organizational unit'].values:
        curr = root_id
        st.session_state['curr'] = root_id

    row = df_units[df_units['Organizational unit'] == curr].iloc[0]
    
    c_nav = st.columns([1.5, 1.5, 5])
    if row['Parent_Org_Code'] in df_units['Organizational unit'].values:
        if c_nav[0].button('بازگشت به والد ↑', use_container_width=True): 
            st.session_state['curr'] = row['Parent_Org_Code']
            st.rerun()
    if curr != root_id:
        if c_nav[1].button('بازگشت به رأس ساختار', use_container_width=True): 
            st.session_state['curr'] = root_id
            st.rerun()

    def get_all_subordinates(root):
        result = [root]
        queue = [root]
        while queue:
            p = queue.pop(0)
            subs = df_units.loc[df_units['Parent_Org_Code'] == p, 'Organizational unit'].tolist()
            result.extend(subs)
            queue.extend(subs)
        return list(set(result))

    sub_unit_ids = get_all_subordinates(curr)
    sub_units = df_units[df_units['Organizational unit'].isin(sub_unit_ids)]
    sub_pos = df_pos[df_pos['Org.Unit'].isin(sub_unit_ids)]

    sub_cmd_pos_heads = len(sub_units['Elected_Head_Pos'].dropna().unique())
    sub_cmd_emp_heads = len(sub_units['Elected_Head_Emp'].dropna().unique())
    sub_total_posts = len(sub_pos)
    sub_active_emp = int(sub_pos['Is_Active_Emp'].sum())

    kpi_col1, kpi_col2 = st.columns(2)
    kpi_col1.markdown(
        f'''<div class="kpi-card" style="border-top-color:{BLUE}">
            <div>نسبت فرماندهی به کل ( بر اساس تعداد پست‌ها)</div>
            <div class="kpi-value">{percent_label(sub_cmd_pos_heads, sub_total_posts)}</div>
            <div class="kpi-note">{sub_cmd_pos_heads:,} پست فرماندهی از {sub_total_posts:,} کل پست‌ها</div>
        </div>''', 
        unsafe_allow_html=True
    )
    kpi_col2.markdown(
        f'''<div class="kpi-card" style="border-top-color:{CYAN}">
            <div>نسبت فرماندهی به کل ( بر اساس پرسنل‌ها)</div>
            <div class="kpi-value">{percent_label(sub_cmd_emp_heads, sub_active_emp)}</div>
            <div class="kpi-note">{sub_cmd_emp_heads:,} شاغل فرمانده از {sub_active_emp:,} شاغل فعال</div>
        </div>''', 
        unsafe_allow_html=True
    )

    st.write('')

    dL, dR = st.columns([3, 2])
    with dL:
        span_pos_txt = f"{int(row['Span_Position'])}" if pd.notna(row['Span_Position']) else 'فاقد فرمانده'
        span_emp_txt = f"{int(row['Span_Employee'])}" if pd.notna(row['Span_Employee']) else 'فاقد فرمانده'
        tie_badge = " <span style='color:orange;'>[انتخاب با تساوی رده]</span>" if row['Has_Tie_Pos'] else ""
        
        st.markdown(
            f'''<div class="org-card-parent">
                <small>واحد انتخاب شده</small>
                <h3 style="margin:5px 0;">{row["Org Unit Long Text"]}</h3>
                <span>کد واحد: {row["Organizational unit"]} | حیطه نظارت پستی: <b>{span_pos_txt}</b> | حیطه نظارت پرسنلی: <b>{span_emp_txt}</b>{tie_badge}</span><br>
                <small style="color:#64748B;">منطق انتخاب سرپرست: {row['Head_Pos_Rationale']}</small>
            </div>''', 
            unsafe_allow_html=True
        )
        
        children = df_units[df_units['Parent_Org_Code'] == curr]
        if children.empty:
            st.info('این واحد سازمانی دارای زیرمجموعه مستقیم نمی‌باشد.')
        else:
            cols = st.columns(3)
            for idx, (_, ch) in enumerate(children.iterrows()):
                ch_p_txt = f"{int(ch['Span_Position'])}" if pd.notna(ch['Span_Position']) else '—'
                ch_e_txt = f"{int(ch['Span_Employee'])}" if pd.notna(ch['Span_Employee']) else '—'
                with cols[idx % 3]:
                    st.markdown(
                        f'''<div class="org-card-child">
                            <b>{ch["Org Unit Long Text"]}</b><br>
                            <small>کد: {ch["Organizational unit"]}</small><br>
                            <div style="margin-top:6px; font-size:13px;">
                                <span>حیطه پست: {ch_p_txt}</span> | <span>حیطه نفر: {ch_e_txt}</span>
                            </div>
                        </div>''', 
                        unsafe_allow_html=True
                    )
                    if st.button('تمرکز بر واحد', key=f'go_{ch["Organizational unit"]}', use_container_width=True):
                        st.session_state['curr'] = ch['Organizational unit']
                        st.rerun()

    with dR:
        zero_span_units = sub_units[(sub_units['Span_Position'] == 0) & (pd.notna(sub_units['Elected_Head_Pos']))]
        
        st.markdown(
            f'''<div class="kpi-card" style="border-top-color:{AMBER}">
                <div>پست‌های فرماندهی با حیطه نظارت صفر</div>
                <div class="kpi-value" style="color:{AMBER}">{len(zero_span_units):,}</div>
                <div class="kpi-note">دارای مسئولیت سازمانی بدون زیرمجموعه در شاخه جاری</div>
            </div>''', 
            unsafe_allow_html=True
        )
        
        with st.expander('مشاهده جزئیات پست‌های فرماندهی بدون زیرمجموعه (حیطه صفر)'):
            if not zero_span_units.empty:
                z_positions = df_pos[df_pos['Position'].isin(zero_span_units['Elected_Head_Pos'])]
                st.dataframe(
                    z_positions[[
                        'Position', 'Position Text', 'Position Level Text',
                        'Org.Unit', 'Org Unit Long Text', 'Employee_Name',
                        'Dim 1', 'Dim 2', 'Dim 3'
                    ]].rename(columns={
                        'Position': 'کد پست',
                        'Position Text': 'شرح پست',
                        'Position Level Text': 'رده سازمانی',
                        'Org.Unit': 'کد واحد',
                        'Org Unit Long Text': 'شرح واحد',
                        'Employee_Name': 'نام شاغل'
                    }),
                    hide_index=True,
                    use_container_width=True
                )
            else:
                st.caption('در شاخه جاری پست فرماندهی با حیطه صفر وجود ندارد.')

    st.write('---')
    st.markdown('##### ویژوال‌های تحلیلی شاخه تحت تمرکز')
    v_c1, v_c2 = st.columns(2)

    with v_c1:

        span_counts = sub_units['Span_Position'].fillna(0).astype(int).value_counts().sort_index()
        fig_span = go.Figure(go.Bar(
            x=span_counts.index.astype(str),
            y=span_counts.values,
            marker_color=BLUE,
            text=span_counts.values,
            textposition='outside',
            name='تعداد واحدها',
        ))
        show_chart(fig_span, 'branch_span_distribution', title_text='توزیع حیطه نظارت پستی در شاخه',
                   height=350, xaxis_title='تعداد پست‌های تحت نظارت', yaxis_title='تعداد واحدها')

    with v_c2:
        dim_counts = sub_units['Dim 1'].fillna(UNMAPPED).value_counts().head(12).sort_values()
        fig_dim = go.Figure(go.Bar(
            x=dim_counts.values,
            y=dim_counts.index,
            orientation='h',
            marker_color=CYAN,
            text=dim_counts.values,
            textposition='outside',
        ))
        show_chart(fig_dim, 'branch_dim_distribution', title_text='ترکیب واحدهای شاخه بر اساس بعد اول',
                   height=350, xaxis_title='تعداد واحدها', yaxis_title='بعد اول')

# ------------------------------------------
# Tab 4: Span of Control & Compliance
# ------------------------------------------
with t4:
    st.markdown('#### تحلیل حیطه نظارت و انطباق ساختار')
    threshold = st.selectbox('حد بالای حیطه نظارت قابل قبول', [5, 7, 10, 12], index=1, key='soc_threshold')
    eligible = filtered_units[filtered_units['Elected_Head_Pos'].notna()].copy()
    if eligible.empty:
        st.info('در فیلترهای انتخاب‌شده واحد دارای پست فرماندهی وجود ندارد.')
    else:
        span_vals = pd.to_numeric(eligible['Span_Position'], errors='coerce').fillna(0)
        zero_count = int(span_vals.eq(0).sum())
        compliant_count = int(span_vals.between(1, threshold).sum())
        high_count = int(span_vals.gt(threshold).sum())
        kpi = st.columns(4)
        summary = [
            ('واحدهای دارای فرمانده', f'{len(eligible):,}', 'بر مبنای پست فرماندهی منتخب'),
            ('در محدوده ۱ تا حد مجاز', f'{compliant_count:,}', percent_label(compliant_count, len(eligible))),
            ('بدون زیرمجموعه', f'{zero_count:,}', 'حیطه پستی برابر صفر'),
            (f'بالاتر از {threshold}', f'{high_count:,}', 'نیازمند بررسی ظرفیت نظارت'),
        ]
        for col, (label, value, note) in zip(kpi, summary):
            col.markdown(f'<div class="kpi-card"><div>{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>', unsafe_allow_html=True)

        left, right = st.columns(2)
        with left:
            bins = eligible['Span_Position'].fillna(0).astype(int).value_counts().sort_index()
            fig = go.Figure(go.Bar(x=bins.index.astype(str), y=bins.values, marker_color=BLUE,
                                   text=bins.values, textposition='outside'))
            show_chart(fig, 'soc_distribution', title_text='توزیع حیطه نظارت پستی',
                       xaxis_title='حیطه نظارت', yaxis_title='تعداد واحدها', height=400)
        with right:
            compliance = pd.DataFrame({
                'وضعیت': ['بدون زیرمجموعه', f'مجاز (۱ تا {threshold})', f'بالاتر از {threshold}'],
                'تعداد': [zero_count, compliant_count, high_count],
            })
            fig = px.pie(compliance, names='وضعیت', values='تعداد', hole=0.48,
                         color_discrete_sequence=[AMBER, GREEN, RED])
            show_chart(fig, 'soc_compliance', title_text='وضعیت انطباق حیطه نظارت', height=400)

        exceptions = eligible[(eligible['Span_Position'].fillna(0) == 0) |
                              (eligible['Span_Position'].fillna(0) > threshold)].copy()
        st.markdown('##### واحدهای نیازمند بررسی')
        if exceptions.empty:
            st.success('واحد خارج از محدوده انتخاب‌شده وجود ندارد.')
        else:
            exception_view = exceptions[[
                'Organizational unit', 'Org Unit Long Text', 'Dim 1', 'Dim 2',
                'Span_Position', 'Span_Employee', 'Elected_Head_Pos', 'Head_Pos_Rationale'
            ]].rename(columns={
                'Organizational unit': 'کد واحد', 'Org Unit Long Text': 'شرح واحد',
                'Dim 1': 'بعد اول', 'Dim 2': 'بعد دوم', 'Span_Position': 'حیطه پستی',
                'Span_Employee': 'حیطه پرسنلی', 'Elected_Head_Pos': 'پست فرمانده',
                'Head_Pos_Rationale': 'مبنای انتخاب فرمانده',
            }).sort_values('حیطه پستی', ascending=False)
            st.dataframe(exception_view, use_container_width=True, hide_index=True)

# ------------------------------------------
# Tab 5: Leadership Ratios
# ------------------------------------------
with t5:
    st.markdown('#### نسبت رهبری و سهم پست‌های فرماندهی')
    total_positions = len(filtered_pos)
    active_employees = int(filtered_pos['Is_Active_Emp'].sum())
    leader_positions = filtered_units['Elected_Head_Pos'].dropna().nunique()
    leader_employees = filtered_units['Elected_Head_Emp'].dropna().nunique()
    k1, k2, k3, k4 = st.columns(4)
    leader_cards = [
        ('نسبت فرماندهی به کل پست‌ها', percent_label(leader_positions, total_positions), f'{leader_positions:,} از {total_positions:,}'),
        ('نسبت فرماندهی به شاغلان', percent_label(leader_employees, active_employees), f'{leader_employees:,} از {active_employees:,}'),
        ('پست‌های فرماندهی منتخب', f'{leader_positions:,}', 'پست‌های یکتای سرپرستی'),
        ('فرماندهان شاغل یکتا', f'{leader_employees:,}', 'بر مبنای شماره پرسنلی'),
    ]
    for col, (label, value, note) in zip([k1, k2, k3, k4], leader_cards):
        col.markdown(f'<div class="kpi-card"><div>{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>', unsafe_allow_html=True)

    by_dim = []
    for dim_value, grp in filtered_units.groupby('Dim 1', dropna=False):
        ids = grp['Organizational unit']
        pos_grp = filtered_pos[filtered_pos['Org.Unit'].isin(ids)]
        heads_pos = grp['Elected_Head_Pos'].dropna().nunique()
        heads_emp = grp['Elected_Head_Emp'].dropna().nunique()
        by_dim.append({
            'بعد اول': UNMAPPED if pd.isna(dim_value) else dim_value,
            'کل پست‌ها': len(pos_grp),
            'شاغلان': int(pos_grp['Is_Active_Emp'].sum()),
            'پست فرماندهی': heads_pos,
            'فرمانده شاغل': heads_emp,
            'نسبت فرماندهی به پست': heads_pos / len(pos_grp) if len(pos_grp) else 0,
            'نسبت فرماندهی به شاغل': heads_emp / int(pos_grp['Is_Active_Emp'].sum()) if int(pos_grp['Is_Active_Emp'].sum()) else 0,
        })
    leadership = pd.DataFrame(by_dim)
    if leadership.empty:
        st.info('داده‌ای برای محاسبه نسبت رهبری در فیلترهای انتخاب‌شده موجود نیست.')
    else:
        show = leadership.sort_values('کل پست‌ها', ascending=False).head(15)
        fig = go.Figure([
            go.Bar(x=show['بعد اول'], y=show['نسبت فرماندهی به پست'], name='نسبت فرماندهی به پست', marker_color=BLUE),
            go.Bar(x=show['بعد اول'], y=show['نسبت فرماندهی به شاغل'], name='نسبت فرماندهی به شاغل', marker_color=CYAN),
        ])
        show_chart(fig, 'leadership_by_dim', title_text='مقایسه نسبت رهبری در ابعاد سازمانی',
                   barmode='group', yaxis_tickformat='.0%', height=430)
        leadership_display = leadership.copy()
        for col in ['نسبت فرماندهی به پست', 'نسبت فرماندهی به شاغل']:
            leadership_display[col] = leadership_display[col].map(lambda v: f'{v:.1%}')
        st.dataframe(leadership_display.sort_values('کل پست‌ها', ascending=False),
                     use_container_width=True, hide_index=True)

# ------------------------------------------
# Tab 6: Organizational Hierarchy
# ------------------------------------------
with t6:
    st.markdown('#### نمای سلسله‌مراتب واحدهای سازمانی')
    hierarchy = filtered_units.copy()
    if hierarchy.empty:
        st.info('واحدی با فیلترهای فعلی یافت نشد.')
    else:
        visible_ids = set(hierarchy['Organizational unit'].tolist())
        labels = hierarchy.set_index('Organizational unit')['Org Unit Long Text'].fillna('').to_dict()
        ids, parents, node_labels, values = [], [], [], []
        for _, unit in hierarchy.iterrows():
            uid = unit['Organizational unit']
            parent = unit['Parent_Org_Code']
            ids.append(str(uid))
            parents.append(str(parent) if parent in visible_ids and parent != uid else '')
            node_labels.append(str(labels.get(uid, uid)))
            values.append(max(1, int((filtered_pos['Org.Unit'] == uid).sum())))
        fig = go.Figure(go.Treemap(
            ids=ids, labels=node_labels, parents=parents, values=values,
            branchvalues='total',
            marker=dict(colors=values, colorscale=[[0, '#DCEEF8'], [1, BLUE]],
                        line=dict(color='white', width=1)),
            hovertemplate='<b>%{label}</b><br>پست‌ها: %{value}<extra></extra>',
            root=dict(color='#F1F5F9'),
        ))
        show_chart(fig, 'organizational_hierarchy', title_text='درخت واحدهای سازمانی (اندازه بر اساس تعداد پست)',
                   height=650, margin=dict(l=15, r=15, t=55, b=15))

        hierarchy_view = hierarchy[[
            'Organizational unit', 'Org Unit Long Text', 'Parent_Org_Code',
            'Dim 1', 'Dim 2', 'Dim 3', 'Span_Position', 'Span_Employee',
            'Elected_Head_Pos', 'Elected_Head_Emp'
        ]].copy()
        hierarchy_view['تعداد پست'] = hierarchy_view['Organizational unit'].map(
            filtered_pos.groupby('Org.Unit').size()
        ).fillna(0).astype(int)
        hierarchy_view = hierarchy_view.rename(columns={
            'Organizational unit': 'کد واحد', 'Org Unit Long Text': 'شرح واحد',
            'Parent_Org_Code': 'کد واحد والد', 'Dim 1': 'بعد اول', 'Dim 2': 'بعد دوم',
            'Dim 3': 'بعد سوم', 'Span_Position': 'حیطه پستی', 'Span_Employee': 'حیطه پرسنلی',
            'Elected_Head_Pos': 'پست فرمانده', 'Elected_Head_Emp': 'شماره پرسنلی فرمانده',
        }).sort_values(['کد واحد'])
        st.dataframe(hierarchy_view, use_container_width=True, hide_index=True)
