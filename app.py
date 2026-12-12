# -*- coding: utf-8 -*-

import base64
from io import BytesIO
from pathlib import Path

import pandas as pd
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
FONT = 'B Nazanin, Tahoma, Arial, sans-serif'
DIMS = ['Dim 1', 'Dim 2', 'Dim 3']
UNMAPPED = 'تعریف‌نشده'


# آیکون چارت سازمانی برای تب مرورگر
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
    page_title='SOLICO GROUP',
    page_icon=icon,
    layout='wide',
    initial_sidebar_state='expanded',
)


def asset_base64(*filenames):
    for folder in (APP_DIR, APP_DIR / 'static', APP_DIR / 'data', Path('/mnt/data')):
        for filename in filenames:
            path = folder / filename
            if path.is_file():
                return base64.b64encode(path.read_bytes()).decode('ascii')
    return ''


font_base64 = asset_base64('B Nazanin.TTF', 'B-Nazanin.ttf')
logo_base64 = asset_base64('solico_group_logo.png')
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
    [data-testid='stAppViewContainer'] {{ direction: rtl; }}
    [data-testid='stMain'], [data-testid='stSidebar'] {{
        direction: rtl;
        text-align: right;
        font-family: {FONT};
    }}
    [data-testid='stSidebar'] {{
        background-color: #EEF2F6;
        border-left: 1px solid #CBD5E1;
    }}
    
    /* حذف خطوط کادر و اصلاح نمایش در موبایل */
    @media (max-width: 768px) {{
        [data-testid='stSidebar'] {{
            border-left: none !important;
            border-right: none !important;
        }}
        .solico-header {{ font-size: 20px !important; }}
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
    [data-baseweb='tab-list'] {{ direction: rtl; gap: 8px; }}
    [data-baseweb='tab'] {{ color: {NAVY}; padding-inline: 14px; font-size: 17px; }}
    [data-baseweb='tab'][aria-selected='true'] {{ color: {BLUE}; font-weight: bold; border-bottom: 3px solid {BLUE}; }}
    
    .solico-header {{
        background: linear-gradient(135deg, {NAVY}, {BLUE});
        color: white;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 20px;
        font-family: {FONT};
        font-size: 26px;
        text-align: center;
        box-shadow: 0 4px 10px rgba(0,0,0,0.1);
    }}
    .solico-header small {{ display: block; font-size: 16px; margin-top: 5px; opacity: 0.85; }}
    
    .kpi-card {{
        text-align: center;
        background: #FFFFFF;
        color: {NAVY};
        border: 1px solid #E2E8F0;
        border-top: 4px solid {BLUE};
        border-radius: 10px;
        min-height: 125px;
        padding: 15px;
        font-family: {FONT};
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        box-shadow: 0 2px 5px rgba(0,0,0,0.04);
    }}
    .kpi-value {{ font-size: 28px; font-weight: bold; color: {NAVY}; }}
    .kpi-note {{ color: #64748B; font-size: 14px; margin-top: 5px; }}
    
    .org-card-parent {{
        background: #F0F9FF;
        border: 2px solid {BLUE};
        border-radius: 12px;
        padding: 20px;
        text-align: center;
        color: {NAVY};
        font-family: {FONT};
        margin-bottom: 20px;
    }}
    .org-card-child {{
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 3px solid {CYAN};
        border-radius: 10px;
        padding: 15px;
        text-align: center;
        font-family: {FONT};
        min-height: 135px;
        margin-bottom: 12px;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


def numeric(column):
    return pd.to_numeric(column.astype('string').str.strip(), errors='coerce')


def org_code(column):
    return numeric(column).fillna(0).astype('int64')


def load_and_process_od_data(csv_bytes, unit_bytes, dimension_bytes):
    positions = pd.read_csv(BytesIO(csv_bytes), low_memory=False)
    positions['Org.Unit'] = org_code(positions['Org.Unit'])
    positions['Position'] = org_code(positions['Position'])
    positions['Personnel No.'] = numeric(positions['Personnel No.'])

    # شناسایی دقیق بلاتصدی
    personnel = positions['Personnel No.']
    positions['Is_Vacant'] = personnel.eq(0).fillna(False)
    positions['Is_Active_Emp'] = personnel.gt(0).fillna(False)
    positions['Position Level Text'] = positions.get('Position Level Text', pd.Series('نامشخص', index=positions.index)).fillna('نامشخص')
    positions['Position Text'] = positions.get('Position Text', pd.Series('نامشخص', index=positions.index)).fillna('نامشخص')
    
    # استخراج نام و نام خانوادگی
    fn = positions.get('First Name', pd.Series('', index=positions.index)).fillna('')
    ln = positions.get('Last Name', pd.Series('', index=positions.index)).fillna('')
    positions['Employee_Name'] = (fn.astype(str) + ' ' + ln.astype(str)).str.strip().replace('', 'بلاتصدی')
    positions.loc[positions['Is_Vacant'], 'Employee_Name'] = 'بلاتصدی'

    units = pd.read_excel(BytesIO(unit_bytes), sheet_name='Sheet1')
    units['Organizational unit'] = org_code(units['Organizational unit'])
    units['Parent_Org_Code'] = org_code(units['Higher Org.Unit'])
    units['Direct_Head_Pos'] = org_code(units['Head Position'])
    units['Org Unit Long Text'] = units['Org Unit Long Text'].fillna(units['Organizational unit'].astype(str))

    mapping_frames = []
    with pd.ExcelFile(BytesIO(dimension_bytes)) as workbook:
        for sheet, key in [('HRMS', 'MD_HR_ORGANIZATION_CODE'), ('HCM', 'Org.Unit')]:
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

    # الحاق اطلاعات واحد و Dim به جدول پست‌ها برای نمایش در جدول تفصیلی
    unit_lookup = units[['Organizational unit', 'Org Unit Long Text', *DIMS]]
    positions = positions.merge(unit_lookup, left_on='Org.Unit', right_on='Organizational unit', how='left', suffixes=('', '_unit'))

    parent_by_unit = units.set_index('Organizational unit')['Parent_Org_Code'].to_dict()
    head_by_unit = units.set_index('Organizational unit')['Direct_Head_Pos'].to_dict()
    active_positions = set(positions.loc[positions['Is_Active_Emp'], 'Position'])
    active_positions.discard(0)

    def find_final_head(unit_code):
        visited = set()
        while unit_code and unit_code not in visited:
            visited.add(unit_code)
            head = head_by_unit.get(unit_code, 0)
            if head in active_positions: return head
            unit_code = parent_by_unit.get(unit_code, 0)
        return 0

    units['Final Head Position'] = units['Organizational unit'].map(find_final_head)
    units['Span_Employee'] = units['Organizational unit'].map(positions.loc[positions['Is_Active_Emp']].groupby('Org.Unit').size()).fillna(0).astype(int)
    units['Span_Position'] = units['Organizational unit'].map(positions.groupby('Org.Unit').size()).fillna(0).astype(int)
    
    return positions, units


def positive_median(values):
    vals = values[values > 0]
    return vals.median() if not vals.empty else 0.0


def median_label(value):
    return '—' if pd.isna(value) or value == 0 else f'{value:,.1f}'


def percent_label(numerator, denominator):
    return f'{numerator / denominator:.1%}' if denominator else '—'


def show_chart(fig, key, height=390, **layout):
    fig.update_layout(
        template='plotly_white',
        font=dict(family='B Nazanin, Tahoma', size=14, color=NAVY),
        title=dict(font=dict(size=17), x=0.5, xanchor='center'),
        height=height,
        margin=dict(l=30, r=30, t=50, b=50),
        legend=dict(orientation='h', y=1.08, x=0.5, xanchor='center'),
        **layout,
    )
    st.plotly_chart(fig, use_container_width=True, key=key)


if 'od_upload_generation' not in st.session_state:
    st.session_state['od_upload_generation'] = 0

def reopen_upload():
    st.session_state.pop('od_data', None)
    st.session_state['od_upload_generation'] += 1

with st.sidebar:
    if logo_base64:
        st.markdown(f'<div style="text-align:center; margin-bottom:15px;"><img src="data:image/png;base64,{logo_base64}" width="150"></div>', unsafe_allow_html=True)
    if 'od_data' in st.session_state:
        st.button('بارگذاری مجدد دیتا', on_click=reopen_upload, use_container_width=True)

st.markdown('<div class="solico-header">داشبورد تحلیل ساختار سازمانی و حیطه نظارت<small>SOLICO GROUP</small></div>', unsafe_allow_html=True)

if 'od_data' not in st.session_state:
    gen = st.session_state['od_upload_generation']
    with st.form(key=f'upload_form_{gen}'):
        c1 = st.file_uploader('2026.11.03.csv', type=['csv'], key=f'csv_{gen}')
        c2 = st.file_uploader('2026.11.03.XLSX', type=['xlsx'], key=f'units_{gen}')
        c3 = st.file_uploader('2026.10.19.xlsx', type=['xlsx'], key=f'dims_{gen}')
        if st.form_submit_button('بارگذاری دیتا', type='primary', use_container_width=True):
            if c1 and c2 and c3:
                try:
                    st.session_state['od_data'] = load_and_process_od_data(c1.getvalue(), c2.getvalue(), c3.getvalue())
                    st.rerun()
                except Exception as e: st.error(f'خطا در فایل‌ها: {e}')
    st.stop()

df_pos, df_units = st.session_state['od_data']
filtered_units = df_units
with st.sidebar:
    st.markdown('### DIMENSION')
    for dim in DIMS:
        opts = [None, *sorted(filtered_units[dim].dropna().unique())]
        sel = st.selectbox(dim, opts, format_func=lambda x: 'همه' if x is None else str(x), key=f'f_{dim}')
        if sel: filtered_units = filtered_units[filtered_units[dim] == sel]

filtered_pos = df_pos[df_pos['Org.Unit'].isin(filtered_units['Organizational unit'])]

t1, t2, t3, t4, t5, t6 = st.tabs(['خلاصه مدیریتی', 'DIM Metrics', 'کاوشگر ساختار دولایه', 'حیطه نظارت و انطباق', 'نسبت رهبری', 'سلسله‌مراتب'])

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
    
    lv = filtered_pos.groupby('Position Level Text').agg(A=('Is_Active_Emp', 'sum'), T=('Position', 'size')).reset_index().sort_values('T', ascending=False)
    fig_lv = go.Figure([go.Bar(x=lv['Position Level Text'], y=lv['A'], name='شاغلان', marker_color=BLUE), go.Bar(x=lv['Position Level Text'], y=lv['T'], name='کل پست‌ها', marker_color=CYAN)])
    show_chart(fig_lv, 'lv_ch', barmode='group', title='توزیع پست‌ها و شاغلان در سطوح سازمانی')

with t2:
    m = filtered_units.groupby(['Dim 1', 'Dim 2']).agg(U=('Organizational unit', 'size'), P=('Span_Position', 'sum'), E=('Span_Employee', 'sum'), MP=('Span_Position', positive_median), ME=('Span_Employee', positive_median), C=('Span_Position', lambda x: (x > 0).sum())).reset_index()
    m['Ratio'] = (m['C'] / m['P']).fillna(0).map('{:.1%}'.format)
    st.dataframe(m.rename(columns={'U':'واحدها','P':'پست‌ها','E':'شاغلان','MP':'میانه پستی','ME':'میانه شاغل','Ratio':'نسبت فرماندهی'}), use_container_width=True, hide_index=True)

with t3:
    st.markdown('<h4 style="text-align: right;">کاوشگر ساختار و حیطه نظارت زیرمجموعه‌ها</h4>', unsafe_allow_html=True)
    root_id = 50003237 if 50003237 in df_units['Organizational unit'].values else df_units.iloc[0]['Organizational unit']
    if 'curr' not in st.session_state: st.session_state['curr'] = root_id
    
    curr = st.session_state['curr']
    row = df_units[df_units['Organizational unit'] == curr].iloc[0]
    
    c_nav = st.columns([1.5, 1.5, 5])
    if row['Parent_Org_Code'] in df_units['Organizational unit'].values:
        if c_nav[0].button('بازگشت به والد ↑', use_container_width=True): 
            st.session_state['curr'] = row['Parent_Org_Code']
            st.rerun()
    if curr != root_id:
        if c_nav[1].button('بازگشت به رأس', use_container_width=True): 
            st.session_state['curr'] = root_id
            st.rerun()

    dL, dR = st.columns([3, 2])
    with dL:
        st.markdown(f'<div class="org-card-parent"><small>واحد جاری</small><h3>{row["Org Unit Long Text"]}</h3>کد: {row["Organizational unit"]} | حیطه پستی: {row["Span_Position"]}</div>', unsafe_allow_html=True)
        children = df_units[df_units['Parent_Org_Code'] == curr]
        if children.empty: st.info('زیرمجموعه‌ای یافت نشد.')
        else:
            cols = st.columns(3)
            for idx, (_, ch) in enumerate(children.iterrows()):
                with cols[idx % 3]:
                    st.markdown(f'<div class="org-card-child"><b>{ch["Org Unit Long Text"]}</b><br><small>کد: {ch["Organizational unit"]}</small><br>پست: {ch["Span_Position"]} | نفر: {ch["Span_Employee"]}</div>', unsafe_allow_html=True)
                    if st.button('تمرکز بر واحد', key=f'go_{ch["Organizational unit"]}', use_container_width=True):
                        st.session_state['curr'] = ch['Organizational unit']
                        st.rerun()

    with dR:
        # شناسایی پست‌های فرماندهی با حیطه نظارت صفر
        def get_sub_ids(rid):
            res = [rid]
            q = [rid]
            while q:
                p = q.pop(0)
                cc = df_units.loc[df_units['Parent_Org_Code'] == p, 'Organizational unit'].tolist()
                res.extend(cc); q.extend(cc)
            return list(set(res))
        
        sub_ids = get_sub_ids(curr)
        sub_u = df_units[df_units['Organizational unit'].isin(sub_ids)]
        sub_p = df_pos[df_pos['Org.Unit'].isin(sub_ids)]
        
        zero_u = sub_u[(sub_u['Direct_Head_Pos'] > 0) & (sub_u['Span_Position'] == 0)]
        
        st.markdown(f'<div class="kpi-card" style="border-top-color:{AMBER}"><small>پست‌های فرماندهی با حیطه نظارت صفر</small><div class="kpi-value" style="color:{AMBER}">{len(zero_u):,}</div></div>', unsafe_allow_html=True)
        with st.expander('مشاهده جزئیات پست‌های فرماندهی با حیطه صفر'):
            if not zero_u.empty:
                z_df = df_pos[df_pos['Position'].isin(zero_u['Direct_Head_Pos'])]
                st.dataframe(z_df[['Position','Position Text','Position Level Text','Org.Unit','Org Unit Long Text','Employee_Name','Dim 1','Dim 2','Dim 3']].rename(columns={'Position':'کد پست','Position Text':'شرح پست','Position Level Text':'رده','Org.Unit':'کد واحد','Org Unit Long Text':'نام واحد','Employee_Name':'شاغل'}), hide_index=True)
            else: st.caption('موردی یافت نشد.')

        st.markdown(f'<div class="kpi-card" style="margin-top:10px"><small>نسبت فرماندهی پستی به کل پست‌ها</small><div class="kpi-value">{percent_label(int(sub_u["Span_Position"].gt(0).sum()), len(sub_p))}</div></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="kpi-card" style="margin-top:10px"><small>نسبت فرماندهی شاغلان به کل شاغلان</small><div class="kpi-value">{percent_label(int(sub_u["Span_Position"].gt(0).sum()), int(sub_p["Is_Active_Emp"].sum()))}</div></div>', unsafe_allow_html=True)

        if not children.empty:
            c8 = children.sort_values('Span_Position').tail(8)
            fig_db = go.Figure([go.Bar(y=c8['Org Unit Long Text'], x=c8['Span_Position'], name='حیطه پستی', orientation='h', marker_color=BLUE), go.Bar(y=c8['Org Unit Long Text'], x=c8['Span_Employee'], name='حیطه پرسنلی', orientation='h', marker_color=CYAN)])
            show_chart(fig_db, 'db_bar', height=350, barmode='group', title='مقایسه حیطه نظارت زیرمجموعه‌ها')

with t4:
    sm = st.radio('مبنا:', ['Employee', 'Position'], horizontal=True, key='sm_comp')
    sc = f'Span_{sm}'
    st_ord = ['بدون زیردست (0)', 'پایین‌تر (1-3)', 'استاندارد (4-8)', 'فراتر (>8)']
    clrs = {st_ord[0]: GRAY, st_ord[1]: AMBER, st_ord[2]: BLUE, st_ord[3]: CYAN}
    filtered_units = filtered_units.copy()
    filtered_units['Status'] = pd.cut(filtered_units[sc], bins=[-1, 0, 3, 8, float('inf')], labels=st_ord)
    
    cL, cR = st.columns(2)
    with cL: show_chart(px.pie(filtered_units['Status'].value_counts().reset_index(), names='Status', values='count', hole=0.4, color='Status', color_discrete_map=clrs, title='توزیع کل'), 'p_comp')
    with cR:
        b_dim = filtered_units.groupby(['Dim 1', 'Status'], observed=False).size().reset_index(name='V')
        b_dim['P'] = b_dim['V'] / b_dim.groupby('Dim 1')['V'].transform('sum')
        show_chart(px.bar(b_dim, x='Dim 1', y='P', color='Status', color_discrete_map=clrs, title='ترکیب در Dim 1'), 'b_comp', barmode='stack')

with t5:
    ld = filtered_units.groupby('Dim 2').agg(E=('Span_Employee','sum'), P=('Span_Position','sum')).reset_index().sort_values('P').tail(15)
    show_chart(go.Figure([go.Bar(y=ld['Dim 2'], x=ld['E'], name='شاغلان', orientation='h', marker_color=BLUE), go.Bar(y=ld['Dim 2'], x=ld['P'], name='پست‌ها', orientation='h', marker_color=CYAN)]), 'ld_ch', barmode='group', title='نسبت رهبری در ابعاد')

with t6:
    st.dataframe(filtered_units[['Organizational unit','Org Unit Long Text','Dim 1','Dim 2','Dim 3','Span_Employee','Span_Position']].head(100), use_container_width=True, hide_index=True)
