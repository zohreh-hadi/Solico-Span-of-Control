"""OD dashboard add-on: span of control, vacancies, benchmarks and org views.

Integration (Streamlit): import app_od_v2 as od; call od.unique_position_occupancy(m01),
 vacancy_summary(m01), classify_benchmarks(span_df, benchmark_df), org_tree_figure(org_df),
 and zero_span_view(span_df). Add the returned Plotly figure with st.plotly_chart(...).
The benchmark workbook must be supplied by the user; accepted columns are Category/Range/Min/Max
(or equivalent names), and the module never embeds a benchmark. Org tree expects Organizational
unit and Higher Org.Unit (parent) columns. M01 vacancy is determined from its Vacant flag.
Position occupancy is deduplicated by Position; multiple assignments are surfaced for review.
"""
from __future__ import annotations
import re
import pandas as pd

def _col(df, *names):
    canon=lambda s: re.sub(r"[^a-z0-9]", "", str(s).casefold())
    cols={canon(c):c for c in df.columns}
    for n in names:
        if canon(n) in cols: return cols[canon(n)]
    for c in df.columns:
        if any(canon(n) in canon(c) for n in names): return c
    raise KeyError(f"Missing column; expected one of {names}")
def _clean(s): return s.astype("string").fillna("").str.strip().str.replace(r"\.0+$","",regex=True)
def _yes(s): return s.astype("string").fillna("").str.strip().str.casefold().isin(["x","1","true","yes","y","بله","بلی"])
def unique_position_occupancy(m01):
    """One row per position; report conflicting duplicate assignments without merging them."""
    p=_col(m01,"Position","Position No","Position Number"); n=_col(m01,"Personnel No.","Personnel No","Personnel Number")
    d=m01.copy(); d["_position"]=_clean(d[p]); d["_person"]=_clean(d[n]); d=d[d._position.ne("")]
    rows=[]
    for pos,g in d.groupby("_position",sort=False):
        people=sorted(set(x for x in g._person if x and x!="0"))
        rows.append({"Position":pos,"Occupied":bool(people),"Personnel Count":len(people),"Personnel No.":"; ".join(people),"Source Rows":len(g),"Multiple Assignments":len(people)>1})
    return pd.DataFrame(rows)
def vacancy_summary(m01):
    """Vacancy counts from the M01 Vacant marker, counting unique positions."""
    p=_col(m01,"Position","Position No","Position Number"); v=_col(m01,"Vacant","Vacancy")
    d=m01.copy(); d["_position"]=_clean(d[p]); d["_vacant"]=_yes(d[v]); d=d[d._position.ne("")]
    # A position counts vacant if its distinct rows contain the explicit vacancy marker.
    flags=d.groupby("_position")._vacant.any()
    return {"total_unique_positions":int(len(flags)),"vacant_positions":int(flags.sum()),"occupied_positions":int((~flags).sum()),"vacancy_flag_column":v}
def classify_benchmarks(span_df, benchmark_df, value_col="Span of Control"):
    """Assign user-provided range bands; discovers Category, Min and Max columns."""
    c=_col(benchmark_df,"Category","Band","Range","Benchmark"); lo=_col(benchmark_df,"Min","Minimum","From","Lower Bound"); hi=_col(benchmark_df,"Max","Maximum","To","Upper Bound")
    val=_col(span_df,value_col) if value_col not in span_df.columns else value_col
    b=benchmark_df.copy(); b["_lo"]=pd.to_numeric(b[lo],errors="coerce"); b["_hi"]=pd.to_numeric(b[hi],errors="coerce")
    out=span_df.copy(); x=pd.to_numeric(out[val],errors="coerce")
    def assign(v):
        m=b[(b._lo<=v)&(b._hi>=v)]
        return str(m.iloc[0][c]) if len(m) else "Unclassified"
    out["Benchmark Category"]=x.map(lambda v: assign(v) if pd.notna(v) else "Unclassified")
    return out
def org_tree_figure(org_df):
    """Build a parent-child treemap from Org parent columns."""
    import plotly.graph_objects as go
    u=_col(org_df,"Organizational unit","Org.Unit","Org Unit"); p=_col(org_df,"Higher Org.Unit","Higher Org Unit","Parent Org Unit")
    d=org_df[[u,p]].copy(); d.columns=["unit","parent"]; d["unit"]=_clean(d.unit); d["parent"]=_clean(d.parent); d=d[d.unit.ne("")].drop_duplicates("unit")
    existing=set(d.unit); d["parent"]=d.parent.where(d.parent.isin(existing),"")
    return go.Figure(go.Treemap(labels=d.unit,parents=d.parent,ids=d.unit,branchvalues="remainder",textinfo="label" )).update_layout(title="Organizational Structure")
def zero_span_view(span_df):
    """Separate review table of units whose numeric span is zero."""
    c=_col(span_df,"Span of Control","Span"); v=pd.to_numeric(span_df[c],errors="coerce")
    return span_df.loc[v.eq(0)].copy()
