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
# 5. Automatic Data Loading & Sidebar Flow
# ==========================================
DEFAULT_FILES = {
    'csv': '2026.11.03.csv',
    'units': '2026.11.03.XLSX',
    'dims': '2026.10.19.xlsx',
}
DEFAULT_DIRS = (APP_DIR, APP_DIR / 'data', Path('/mnt/data'))

def find_default_files():
    """Find each expected source file in the supported local directories."""
    found = {}
    for role, filename in DEFAULT_FILES.items():
        found[role] = next(
            (folder / filename for folder in DEFAULT_DIRS
             if (folder / filename).is_file()),
            None,
        )
    return found

@st.cache_data(show_spinner='در حال بارگذاری خودکار داده‌ها...')
def load_auto_data(csv_path, units_path, dims_path, file_signatures):
    """Read and process local files; signatures invalidate cache when files change."""
    csv_bytes = Path(csv_path).read_bytes()
    units_bytes = Path(units_path).read_bytes()
    dims_bytes = Path(dims_path).read_bytes()
    return load_and_process_od_data(csv_bytes, units_bytes, dims_bytes)

if 'od_upload_generation' not in st.session_state:
    st.session_state['od_upload_generation'] = 0

def reopen_upload():
    st.session_state.pop('od_data', None)
    st.session_state.pop('auto_loaded', None)
    st.session_state['force_manual'] = True
    st.session_state['od_upload_generation'] += 1

DEFAULT_PATHS = find_default_files()
has_defaults = all(DEFAULT_PATHS.values())
if (has_defaults and 'od_data' not in st.session_state
        and not st.session_state.get('force_manual', False)):
    try:
        paths = [DEFAULT_PATHS[key] for key in ('csv', 'units', 'dims')]
        signatures = tuple((p.stat().st_size, p.stat().st_mtime_ns) for p in paths)
        st.session_state['od_data'] = load_auto_data(
            *(str(p) for p in paths), file_signatures=signatures
        )
        st.session_state['auto_loaded'] = True
    except Exception as e:
        st.error(f'خطا در بارگذاری خودکار داده‌ها: {e}')
        st.session_state['force_manual'] = True

with st.sidebar:
    if logo_base64:
        st.markdown(
            f'<div style="text-align:center; margin-bottom:15px;"><img src="data:image/png;base64,{logo_base64}" width="140"></div>',
            unsafe_allow_html=True
        )
    if st.session_state.get('auto_loaded', False):
        st.success('داده‌ها به صورت خودکار از سرور/سیستم بارگذاری شدند')
        st.button(
            'بارگذاری فایل‌های جدید (آپلود دستی)',
            on_click=reopen_upload,
            use_container_width=True,
        )
    elif 'od_data' in st.session_state:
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
                        st.session_state['od_data'] = load_and_process_od_data(
                            c1.getvalue(), c2.getvalue(), c3.getvalue()
                        )
                    st.session_state.pop('auto_loaded', None)
                    st.session_state.pop('force_manual', None)
                    st.rerun()
                except Exception as e:
                    st.error(f'خطا در بارگذاری و پردازش فایل‌ها: {e}')
    st.stop()

df_pos, df_units = st.session_state['od_data']

# ------------------------------------------
# Executive UI: reusable hierarchy + span analysis
# ------------------------------------------
import html

def esc(v):
    return html.escape(str(v if pd.notna(v) else '—'))

def fmtspan(v):
    return '—' if pd.isna(v) else f'{int(v):,}'

def descendants(root, frame):
    cmap = {}
    for p, c in zip(frame['Parent_Org_Code'], frame['Organizational unit']):
        if p != c:
            cmap.setdefault(p, []).append(c)
    found, queue = {root}, [root]
    while queue:
        p = queue.pop(0)
        for c in cmap.get(p, []):
            if c not in found:
                found.add(c); queue.append(c)
    return found

st.markdown(f"""
<style>
:root {{ --navy:{NAVY}; --blue:{BLUE}; --cyan:{CYAN}; --green:{GREEN}; --red:{RED}; }}
html,body,[class*="css"]{{font-family:'B Nazanin','Vazirmatn',Tahoma,Arial,sans-serif!important}}
[data-testid="stAppViewContainer"]{{direction:rtl;background:linear-gradient(145deg,#F8FAFC,#F1F6FA,#F8FAFC)}}
[data-testid="stMain"],[data-testid="stSidebar"]{{direction:rtl;text-align:right}}
[data-testid="stSidebar"]{{background:#F1F5F9;border-left:1px solid #DCE5ED}}
.block-container{{max-width:1500px;padding-top:1.1rem;padding-bottom:3rem}}
.stButton>button,.stDownloadButton>button{{border-radius:12px;border:1px solid #D7E3EC;background:white;color:#002B49;font-weight:700;box-shadow:0 4px 12px #002b4910}}
.stButton>button:hover,.stDownloadButton>button:hover{{border-color:#00A3E0;color:#005F9E}}
.solico-header{{padding:20px 26px;border-radius:20px;margin:0 0 15px;background:linear-gradient(120deg,#002B49,#005F9E 70%,#00A3E0 130%);box-shadow:0 14px 32px #002b4929;color:white;font-size:28px;font-weight:900}}
.solico-header small{{display:block;color:#DCEFFA;font-size:14px;font-weight:500}}
.explorer-banner{{padding:20px 25px;border-radius:20px;margin:4px 0 14px;background:linear-gradient(120deg,#002B49,#005F9E 70%,#00A3E0 130%);box-shadow:0 14px 32px #002b4929;color:white}}
.explorer-banner h2{{color:white;font-size:27px;margin:0 0 3px}}.explorer-banner p{{color:#DCEFFA;margin:0}}
.breadcrumb{{direction:rtl;display:flex;flex-wrap:wrap;gap:8px;padding:12px 16px;margin-bottom:15px;background:#ffffffcc;border:1px solid #E2E8F0;border-radius:14px;color:#64748B}}
.crumb{{color:#005F9E;font-weight:700}}.crumb-current{{color:#002B49;font-weight:900}}.crumb-sep{{color:#94A3B8}}
.section-heading{{color:#002B49;font-size:20px;font-weight:900;margin:18px 0 11px}}
.kpi-card{{height:100%;min-height:120px;padding:15px 17px;border-radius:17px;background:#fffffff0;border:1px solid #E2E8F0;box-shadow:0 8px 24px #0f172a0e;border-top:3px solid #00A3E0;text-align:right}}
.kpi-label{{color:#475569;font-size:14px;font-weight:700}}.kpi-value{{color:#002B49;font-size:28px;font-weight:900;margin:7px 0 4px}}.kpi-note{{color:#64748B;font-size:12px}}
.hero-card{{padding:21px 23px;margin:10px 0 16px;border-radius:20px;background:linear-gradient(135deg,#fff,#eff8fdee);border:1px solid #CFE3EF;box-shadow:0 12px 30px #002b4914}}
.hero-title{{color:#002B49;font-size:22px;font-weight:900;margin:5px 0}}.hero-sub{{color:#64748B;font-size:13px}}
.hero-grid{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:15px}}
.hero-item{{padding:11px 13px;border-radius:13px;background:#ffffffd9;border:1px solid #E2E8F0}}.hero-label{{display:block;font-size:12px;color:#64748B;margin-bottom:4px}}.hero-value{{color:#0F172A;font-weight:800;font-size:14px;overflow-wrap:anywhere}}
.pill{{display:inline-block;padding:4px 10px;margin:3px;border-radius:99px;font-size:12px;font-weight:800;border:1px solid #D6E8F2;background:#EFF8FC;color:#005F9E}}
.pill-green{{color:#047857;background:#ECFDF5;border-color:#A7F3D0}}.pill-red{{color:#B91C1C;background:#FEF2F2;border-color:#FECACA}}.pill-slate{{color:#475569;background:#F1F5F9}}
.unit-card{{min-height:180px;padding:16px;margin:4px 0 8px;border-radius:18px;background:#fff;border:1px solid #E2E8F0;border-top:3px solid #00A3E0;box-shadow:0 7px 20px #0f172a0e}}
.unit-name{{color:#002B49;font-size:17px;font-weight:900;line-height:1.45;min-height:48px}}.unit-code{{color:#64748B;font-size:12px;margin:4px 0 9px}}
@media(max-width:850px){{.hero-grid{{grid-template-columns:repeat(2,1fr)}}.explorer-banner h2{{font-size:23px}}}}
</style>
""", unsafe_allow_html=True)

all_units = df_units.copy()
if all_units.empty:
    st.error('داده‌ای برای نمایش موجود نیست.'); st.stop()

# Persistent dimension slicers apply to both tabs; stored in sidebar.
filtered_units = all_units.copy()
with st.sidebar:
    st.markdown('### فیلترهای ابعاد سازمانی')
    for dim in DIMS:
        vals = [str(x) for x in filtered_units[dim].dropna().unique() if str(x) != UNMAPPED]
        opts = [None, *sorted(vals)]
        if UNMAPPED in filtered_units[dim].astype(str).values:
            opts.append(UNMAPPED)
        sel = st.selectbox(dim, opts, format_func=lambda x: 'همه' if x is None else str(x), key=f'global_filter_{dim}')
        if sel is not None:
            filtered_units = filtered_units[filtered_units[dim].astype(str).eq(str(sel))]

st.markdown('<div class="solico-header">داشبورد جامع تحلیل ساختار سازمانی و حیطه نظارت<small>SOLICO GROUP · تحلیل مدیریتی منابع انسانی</small></div>', unsafe_allow_html=True)
tab_explorer, tab_span = st.tabs(['گزارش واحدهای سازمانی', 'وضعیت حیطه نظارت‌ها'])

# --- Tab 1: Organizational unit and hierarchy explorer ---
with tab_explorer:
    st.markdown("<div class='explorer-banner'><h2>کاوشگر ساختار سازمانی</h2><p>گزارش جامع واحدها، حرکت در سلسله‌مراتب و تحلیل زیرشاخه</p></div>", unsafe_allow_html=True)
    ids = set(all_units['Organizational unit'])
    eligible = filtered_units.copy() if not filtered_units.empty else all_units.copy()
    roots = all_units.loc[~all_units['Parent_Org_Code'].isin(ids), 'Organizational unit']
    root_id = 50003237 if 50003237 in ids else (roots.iloc[0] if not roots.empty else all_units.iloc[0]['Organizational unit'])
    if 'curr' not in st.session_state or st.session_state['curr'] not in ids:
        st.session_state['curr'] = root_id
    # Unit picker is a convenient navigation aid; parent/child controls below remain available.
    by_id = all_units.set_index('Organizational unit', drop=False)
    options = eligible['Organizational unit'].tolist()
    if st.session_state['curr'] not in options: options = [st.session_state['curr'], *options]
    curr = st.selectbox('انتخاب واحد برای کاوش', options, index=options.index(st.session_state['curr']),
                        format_func=lambda u: f"{u} · {by_id.loc[u, 'Org Unit Long Text']}", key='explorer_unit_picker')
    if curr != st.session_state['curr']:
        st.session_state['curr'] = curr
    row = by_id.loc[curr]
    chain=[]; seen=set(); walk=curr
    while walk in ids and walk not in seen:
        seen.add(walk); chain.append(walk); p=by_id.loc[walk,'Parent_Org_Code']
        if p not in ids or p == walk: break
        walk=p
    chain.reverse(); crumbs=['<span class="crumb">ریشه</span>']
    for i,uid in enumerate(chain):
        crumbs.extend(['<span class="crumb-sep">‹</span>', f'<span class="{"crumb-current" if i==len(chain)-1 else "crumb"}">{esc(by_id.loc[uid,"Org Unit Long Text"])}</span>'])
    st.markdown('<div class="breadcrumb">'+''.join(crumbs)+'</div>', unsafe_allow_html=True)
    nav1,nav2,nav3=st.columns([1.4,1.4,4.2]); parent=row['Parent_Org_Code']
    if parent in ids and parent!=curr and nav1.button('↑ بازگشت به والد',use_container_width=True,key='nav_parent'):
        st.session_state['curr']=parent; st.rerun()
    if curr!=root_id and nav2.button('بازگشت به ریشه',use_container_width=True,key='nav_root'):
        st.session_state['curr']=root_id; st.rerun()
    nav3.caption(f"واحد جاری: {row['Org Unit Long Text']} · کد {curr:,}")
    sub_ids=descendants(curr,all_units); sub_units=all_units[all_units['Organizational unit'].isin(sub_ids)].copy(); sub_pos=df_pos[df_pos['Org.Unit'].isin(sub_ids)].copy()
    cmdp=sub_units['Elected_Head_Pos'].dropna().nunique(); cmde=sub_units['Elected_Head_Emp'].dropna().nunique(); total=len(sub_pos); active=int(sub_pos['Is_Active_Emp'].sum()); vacant=int(sub_pos['Is_Vacant'].sum())
    st.markdown('<div class="section-heading">شاخص‌های کلیدی زیرشاخه</div>',unsafe_allow_html=True)
    kpis=[('نسبت فرماندهی به کل پست‌ها',percent_label(cmdp,total),f'{cmdp:,} پست فرماندهی از {total:,} پست',BLUE),('نسبت فرماندهی به کل پرسنل',percent_label(cmde,active),f'{cmde:,} فرمانده شاغل از {active:,} نفر',CYAN),('پست‌ها و شاغلان فعال',f'{total:,} / {active:,}',f'{len(sub_units):,} واحد · {vacant:,} بلاتصدی',GREEN),('میانه حیطه نظارت پستی',median_label(positive_median(sub_units['Span_Position'])),f"میانه پرسنلی: {median_label(positive_median(sub_units['Span_Employee']))}",'#F39200')]
    for col,(label,value,note,color) in zip(st.columns(4),kpis):
        col.markdown(f'<div class="kpi-card" style="border-top-color:{color}"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>',unsafe_allow_html=True)
    headid=row['Elected_Head_Pos']; headrow=df_pos[df_pos['Position'].eq(headid)] if pd.notna(headid) else pd.DataFrame()
    headpos=headrow.iloc[0]['Position Text'] if not headrow.empty else 'پست فرمانده انتخاب نشده'; headrank=headrow.iloc[0]['Position Level Text'] if not headrow.empty else '—'; person=headrow.iloc[0]['Employee_Name'] if not headrow.empty else '—'
    heademp=row['Elected_Head_Emp'] if pd.notna(row['Elected_Head_Emp']) else '—'; direct=df_pos[df_pos['Org.Unit'].eq(curr)]
    tie='<span class="pill pill-slate">انتخاب با رفع تساوی</span>' if bool(row.get('Has_Tie_Pos',False)) else ''
    st.markdown(f"""<div class="hero-card"><span class="pill">واحد منتخب</span>{tie}<div class="hero-title">{esc(row['Org Unit Long Text'])}</div><div class="hero-sub">کد واحد: {curr:,} · {' · '.join(esc(row[d]) for d in DIMS if pd.notna(row[d]) and str(row[d])!=UNMAPPED) or '—'}</div><div class="hero-grid">
    <div class="hero-item"><span class="hero-label">رئیس / پست فرمانده منتخب</span><span class="hero-value">{esc(headpos)} · {esc(person)}</span></div>
    <div class="hero-item"><span class="hero-label">رده و شماره پرسنلی</span><span class="hero-value">{esc(headrank)} · {esc(heademp)}</span></div>
    <div class="hero-item"><span class="hero-label">منطق انتخاب</span><span class="hero-value">{esc(row['Head_Pos_Rationale'])}</span></div>
    <div class="hero-item"><span class="hero-label">پست و شاغل مستقیم</span><span class="hero-value">{len(direct):,} پست · {int(direct['Is_Active_Emp'].sum()):,} شاغل</span></div>
    <div class="hero-item"><span class="hero-label">حیطه نظارت پستی</span><span class="hero-value">{fmtspan(row['Span_Position'])} پست</span></div>
    <div class="hero-item"><span class="hero-label">حیطه نظارت پرسنلی</span><span class="hero-value">{fmtspan(row['Span_Employee'])} نفر</span></div>
    <div class="hero-item"><span class="hero-label">واحدهای زیرشاخه</span><span class="hero-value">{len(sub_units)-1:,} واحد</span></div>
    <div class="hero-item"><span class="hero-label">وضعیت پست فرمانده</span><span class="hero-value">{'شاغل' if not headrow.empty and bool(headrow.iloc[0]['Is_Active_Emp']) else 'بلاتصدی / نامشخص'}</span></div></div></div>""",unsafe_allow_html=True)
    children=all_units[all_units['Parent_Org_Code'].eq(curr)]
    st.markdown('<div class="section-heading">واحدهای زیرمجموعه مستقیم</div>',unsafe_allow_html=True)
    if children.empty: st.info('این واحد سازمانی زیرمجموعه مستقیمی ندارد.')
    for i,(_,ch) in enumerate(children.iterrows()):
        cid=ch['Organizational unit']; p=df_pos[df_pos['Org.Unit'].eq(cid)]; ac=int(p['Is_Active_Emp'].sum()); vc=int(p['Is_Vacant'].sum())
        if i%3==0: cols=st.columns(3)
        with cols[i%3]:
            st.markdown(f"<div class='unit-card'><div class='unit-name'>{esc(ch['Org Unit Long Text'])}</div><div class='unit-code'>کد: {cid:,} · رده: {esc(ch['Dim 3'])}</div><span class='pill'>حیطه پست: {fmtspan(ch['Span_Position'])}</span><span class='pill'>حیطه نفر: {fmtspan(ch['Span_Employee'])}</span><span class='pill pill-green'>شاغل: {ac:,}</span><span class='pill {'pill-red' if vc else 'pill-slate'}'>{'بلاتصدی: '+format(vc,',') if vc else 'بدون بلاتصدی'}</span></div>",unsafe_allow_html=True)
            if st.button('تمرکز بر این واحد ↙',key=f'go_{cid}',use_container_width=True): st.session_state['curr']=cid; st.rerun()
    st.markdown('<div class="section-heading">تحلیل‌های زیرشاخه جاری</div>',unsafe_allow_html=True)
    c1,c2=st.columns(2)
    with c1:
        pc=sub_units['Span_Position'].fillna(0).astype(int).value_counts().sort_index(); ec=sub_units['Span_Employee'].fillna(0).astype(int).value_counts().sort_index(); xs=sorted(set(pc.index)|set(ec.index))
        fig=go.Figure([go.Bar(x=list(map(str,xs)),y=[int(pc.get(x,0)) for x in xs],name='حیطه پستی',marker_color=BLUE,text=[int(pc.get(x,0)) for x in xs],textposition='outside'),go.Bar(x=list(map(str,xs)),y=[int(ec.get(x,0)) for x in xs],name='حیطه پرسنلی',marker_color=CYAN,text=[int(ec.get(x,0)) for x in xs],textposition='outside')])
        show_chart(fig,'explorer_span',title_text='توزیع حیطه نظارت پست‌ها و شاغلان',barmode='group',height=370,xaxis_title='حیطه نظارت',yaxis_title='تعداد واحدها')
    with c2:
        headids=sub_units['Elected_Head_Pos'].dropna().unique().tolist(); ranks=df_pos[df_pos['Position'].isin(headids)]['Position Level Text'].fillna('نامشخص').value_counts()
        if ranks.empty: ranks=pd.Series({'فاقد پست فرمانده':1})
        fig=go.Figure(go.Pie(labels=ranks.index.astype(str),values=ranks.values,hole=.6,textinfo='label+value+percent',marker=dict(colors=['#005F9E','#00A3E0','#10B981','#F39200','#8B5CF6','#EF4444','#94A3B8'])))
        show_chart(fig,'explorer_ranks',title_text='توزیع رده‌های فرماندهی در زیرشاخه',height=370)
    c3,c4=st.columns(2)
    with c3:
        fig=go.Figure(go.Pie(labels=['شاغل فعال','بلاتصدی'],values=[active,vacant],hole=.6,textinfo='label+value+percent',marker=dict(colors=[GREEN,RED])))
        show_chart(fig,'explorer_status',title_text='وضعیت تصدی پست‌های زیرشاخه',height=340)
    with c4:
        st.markdown(f'<div class="section-heading">خلاصه وضعیت تصدی</div><div class="kpi-card" style="border-top-color:{GREEN}"><div class="kpi-label">کل پست‌های زیرشاخه</div><div class="kpi-value">{total:,}</div><div class="kpi-note">{active:,} شاغل فعال · {vacant:,} پست بلاتصدی</div></div>',unsafe_allow_html=True)
    st.markdown('<div class="section-heading">جدول تفصیلی پست‌های زیرشاخه</div>',unsafe_allow_html=True)
    mode=st.radio('دامنه جدول',['پست‌های حیطه صفر','تمام پست‌های زیرشاخه'],horizontal=True,key='explorer_mode')
    if mode=='پست‌های حیطه صفر':
        zero=set(sub_units.loc[sub_units['Span_Position'].eq(0)&sub_units['Elected_Head_Pos'].notna(),'Elected_Head_Pos']); table=sub_pos[sub_pos['Position'].isin(zero)].copy()
    else: table=sub_pos.copy()
    query=st.text_input('جستجو در جدول (شرح پست، واحد، شاغل، رده یا کد)',key='explorer_search',placeholder='عبارت موردنظر را وارد کنید…')
    if query.strip() and not table.empty:
        sc=[x for x in ['Position','Position Text','Position Level Text','Org.Unit','Org Unit Long Text','Employee_Name','Dim 1','Dim 2','Dim 3'] if x in table]
        table=table[table[sc].astype(str).apply(lambda x:x.str.contains(query.strip(),case=False,na=False)).any(axis=1)]
    lookup=all_units.set_index('Organizational unit'); table['حیطه پستی واحد']=table['Org.Unit'].map(lookup['Span_Position']); table['حیطه پرسنلی واحد']=table['Org.Unit'].map(lookup['Span_Employee'])
    cols=[x for x in ['Position','Position Text','Position Level Text','Org.Unit','Org Unit Long Text','Employee_Name','Is_Active_Emp','حیطه پستی واحد','حیطه پرسنلی واحد'] if x in table]
    shown=table[cols].rename(columns={'Position':'کد پست','Position Text':'شرح پست','Position Level Text':'رده سازمانی','Org.Unit':'کد واحد','Org Unit Long Text':'شرح واحد','Employee_Name':'نام شاغل','Is_Active_Emp':'شاغل فعال'})
    st.caption(f'{len(shown):,} ردیف · خروجی CSV با کدگذاری UTF-8')
    st.download_button('دانلود جدول CSV',shown.to_csv(index=False).encode('utf-8-sig'),'hierarchy_explorer_positions.csv','text/csv')
    st.dataframe(shown,use_container_width=True,hide_index=True,height=440)

# --- Tab 2: Span of control status ---
with tab_span:
    st.markdown("<div class='explorer-banner'><h2>وضعیت حیطه نظارت‌ها</h2><p>طبقه‌بندی واحدها بر پایه تعداد گزارش‌دهندگان مستقیم به مدیر واحد</p></div>", unsafe_allow_html=True)
    top1,top2,top3=st.columns([1,1,2])
    with top1:
        min_std=st.number_input('حد پایین بازه استاندارد',min_value=0,max_value=50,value=3,step=1,key='span_min')
    with top2:
        max_std=st.number_input('حد بالای بازه استاندارد',min_value=1,max_value=100,value=7,step=1,key='span_max')
    with top3:
        metric=st.selectbox('مبنای تحلیل', ['حیطه پستی مستقیم','حیطه پرسنلی مستقیم'],key='span_metric')
    if max_std < min_std:
        st.error('حد بالای بازه باید بزرگ‌تر یا مساوی حد پایین باشد.')
        st.stop()
    measure='Span_Position' if metric=='حیطه پستی مستقیم' else 'Span_Employee'
    span_scope=filtered_units.copy()
    span_scope['حیطه نظارت'] = pd.to_numeric(span_scope[measure],errors='coerce').fillna(0)
    # Unit-level categorization using the selected standard interval.
    labels=['کمتر از استاندارد','داخل بازه استاندارد','بالاتر از استاندارد']
    def categorize(v):
        if v < min_std: return labels[0]
        if v > max_std: return labels[2]
        return labels[1]
    span_scope['وضعیت حیطه نظارت']=span_scope['حیطه نظارت'].apply(categorize)
    counts=span_scope['وضعیت حیطه نظارت'].value_counts().reindex(labels,fill_value=0)
    ca,cb=st.columns([1.35,1])
    with ca:
        fig=go.Figure(go.Pie(labels=labels,values=counts.values,hole=.58,sort=False,
            marker=dict(colors=['#F59E0B','#10B981','#EF4444'],line=dict(color='white',width=3)),
            textinfo='label+value+percent',hovertemplate='%{label}<br>واحدها: %{value}<br>سهم: %{percent}<extra></extra>'))
        fig.update_layout(height=430,margin=dict(l=20,r=20,t=45,b=20),legend=dict(orientation='h',y=-.12),font=dict(family='B Nazanin, Tahoma, Arial',size=14),title='توزیع وضعیت حیطه نظارت واحدها')
        try:
            event=st.plotly_chart(fig,use_container_width=True,key='span_status_pie',on_select='rerun',selection_mode='points')
            selected_points=event.selection.points if hasattr(event,'selection') else []
            if selected_points:
                point=selected_points[0]
                clicked=point.get('label') or (labels[int(point.get('point_index',0))] if point.get('point_index') is not None else None)
                if clicked in labels: st.session_state['span_selected_category']=clicked
        except TypeError:
            # Compatibility with older Streamlit releases; selector below remains fully interactive.
            st.plotly_chart(fig,use_container_width=True,key='span_status_pie_fallback')
    with cb:
        st.markdown('<div class="section-heading">خلاصه مدیریتی</div>',unsafe_allow_html=True)
        for label,color in zip(labels,['#F59E0B','#10B981','#EF4444']):
            n=int(counts[label]); pct=(100*n/len(span_scope)) if len(span_scope) else 0
            cbx=st.container(border=True)
            cbx.markdown(f'<div class="kpi-card" style="min-height:80px;border-top-color:{color}"><div class="kpi-label">{label}</div><div class="kpi-value">{n:,}</div><div class="kpi-note">{pct:.1f}% از {len(span_scope):,} واحد</div></div>',unsafe_allow_html=True)
        st.caption(f'معیار جاری: {metric} · بازه استاندارد: {min_std} تا {max_std}')
    chosen=st.selectbox('انتخاب دسته برای مشاهده جزئیات (یا انتخاب بخش نمودار)',labels,
                        index=labels.index(st.session_state.get('span_selected_category',labels[1])),key='span_category_picker')
    st.session_state['span_selected_category']=chosen
    detail=span_scope[span_scope['وضعیت حیطه نظارت'].eq(chosen)].copy()
    # Expander is the dismissible drill-down panel; closing it returns the user to the chart.
    with st.expander(f'جزئیات دسته «{chosen}» · {len(detail):,} واحد (برای بازگشت، این بخش را ببندید)',expanded=True):
        if detail.empty:
            st.info('در این دسته واحدی وجود ندارد.')
        else:
            details=detail[['Organizational unit','Org Unit Long Text','Parent_Org_Code','Higher Org.Long Text',*DIMS,'حیطه نظارت']].copy()
            details=details.rename(columns={'Organizational unit':'کد واحد','Org Unit Long Text':'نام واحد','Parent_Org_Code':'کد واحد والد','Higher Org.Long Text':'نام واحد والد'})
            details=details.sort_values(['حیطه نظارت','نام واحد'],ascending=[False,True])
            st.download_button('دانلود فهرست این دسته (CSV)',details.to_csv(index=False).encode('utf-8-sig'),
                               f'span_status_{chosen.replace(" ","_")}.csv','text/csv',key='span_detail_download')
            st.dataframe(details,use_container_width=True,hide_index=True,height=420)
