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
    
    /* رفع کامل خط عمودی روی صفحه در گوشی و صفحات باریک */
    @media (max-width: 768px) {{
        [data-testid='stSidebar'] {{
            border-left: none !important;
            border-right: none !important;
            border: none !important;
            box-shadow: none !important;
        }}
        [data-testid='stAppViewContainer'] {{
            overflow-x: hidden !important;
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
    [data-baseweb='tab-list'] {{ direction: rtl; gap: 6px; }}
    [data-baseweb='tab'] {{ color: {NAVY}; padding-inline: 12px; }}
    [data-baseweb='tab'][aria-selected='true'] {{ color: {BLUE}; font-weight: bold; }}
    
    .solico-header {{
        background: linear-gradient(135deg, {NAVY}, {BLUE});
        color: white;
        border-radius: 12px;
        padding: 18px 24px;
        margin-bottom: 18px;
        font-family: {FONT};
        font-size: 26px;
        text-align: center;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }}
    .solico-header small {{ display: block; font-size: 16px; margin-top: 4px; opacity: 0.9; }}
    
    .kpi-card {{
        text-align: center;
        background: #FFFFFF;
        color: {NAVY};
        border: 1px solid #E2E8F0;
        border-top: 4px solid {BLUE};
        border-radius: 10px;
        min-height: 120px;
        padding: 12px;
        font-family: {FONT};
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.03);
    }}
    .kpi-value {{ font-size: 26px; font-weight: bold; line-height: 1.3; color: {NAVY}; }}
    .kpi-note {{ color: #64748B; font-size: 13.5px; margin-top: 4px; }}
    
    .org-card-parent {{
        background: #F0F9FF;
        border: 2px solid {BLUE};
        border-radius: 10px;
        padding: 16px;
        text-align: center;
        color: {NAVY};
        font-family: {FONT};
        margin-bottom: 16px;
        box-shadow: 0 2px 5px rgba(0, 95, 158, 0.08);
    }}
    .org-card-child {{
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 3px solid {CYAN};
        border-radius: 8px;
        padding: 12px;
        text-align: center;
        font-family: {FONT};
        min-height: 125px;
        margin-bottom: 10px;
        transition: transform 0.1s ease-in-out;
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

    # قاعده قطعی: منحصراً و دقیقاً مقدار صفر نشان‌دهنده بلاتصدی بودن است
    personnel = positions['Personnel No.']
    positions['Is_Vacant'] = personnel.eq(0).fillna(False)
    positions['Is_Active_Emp'] = personnel.gt(0).fillna(False)
    positions['Position Level Text'] = positions.get(
        'Position Level Text', pd.Series(index=positions.index, dtype='string')
    ).fillna('نامشخص').astype(str)
    positions['Position Text'] = positions.get(
        'Position Text', pd.Series(index=positions.index, dtype='string')
    ).fillna('نامشخص').astype(str)

    # نام و نام خانوادگی
    fn = positions.get('First Name', pd.Series('', index=positions.index)).fillna('')
    ln = positions.get('Last Name', pd.Series('', index=positions.index)).fillna('')
    full_name = (fn.astype(str) + ' ' + ln.astype(str)).str.strip()
    positions['Employee_Name'] = full_name.where(positions['Is_Active_Emp'], 'بلاتصدی')

    units = pd.read_excel(BytesIO(unit_bytes), sheet_name='Sheet1')
    units['Organizational unit'] = org_code(units['Organizational unit'])
    units['Parent_Org_Code'] = org_code(units['Higher Org.Unit'])
    units['Direct_Head_Pos'] = org_code(units['Head Position'])
    units['Org Unit Long Text'] = units['Org Unit Long Text'].fillna(
        units['Organizational unit'].astype(str)
    )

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

    dimension_map = pd.concat(mapping_frames, ignore_index=True)
    dimension_map = dimension_map.drop_duplicates('Organizational unit', keep='first')
    units = units.merge(dimension_map, on='Organizational unit', how='left')
    units[DIMS] = units[DIMS].fillna(UNMAPPED)

    # اتصال ابعاد و مشخصات واحد به جدول پست‌ها
    unit_info = units[['Organizational unit', 'Org Unit Long Text', *DIMS]]
    positions = positions.merge(unit_info, left_on='Org.Unit', right_on='Organizational unit', how='left')
    positions[DIMS] = positions[DIMS].fillna(UNMAPPED)
    positions['Org Unit Long Text'] = positions['Org Unit Long Text'].fillna(positions['Org.Unit'].astype(str))

    parent_by_unit = units.set_index('Organizational unit')['Parent_Org_Code'].to_dict()
    head_by_unit = units.set_index('Organizational unit')['Direct_Head_Pos'].to_dict()
    active_positions = set(positions.loc[positions['Is_Active_Emp'], 'Position'])
    active_positions.discard(0)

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
    employee_counts = positions.loc[positions['Is_Active_Emp']].groupby('Org.Unit').size()
    position_counts = positions.groupby('Org.Unit').size()
    units['Span_Employee'] = units['Organizational unit'].map(employee_counts).fillna(0).astype(int)
    units['Span_Position'] = units['Organizational unit'].map(position_counts).fillna(0).astype(int)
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
        font=dict(family='B Nazanin, Tahoma, sans-serif', size=14, color=NAVY),
        title=dict(font=dict(family='B Nazanin, Tahoma, sans-serif', size=16, color=NAVY), x=0.5, xanchor='center'),
        height=height,
        margin=dict(l=28, r=28, t=42, b=45),
        legend=dict(
            orientation='h',
            y=1.06,
            x=0.5,
            xanchor='center',
            font=dict(family='B Nazanin, Tahoma, sans-serif', size=13)
        ),
        **layout,
    )
    st.plotly_chart(fig, use_container_width=True, key=key)


if 'od_upload_generation' not in st.session_state:
    st.session_state['od_upload_generation'] = 0


def reopen_upload():
    st.session_state.pop('od_data', None)
    st.session_state['od_upload_generation'] += 1
    for dim in DIMS:
        st.session_state.pop(f'filter_{dim}', None)
    st.session_state.pop('current_drill_unit', None)


with st.sidebar:
    if logo_base64:
        st.markdown(
            f'<div style="text-align:center; margin-bottom: 12px;"><img src="data:image/png;base64,{logo_base64}" '
            'width="145" alt="SOLICO GROUP"></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<h3 style="text-align:center;">SOLICO GROUP</h3>', unsafe_allow_html=True)

    if 'od_data' in st.session_state:
        st.button('بارگذاری مجدد دیتا', on_click=reopen_upload, use_container_width=True)

st.markdown(
    '<div class="solico-header">داشبورد تحلیل ساختار سازمانی و حیطه نظارت'
    '<small>SOLICO GROUP</small></div>',
    unsafe_allow_html=True,
)

if 'od_data' not in st.session_state:
    generation = st.session_state['od_upload_generation']
    st.markdown('<h4 style="text-align: center;">بارگذاری دیتا</h4>', unsafe_allow_html=True)
    with st.form(key=f'od_upload_form_{generation}'):
        csv_file = st.file_uploader(
            '2026.11.03.csv', type=['csv'], key=f'od_csv_{generation}'
        )
        units_file = st.file_uploader(
            '2026.11.03.XLSX', type=['xlsx'], key=f'od_units_{generation}'
        )
        dims_file = st.file_uploader(
            '2026.10.19.xlsx', type=['xlsx'], key=f'od_dims_{generation}'
        )
        submitted = st.form_submit_button('بارگذاری دیتا', type='primary', use_container_width=True)

    if submitted:
        if any(upload is None for upload in (csv_file, units_file, dims_file)):
            st.warning('لطفاً برای ادامه، هر سه فایل بالا را انتخاب فرمایید.')
        else:
            try:
                with st.spinner('در حال پردازش ساختار و شاخص‌های سازمانی…'):
                    data = load_and_process_od_data(
                        csv_file.getvalue(), units_file.getvalue(), dims_file.getvalue()
                    )
            except KeyError as exc:
                st.error(f'ستون مورد نظر در فایل‌های انتخابی یافت نشد: {exc}')
            except Exception as exc:
                st.error(f'خطا در پردازش فایل‌ها. صحت شیت‌ها و ساختار را بازبینی فرمایید: {exc}')
            else:
                st.session_state['od_data'] = data
                st.rerun()
    st.stop()


df_pos, df_units = st.session_state['od_data']

# فیلترهای آبشاری DIMENSION در منوی کناری
filtered_units = df_units
with st.sidebar:
    st.markdown('### DIMENSION')
    for dim in DIMS:
        options = [None, *sorted(filtered_units[dim].dropna().unique())]
        widget_key = f'filter_{dim}'
        if widget_key in st.session_state and st.session_state[widget_key] not in options:
            st.session_state[widget_key] = None
        selected = st.selectbox(
            dim,
            options,
            format_func=lambda value: 'همه' if value is None else str(value),
            key=widget_key,
        )
        if selected is not None:
            filtered_units = filtered_units.loc[filtered_units[dim].eq(selected)]

filtered_units = filtered_units.copy()
filtered_pos = df_pos.loc[df_pos['Org.Unit'].isin(filtered_units['Organizational unit'])]

st.markdown(
    f'<p style="text-align: center; color: #64748B;">'
    f'تعداد واحدهای منتخب: <b>{len(filtered_units):,}</b> | کل پست‌های مربوطه: <b>{len(filtered_pos):,}</b>'
    f'</p>',
    unsafe_allow_html=True,
)

tab_exec, tab_dim, tab_drill, tab_span, tab_lead, tab_hier = st.tabs([
    'خلاصه مدیریتی',
    'DIM Metrics',
    'کاوشگر ساختار دولایه',
    'حیطه نظارت و انطباق',
    'نسبت رهبری به کارکنان',
    'کاوشگر سلسله‌مراتب',
])


with tab_exec:
    total_positions = len(filtered_pos)
    total_active = int(filtered_pos['Is_Active_Emp'].sum())
    total_vacant = int(filtered_pos['Is_Vacant'].sum())
    supervising_units = int(filtered_units['Span_Position'].gt(0).sum())

    cards = [
        ('کل پست‌های سازمانی', f'{total_positions:,}',
         f'شاغل: {total_active:,} | بلاتصدی: {total_vacant:,}'),
        ('نسبت پست‌های فرماندهی', percent_label(supervising_units, total_positions),
         'Command Position Ratio'),
        ('نسبت شاغلان فرماندهی', percent_label(supervising_units, total_active),
         'Command Personnel Ratio'),
        ('میانه حیطه نظارت شاغلان', median_label(positive_median(filtered_units['Span_Employee'])),
         'Median Span - Employee'),
        ('میانه حیطه نظارت پستی', median_label(positive_median(filtered_units['Span_Position'])),
         'Median Span - Position'),
    ]
    cols = st.columns(5)
    for col, (label, value, note) in zip(cols, cards):
        col.markdown(
            f'<div class="kpi-card"><div>{label}</div>'
            f'<div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown('<br><h4 style="text-align: right;">شاغلان و کل پست‌ها به تفکیک Position Level</h4>', unsafe_allow_html=True)
    level_summary = filtered_pos.groupby('Position Level Text').agg(
        Active_Employees=('Is_Active_Emp', 'sum'),
        Total_Positions=('Position', 'size'),
    ).reset_index().sort_values('Total_Positions', ascending=False)
    
    fig = go.Figure()
    fig.add_bar(x=level_summary['Position Level Text'], y=level_summary['Active_Employees'],
                name='شاغلان فعال', marker_color=BLUE)
    fig.add_bar(x=level_summary['Position Level Text'], y=level_summary['Total_Positions'],
                name='کل پست‌ها', marker_color=CYAN)
    show_chart(fig, 'exec_levels_chart', barmode='group')


with tab_dim:
    st.markdown('<h4 style="text-align: right;">ماتریس DIM Metrics</h4>', unsafe_allow_html=True)
    matrix = filtered_units.groupby(['Dim 1', 'Dim 2']).agg(
        Units_Count=('Organizational unit', 'size'),
        Total_Positions=('Span_Position', 'sum'),
        Total_Employees=('Span_Employee', 'sum'),
        Med_Span_Pos=('Span_Position', positive_median),
        Med_Span_Emp=('Span_Employee', positive_median),
        Command_Units=('Span_Position', lambda s: (s > 0).sum()),
    ).reset_index()

    matrix['Command_Ratio'] = (
        (matrix['Command_Units'] / matrix['Total_Positions'])
        .fillna(0)
        .map(lambda r: f'{r:.1%}')
    )
    
    col_rename = {
        'Dim 1': 'Dim 1',
        'Dim 2': 'Dim 2',
        'Units_Count': 'تعداد واحدها',
        'Total_Positions': 'کل پست‌ها',
        'Total_Employees': 'کل شاغلان',
        'Med_Span_Pos': 'میانه حیطه نظارت پستی',
        'Med_Span_Emp': 'میانه حیطه نظارت شاغل',
        'Command_Ratio': 'نسبت فرماندهی به کل',
    }
    matrix_disp = matrix.drop(columns=['Command_Units']).rename(columns=col_rename)
    st.dataframe(matrix_disp, use_container_width=True, height=460, hide_index=True)
    st.download_button(
        'دانلود جدول DIM Metrics (CSV)',
        data=matrix_disp.to_csv(index=False).encode('utf-8-sig'),
        file_name='solico_dim_metrics.csv',
        mime='text/csv',
    )


with tab_drill:
    st.markdown('<h4 style="text-align: right;">کاوشگر ساختار سازمانی در دو لایه (Two-Level Drill-down)</h4>', unsafe_allow_html=True)
    
    all_parents = set(df_units['Parent_Org_Code'].unique())
    all_units = set(df_units['Organizational unit'].unique())
    roots = df_units[~df_units['Parent_Org_Code'].isin(all_units) | (df_units['Parent_Org_Code'] == 0)]
    
    if 50003237 in df_units['Organizational unit'].values:
        default_root = 50003237
    elif not roots.empty:
        child_freq = df_units['Parent_Org_Code'].value_counts()
        root_candidates = [r for r in roots['Organizational unit'] if r in child_freq]
        default_root = root_candidates[0] if root_candidates else roots.iloc[0]['Organizational unit']
    else:
        default_root = df_units.iloc[0]['Organizational unit']

    if 'current_drill_unit' not in st.session_state or st.session_state['current_drill_unit'] not in all_units:
        st.session_state['current_drill_unit'] = default_root

    current_node = st.session_state['current_drill_unit']
    node_row = df_units.loc[df_units['Organizational unit'] == current_node].iloc[0]
    node_parent = node_row['Parent_Org_Code']

    def get_subtree_units(root_u):
        tree = [root_u]
        queue = [root_u]
        while queue:
            parent = queue.pop(0)
            children = df_units.loc[df_units['Parent_Org_Code'] == parent, 'Organizational unit'].tolist()
            tree.extend(children)
            queue.extend(children)
        return list(set(tree))

    subtree_units = get_subtree_units(current_node)
    subtree_df_units = df_units[df_units['Organizational unit'].isin(subtree_units)]
    direct_children = df_units[df_units['Parent_Org_Code'] == current_node].copy()

    nav_col1, nav_col2, _ = st.columns([1.5, 1.5, 5])
    if node_parent in all_units:
        if nav_col1.button('بازگشت به لایه والد ↑', use_container_width=True):
            st.session_state['current_drill_unit'] = node_parent
            st.rerun()
    if current_node != default_root:
        if nav_col2.button('بازنشانی به بالاترین سطح (رأس)', use_container_width=True):
            st.session_state['current_drill_unit'] = default_root
            st.rerun()

    drill_left, drill_right = st.columns([3.1, 1.9])

    with drill_left:
        st.markdown(
            f"""
            <div class="org-card-parent">
                <span style="font-size: 14px; color: #475569;">لایه اول (واحد مافوق / جاری)</span>
                <h3 style="margin: 4px 0; color: {NAVY};">{node_row['Org Unit Long Text']}</h3>
                <span style="font-size: 15px;">کد واحد: <b>{node_row['Organizational unit']}</b> | 
                حیطه نظارت پستی: <b>{node_row['Span_Position']}</b> | 
                حیطه نظارت شاغلان: <b>{node_row['Span_Employee']}</b></span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            f'<h5 style="text-align: right; color: {BLUE};">'
            f'واحدهای زیرمجموعه مستقیم ({len(direct_children):,} واحد)'
            f'</h5>',
            unsafe_allow_html=True,
        )

        if direct_children.empty:
            st.info('این واحد در ساختار سازمانی زیرمجموعه مستقیمی ندارد.')
        else:
            child_cols = st.columns(3)
            for idx, (_, ch_row) in enumerate(direct_children.iterrows()):
                with child_cols[idx % 3]:
                    st.markdown(
                        f"""
                        <div class="org-card-child">
                            <b style="font-size: 15px; color: {NAVY};">{ch_row['Org Unit Long Text']}</b><br>
                            <small style="color: #64748B;">کد: {ch_row['Organizational unit']}</small><br>
                            <span style="font-size: 13px; color: #0284C7;">حیطه نظارت پستی: <b>{ch_row['Span_Position']}</b></span><br>
                            <span style="font-size: 13px; color: #059669;">حیطه نظارت شاغل: <b>{ch_row['Span_Employee']}</b></span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button('انتخاب و تمرکز بر واحد', key=f'btn_drill_{ch_row["Organizational unit"]}', use_container_width=True):
                        st.session_state['current_drill_unit'] = ch_row['Organizational unit']
                        st.rerun()

    with drill_right:
        st.markdown(f'<h5 style="text-align: center; color: {NAVY};">شاخص‌های تحلیلی شاخه</h5>', unsafe_allow_html=True)
        
        branch_positions = df_pos[df_pos['Org.Unit'].isin(subtree_units)]
        total_branch_pos = len(branch_positions)
        active_branch_emp = int(branch_positions['Is_Active_Emp'].sum())
        vacant_branch_pos = int(branch_positions['Is_Vacant'].sum())
        
        # واحدهای سرپرستی بدون زیرمجموعه: واحد دارای سرپرست ولی مجموع حیطه نظارت پستی صفر است
        zero_span_units = subtree_df_units.loc[
            (subtree_df_units['Direct_Head_Pos'] > 0) & (subtree_df_units['Span_Position'] == 0)
        ]
        cmd_no_sub = len(zero_span_units)
        cmd_count = int(subtree_df_units['Span_Position'].gt(0).sum())
        med_branch_span = positive_median(subtree_df_units['Span_Position'])
        
        st.markdown(
            f"""
            <div class="kpi-card" style="margin-bottom: 8px;">
                <div>تعداد پست‌های فرماندهی بدون زیرمجموعه</div>
                <div class="kpi-value" style="color: {AMBER};">{cmd_no_sub:,}</div>
                <div class="kpi-note">Head Position with Zero Subordinates</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # امکان کلیک و بررسی تفصیلی پست‌های با حیطه نظارت صفر
        with st.expander('مشاهده جزئیات پست‌های فرماندهی بدون زیرمجموعه'):
            if cmd_no_sub == 0:
                st.caption('در این شاخه، پست سرپرستی با حیطه نظارت صفر وجود ندارد.')
            else:
                zero_head_positions = zero_span_units['Direct_Head_Pos'].unique()
                zero_df = df_pos[df_pos['Position'].isin(zero_head_positions)].copy()
                
                show_cols = [
                    'Position', 'Position Text', 'Position Level Text',
                    'Org.Unit', 'Org Unit Long Text', 'Employee_Name',
                    'Dim 1', 'Dim 2', 'Dim 3'
                ]
                # اطمینان از وجود کلیه ستون‌ها
                for c in show_cols:
                    if c not in zero_df.columns:
                        zero_df[c] = '—'
                        
                display_zero_df = zero_df[show_cols].rename(columns={
                    'Position': 'کد پست',
                    'Position Text': 'شرح پست',
                    'Position Level Text': 'رده سازمانی',
                    'Org.Unit': 'کد واحد',
                    'Org Unit Long Text': 'نام واحد',
                    'Employee_Name': 'نام و نام خانوادگی شاغل',
                    'Dim 1': 'Dim 1',
                    'Dim 2': 'Dim 2',
                    'Dim 3': 'Dim 3'
                })
                st.dataframe(display_zero_df, use_container_width=True, hide_index=True)
                st.download_button(
                    'دانلود لیست پست‌های بدون زیرمجموعه (CSV)',
                    data=display_zero_df.to_csv(index=False).encode('utf-8-sig'),
                    file_name='zero_span_heads.csv',
                    mime='text/csv',
                    key='dl_zero_heads'
                )

        # کاردهای شفاف و مستقل با محاسبه دقیق بر حسب پست و بر حسب پرسنل
        st.markdown(
            f"""
            <div class="kpi-card" style="margin-bottom: 8px;">
                <div>نسبت فرماندهی پستی به کل پست‌ها</div>
                <div class="kpi-value">{percent_label(cmd_count, total_branch_pos)}</div>
                <div class="kpi-note">مبنا: {cmd_count:,} واحد سرپرستی از {total_branch_pos:,} کل پست‌ها</div>
            </div>
            <div class="kpi-card" style="margin-bottom: 8px;">
                <div>نسبت فرماندهی شاغلان به کل شاغلان</div>
                <div class="kpi-value">{percent_label(cmd_count, active_branch_emp)}</div>
                <div class="kpi-note">مبنا: {cmd_count:,} واحد سرپرستی از {active_branch_emp:,} شاغل فعال</div>
            </div>
            <div class="kpi-card" style="margin-bottom: 8px;">
                <div>میانه حیطه نظارت پستی در شاخه</div>
                <div class="kpi-value">{median_label(med_branch_span)}</div>
                <div class="kpi-note">پست‌های بلاتصدی شاخه: {vacant_branch_pos:,}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # نمودار میله‌ای دو ستونه مقایسه حیطه نظارت پستی و پرسنلی زیرمجموعه‌ها
        if not direct_children.empty:
            chart_data = direct_children.sort_values('Span_Position', ascending=True).tail(8)
            fig_double = go.Figure()
            fig_double.add_bar(
                y=chart_data['Org Unit Long Text'],
                x=chart_data['Span_Position'],
                name='حیطه نظارت بر حسب پست',
                orientation='h',
                marker_color=BLUE
            )
            fig_double.add_bar(
                y=chart_data['Org Unit Long Text'],
                x=chart_data['Span_Employee'],
                name='حیطه نظارت بر حسب پرسنل',
                orientation='h',
                marker_color=CYAN
            )
            fig_double.update_layout(
                title='مقایسه حیطه نظارت زیرمجموعه‌ها',
                barmode='group',
                yaxis_title='',
                xaxis_title='حیطه نظارت',
                height=340
            )
            show_chart(fig_double, 'drill_double_bar_chart', height=340)


with tab_span:
    st.markdown('<h4 style="text-align: right;">حیطه نظارت و انطباق استاندارد</h4>', unsafe_allow_html=True)
    
    span_mode = st.radio(
        'مبنای حیطه نظارت:',
        ['Employee', 'Position'],
        horizontal=True,
        key='span_mode_compliance'
    )
    span_col = 'Span_Employee' if span_mode == 'Employee' else 'Span_Position'

    if filtered_units.empty:
        st.caption('برای فیلترهای انتخابی داده‌ای موجود نیست.')
    else:
        status_order = [
            'بدون زیردست (0)', 'پایین‌تر از استاندارد (1-3)',
            'در حد استاندارد (4-8)', 'فراتر از استاندارد (>8)',
        ]
        status_colors = dict(zip(status_order, [GRAY, AMBER, BLUE, CYAN]))
        status = pd.cut(
            f
