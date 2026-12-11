# -*- coding: utf-8 -*-
"""
توسعه سازمان (OD) - گروه سولیکو
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# تنظیمات صفحه
st.set_page_config(
    page_title="توسعه سازمان (OD) - گروه سولیکو",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# استایل اختصاصی: راست‌چین کامل (RTL)، رنگ‌های برند سولیکو و فونت B Nazanin
st.markdown("""
<style>
@font-face {
    font-family: 'BNazanin';
    src: local('B Nazanin'), url('B Nazanin.TTF') format('truetype');
}
html, body, [class*="css"], .stApp, div, span, p, h1, h2, h3, h4, h5, h6 {
    font-family: 'BNazanin', 'Vazirmatn', Tahoma, sans-serif !important;
    direction: rtl !important;
    text-align: right !important;
}
/* سایدبار و المان‌ها */
section[data-testid="stSidebar"] {
    direction: rtl !important;
    text-align: right !important;
    background-color: #F8F9FA;
    border-left: 1px solid #E5E7EB;
}
/* کارت‌های KPI سولیکو */
.kpi-card {
    background-color: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-right: 5px solid #133A6B;
    border-radius: 8px;
    padding: 16px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    text-align: right;
}
.kpi-title {
    font-size: 14px;
    color: #4B5563;
    margin-bottom: 8px;
}
.kpi-value {
    font-size: 26px;
    font-weight: bold;
    color: #0B2545;
}
</style>
""", unsafe_allow_html=True)

# ----------------- بارگذاری داده‌ها -----------------
@st.cache_data
def load_data():
    try:
        # فایل اصلی پوزیشن‌ها
        df_m01 = pd.read_csv("2026.11.03.csv", low_memory=False)
        # اعمال قاعده دقیق پست خالی: فقط Personnel No. == 0
        df_m01['Personnel No.'] = pd.to_numeric(df_m01['Personnel No.'], errors='coerce').fillna(-1)
        df_m01['Is_Vacant'] = df_m01['Personnel No.'] == 0
        return df_m01
    except Exception:
        return pd.DataFrame()

df_raw = load_data()

# ----------------- سایدبار: فیلترهای دائم سازمانی -----------------
with st.sidebar:
    st.markdown("<h3 style='color:#133A6B; text-align:center;'>گروه سولیکو | OD</h3>", unsafe_allow_html=True)
    st.markdown("---")
    st.subheader("فیلترهای سازمانی")
    
    if not df_raw.empty:
        # فیلتر ترکیبی واحد سازمانی (کد + نام)
        df_raw['Org_Display'] = df_raw['Org.Unit'].astype(str) + " - " + df_raw['Org.Unit Text'].astype(str)
        org_options = ["همه واحدها"] + sorted(df_raw['Org_Display'].dropna().unique().tolist())
        selected_org = st.selectbox("انتخاب کد و عنوان واحد سازمانی:", org_options)
        
        # فیلتر رده پست سازمانی (Position Level)
        level_options = ["همه سطوح"] + sorted(df_raw['Position Level'].dropna().astype(str).unique().tolist())
        selected_level = st.selectbox("سطح پست (Position Level):", level_options)
        
        # اعمال فیلترها
        filtered_df = df_raw.copy()
        if selected_org != "همه واحدها":
            filtered_df = filtered_df[filtered_df['Org_Display'] == selected_org]
        if selected_level != "همه سطوح":
            filtered_df = filtered_df[filtered_df['Position Level'].astype(str) == selected_level]
    else:
        filtered_df = pd.DataFrame()
        st.warning("داده‌های اولیه یافت نشد.")

# ----------------- محاسبات شاخص‌های کلیدی (KPIs) -----------------
if not filtered_df.empty:
    total_positions = filtered_df['Position'].nunique()
    vacant_positions = filtered_df[filtered_df['Is_Vacant']]['Position'].nunique()
    occupied_positions = total_positions - vacant_positions
    vacancy_rate = (vacant_positions / total_positions * 100) if total_positions > 0 else 0
    
    # حیطه نظارت میانگین
    span_avg = filtered_df.groupby('Higher Org.Unit')['Position'].count().mean() if 'Higher Org.Unit' in filtered_df.columns else 0

    # نمایش ردیف شاخص‌ها
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">ظرفیت کل سازمانی (پست‌ها)</div>
            <div class="kpi-value">{total_positions:,}</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">پست‌های متصدی‌دار</div>
            <div class="kpi-value">{occupied_positions:,}</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">پست‌های بلاتصدی (خالی)</div>
            <div class="kpi-value">{vacant_positions:,} <span style="font-size:14px;color:#DC2626;">({vacancy_rate:.1f}%)</span></div>
        </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">حیطه نظارت میانگین</div>
            <div class="kpi-value">{span_avg:.1f}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ----------------- نمودارهای تعاملی Power BI -----------------
    c_chart1, c_chart2 = st.columns(2)
    
    # پالت رنگی سولیکو
    solico_blue = "#133A6B"
    solico_light_blue = "#3B82F6"
    solico_gray = "#9CA3AF"
    solico_red = "#EF4444"

    with c_chart1:
        st.markdown("##### وضعیت ظرفیت و پست‌های بلاتصدی بر حسب سطح")
        level_agg = filtered_df.groupby('Position Level').agg(
            تصدی=('Is_Vacant', lambda x: (~x).sum()),
            خالی=('Is_Vacant', 'sum')
        ).reset_index()

        fig1 = go.Figure(data=[
            go.Bar(name='متصدی‌دار', x=level_agg['Position Level'].astype(str), y=level_agg['تصدی'], marker_color=solico_blue),
            go.Bar(name='بلاتصدی', x=level_agg['Position Level'].astype(str), y=level_agg['خالی'], marker_color=solico_red)
        ])
        fig1.update_layout(barmode='stack', font_family='BNazanin', height=350, margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig1, use_container_width=True)

    with c_chart2:
        st.markdown("##### بیشترین پست‌های بلاتصدی در واحدهای سازمانی")
        unit_agg = filtered_df[filtered_df['Is_Vacant']].groupby('Org.Unit Text')['Position'].count().nlargest(10).reset_index()
        fig2 = px.bar(
            unit_agg,
            x='Position',
            y='Org.Unit Text',
            orientation='h',
            color_discrete_sequence=[solico_blue]
        )
        fig2.update_layout(font_family='BNazanin', height=350, xaxis_title="تعداد پست خالی", yaxis_title="", margin=dict(l=20, r=20, t=30, b=20))
        st.plotly_chart(fig2, use_container_width=True)

    # جدول تفصیلی داده‌ها
    st.markdown("##### فهرست تفصیلی پست‌ها و حیطه نظارت")
    display_cols = ['Org.Unit', 'Org.Unit Text', 'Position', 'Position Text', 'Position Level', 'Is_Vacant']
    st.dataframe(filtered_df[display_cols].rename(columns={'Is_Vacant': 'وضعیت بلاتصدی'}), use_container_width=True, height=250)
