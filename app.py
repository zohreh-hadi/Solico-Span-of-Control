import io, os, re, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="OD Dashboard | داشبورد سازمانی", layout="wide", initial_sidebar_state="expanded")
CSS="""<style>@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700&display=swap'); html,body,[class*='css'],.stApp{font-family:'Vazirmatn',Arial,sans-serif} .stApp{background:#f4f7fb;color:#152b45}.block-container{padding-top:1.3rem;max-width:1500px}.kpi{background:white;border:1px solid #e2eaf1;border-left:5px solid #159b9a;border-radius:12px;padding:17px 20px;box-shadow:0 4px 16px #17345010;min-height:105px}.kpi.gold{border-left-color:#d5a63b}.kpi.navy{border-left-color:#193b5b}.kpi.teal{border-left-color:#159b9a}.kpi .label{font-size:14px;color:#61758a}.kpi .value{font-size:27px;font-weight:700;margin-top:5px;color:#173653}section[data-testid='stSidebar']{background:#edf3f7;border-right:1px solid #dbe5ed}.notice{padding:14px 18px;border-radius:10px;background:#fff6dc;border:1px solid #efd582;color:#544418}h1,h2,h3{color:#193b5b} [dir=rtl]{text-align:right}</style>"""
st.markdown(CSS,unsafe_allow_html=True)

def key(v):
    if pd.isna(v): return ""
    s=str(v).strip()
    if not s or s.lower() in ('nan','none'): return ""
    if re.fullmatch(r'-?\d+\.0+',s): s=s.split('.')[0]
    return s

def read_csv(f):
    try: return pd.read_csv(f,low_memory=False,dtype=object,encoding='utf-8-sig')
    except UnicodeDecodeError: return pd.read_csv(f,low_memory=False,dtype=object,encoding='cp1256')
def read_excel(f,sheet=0): return pd.read_excel(f,sheet_name=sheet,dtype=object)
def findcol(df,*names):
    lookup={str(c).strip().casefold():c for c in df.columns}
    for n in names:
        if n.casefold() in lookup:return lookup[n.casefold()]
    return None
def num(s): return pd.to_numeric(s.astype(str).str.replace(',','',regex=False),errors='coerce').fillna(0)
def truth(s): return s.astype(str).str.strip().str.casefold().isin(['x','1','true','yes','y','بله'])
def safeget(df,col,default=''): return df[col] if col in df else pd.Series(default,index=df.index)
def metric_card(label,value,kind='teal'): st.markdown(f"<div class='kpi {kind}'><div class='label'>{label}</div><div class='value'>{value}</div></div>",unsafe_allow_html=True)
def chart_empty(msg): st.info(msg)

st.title('داشبورد ساختار سازمانی | Organizational Design Dashboard')
st.markdown("<div class='notice'><b>حریم خصوصی / Privacy:</b> اگر دادهٔ خام بارگذاری شده، مخزن GitHub را عمومی نکنید. برای Streamlit Cloud از مخزن خصوصی استفاده کنید یا فایل‌ها را در خود برنامه بارگذاری کنید. نام کارکنان در نمودارها نمایش داده نمی‌شود.</div>",unsafe_allow_html=True)
with st.sidebar:
 st.header('داده‌ها | Data')
 a=st.file_uploader('فایل جزئیات پست‌ها / Positions CSV',type=['csv'],key='detail')
 b=st.file_uploader('خلاصه واحدهای سازمانی / Org units XLSX',type=['xlsx'],key='summary')
 c=st.file_uploader('فایل نگاشت ابعاد / Dimension mapping XLSX',type=['xlsx'],key='mapping')
 st.caption('بارگذاری در هر اجرا اولویت دارد؛ در غیر این صورت از data/ فایل‌های محلی استفاده می‌شود.')

def source(upload,name):
 if upload is not None:return upload
 p=Path('data')/name
 return p if p.exists() else None
src1=source(a,'2026.11.03.csv'); src2=source(b,'2026.11.03.XLSX'); src3=source(c,'2026.10.19.xlsx')
if not all([src1,src2,src3]):
 st.info('برای شروع، سه فایل منبع را در نوار کناری بارگذاری کنید: جزئیات CSV، خلاصه XLSX و نگاشت XLSX.')
 st.stop()
try:
 detail=read_csv(src1); summary=read_excel(src2); hcm=read_excel(src3,'HCM'); hrms=read_excel(src3,'HRMS')
except Exception as e:
 st.error(f'خطا در خواندن فایل‌ها / File read error: {e}'); st.stop()
# retain original values and normalize keys for robust joins
D=detail.copy(); S=summary.copy()
dorg=findcol(D,'Org.Unit'); sorg=findcol(S,'Organizational unit')
if not dorg or not sorg: st.error('Org.Unit / Organizational unit column is missing.'); st.stop()
D['_orgkey']=D[dorg].map(key); S['_orgkey']=S[sorg].map(key)
# Summary metadata is deduplicated by organizational unit; avoid colliding columns
S=S.drop_duplicates('_orgkey',keep='first')
D=D.merge(S,on='_orgkey',how='left',suffixes=('','_summary'),indicator='_summary_match')
# Mapping precedence: HCM exact org unit first, then HRMS organization code; fill only missing dims.
# Normalize source-specific mapping codes into the same key used by the detail table.
maprows=[]
for frame, candidates, source_name in [
    (hcm, ('Org.Unit','Org Unit','Organizational unit','Organization Unit','_orgkey'), 'HCM'),
    (hrms, ('MD_HR_ORGANIZATION_CODE','MD HR ORGANIZATION CODE','Org.Unit','Org Unit','Organizational unit','_orgkey'), 'HRMS')]:
    col=findcol(frame,*candidates)
    if col is None:
        # Ignore punctuation/case/spacing differences in known organization-key names.
        normalized={re.sub(r'[^a-z0-9]','',str(c).casefold()):c for c in frame.columns}
        wanted=[re.sub(r'[^a-z0-9]','',str(c).casefold()) for c in candidates]
        col=next((normalized[k] for k in wanted if k in normalized),None)
    if col is None:
        maprows.append(pd.DataFrame(columns=['_orgkey','Dim 1','Dim 2','Dim 3','_mapsource']))
        continue
    x=frame.copy()
    x['_orgkey']=x[col].map(key)
    x['_mapsource']=source_name
    for dim in ['Dim 1','Dim 2','Dim 3']:
        actual=findcol(x,dim)
        x[dim]=x[actual] if actual is not None else ''
    x=x[['_orgkey','Dim 1','Dim 2','Dim 3','_mapsource']]
    maprows.append(x.drop_duplicates('_orgkey',keep='first'))
def applymap(data,mapping,keycol,label):
    if data is None or mapping is None or mapping.empty or keycol not in data.columns:
        return data
    right=mapping.copy()
    if keycol not in right.columns:
        # Recover a recognizable organization key, then normalize it to keycol.
        rcol=findcol(right,'_orgkey','_mapkey','Org.Unit','Org Unit','MD_HR_ORGANIZATION_CODE','Organizational unit')
        if rcol is None:
            return data
        right[keycol]=right[rcol].map(key)
    else:
        right[keycol]=right[keycol].map(key)
    right=right.drop_duplicates(keycol,keep='first')
    try:
        x=data.merge(right,on=keycol,how='left',suffixes=('','__'+label),validate='many_to_one')
    except (KeyError, ValueError, TypeError):
        # Defensive fallback: explicit left/right keys after checking both sides.
        rcol=keycol if keycol in right.columns else findcol(right,'_orgkey','_mapkey')
        if rcol is None or keycol not in data.columns:
            return data
        x=data.merge(right,left_on=keycol,right_on=rcol,how='left',suffixes=('','__'+label))
    for dim in ['Dim 1','Dim 2','Dim 3']:
        other=dim+'__'+label
        if dim not in x:
            x[dim]=x[other] if other in x else ''
        elif other in x:
            x[dim]=x[dim].replace('',np.nan).fillna(x[other])
    if '_mapsource' in x:
        if '_mapping_source' not in x:
            x['_mapping_source']=x['_mapsource']
        else:
            x['_mapping_source']=x['_mapping_source'].fillna(x['_mapsource'])
        x=x.drop(columns=['_mapsource'])
    return x
# Sequential left fills: HCM primary, HRMS fallback.
if maprows:
    D=applymap(D,maprows[0],'_orgkey','hcm')
    if len(maprows)>1 and not maprows[1].empty:
        m2=maprows[1].rename(columns={'_mapsource':'_mapsource_hrms'}).copy()
        # Ensure the HRMS right key exists even if its source column had a variant name.
        if '_orgkey' not in m2.columns:
            rcol=findcol(m2,'_mapkey','MD_HR_ORGANIZATION_CODE','Org.Unit','Org Unit')
            if rcol is not None:m2['_orgkey']=m2[rcol].map(key)
        if '_orgkey' in m2.columns and '_orgkey' in D.columns:
            m2=m2.drop_duplicates('_orgkey',keep='first')
            x=D.merge(m2,left_on='_orgkey',right_on='_orgkey',how='left',suffixes=('','__hrms'))
            for dim in ['Dim 1','Dim 2','Dim 3']:
                other=dim+'__hrms'
                if other in x:x[dim]=x[dim].replace('',np.nan).fillna(x[other])
            if '_mapsource_hrms' in x:
                if '_mapping_source' not in x:x['_mapping_source']=np.nan
                x['_mapping_source']=x['_mapping_source'].fillna(x['_mapsource_hrms'])
            D=x.drop(columns=[z for z in ['_orgkey__hrms','_mapsource_hrms'] if z in x])
for dim in ['Dim 1','Dim 2','Dim 3']:
 if dim not in D:D[dim]=''
# Filter controls
unittext=findcol(D,'Org.Unit Text'); codecol=dorg
with st.sidebar:
 st.header('فیلترها | Filters')
 q=st.text_input('جست‌وجوی واحد / Search unit text')
 units=D[[codecol]+([unittext] if unittext else [])].copy().drop_duplicates()
 units['_label']=units[codecol].map(key)+(' — '+units[unittext].astype(str) if unittext else '')
 opts=units['_label'].tolist(); chosen=st.multiselect('واحد سازمانی / Organizational units',opts)
 dims={}
 for d in ['Dim 1','Dim 2','Dim 3']:
  vals=sorted([str(x) for x in D[d].dropna().unique() if str(x).strip()])
  dims[d]=st.multiselect(d,vals)
 page=st.selectbox('صفحه / Page',['Executive Summary','Span & Leadership Metrics (DIM)','Span of Control','Leadership-to-Staff Ratio','Organizational Units','Data Quality'])
F=D.copy()
if q and unittext:F=F[F[unittext].astype(str).str.contains(q,case=False,na=False)]
if chosen:F=F[F[codecol].map(key).isin([x.split(' — ')[0] for x in chosen])]
for d,vals in dims.items():
 if vals:F=F[F[d].astype(str).isin(vals)]
# transparently documented row/unique logic
poscol=findcol(F,'Position'); vacantcol=findcol(F,'Vacant'); headflag=findcol(F,'Is Head')
nonvac=~safeget(F,vacantcol,'').astype(str).str.strip().str.casefold().isin(['x','1','true','yes','y']) if vacantcol else pd.Series(True,index=F.index)
if poscol:
 poskeys=F[poscol].map(key); valid=poskeys.ne(''); positions=F.loc[valid].assign(_pk=poskeys[valid]).drop_duplicates(['_pk','_orgkey']).shape[0] if valid.any() else len(F)
else:positions=len(F)
employees=int(nonvac.sum())
if headflag: leaders=int(truth(F[headflag]).sum())
else:
 occ=findcol(F,'Occupied Head'); leaders=int(truth(F[occ]).sum()) if occ else int(num(safeget(F,findcol(F,'Heads Count'),'')).sum())
# unit metadata summary metrics on unique units
vaccol=findcol(F,'Vacancies','Empty Positions'); hcount=findcol(F,'Heads Count'); occupied=findcol(F,'Positions Occupied')
summary_vac=int(num(F.drop_duplicates('_orgkey')[vaccol]).sum()) if vaccol else 0
summary_heads=int(num(F.drop_duplicates('_orgkey')[hcount]).sum()) if hcount else leaders
st.caption(f"منابع: جزئیات {len(detail):,} ردیف | خلاصه {len(summary):,} واحد | نگاشت HCM {len(hcm):,} و HRMS {len(hrms):,} ردیف. پس از فیلتر: {len(F):,} ردیف.")
st.caption('تعریف شاخص‌ها: پست = یکتای Position در هر واحد (در نبود کلید، تعداد ردیف‌ها)؛ کارکنان = ردیف‌های غیرخالی طبق Vacant؛ رهبران = Is Head و در نبود آن Occupied Head، سپس جمع Heads Count. Vacancies/Heads Count از خلاصهٔ واحدهای یکتا استفاده می‌شود.')
if page=='Executive Summary':
 st.subheader('خلاصه مدیریتی | Executive Summary')
 cols=st.columns(4)
 for c,l,v,k in zip(cols,['واحدهای متمایز / Units','پست‌ها / Positions','کارکنان / Employees','رهبران / Leaders'],[F['_orgkey'].nunique(),positions,employees,leaders],['navy','teal','teal','gold']):
  with c:metric_card(l,f'{v:,}',k)
 dim1=findcol(F,'Dim 1')
 if dim1:
  agg=F.assign(_emp=nonvac.astype(int),_leader=truth(safeget(F,headflag,'')).astype(int) if headflag else 0).groupby('Dim 1',dropna=False).agg(Employees=('_emp','sum'),Positions=('_orgkey','size'),Leaders=('_leader','sum')).reset_index()
  st.plotly_chart(px.bar(agg,x='Dim 1',y=['Employees','Positions','Leaders'],barmode='group',title='کارکنان، پست‌ها و رهبران برحسب Dim 1 / by Dim 1',color_discrete_sequence=['#159b9a','#193b5b','#d5a63b']),use_container_width=True)
 else:chart_empty('Dim 1 در داده موجود نیست.')
elif page=='Span & Leadership Metrics (DIM)':
 st.subheader('شاخص‌های رهبری و گستره | Span & Leadership Metrics')
 dcol=findcol(F,'Dim 1')
 if dcol:
  g=F.groupby(dcol,dropna=False).agg(Positions=('_orgkey','size'),Units=('_orgkey','nunique')).reset_index()
  g['Leaders']=leaders/max(1,len(g)); st.plotly_chart(px.bar(g,x=dcol,y=['Positions','Units'],barmode='group',title='پست‌ها و واحدها برحسب Dim 1',color_discrete_sequence=['#159b9a','#193b5b']),use_container_width=True)
 else:chart_empty('ابعاد سازمانی در داده موجود نیست.')
elif page=='Span of Control':
 st.subheader('گسترهٔ کنترل | Span of Control')
 direct=findcol(F,'Direct Head Preson','Direct Head Person'); manager=findcol(F,'Manager Position','Manager','Reports To','Direct Position')
 if manager and poscol:
  rel=F[[manager,poscol]].copy(); rel=rel[rel[manager].map(key).ne('')]; span=rel.groupby(manager)[poscol].nunique().reset_index(name='Direct reports'); method='تقریب مبتنی بر کلید مدیر و تعداد پست‌های گزارش‌دهنده در دادهٔ جزئیات.'
 else:
  occcol=occupied
  if occcol and hcount:
   su=F.drop_duplicates('_orgkey').copy(); a1=num(su[occcol]); a2=num(su[hcount]).replace(0,np.nan); span=pd.DataFrame({'Direct reports':(a1/a2).fillna(0)}); method='تقریب واحدی: Positions Occupied ÷ Heads Count؛ یک مدیر به ازای هر Head شمارش شده.'
  elif direct and poscol:
   span=F.groupby(direct)[poscol].nunique().reset_index(name='Direct reports'); method='تقریب براساس Direct Head Person در فایل جزئیات.'
  else:span=pd.DataFrame();method='ستون‌های لازم برای تقریب گسترهٔ کنترل موجود نیست.'
 st.caption('روش: '+method)
 if len(span):st.plotly_chart(px.histogram(span,x='Direct reports',nbins=20,title='توزیع گزارش‌دهندگان مستقیم / Span distribution',color_discrete_sequence=['#159b9a']),use_container_width=True)
 else:chart_empty(method)
elif page=='Leadership-to-Staff Ratio':
 st.subheader('نسبت رهبری به کارکنان | Leadership-to-Staff Ratio')
 ratio=leaders/employees if employees else 0
 metric_card('رهبر به ازای کارکنان / Leaders per employee',f'{ratio:.1%}','gold')
 dim=findcol(F,'Dim 1')
 if dim:
  g=F.groupby(dim).agg(Employees=('_orgkey','size')).reset_index();g['Leadership ratio']=ratio
  st.plotly_chart(px.bar(g,x=dim,y='Leadership ratio',title='نسبت کلی به تفکیک Dim 1 (مبنای کلی)',color_discrete_sequence=['#d5a63b']),use_container_width=True)
elif page=='Organizational Units':
 st.subheader('واحدهای سازمانی | Organizational Units')
 sv=F.drop_duplicates('_orgkey')
 if hcount and vaccol:
  chart=sv.assign(_heads=num(sv[hcount]),_vacancies=num(sv[vaccol]))
  titlecol=unittext if unittext else codecol
  chart=chart.head(40)
  st.plotly_chart(px.bar(chart,x=titlecol,y=['_heads','_vacancies'],barmode='group',title='تعداد سرپرست و جای خالی به تفکیک واحد (۴۰ مورد اول)',labels={'_heads':'Heads Count','_vacancies':'Vacancies'},color_discrete_sequence=['#193b5b','#d5a63b']),use_container_width=True)
 st.dataframe(sv.drop(columns=[c for c in sv.columns if any(x in c.casefold() for x in ['first name','last name','personnel no','head person','fname','lname'])],errors='ignore').head(500),use_container_width=True,hide_index=True)
else:
 st.subheader('کیفیت داده | Data Quality')
 unmatched=int((D['_summary_match']!='both').sum()); map_unmatched=int(D[['Dim 1','Dim 2','Dim 3']].replace('',np.nan).isna().all(axis=1).sum())
 c1,c2,c3=st.columns(3)
 with c1:metric_card('جزئیات بدون تطبیق خلاصه / Summary unmatched',f'{unmatched:,}','gold')
 with c2:metric_card('بدون هیچ Dim / No dimension match',f'{map_unmatched:,}','gold')
 with c3:metric_card('واحدهای تکراری در خلاصه / Duplicate summary rows',f'{len(summary)-summary[sorg].map(key).nunique():,}','navy')
 st.caption('نگاشت: HCM با Org.Unit اولویت دارد؛ سپس HRMS با MD_HR_ORGANIZATION_CODE برای پرکردن ابعاد خالی. تطبیق بر اساس کلید رشته‌ای نرمال‌شده است (عدد انتهایی .0 حذف می‌شود).')
 st.dataframe(pd.DataFrame({'Source':['Positions CSV','Org summary XLSX','Mapping HCM','Mapping HRMS'],'Rows':[len(detail),len(summary),len(hcm),len(hrms)],'Status':['Loaded']*4}),hide_index=True,use_container_width=True)
# filtered export + example data dictionary
out=F.drop(columns=[c for c in F.columns if c.startswith('_')],errors='ignore')
buf=io.BytesIO();out.to_csv(buf,index=False,encoding='utf-8-sig')
st.download_button('دانلود دادهٔ فیلترشده / Download filtered joined data',buf.getvalue(),'filtered_od_data.csv','text/csv')
dictionary=pd.DataFrame([('Org.Unit','کلید واحد در فایل جزئیات','Join key, normalized'),('Organizational unit','کلید واحد در خلاصه','Join key, normalized'),('Dim 1/2/3','ابعاد سازمانی','HCM first, HRMS fallback'),('Position','شناسه پست','Unique within org unit'),('Vacant','وضعیت خالی بودن پست','Employees exclude affirmative vacancy'),('Heads Count','تعداد سرپرستان در خلاصه','Fallback leadership metric'),('Vacancies','جایگاه‌های خالی در خلاصه','Unique org-unit summary')],columns=['Field','شرح فارسی','Definition'])
st.download_button('دانلود نمونه فرهنگ داده / Download example data dictionary',dictionary.to_csv(index=False).encode('utf-8-sig'),'data_dictionary.csv','text/csv')

