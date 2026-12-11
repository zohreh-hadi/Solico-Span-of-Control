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
    [data-baseweb='tab'][aria-selected='true'] {{ color: {BLUE}; }}
    .solico-header {{
        background: linear-gradient(135deg, {NAVY}, {BLUE});
        color: white;
        border-radius: 12px;
        padding: 18px 24px;
        margin-bottom: 18px;
        font-family: {FONT};
        font-size: 26px;
    }}
    .solico-header small {{ display: block; font-size: 16px; }}
    .kpi-card {{
        text-align: center;
        background: #F8FAFC;
        color: {NAVY};
        border: 1px solid #E2E8F0;
        border-top: 4px solid {BLUE};
        border-radius: 10px;
        min-height: 116px;
        padding: 12px;
        font-family: {FONT};
    }}
    .kpi-value {{ font-size: 27px; font-weight: bold; }}
    .kpi-note {{ color: #475569; font-size: 14px; }}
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

    personnel = positions['Personnel No.']
    positions['Is_Vacant'] = personnel.eq(0).fillna(False)
    positions['Is_Active_Emp'] = personnel.gt(0).fillna(False)
    positions['Is_Unknown_Emp'] = ~(
        positions['Is_Vacant'] | positions['Is_Active_Emp']
    )
    positions['Position Level Text'] = positions.get(
        'Position Level Text', pd.Series(index=positions.index, dtype='string')
    ).fillna('نامشخص').astype(str)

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

    # برای کد مشترک، رکورد HRMS در اولویت است. HCM کدهای دیگر را پوشش می‌دهد.
    dimension_map = pd.concat(mapping_frames, ignore_index=True)
    dimension_map = dimension_map.drop_duplicates('Organizational unit', keep='first')
    units = units.merge(dimension_map, on='Organizational unit', how='left')
    units[DIMS] = units[DIMS].fillna(UNMAPPED)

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
    return values[values > 0].median()


def median_label(value):
    return '—' if pd.isna(value) else f'{value:,.1f}'


def percent_label(numerator, denominator):
    return f'{numerator / denominator:.1%}' if denominator else '—'


def show_chart(fig, key, height=390, **layout):
    fig.update_layout(
        template='plotly_white',
        font=dict(family=FONT, size=16, color=NAVY),
        height=height,
        margin=dict(l=28, r=28, t=36, b=45),
        legend=dict(orientation='h', y=1.04, x=1, xanchor='right'),
        **layout,
    )
    st.plotly_chart(fig, use_container_width=True, key=key)


# داده‌های بارگذاری‌شده در همان نشست مرورگر نگهداری می‌شوند.
if 'od_upload_generation' not in st.session_state:
    st.session_state['od_upload_generation'] = 0


def reopen_upload():
    st.session_state.pop('od_data', None)
    st.session_state['od_upload_generation'] += 1
    for dim in DIMS:
        st.session_state.pop(f'filter_{dim}', None)
    st.session_state.pop('span_mode', None)


with st.sidebar:
    if logo_base64:
        st.markdown(
            f'<div style="text-align:center"><img src="data:image/png;base64,{logo_base64}" '
            'width="145" alt="SOLICO GROUP"></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown('### SOLICO GROUP')

    if 'od_data' in st.session_state:
        st.button('بارگذاری مجدد دیتا', on_click=reopen_upload, use_container_width=True)

st.markdown(
    '<div class="solico-header">داشبورد تحلیل ساختار سازمانی و حیطه نظارت'
    '<small>SOLICO GROUP</small></div>',
    unsafe_allow_html=True,
)

if 'od_data' not in st.session_state:
    generation = st.session_state['od_upload_generation']
    st.subheader('بارگذاری دیتا')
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
        submitted = st.form_submit_button('بارگذاری دیتا', type='primary')

    if submitted:
        if any(upload is None for upload in (csv_file, units_file, dims_file)):
            st.caption('برای ادامه، هر سه فایل را انتخاب کنید.')
        else:
            try:
                with st.spinner('در حال پردازش دیتا…'):
                    data = load_and_process_od_data(
                        csv_file.getvalue(), units_file.getvalue(), dims_file.getvalue()
                    )
            except KeyError as exc:
                st.error(f'ستون لازم در فایل‌های انتخاب‌شده پیدا نشد. نام ستون: {exc}')
            except (ValueError, OSError, EOFError):
                st.error('خواندن دیتا انجام نشد. نوع فایل‌ها و نام شیت‌های Excel را بررسی کنید.')
            else:
                st.session_state['od_data'] = data
                st.rerun()
    st.stop()


df_pos, df_units = st.session_state['od_data']

# هر فیلتر از نتایج تمام فیلترهای قبلی همان زنجیره تغذیه می‌شود.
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
            format_func=lambda value: 'همه' if value is None else value,
            key=widget_key,
        )
        if selected is not None:
            filtered_units = filtered_units.loc[filtered_units[dim].eq(selected)]

    span_mode = st.radio(
        'مبنای حیطه نظارت', ['Employee', 'Position'], key='span_mode'
    )

filtered_units = filtered_units.copy()
filtered_pos = df_pos.loc[df_pos['Org.Unit'].isin(filtered_units['Organizational unit'])]
span_col = 'Span_Employee' if span_mode == 'Employee' else 'Span_Position'

st.caption(f'واحدهای انتخابی: {len(filtered_units):,} | پست‌ها: {len(filtered_pos):,}')

executive, dimensions, compliance, leadership, hierarchy = st.tabs([
    'خلاصه مدیریتی',
    'DIM Metrics',
    'حیطه نظارت و انطباق',
    'نسبت رهبری به کارکنان',
    'کاوشگر ساختار سلسله‌مراتب',
])


with executive:
    total_positions = len(filtered_pos)
    total_active = int(filtered_pos['Is_Active_Emp'].sum())
    total_vacant = int(filtered_pos['Is_Vacant'].sum())
    total_unknown = int(filtered_pos['Is_Unknown_Emp'].sum())
    supervising_units = int(filtered_units['Span_Position'].gt(0).sum())

    cards = [
        ('کل پست‌های سازمانی', f'{total_positions:,}',
         f'شاغل: {total_active:,} | بلاتصدی: {total_vacant:,} | نامشخص: {total_unknown:,}'),
        ('نسبت پست‌های فرماندهی', percent_label(supervising_units, total_positions),
         'Command Position Ratio'),
        ('نسبت شاغلان فرماندهی', percent_label(supervising_units, total_active),
         'Command Personnel Ratio'),
        ('میانه حیطه نظارت شاغلان', median_label(positive_median(filtered_units['Span_Employee'])),
         'Median Span - Employee'),
        ('میانه حیطه نظارت پستی', median_label(positive_median(filtered_units['Span_Position'])),
         'Median Span - Position'),
    ]
    for column, (label, value, note) in zip(st.columns(5), cards):
        column.markdown(
            f'<div class="kpi-card"><div>{label}</div>'
            f'<div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>',
            unsafe_allow_html=True,
        )

    st.subheader('شاغلان و پست‌های سازمانی به تفکیک Position Level')
    level_summary = filtered_pos.groupby('Position Level Text').agg(
        Active_Employees=('Is_Active_Emp', 'sum'),
        Total_Positions=('Position', 'size'),
    ).reset_index()
    level_summary = level_summary.sort_values('Total_Positions', ascending=False)
    fig = go.Figure()
    fig.add_bar(x=level_summary['Position Level Text'], y=level_summary['Active_Employees'],
                name='شاغلان فعال', marker_color=BLUE)
    fig.add_bar(x=level_summary['Position Level Text'], y=level_summary['Total_Positions'],
                name='کل پست‌ها', marker_color=CYAN)
    show_chart(fig, 'executive_levels', barmode='group')


with dimensions:
    st.subheader('DIM Metrics')
    matrix = filtered_units.groupby(['Dim 1', 'Dim 2']).agg(
        Units_Count=('Organizational unit', 'size'),
        Total_Positions=('Span_Position', 'sum'),
        Total_Employees=('Span_Employee', 'sum'),
        Med_Span_Pos=('Span_Position', positive_median),
        Med_Span_Emp=('Span_Employee', positive_median),
    ).reset_index()
    st.dataframe(matrix, use_container_width=True, height=450, hide_index=True)
    st.download_button(
        'دانلود جدول DIM Metrics (CSV)',
        data=matrix.to_csv(index=False).encode('utf-8-sig'),
        file_name='solico_dim_metrics.csv',
        mime='text/csv',
    )


with compliance:
    st.subheader('حیطه نظارت و انطباق')
    if filtered_units.empty:
        st.caption('برای فیلترهای فعلی داده‌ای وجود ندارد.')
    else:
        status_order = [
            'بدون زیردست (0)', 'پایین‌تر از استاندارد',
            'در حد استاندارد', 'فراتر از استاندارد',
        ]
        status_colors = dict(zip(status_order, [GRAY, AMBER, BLUE, CYAN]))
        status = pd.cut(
            filtered_units[span_col],
            bins=[-1, 0, 3, 8, float('inf')],
            labels=status_order,
        )
        compliance_data = filtered_units.assign(Span_Status=status)
        counts = status.value_counts().rename_axis('Span Status').reset_index(name='تعداد واحدها')
        left, right = st.columns(2)
        with left:
            fig = px.pie(counts, names='Span Status', values='تعداد واحدها',
                         hole=0.45, color='Span Status', color_discrete_map=status_colors)
            show_chart(fig, 'compliance_donut')
        with right:
            by_dim = compliance_data.groupby(['Dim 1', 'Span_Status'], observed=True).size()
            by_dim = by_dim.rename('تعداد').reset_index()
            by_dim['درصد'] = by_dim['تعداد'] / by_dim.groupby('Dim 1')['تعداد'].transform('sum')
            fig = px.bar(by_dim, x='Dim 1', y='درصد', color='Span_Status',
                         color_discrete_map=status_colors,
                         category_orders={'Span_Status': status_order})
            fig.update_yaxes(tickformat='.0%', range=[0, 1])
            show_chart(fig, 'compliance_stacked', barmode='stack')


with leadership:
    st.subheader('نسبت رهبری به کارکنان')
    leadership_data = filtered_units.groupby('Dim 2').agg(
        Active_Employees=('Span_Employee', 'sum'),
        Total_Positions=('Span_Position', 'sum'),
    ).reset_index()
    leadership_data = leadership_data.loc[leadership_data['Total_Positions'].gt(0)]
    leadership_data = leadership_data.sort_values('Total_Positions').tail(15)
    fig = go.Figure()
    fig.add_bar(y=leadership_data['Dim 2'], x=leadership_data['Active_Employees'],
                name='شاغلان فعال', orientation='h', marker_color=BLUE)
    fig.add_bar(y=leadership_data['Dim 2'], x=leadership_data['Total_Positions'],
                name='کل پست‌ها', orientation='h', marker_color=CYAN)
    show_chart(fig, 'leadership_dim2', height=480, barmode='group')


with hierarchy:
    st.subheader('کاوشگر ساختار سلسله‌مراتب')
    tree_data = filtered_units.loc[filtered_units[span_col].gt(0)].head(250)
    if tree_data.empty:
        st.caption('برای نمایش نمودار، واحدی با حیطه نظارت مثبت در انتخاب فعلی وجود ندارد.')
    else:
        fig = px.sunburst(
            tree_data,
            path=['Dim 1', 'Dim 2', 'Org Unit Long Text'],
            values=span_col,
            color=span_col,
            color_continuous_scale='Blues',
        )
        show_chart(fig, 'hierarchy_sunburst', height=520)

    detail_columns = [
        'Organizational unit', 'Org Unit Long Text', 'Dim 1', 'Dim 2', 'Dim 3',
        'Direct_Head_Pos', 'Final Head Position', 'Span_Employee', 'Span_Position',
    ]
    st.dataframe(
        filtered_units[detail_columns].head(100),
        use_container_width=True,
        hide_index=True,
        height=320,
    )
