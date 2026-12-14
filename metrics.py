"""Reusable organization-wide KPI and span summaries."""
import pandas as pd

def kpis(p,u):
    return {"units":int(len(u)),"positions":int(u.total.sum()),"occupied_positions":int(u.filled.sum()),"vacant_positions":int(u.vacant.sum()),"employees":int(p.loc[p.active,"Personnel No."].nunique()),"units_with_job_head":int(u.job.notna().sum()),"units_with_staffed_head":int(u.emp.notna().sum()),"ambiguous_units":int(u.job_tie.sum()),"level_issues":int(p.level_issue.sum())}

def span_distribution(u):
    bins=[-1,0,1,2,4,7,10,15,float("inf")]
    labels=["0","1","2","3–4","5–7","8–10","11–15","16+"]
    rows=[]
    for key,label in [("job","پستی"),("emp","پرسنلی")]:
        counts=pd.cut(u[key].dropna().astype(int),bins=bins,labels=labels).value_counts().reindex(labels,fill_value=0)
        rows += [{"نوع حیطه":label,"بازه":str(k),"تعداد واحد":int(v)} for k,v in counts.items()]
    return pd.DataFrame(rows)
