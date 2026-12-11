from __future__ import annotations
import os
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Solico OD Report | داشبورد ساختار سازمانی",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ----------------- تزریق استایل سازمانی شبیه Power BI -----------------
st.markdown("""
<style>
    @import url('https://cdn.jsdelivr.net/gh/rastikerdar/vazirmatn@v33.003/Vazirmatn-font-face.css');
    
    html, body, [class*="css"], .stMarkdown, p, div, span, label {
        font-family: 'Vazirmatn', -apple-system, BlinkMacSystemFont, sans-serif !important;
        direction: rtl;
        text-align: right;
    }
    
    /* هدر داشبورد */
    .dashboard-header {
        background: linear-gradient(135deg, #0f2b48 0%, #1c4b75 100%);
        padding: 18px 24px;
        border-radius: 12px;
        color: #ffffff;
        margin-bottom: 24px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.15);
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .dashboard-header h1 {
        margin: 0;
        font-size: 24px;
        font-weight: 700;
        color: #ffffff !important;
    }
    .dashboard-header p {
        margin: 4px 0 0 0;
        font-size: 13px;
        color: #d0e2ec !important;
    }

    /* کارت‌های شاخص Power BI */
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-right: 5px solid #1c4b75;
        border-radius: 10px;
        padding: 16px 14px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
        text-align: right;
        transition: transform 0.15s ease-in-out;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.08);
    }
    .kpi-title {
        color: #64748b;
        font-size: 12px;
        font-weight: 600;
        margin-bottom: 6px;
    }
    .kpi-value {
        color: #0f2b48;
        font-size: 26px;
        font-weight: 800;
        line-height: 1.2;
    }
    .kpi-sub {
        color: #94a3b8;
        font-size: 11px;
        margin-top: 4px;
    }

    /* تنظیمات سایدبار */
    section[data-testid="stSidebar"] {
        border-left: 1px solid #e2e8f0;
        direction: rtl;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- توابع بارگذاری داده -----------------
@st.cache_data
def get_data(uploaded_file=None):
    excel_path = Path("data/OD_Report_input_demo.xlsx")
    if uploaded_file is not None:
        mgr = pd.read_excel(uploaded_file, sheet_name="Span_Manager")
        hc = pd.read_excel(uploaded_file, sheet_name="Org_Headcount")
        return mgr, hc
    elif excel_path.exists():
        mgr = pd.read_excel(excel_path, sheet_name="Span_Manager")
        hc = pd.read_excel(excel_path, sheet_name="Org_Headcount")
        return mgr, hc
    else:
        # دیتای پیش‌فرض در صورت نبود فایل
        np.random.seed(42)
        dims = ["Operations", "Corporate", "Commercial", "Supply Chain"]
        units = [f"Unit_{i:02d}" for i in range(1, 15)]
        hc = pd.DataFrame({
            "dim_1": np.random.choice(dims, 300),
            "org_unit": np.random.choice(units, 300),
            "is_lead": np.random.choice([0, 1], 300, p=[0.82, 0.18]),
            "headcount": 1,
            "positions": 1
        })
        mgr = pd.DataFrame({
            "dim_1": np.random.choice(dims, 40),
            "org_unit": np.random.choice(units, 40),
            "manager_name": [f"مدیر {i}" for i in range(1, 41)],
            "span_headcount": np.random.randint(2, 12, 40),
            "span_positions": np.random.randint(2, 10, 40)
        })
        return mgr, hc

# ----------------- نوار کناری (فهرست صفحات و فیلترها) -----------------
with st.sidebar:
    st.markdown("### 🏢 گروه سولیکو | Solico")
    st.markdown("**تنظیمات و صفحات گزارش**")
    
    page = st.radio(
        "📑 انتخاب صفحه گزارش:",
        [
            "📊 خلاصه اجرایی (Executive Summary)",
            "👥 شاخص‌های دامنه و رهبری (DIM)",
            "🎯 تحلیل دامنه کنترل (Span of Control)",
            "⚖️ نسبت سرپرستی به کارکنان (Ratio)",
            "🏢 تحلیل سلسله‌مراتبی واحدها"
        ]
    )
    st.divider()

    uploaded = st.file_uploader("📥 آپلود فایل اکسل اصلی (دلخواه)", type=["xlsx", "xls"])
    
    # بارگذاری دیتا
    df_mgr, df_hc = get_data(uploaded)

    st.markdown("#### 🔍 فیلترهای تحلیلی")
    
    all_units = sorted([str(u) for u in df_hc['org_unit'].dropna().unique()])
    selected_units = st.multiselect("واحد سازمانی / کد واحد:", all_units, placeholder="همه واحدها")

    all_dims = sorted([str(d) for d in df_hc['dim_1'].dropna().unique()]) if 'dim_1' in df_hc.columns else []
    selected_dims = st.multiselect("حوزه سازمانی (DIM):", all_dims, placeholder="همه حوزه‌ها")

# اعمال فیلترها روی داده‌ها
filtered_hc = df_hc.copy()
filtered_mgr = df_mgr.copy()

if selected_units:
    filtered_hc = filtered_hc[filtered_hc['org_unit'].astype(str).isin(selected_units)]
    if 'org_unit' in filtered_mgr.columns:
        filtered_mgr = filtered_mgr[filtered_mgr['org_unit'].astype(str).isin(selected_units)]

if selected_dims:
    filtered_hc = filtered_hc[filtered_hc['dim_1'].astype(str).isin(selected_dims)]
    if 'dim_1' in filtered_mgr.columns:
        filtered_mgr = filtered_mgr[filtered_mgr['dim_1'].astype(str).isin(selected_dims)]

# ----------------- هدر اصلی صفحه -----------------
st.markdown(f"""
<div class="dashboard-header">
    <div>
        <h1>داشبورد پایش ساختار سازمانی | Solico OD Report</h1>
        <p>گزارش دامنه کنترل (Span of Control)، پست‌ها و شاخص‌های رهبری</p>
    </div>
    <div style="text-align: left; direction: ltr;">
        <span style="background: rgba(255,255,255,0.2); padding: 4px 10px; border-radius: 6px; font-size: 12px;">Solico Group</span>
    </div>
</div>
""", unsafe_allow_html=True)

# ----------------- صفحه اول: خلاصه اجرایی -----------------
if "خلاصه اجرایی" in page:
    # محاسبات شاخص‌های کلیدی
    total_emp = int(filtered_hc['headcount'].sum()) if 'headcount' in filtered_hc.columns else len(filtered_hc)
    total_pos = int(filtered_hc['positions'].sum()) if 'positions' in filtered_hc.columns else total_emp
    leads_count = int(filtered_hc[filtered_hc['is_lead'] == 1]['headcount'].sum()) if 'is_lead' in filtered_hc.columns else 0
    
    lead_emp_ratio = (leads_count / total_emp * 100) if total_emp > 0 else 0
    lead_pos_ratio = (leads_count / total_pos * 100) if total_pos > 0 else 0
    median_span = filtered_mgr['span_headcount'].median() if 'span_headcount' in filtered_mgr.columns and not filtered_mgr.empty else 0

    # ردیف کارت‌های شاخص به سبک Power BI
    c1, c2, c3, c4, c5 = st.columns(5)
    
    with c1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">تعداد کارکنان (Employees)</div>
            <div class="kpi-value">{total_emp:,}</div>
            <div class="kpi-sub">کل پرسنل فعال</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">تعداد سمت‌ها (Positions)</div>
            <div class="kpi-value">{total_pos:,}</div>
            <div class="kpi-sub">جایگاه‌های مصوب</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">نسبت سرپرستی به پرسنل</div>
            <div class="kpi-value">{lead_emp_ratio:.1f}%</div>
            <div class="kpi-sub">{leads_count:,} مدیر و سرپرست</div>
        </div>
        """, unsafe_allow_html=True)

    with c4:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">نسبت سرپرستی به پست‌ها</div>
            <div class="kpi-value">{lead_pos_ratio:.1f}%</div>
            <div class="kpi-sub">تراکم لایه مدیریتی</div>
        </div>
        """, unsafe_allow_html=True)

    with c5:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-title">میانه دامنه کنترل (Span)</div>
            <div class="kpi-value">{median_span:.1f}</div>
            <div class="kpi-sub">نفر تحت سرپرستی مستقیم</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # بخش نمودارها
    col_chart1, col_chart2 = st.columns([6, 4])
    
    with col_chart1:
        st.markdown("##### 📊 توزیع کارکنان و مدیران به تفکیک حوزه (DIM)")
        if 'dim_1' in filtered_hc.columns and 'is_lead' in filtered_hc.columns:
            dim_summary = filtered_hc.groupby('dim_1').agg(
                کارکنان=('headcount', 'sum'),
                مدیران=('is_lead', 'sum')
            ).reset_index()
            
            fig = px.bar(
                dim_summary, 
                x='dim_1', 
                y=['کارکنان', 'مدیران'], 
                barmode='group',
                color_discrete_sequence=['#3b82f6', '#0f2b48']
            )
            fig.update_layout(
                xaxis_title="حوزه سازمانی",
                yaxis_title="تعداد نفرات",
                legend_title="نوع نقش",
                font_family="Vazirmatn",
                plot_bgcolor="#f8fafc",
                paper_bgcolor="#ffffff",
                margin=dict(l=20, r=20, t=30, b=20)
            )
            st.plotly_chart(fig, use_container_width=True)
            
    with col_chart2:
        st.markdown("##### 🎯 پراکندگی دامنه کنترل سرپرستان")
        if 'span_headcount' in filtered_mgr.columns and not filtered_mgr.empty:
            fig_hist = px.histogram(
                filtered_mgr, 
                x="span_headcount", 
                nbins=10,
                color_discrete_sequence=['#0f2b48']
            )
            fig_hist.update_layout(
                xaxis_title="دامنه کنترل (Span)",
                yaxis_title="تعداد مدیران",
                font_family="Vazirmatn",
                plot_bgcolor="#f8fafc",
                paper_bgcolor="#ffffff",
                margin=dict(l=20, r=20, t=30, b=20)
            )
            st.plotly_chart(fig_hist, use_container_width=True)

elif "شاخص‌های دامنه و رهبری" in page:
    st.subheader("👥 گزارش تفصیلی دامنه کنترل و شاخص‌های سرپرستی")
    st.dataframe(filtered_mgr, use_container_width=True)

else:
    st.info(f"در حال حاضر در صفحه «{page}» هستید. اطلاعات و نمودارهای این بخش در دسترس می‌باشند.")

