from __future__ import annotations

import io
import os
import re
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Solico Group | OD Dashboard", page_icon="◈", layout="wide", initial_sidebar_state="expanded")

# ---------- Visual system ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800&display=swap');
:root { --navy:#0d233a; --teal:#007788; --gold:#c59b27; --bg:#f8fafc; }
html, body, [class*="css"], .stApp { font-family:'B Nazanin','Vazirmatn',Tahoma,sans-serif; }
.stApp { background:var(--bg); color:var(--navy); direction:rtl; }
.stApp, .stApp * { direction:rtl; text-align:right; }
.block-container { max-width:1540px; padding:1.2rem 2.2rem 2.5rem; }
section[data-testid="stSidebar"] { background:#eef3f7; border-left:1px solid #d8e1e8; border-right:0; }
section[data-testid="stSidebar"] > div { padding:1rem 1rem; }
/* Keep the sidebar collapse control legible when the panel is closed. */
[data-testid="collapsedControl"] { direction:ltr !important; text-align:center !important; }
[data-testid="collapsedControl"] * { direction:ltr !important; text-align:center !important; }
.stApp [data-testid="stSidebarCollapsedControl"] { direction:ltr !important; text-align:center !important; }
.hero { background:linear-gradient(120deg,#0d233a 0%,#123c56 58%,#007788 100%); color:#fff; border-radius:18px; padding:22px 28px; margin-bottom:22px; box-shadow:0 10px 28px #0d233a22; }
.hero .brand { color:#d7b451; font-size:15px; font-weight:700; letter-spacing:.4px; }
.hero h1 { color:#fff; font-size:30px; margin:6px 0 2px; font-weight:800; }
.hero p { color:#dbe9ef; margin:0; font-size:16px; }
.kpi { background:#fff; border:1px solid #e1e8ee; border-right:5px solid var(--teal); border-radius:13px; padding:16px 18px; min-height:108px; box-shadow:0 5px 18px #0d233a0c; }
.kpi.gold { border-right-color:var(--gold); } .kpi.navy { border-right-color:var(--navy); }
.kpi .label { color:#5a7080; font-size:14px; } .kpi .value { color:var(--navy); font-size:27px; font-weight:800; margin-top:8px; }
.section-title { color:var(--navy); border-right:4px solid var(--gold); padding-right:10px; margin:24px 0 12px; font-weight:800; font-size:21px; }
[data-testid="stMetricValue"] { color:var(--navy); }
.stDownloadButton button { background:var(--teal); color:white; border:0; }
footer { visibility:hidden; }
</style>
""", unsafe_allow_html=True)

# ---------- Exact Power Query Span of Control logic ----------
def calculate_span_tables(org_df: pd.DataFrame, m01_df: pd.DataFrame):
    """Translate the supplied Power Query head and subordinate traversals."""
    def cleaned(v): return norm(v)
    org = org_df.copy(); m = m01_df.copy()
    unitc=find_col(org,"Organizational unit"); higherc=find_col(org,"Higher Org.Unit"); headc=find_col(org,"Head Position")
    occc=find_col(org,"Positions Occupied"); countc=find_col(org,"Position Count")
    posc=find_col(m,"Position"); persc=find_col(m,"Personnel No."); morgc=find_col(m,"Org.Unit")
    jobc=find_col(m,"Job"); levelc=find_col(m,"Position Level Text")
    for c in (unitc,higherc,headc): org[c]=org[c].map(cleaned)
    for c in (posc,persc,morgc):
        if c: m[c]=m[c].map(cleaned)
    def first_map(df,key,val): return df.drop_duplicates(key,keep="first").set_index(key)[val].to_dict()
    parent=first_map(org,unitc,higherc); ownhead=first_map(org,unitc,headc)
    occupied={k:pd.to_numeric(v,errors="coerce") for k,v in first_map(org,unitc,occc).items()} if occc else {}
    poscount={k:pd.to_numeric(v,errors="coerce") for k,v in first_map(org,unitc,countc).items()} if countc else {}
    personnel=first_map(m,posc,persc); children={}
    for _,r in org.iterrows(): children.setdefault(r[higherc],[]).append(r[unitc])
    def valid(x): return x not in (None,"","0")
    def find_emp(u,seen=()):
        if not u or u in seen: return (None,None)
        hp=ownhead.get(u); pn=personnel.get(hp) if hp else None
        if valid(pn): return hp,pn
        h=parent.get(u)
        return find_emp(h,seen+(u,)) if h and h not in seen else (None,None)
    def find_post(u,seen=()):
        if not u or u in seen:return None
        h=ownhead.get(u)
        if valid(h):return h
        par=parent.get(u)
        return find_post(par,seen+(u,)) if par and par not in seen else None
    empheads={u:find_emp(u) for u in ownhead}; postheads={u:find_post(u) for u in ownhead}
    def number(d,k):
        x=d.get(k,0); return 0 if pd.isna(x) else float(x)
    def calc(u,head,counts,heads,visited=()):
        if not u or u in visited:return (0,0)
        th=tp=0
        for ch in dict.fromkeys(children.get(u,[])):
            cnt=number(counts,ch); chhead=heads.get(ch)
            if cnt==0: a,b=calc(ch,head,counts,heads,visited+(u,))
            elif chhead is not None and chhead != head: a,b=1,0
            else:
                a,b=calc(ch,head,counts,heads,visited+(u,)); b+=cnt
            th+=a;tp+=b
        return th,tp
    mmeta=m.drop_duplicates(posc,keep="first").set_index(posc) if posc else pd.DataFrame()
    employee=[]
    uniq=[]
    for u in ownhead:
        hp,pn=empheads[u]
        if valid(hp) and hp not in [r["Final Head Position"] for r in uniq]:
            mi=mmeta.loc[hp] if hp in mmeta.index else {}
            ou=cleaned(mi.get(morgc,"")) if isinstance(mi,pd.Series) else ""
            uniq.append({"OrgUnit":ou,"Final Head Position":hp,"Job":mi.get(jobc) if isinstance(mi,pd.Series) else None,"Position Level Text":mi.get(levelc) if isinstance(mi,pd.Series) else None})
    for r in uniq:
        u=r["OrgUnit"]; h=r["Final Head Position"]
        own=max(0,number(occupied,u)-1)
        other=sum(number(occupied,k) for k,v in empheads.items() if v[0]==h and k!=u)
        heads,_=calc(u,h,occupied,{k:v[0] for k,v in empheads.items()})
        employee.append({**r,"Own Unit Employees":own,"Other Units Posts":other,"Heads of Sub-units":heads,"Span of Control":own+other+heads,"Calculation Method":"Span of Control (Employee)"})
    position=[]
    uq=[]
    for u,h in postheads.items():
        if valid(h) and h not in [r[1] for r in uq]: uq.append((u,h))
    for u,h in uq:
        own=max(0,number(poscount,u)-1); heads,posts=calc(u,h,poscount,postheads)
        mi=mmeta.loc[h] if h in mmeta.index else {}
        position.append({"OrgUnit":cleaned(mi.get(morgc,"")) if isinstance(mi,pd.Series) else "","Final Head Position":h,"Job":mi.get(jobc) if isinstance(mi,pd.Series) else None,"Position Level Text":mi.get(levelc) if isinstance(mi,pd.Series) else None,"OwnPosts":own,"Heads of Sub-units":heads,"Posts in Headless Sub-units":posts,"Span of Control":own+heads+posts,"Calculation Method":"Span Of Control (Position)"})
    e=pd.DataFrame(employee); q=pd.DataFrame(position)
    return e,q,pd.concat([e,q],ignore_index=True,sort=False)

# ---------- Defensive helpers ----------
def norm(v) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)): return ""
    s = str(v).strip()
    if s.lower() in {"nan", "none", "nat"}: return ""
    return re.sub(r"\.0+$", "", s) if re.fullmatch(r"-?\d+\.0+", s) else s

def canon(v) -> str:
    return re.sub(r"[^a-z0-9آ-ی]", "", str(v).casefold())

def find_col(df: pd.DataFrame, *names: str):
    cols = {canon(c): c for c in df.columns}
    for name in names:
        if canon(name) in cols: return cols[canon(name)]
    for c in df.columns:
        cc = canon(c)
        if any(canon(n) in cc or cc in canon(n) for n in names): return c
    return None

def series(df, col, default=""):
    return df[col] if col is not None and col in df.columns else pd.Series(default, index=df.index)

def numeric(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "", regex=False), errors="coerce").fillna(0)

def yes(s):
    return s.astype(str).str.strip().str.casefold().isin({"x","1","true","yes","y","بله","بلی"})

def read_csv(src):
    try: return pd.read_csv(src, dtype=object, low_memory=False, encoding="utf-8-sig")
    except UnicodeDecodeError: return pd.read_csv(src, dtype=object, low_memory=False, encoding="cp1256")

def read_xlsx(src, sheet=0): return pd.read_excel(src, sheet_name=sheet, dtype=object)

def local_file(name: str):
    for p in (Path.cwd()/name, Path("/mnt/data")/name, Path.cwd()/"data"/name, Path("/mnt/data")/"data"/name):
        if p.exists(): return p
    return None

def source(upload, filename): return upload if upload is not None else local_file(filename)

def card(label, value, color="teal"):
    st.markdown(f'<div class="kpi {color}"><div class="label">{label}</div><div class="value">{value}</div></div>', unsafe_allow_html=True)

def unique_count(df, col): return int(df[col].map(norm).replace("", np.nan).nunique()) if col else len(df)

# ---------- Branding ----------
st.markdown("""
<div class="hero"><div class="brand">SOLICO GROUP  |  گروه سولیکو</div>
<h1>توسعه سازمان (OD)</h1></div>
""", unsafe_allow_html=True)

# ---------- Sidebar data sources ----------
with st.sidebar:
    st.markdown("### منابع داده | Data Sources")
    up_detail = st.file_uploader("گزارش M01", type=["csv"], key="m01")
    up_org = st.file_uploader("گزارش Organizational Unit", type=["xlsx","xls"], key="org")
    up_dim = st.file_uploader("فایل Dimension", type=["xlsx","xls"], key="dim")
    for uploaded in (up_detail, up_org, up_dim):
        if uploaded is not None:
            st.caption(f"{uploaded.name}: {uploaded.size / (1024*1024):.2f} مگابایت")

src_detail = source(up_detail, "2026.11.03.csv")
src_org = source(up_org, "2026.11.03.XLSX")
src_dim = source(up_dim, "2026.10.19.xlsx")
if not src_detail or not src_org or not src_dim:
    st.info("برای نمایش داشبورد، هر سه فایل منبع را بارگذاری کنید.")
    st.stop()

try:
    detail = read_csv(src_detail)
    org = read_xlsx(src_org)
    # Dimension may contain multiple useful sheets; concatenate compatible sheets.
    wb = pd.ExcelFile(src_dim)
    dim_frames = [read_xlsx(src_dim, s) for s in wb.sheet_names]
    dim = pd.concat(dim_frames, ignore_index=True, sort=False) if dim_frames else pd.DataFrame()
except Exception as exc:
    st.error(f"خطا در خواندن فایل‌ها: {exc}")
    st.stop()

# ---------- Normalize and enrich ----------
D = detail.copy(); O = org.copy(); M = dim.copy()
d_org = find_col(D, "Org.Unit", "Organizational unit", "Org Unit")
o_org = find_col(O, "Organizational unit", "Org.Unit", "Org Unit")
m_org = find_col(M, "Org.Unit", "Org Unit", "Organizational unit", "MD_HR_ORGANIZATION_CODE")
if not d_org:
    st.error("ستون واحد سازمانی در گزارش M01 پیدا نشد."); st.stop()
D["_org"] = D[d_org].map(norm)
if o_org:
    O["_org"] = O[o_org].map(norm); O = O.drop_duplicates("_org")
    keep = [c for c in O.columns if c != "_org"]
    D = D.merge(O[["_org"] + keep], on="_org", how="left", suffixes=("", "_org_summary"))
if m_org:
    M["_org"] = M[m_org].map(norm); M = M.drop_duplicates("_org")
    for dname in ["Dim 1", "Dim 2", "Dim 3"]:
        mc = find_col(M, dname)
        if mc: D[dname] = D.get(dname, pd.Series("", index=D.index)).replace("", np.nan).fillna(D["_org"].map(M.set_index("_org")[mc]))
for dname in ["Dim 1", "Dim 2", "Dim 3"]:
    if dname not in D: D[dname] = ""
    D[dname] = D[dname].fillna("").map(norm)

# Exact Power Query calculations on the unfiltered source tables.
span_employee, span_position, span_table = calculate_span_tables(O, D)

# ---------- Sidebar slicers ----------
with st.sidebar:
    st.markdown("### فیلترها | Slicers")
    unit_text = find_col(D, "Org.Unit Text", "Org Unit Text", "Org. Unit Long Text", "Org Unit Long Text")
    unit_tbl = D[["_org"] + ([unit_text] if unit_text else [])].drop_duplicates().copy()
    unit_tbl["_label"] = unit_tbl["_org"] + (" — " + unit_tbl[unit_text].map(norm) if unit_text else "")
    search = st.text_input("جستجوی واحد سازمانی", placeholder="کد یا عنوان واحد")
    unit_opts = unit_tbl[unit_tbl["_label"].str.contains(search, case=False, na=False)]["_label"].tolist() if search else unit_tbl["_label"].tolist()
    selected_units = st.multiselect("اسلایسر انتخاب و جستجوی واحد سازمانی - تک انتخابی یا چند انتخابی با کد و عنوان واحد", unit_opts)
    selected_dims = {}
    dim_scope = D.copy()
    for dname in ["Dim 1", "Dim 2", "Dim 3"]:
        vals = sorted(v for v in dim_scope[dname].unique() if v)
        selected_dims[dname] = st.multiselect(dname, vals)
        if selected_dims[dname]:
            dim_scope = dim_scope[dim_scope[dname].isin(selected_dims[dname])]

F = D.copy()
if selected_units: F = F[F["_org"].isin([x.split(" — ")[0] for x in selected_units])]
for dname, values in selected_dims.items():
    if values: F = F[F[dname].isin(values)]

# ---------- Metrics ----------
pos_col = find_col(F, "Position", "Position No", "Position Number")
person_col = find_col(F, "Personnel No.", "Personnel No", "Personnel Number", "Employee ID")
head_col = find_col(F, "Is Head", "Head Position")
level_col = find_col(F, "Position Level Text", "Position Level", "Org. Unit Layer", "Org Unit Layer")
occupied_col = find_col(F, "Positions Occupied", "Occupied Positions")
vac_col = find_col(F, "Vacancies", "Empty Positions", "Vacant")
leaders = yes(series(F, head_col)).sum() if head_col else 0
personnel = int(F[person_col].map(norm).replace("", np.nan).nunique()) if person_col else int(len(F))
positions = unique_count(F, pos_col)
if positions == 0: positions = len(F)
vacant = int(numeric(F[vac_col]).sum()) if vac_col else max(0, positions - personnel)
command_ratio = (leaders / personnel * 100) if personnel else 0

# Span: each organizational unit's position and personnel load divided by its leadership count.
unit_agg = F.groupby("_org", dropna=False).agg(
    Positions=(pos_col, lambda s: s.map(norm).replace("", np.nan).nunique()) if pos_col else ("_org", "size"),
    Personnel=(person_col, lambda s: s.map(norm).replace("", np.nan).nunique()) if person_col else ("_org", "size"),
    Leaders=(head_col, lambda s: int(yes(s).sum())) if head_col else ("_org", lambda s: 0),
).reset_index()
unit_agg["Leaders"] = unit_agg["Leaders"].clip(lower=1)
unit_agg["Span Positions"] = unit_agg["Positions"] / unit_agg["Leaders"]
unit_agg["Span Personnel"] = unit_agg["Personnel"] / unit_agg["Leaders"]
mean_pos = float(unit_agg["Span Positions"].mean()) if len(unit_agg) else 0
median_pos = float(unit_agg["Span Positions"].median()) if len(unit_agg) else 0
mean_people = float(unit_agg["Span Personnel"].mean()) if len(unit_agg) else 0
median_people = float(unit_agg["Span Personnel"].median()) if len(unit_agg) else 0

# ---------- Main dashboard ----------
st.markdown('<div class="section-title">شاخص‌های کلیدی | KPI Overview</div>', unsafe_allow_html=True)
k = st.columns(4)
for c, label, val, color in zip(k, ["تعداد کل پرسنل فعال | Total Headcount", "تعداد کل پست‌ها | Total Positions", "پست‌های بلاتصدی | Vacant Positions", "نسبت فرماندهی | Command Ratio"], [f"{personnel:,}", f"{positions:,}", f"{vacant:,}", f"{command_ratio:.1f}%"], ["teal","navy","gold","teal"]):
    with c: card(label, val, color)
k2 = st.columns(4)
for c, label, val in zip(k2, ["میانگین دامنه کنترل بر اساس پست | Mean Span (Positions)", "میانه دامنه کنترل بر اساس پست | Median Span (Positions)", "میانگین دامنه کنترل بر اساس پرسنل | Mean Span (Personnel)", "میانه دامنه کنترل بر اساس پرسنل | Median Span (Personnel)"], [f"{mean_pos:.1f}", f"{median_pos:.1f}", f"{mean_people:.1f}", f"{median_people:.1f}"]):
    with c: card(label, val, "gold" if "میانه" in label else "teal")

# ---------- Charts ----------
st.markdown('<div class="section-title">تحلیل ساختار و رده‌ها | Structure & Levels</div>', unsafe_allow_html=True)
left, right = st.columns(2)
with left:
    if level_col:
        lev = F.assign(_level=F[level_col].map(norm)).query("_level != ''").groupby("_level").size().reset_index(name="Count").sort_values("Count", ascending=False).head(20)
        fig = px.bar(lev, x="Count", y="_level", orientation="h", title="تعداد پست‌ها به تفکیک رده / Position Level", color_discrete_sequence=["#007788"])
        fig.update_layout(yaxis_title="", xaxis_title="تعداد", height=420, margin=dict(l=10,r=10,t=55,b=10))
        st.plotly_chart(fig, use_container_width=True)
    else: st.info("ستون رده یا سطح سازمانی در داده موجود نیست.")
with right:
    layer_col = find_col(F, "Org. Unit Layer", "Org Unit Layer")
    if layer_col:
        lay = F.assign(_layer=F[layer_col].map(norm)).query("_layer != ''").groupby("_layer").size().reset_index(name="Count")
        fig = px.bar(lay, x="_layer", y="Count", title="توزیع واحدها به تفکیک لایه سازمانی / Org. Unit Layer", color_discrete_sequence=["#c59b27"])
        fig.update_layout(height=420, margin=dict(l=10,r=10,t=55,b=10), xaxis_title="لایه", yaxis_title="تعداد")
        st.plotly_chart(fig, use_container_width=True)
    else: st.info("ستون Org. Unit Layer در داده موجود نیست.")

c1, c2 = st.columns(2)
with c1:
    spans = pd.concat([unit_agg[["Span Positions"]].rename(columns={"Span Positions":"Span"}).assign(Type="پست"), unit_agg[["Span Personnel"]].rename(columns={"Span Personnel":"Span"}).assign(Type="پرسنل")])
    fig = px.histogram(spans, x="Span", color="Type", barmode="overlay", nbins=20, title="توزیع دامنه کنترل | Distribution of Span of Control", color_discrete_sequence=["#0d233a","#007788"])
    fig.update_layout(height=420, margin=dict(l=10,r=10,t=55,b=10), xaxis_title="دامنه کنترل", yaxis_title="تعداد واحد")
    st.plotly_chart(fig, use_container_width=True)
with c2:
    if head_col:
        command = F.assign(_isleader=yes(F[head_col])).groupby(F[level_col].map(norm) if level_col else F["_org"]).agg(Leaders=("_isleader","sum"), Total=("_isleader","size")).reset_index()
        command["Ratio"] = command["Leaders"] / command["Total"] * 100
        command = command.sort_values("Ratio", ascending=False).head(20)
        group_col = command.columns[0]
        fig = px.bar(command, x=group_col, y="Ratio", title="نسبت فرماندهی به تفکیک رده | Command Ratio Breakdown", color_discrete_sequence=["#c59b27"])
        fig.update_layout(height=420, margin=dict(l=10,r=10,t=55,b=10), xaxis_title="رده", yaxis_title="درصد")
        st.plotly_chart(fig, use_container_width=True)
    else: st.info("ستون Is Head برای محاسبه نسبت فرماندهی وجود ندارد.")

# ---------- Export ----------
st.markdown('<div class="section-title">دامنه کنترل بر اساس منطق Power Query</div>', unsafe_allow_html=True)
st.dataframe(span_table, use_container_width=True, hide_index=True)
st.markdown('<div class="section-title">خروجی مدیریتی | Export</div>', unsafe_allow_html=True)
export = unit_agg.copy()
export.insert(0, "Selected Units", ", ".join(selected_units) if selected_units else "همه واحدها")
st.download_button("دانلود جدول Span (CSV)", span_table.to_csv(index=False).encode("utf-8-sig"), "solico_span_of_control.csv", "text/csv")
st.download_button("دانلود خلاصه دامنه کنترل (CSV)", export.to_csv(index=False).encode("utf-8-sig"), "solico_od_span_summary.csv", "text/csv")
st.caption(f"منابع خوانده‌شده: M01 برابر {len(detail):,} ردیف، Organizational Unit برابر {len(org):,} ردیف، Dimension برابر {len(dim):,} ردیف | ردیف‌های پس از فیلتر: {len(F):,}")
