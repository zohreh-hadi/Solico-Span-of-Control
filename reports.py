"""Downloadable Excel and CSV reports for Solico OD Analytics."""
from io import BytesIO
import pandas as pd
from metrics import kpis, span_distribution
from engine import U, NAME, DIMS, P, TITLE, LEVEL, E

def unit_report(u):
    cols=[NAME,"parent","parent_name",*DIMS,"total","filled","vacant","people","job","emp","job_"+P,"emp_"+P]
    # Keep manager identifiers and computed spans explicit.
    cols=[c for c in cols if c in u.columns]
    return u[cols].rename_axis(U).reset_index().rename(columns={NAME:"نام واحد","parent":"کد واحد والد","parent_name":"نام واحد والد","total":"کل پست‌ها","filled":"پست‌های پرشده","vacant":"پست‌های بلاتصدی","people":"شاغلان یکتا","job":"حیطه پستی","emp":"حیطه پرسنلی","job_"+P:"کد پست فرمانده","emp_"+P:"کد پست فرمانده شاغل"})

def position_report(p,u):
    d=p[[U,P,TITLE,LEVEL,E,"person","active","vacant","candidate","level_issue"]].copy()
    d[NAME]=d[U].map(u[NAME])
    return d.rename(columns={U:"کد واحد",NAME:"نام واحد",P:"کد پست",TITLE:"شرح پست",LEVEL:"رده",E:"شماره پرسنلی","person":"شاغل","active":"شاغل است","vacant":"بلاتصدی","candidate":"نامزد فرماندهی","level_issue":"نیازمند بررسی رده"})

def excel_report(p,u):
    out=BytesIO(); k=kpis(p,u)
    with pd.ExcelWriter(out,engine="xlsxwriter") as w:
        pd.DataFrame([{"شاخص":name,"مقدار":value} for name,value in k.items()]).to_excel(w,index=False,sheet_name="خلاصه")
        unit_report(u).to_excel(w,index=False,sheet_name="واحدها")
        position_report(p,u).to_excel(w,index=False,sheet_name="پست‌ها")
        span_distribution(u).to_excel(w,index=False,sheet_name="توزیع حیطه")
        for ws in w.sheets.values():
            ws.freeze_panes(1,0); ws.autofilter(0,0,ws.dim_rowmax,ws.dim_colmax); ws.set_column(0,ws.dim_colmax,20)
    return out.getvalue()
