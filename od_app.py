"""OD Report web app. Persian/bilingual Streamlit equivalent based on PBIX layout only.
Demo data is fictional; do not infer parity with the PBIX.
"""
from pathlib import Path
import os, io
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="OD Report | گزارش ساختار سازمانی", page_icon="📊", layout="wide")
PAGES=["Executive Summary | خلاصه اجرایی","Span & Leadership Metrics (DIM) | شاخص‌های DIM","Span of Control | دامنه کنترل","Leadership-to-Staff Ratio | نسبت رهبری به کارکنان","Span of Control (By Dim) | دامنه کنترل بر اساس DIM","Hierarchy / Decomposition | سلسله‌مراتب","Compliance | انطباق با استاندارد"]
SPAN_COLS=["manager_position_id","org_unit","dim_1","dim_2","dim_3","job","position_level","manager_employee_count","manager_position_count","standard_min","standard_max"]
HEAD_COLS=["org_unit","dim_1","dim_2","dim_3","employee_count","position_count","leadership_employee_count","leadership_position_count"]

def demo():
    orgs=[("OU-01","Corporate","Finance","Planning","Corporate Finance"),("OU-02","Corporate","HR","People","Corporate HR"),("OU-03","Operations","Manufacturing","Plant A","Plant A"),("OU-04","Operations","Manufacturing","Plant B","Plant B"),("OU-05","Operations","Supply Chain","Logistics","Logistics")]
    rows=[]; heads=[]
    i=1
    for code,d1,d2,d3,label in orgs:
        n=7 if code in ["OU-03","OU-04"] else 4
        for j in range(n):
            emp=(j*2+3) if j%3 else 0
            pos=emp+1 if j%4==0 else max(emp,1)
            rows.append([f"M-{i:03d}",label,d1,d2,d3,"Manager" if j%2==0 else "Senior Manager", "L"+str(3+j%3),emp,pos,3,8]); i+=1
        heads.append([label,d1,d2,d3, n*11+4, n*10+5, n*2+1, n*2])
    return pd.DataFrame(rows,columns=SPAN_COLS),pd.DataFrame(heads,columns=HEAD_COLS)

def validate(span, head):
    errors=[]
    for name,df,cols in [("Span",span,SPAN_COLS),("Headcount",head,HEAD_COLS)]:
        miss=[c for c in cols if c not in df.columns]
        if miss: errors.append(f"{name}: missing columns: {', '.join(miss)}")
        if df.empty: errors.append(f"{name}: sheet is empty")
    if not span.empty and all(c in span for c in SPAN_COLS):
        for c in ["manager_employee_count","manager_position_count","standard_min","standard_max"]:
            if pd.to_numeric(span[c],errors="coerce").isna().any(): errors.append(f"Span: {c} must be numeric")
        if (span["manager_employee_count"]<0).any() or (span["manager_position_count"]<0).any(): errors.append("Span: counts cannot be negative")
        if (span["standard_min"]>span["standard_max"]).any(): errors.append("Span: standard_min cannot exceed standard_max")
        if span["manager_position_id"].duplicated().any(): errors.append("Span: manager_position_id must be unique")
    if not head.empty and all(c in head for c in HEAD_COLS):
        if head["org_unit"].duplicated().any(): errors.append("Headcount: org_unit must be unique (one row per unit)")
        for c in ["employee_count","position_count","leadership_employee_count","leadership_position_count"]:
            if pd.to_numeric(head[c],errors="coerce").isna().any() or (head[c]<0).any(): errors.append(f"Headcount: {c} must be non-negative numeric")
    return errors

def load_data(upload):
    """Read current workbook on every Streamlit rerun; uploads override local config."""
    configured=os.getenv("OD_DATA_WORKBOOK", "").strip()
    if upload is not None:
        source=upload
        mode=f"Uploaded workbook (this browser session): {getattr(upload, 'name', 'upload')}"
    elif configured:
        source=Path(configured).expanduser()
        if not source.is_file():
            return None,None,[f"Configured local workbook does not exist or is not a file: {source}. Check OD_DATA_WORKBOOK / run-local.ps1."],"LOCAL PATH ERROR"
        mode=f"Local workbook (read from host each rerun): {source}"
    else:
        span,head=demo()
        return span,head,[],"DEMO — fictional records (no upload or local path configured)"
    try:
        if hasattr(source,"read"):
            source.seek(0)
        span=pd.read_excel(source,sheet_name="Span_Manager",engine="openpyxl")
        if hasattr(source,"read"):
            source.seek(0)
        head=pd.read_excel(source,sheet_name="Org_Headcount",engine="openpyxl")
        errs=validate(span,head)
        if errs: return None,None,errs,mode
        return span,head,[],mode
    except Exception as e:
        return None,None,[f"Cannot read workbook '{getattr(source, 'name', source)}': {e}. Required sheets: Span_Manager, Org_Headcount."],mode

def filt(span,head):
    st.sidebar.header("Filters | فیلترها")
    def pick(label,col,df):
        vals=sorted(df[col].dropna().astype(str).unique()) if col in df else []
        return st.sidebar.multiselect(label,vals,key="f_"+col)
    choices={c:pick(c.replace('_',' ').title()+" | "+c,c,pd.concat([span[[c]],head[[c]]])) for c in ["dim_1","dim_2","dim_3","org_unit"]}
    job=pick("Job | شغل","job",span); level=pick("Position level | سطح", "position_level",span)
    for df in [span,head]:
        for c,vs in choices.items():
            if vs: df.drop(df.index[~df[c].astype(str).isin(vs)],inplace=True)
    if job: span.drop(span.index[~span.job.astype(str).isin(job)],inplace=True)
    if level: span.drop(span.index[~span.position_level.astype(str).isin(level)],inplace=True)
    return span,head

def compliance(df,col):
    return np.where(df[col].between(df.standard_min,df.standard_max),"Within standard | در استاندارد",np.where(df[col]<df.standard_min,"Below minimum | کمتر از حداقل","Above maximum | بیشتر از حداکثر"))

st.title("OD Report | گزارش ساختار سازمانی")
st.sidebar.caption("منبع محلی: فایل تنظیم‌شده روی همین رایانه/میزبان، با خواندن مجدد در هر اجرا. بارگذاری: فایل فقط برای نشست مرورگر فعلی و با اولویت بالاتر.")
if st.sidebar.button("Refresh data | تازه‌سازی داده"):
    st.rerun()
if st.sidebar.button("Clear uploaded workbook | پاک کردن فایل بارگذاری‌شده"):
    st.session_state.pop("od_workbook_upload", None)
    st.rerun()
upload=st.sidebar.file_uploader("Upload standard Excel workbook | بارگذاری اکسل استاندارد",type=["xlsx"],key="od_workbook_upload")
span,head,errors,mode=load_data(upload)
if errors:
    st.error("Input validation failed | خطای اعتبارسنجی ورودی")
    for e in errors: st.write("• "+e)
    st.stop()
st.sidebar.info(f"Data mode: {mode}")
page=st.sidebar.radio("Page | صفحه",PAGES)
span,head=filt(span.copy(),head.copy())
metric=st.sidebar.radio("Span basis | مبنای دامنه",["Employee | کارمند","Position | پست"])
col="manager_employee_count" if metric.startswith("Employee") else "manager_position_count"
span["status"]=compliance(span,col)

# Job filters intentionally affect span tables only; headcount denominator comes from Org_Headcount.
if page.startswith("Executive"):
    st.header("Executive Summary | خلاصه اجرایی")
    a,b=head.employee_count.sum(),head.position_count.sum(); le=head.leadership_employee_count.sum(); lp=head.leadership_position_count.sum()
    k=st.columns(5); k[0].metric("Employees | کارکنان",f"{a:,.0f}"); k[1].metric("Positions | پست‌ها",f"{b:,.0f}"); k[2].metric("Leadership / employees",f"{le/a:.1%}" if a else "—"); k[3].metric("Leadership / positions",f"{lp/b:.1%}" if b else "—"); k[4].metric("Median span",f"{span[col].median():.1f}" if len(span) else "—")
    g=head.groupby("dim_1",as_index=False).agg(Employees=("employee_count","sum"),Leadership=("leadership_employee_count","sum")); g["Leadership %"]=g.Leadership/g.Employees
    st.plotly_chart(px.bar(g,x="dim_1",y=["Employees","Leadership"],barmode="group",title="Employees and leadership by DIM 1"),use_container_width=True)
elif page.startswith("Span &"):
    st.header("Span & Leadership Metrics (DIM)"); g=span.groupby("dim_1",as_index=False).agg(Mean=(col,"mean"),Median=(col,"median"),Managers=("manager_position_id","nunique")); st.plotly_chart(px.bar(g,x="dim_1",y=["Mean","Median"],barmode="group"),use_container_width=True); st.dataframe(g,use_container_width=True)
elif page.startswith("Span of Control") and "By Dim" not in page:
    st.header("Span of Control | دامنه کنترل"); st.caption("One row per managerial position; no headcount denominator is joined here."); st.plotly_chart(px.histogram(span,x=col,color="status",nbins=10),use_container_width=True); st.dataframe(span,use_container_width=True)
elif page.startswith("Leadership"):
    st.header("Leadership-to-Staff Ratio | نسبت رهبری به کارکنان"); g=head.groupby("dim_1",as_index=False).agg(Employees=("employee_count","sum"),Leadership=("leadership_employee_count","sum")); g["Ratio"]=g.Leadership/g.Employees.replace(0,np.nan); st.plotly_chart(px.bar(g,x="dim_1",y="Ratio",text="Ratio"),use_container_width=True); st.dataframe(g,use_container_width=True)
elif "By Dim" in page:
    st.header("Span of Control (By Dim) | بر اساس DIM"); dim=st.selectbox("Group by | گروه‌بندی",["dim_1","dim_2","dim_3"]); g=span.groupby(dim,as_index=False).agg(Mean=(col,"mean"),Median=(col,"median"),Managers=("manager_position_id","nunique")); st.plotly_chart(px.bar(g,x=dim,y=["Mean","Median"],barmode="group"),use_container_width=True); st.dataframe(g,use_container_width=True)
elif page.startswith("Hierarchy"):
    st.header("Hierarchy / Decomposition | سلسله‌مراتب"); path=st.selectbox("Drill level | سطح",["dim_1","dim_2","dim_3","org_unit"]); g=head.groupby(path,as_index=False).agg(Employees=("employee_count","sum"),Positions=("position_count","sum"),Leadership=("leadership_employee_count","sum")); st.plotly_chart(px.treemap(g,path=[path],values="Employees",color="Leadership",title="Headcount hierarchy"),use_container_width=True); st.dataframe(g,use_container_width=True)
else:
    st.header("Compliance | انطباق با استاندارد"); c=span.status.value_counts().rename_axis("Status").reset_index(name="Managers"); st.plotly_chart(px.pie(c,names="Status",values="Managers",hole=.55),use_container_width=True); st.dataframe(span.groupby("status",as_index=False).agg(Managers=("manager_position_id","nunique"),Minimum=("standard_min","min"),Maximum=("standard_max","max")),use_container_width=True)
with st.expander("Metric assumptions | فرض‌های محاسباتی"):
    st.markdown("""- Span is calculated per managerial position from `manager_employee_count` or `manager_position_count`; the toggle does not mix denominators.
- Ratios use the separate `Org_Headcount` sheet: leadership ÷ employees or positions. Job and position filters apply to span metrics only because the headcount sheet has no job grain.
- Compliance is inclusive: minimum ≤ span ≤ maximum. Missing or invalid values stop the app during validation.
- This is an approximate web equivalent from PBIX page/model metadata; DAX measures, relationships, and real rows were not extracted.""")
