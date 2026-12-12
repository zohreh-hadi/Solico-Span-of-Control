# -*- coding: utf-8 -*-
"""
Solico Group OD Analytics & Span of Control Dashboard
Full Enterprise Version - Replicating Power BI Specifications
"""

import base64
from io import BytesIO
from pathlib import Path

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
    
    /* رفع کامل خط اضافه و بهبود حالت موبایل */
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
    vals = values[values > 0]
    return vals.median() if not vals.empty else 0.0

def median_label(value):
    return '—' if pd.isna(value) or value == 0 else f'{value:,.1f}'

def percent_label(numerator, denominator):
    return f'{numerator / denominator:.1%}' if denominator else '—'

def show_chart(fig, key, height=380, **layout):
    fig.update_layout(
        template='plotly_white',
        font=dict(family='B Nazanin, Tahoma', size=13, color=NAVY),
        title=dict(font=dict(size=16), x=0.5, xanchor='center'),
        height=height,
        margin=dict(l=30, r=30, t=50, b=50),
        legend=dict(orientation='h', y=1.08, x=0.5, xanchor='center'),
        **layout,
    )
    st.plotly_chart(fig, use_container_width=True, key=key)

# ==========================================
# 4. Data Processing Core Engine
# ==========================================
def load_and_process_od_data(csv_bytes, unit_bytes, dimension_bytes):
    # الف: جدول پست‌های سازمانی
    positions = pd.read_csv(BytesIO(csv_bytes), low_memory=False)
    positions['Org.Unit'] = org_code(positions['Org.Unit'])
    positions['Position'] = org_code(positions['Position'])
    positions['Personnel No.'] = numeric(positions['Personnel No.'])

    # قاعده بلاتصدی صرفاً Personnel No. == 0
    personnel = positions['Personnel No.']
    positions['Is_Vacant'] = personnel.eq(0).fillna(False)
    positions['Is_Active_Emp'] = personnel.gt(0).fillna(False)
    positions['Position Level Text'] = positions.get('Position Level Text', pd.Series('نامشخص', index=positions.index)).fillna('نامشخص')
    positions['Position Text'] = positions.get('Position Text', pd.Series('نامشخص', index=positions.index)).fillna('نامشخص')
    
    fn = positions.get('First Name', pd.Series('', index=positions.index)).fillna('')
    ln = positions.get('Last Name', pd.Series('', index=positions.index)).fillna('')
    positions['Employee_Name'] = (fn.astype(str) + ' ' + ln.astype(str)).str.strip().replace('', 'بلاتصدی')
    positions.loc[positions['Is_Vacant'], 'Employee_Name'] = 'بلاتصدی'

    # ب: جدول واحدهای سازمانی
    units = pd.read_excel(BytesIO(unit_bytes), sheet_name='Sheet1')
    units['Organizational unit'] = org_code(units['Organizational unit'])
    units['Parent_Org_Code'] = org_code(units['Higher Org.Unit'])
    units['Direct_Head_Pos'] = org_code(units['Head Position'])
    units['Org Unit Long Text'] = units['Org Unit Long Text'].fillna(units['Organizational unit'].astype(str))

    # ج: تطبیق ابعاد سه‌گانه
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

    # اتصال اطلاعات ابعاد به پست‌ها برای گزارش تفصیلی
    unit_lookup = units[['Organizational unit', 'Org Unit Long Text', *DIMS]]
    positions = positions.merge(unit_lookup, left_on='Org.Unit', right_on='Organizational unit', how='left', suffixes=('', '_unit'))

    parent_by_unit = units.set_index('Organizational unit')['Parent_Org_Code'].to_dict()
    head_by_unit = units.set_index('Organizational unit')['Direct_Head_Pos'].to_dict()
    active_positions = set(positions.loc[positions['Is_Active_Emp'], 'Position'])
    active_positions.discard(0)

    # محاسبه Final Head Position
    def find_final_head(unit_code):
        visited = set()
        while unit_code and unit_code not in visited:
            visited.add(unit_code)
            head = head_by_unit.get(unit_code, 0)
            if head in active_positions: 
                return head
            unit_code = parent_by_unit.get(unit_code, 0)
        return 0

    units['Final Head Position'] = units['Organizational unit'].map(find_final_head)
    
    # حیطه نظارت بر حسب پرسنل و پست
    units['Span_Employee'] = units['Organizational unit'].map(
        positions.loc[positions['Is_Active_Emp']].groupby('Org.Unit').size()
    ).fillna(0).astype(int)
    
    units['Span_Position'] = units['Organizational unit'].map(
        positions.groupby('Org.Unit').size()
    ).fillna(0).astype(int)
    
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

st.markdown('<div class="solico-header">داشبورد تحلیل ساختار سازمانی و حیطه نظارت<small>SOLICO GROUP</small></div>', unsafe_allow_html=True)

# فیلد بارگذاری اولیه
if 'od_data' not in st.session_state:
    gen = st.session_state['od_upload_generation']
    with st.form(key=f'upload_form_{gen}'):
        c1 = st.file_uploader('2026.11.03.csv (پست‌های سازمانی)', type=['csv'], key=f'csv_{gen}')
        c2 = st.file_uploader('2026.11.03.XLSX (واحدهای سازمانی)', type=['xlsx'], key=f'units_{gen}')
        c3 = st.file_uploader('2026.10.19.xlsx (نگاشت ابعاد سازمانی)', type=['xlsx'], key=f'dims_{gen}')
        if st.form_submit_button('بارگذاری دیتا', type='primary', use_container_width=True):
            if c1 and c2 and c3:
                try:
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
    metrics = [
        ('کل پست‌های سازمانی', f'{len(filtered_pos):,}', f"شاغل: {int(filtered_pos['Is_Active_Emp'].sum()):,} | بلاتصدی: {int(filtered_pos['Is_Vacant'].sum()):,}"),
        ('نسبت پست‌های فرماندهی', percent_label(int(filtered_units['Span_Position'].gt(0).sum()), len(filtered_pos)), 'Command Position Ratio'),
        ('نسبت شاغلان فرماندهی', percent_label(int(filtered_units['Span_Position'].gt(0).sum()), int(filtered_pos['Is_Active_Emp'].sum())), 'Command Personnel Ratio'),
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
    show_chart(fig_lv, 'lv_ch', barmode='group', title='توزیع پست‌های سازمانی و شاغلان در سطوح شغلی')

# ------------------------------------------
# Tab 2: DIM Metrics
# ------------------------------------------
with t2:
    st.markdown('#### ماتریس شاخص‌های ساختار بر اساس ابعاد سازمانی')
    m = filtered_units.groupby(['Dim 1', 'Dim 2']).agg(
        Units=('Organizational unit', 'size'),
        Positions=('Span_Position', 'sum'),
        Employees=('Span_Employee', 'sum'),
        Med_Pos=('Span_Position', positive_median),
        Med_Emp=('Span_Employee', positive_median),
        Command=('Span_Position', lambda x: (x > 0).sum())
    ).reset_index()
    
    m['Command_Ratio'] = (m['Command'] / m['Positions']).fillna(0).map('{:.1%}'.format)
    st.dataframe(
        m.rename(columns={
            'Dim 1': 'بعد اول (Dim 1)',
            'Dim 2': 'بعد دوم (Dim 2)',
            'Units': 'تعداد واحدها',
            'Positions': 'کل پست‌ها',
            'Employees': 'کل شاغلان',
            'Med_Pos': 'میانه حیطه پستی',
            'Med_Emp': 'میانه حیطه پرسنلی',
            'Command': 'پست‌های فرماندهی',
            'Command_Ratio': 'نسبت فرماندهی به کل'
        }),
        use_container_width=True,
        hide_index=True
    )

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

    dL, dR = st.columns([3, 2])
    with dL:
        st.markdown(
            f'''<div class="org-card-parent">
                <small>واحد انتخاب شده</small>
                <h3 style="margin:5px 0;">{row["Org Unit Long Text"]}</h3>
                <span>کد واحد: {row["Organizational unit"]} | حیطه نظارت پستی: <b>{row["Span_Position"]}</b> | حیطه نظارت پرسنلی: <b>{row["Span_Employee"]}</b></span>
            </div>''', 
            unsafe_allow_html=True
        )
        
        children = df_units[df_units['Parent_Org_Code'] == curr]
        if children.empty:
            st.info('این واحد سازمانی دارای زیرمجموعه مستقیم نمی‌باشد.')
        else:
            cols = st.columns(3)
            for idx, (_, ch) in enumerate(children.iterrows()):
                with cols[idx % 3]:
                    st.markdown(
                        f'''<div class="org-card-child">
                            <b>{ch["Org Unit Long Text"]}</b><br>
                            <small>کد: {ch["Organizational unit"]}</small><br>
                            <div style="margin-top:6px; font-size:13px;">
                                <span>پست: {ch["Span_Position"]}</span> | <span>نفر: {ch["Span_Employee"]}</span>
                            </div>
                        </div>''', 
                        unsafe_allow_html=True
                    )
                    if st.button('تمرکز بر واحد', key=f'go_{ch["Organizational unit"]}', use_container_width=True):
                        st.session_state['curr'] = ch['Organizational unit']
                        st.rerun()

    with dR:
        # استخراج زیرمجموعه‌های شاخه جاری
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
        
        # واحدهایی با پست فرماندهی اما حیطه صفر
        zero_span_units = sub_units[(sub_units['Direct_Head_Pos'] > 0) & (sub_units['Span_Position'] == 0)]
        
        st.markdown(
            f'''<div class="kpi-card" style="border-top-color:{AMBER}">
                <div>پست‌های فرماندهی با حیطه نظارت صفر</div>
                <div class="kpi-value" style="color:{AMBER}">{len(zero_span_units):,}</div>
                <div class="kpi-note">دارای مسئولیت سازمانی بدون زیرمجموعه</div>
            </div>''', 
            unsafe_allow_html=True
        )
        
        # جدول تعاملی جزئیات پست‌های فرماندهی صفر
        with st.expander('مشاهده جزئیات پست‌های فرماندهی بدون زیرمجموعه (حیطه صفر)'):
            if not zero_span_units.empty:
                z_positions = df_pos[df_pos['Position'].isin(zero_span_units['Direct_Head_Pos'])]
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

        st.markdown(
            f'''<div class="kpi-card" style="margin-top:10px">
                <div>نسبت فرماندهی پستی</div>
                <div class="kpi-value">{percent_label(int(sub_units["Span_Position"].gt(0).sum()), len(sub_pos))}</div>
                <div class="kpi-note">مخرج: کل پست‌های سازمانی شاخه جاری</div>
            </div>''', 
            unsafe_allow_html=True
        )
        
        st.markdown(
            f'''<div class="kpi-card" style="margin-top:10px">
                <div>نسبت فرماندهی شاغلان</div>
                <div class="kpi-value">{percent_label(int(sub_units["Span_Position"].gt(0).sum()), int(sub_pos["Is_Active_Emp"].sum()))}</div>
                <div class="kpi-note">مخرج: شاغلان فعال در شاخه جاری</div>
            </div>''', 
            unsafe_allow_html=True
        )

        # نمودار مقایسه دوبل برای زیرمجموعه‌های مستقیم
        if not children.empty:
            c_chart = children.sort_values('Span_Position').tail(8)
            fig_grouped = go.Figure([
                go.Bar(
                    y=c_chart['Org Unit Long Text'],
                    x=c_chart['Span_Position'],
                    name='حیطه بر حسب پست',
                    orientation='h',
                    marker_color=BLUE
                ),
                go.Bar(
                    y=c_chart['Org Unit Long Text'],
                    x=c_chart['Span_Employee'],
                    name='حیطه بر حسب شاغل',
                    orientation='h',
                    marker_color=CYAN
                )
            ])
            show_chart(
                fig_grouped,
                'grouped_span_ch',
                height=360,
                barmode='group',
                title='مقایسه حیطه نظارت زیرمجموعه‌ها (پست در برابر شاغل)'
            )

# ------------------------------------------
# Tab 4: Span of Control Compliance
# ------------------------------------------
with t4:
    sm = st.radio('مبنای تحلیل انطباق حیطه نظارت:', ['Employee', 'Position'], horizontal=True, key='span_basis')
    sc = f'Span_{sm}'
    
    st_ord = ['بدون زیردست (0)', 'پایین‌تر از حد (1-3)', 'حیطه استاندارد (4-8)', 'فراتر از حد (>8)']
    clrs = {st_ord[0]: GRAY, st_ord[1]: AMBER, st_ord[2]: BLUE, st_ord[3]: CYAN}
    
    units_compliance = filtered_units.copy()
    units_compliance['Status'] = pd.cut(
        units_compliance[sc],
        bins=[-1, 0, 3, 8, float('inf')],
        labels=st_ord
    )
    
    cL, cR = st.columns(2)
    with cL:
        pie_data = units_compliance['Status'].value_counts().reset_index()
        fig_pie = px.pie(
            pie_data,
            names='Status',
            values='count',
            hole=0.45,
            color='Status',
            color_discrete_map=clrs,
            title=f'توزیع انطباق حیطه نظارت (بر مبنای {sm})'
        )
        show_chart(fig_pie, 'pie_comp')
        
    with cR:
        b_dim = units_compliance.groupby(['Dim 1', 'Status'], observed=False).size().reset_index(name='Count')
        b_dim['Ratio'] = b_dim['Count'] / b_dim.groupby('Dim 1')['Count'].transform('sum')
        fig_bar = px.bar(
            b_dim,
            x='Dim 1',
            y='Ratio',
            color='Status',
            color_discrete_map=clrs,
            title='درصد ترکیب انطباق در ابعاد اصلی (Dim 1)'
        )
        show_chart(fig_bar, 'bar_comp', barmode='stack')

# ------------------------------------------
# Tab 5: Leadership Ratio
# ------------------------------------------
with t5:
    st.markdown('#### مقایسه ابعاد بر اساس ظرفیت نظارتی و پرسنلی')
    ld = filtered_units.groupby('Dim 2').agg(
        Emp=('Span_Employee', 'sum'),
        Pos=('Span_Position', 'sum')
    ).reset_index().sort_values('Pos').tail(15)
    
    fig_lead = go.Figure([
        go.Bar(y=ld['Dim 2'], x=ld['Emp'], name='شاغلان', orientation='h', marker_color=BLUE),
        go.Bar(y=ld['Dim 2'], x=ld['Pos'], name='پست‌ها', orientation='h', marker_color=CYAN)
    ])
    show_chart(fig_lead, 'lead_ratio_ch', barmode='group', title='نسبت تمرکز پست‌ها و شاغلان در Dim 2')

# ------------------------------------------
# Tab 6: Complete Hierarchy Explorer
# ------------------------------------------
with t6:
    st.markdown('#### داده‌های تفصیلی ساختار و حیطه نظارت')
    st.dataframe(
        filtered_units[[
            'Organizational unit', 'Org Unit Long Text', 'Parent_Org_Code',
            'Dim 1', 'Dim 2', 'Dim 3', 'Span_Position', 'Span_Employee'
        ]].rename(columns={
            'Organizational unit': 'کد واحد',
            'Org Unit Long Text': 'نام واحد سازمانی',
            'Parent_Org_Code': 'کد واحد مافوق',
            'Span_Position': 'حیطه نظارت (پست)',
            'Span_Employee': 'حیطه نظارت (شاغل)'
        }),
        use_container_width=True,
        hide_index=True
    )
