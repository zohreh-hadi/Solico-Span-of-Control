# -*- coding: utf-8 -*-
"""داشبورد حیطه نظارت توسعه سازمان سولیکو
Vacancy is determined exclusively by Personnel No. == 0.
"""
from __future__ import annotations
import io, re, math
from typing import Optional
import pandas as pd
import streamlit as st
import plotly.express as px

st.set_page_config(page_title="توسعه سازمان (OD) - گروه سولیکو", page_icon="🏢", layout="wide")
TITLE = "توسعه سازمان (OD) - گروه سولیکو"
PERS = "Personnel No."
POS = "Position"
ORG = "Org.Unit"

st.markdown("""<style>
@font-face{font-family:BNazanin;src:url('B Nazanin.TTF') format('truetype');}
html,body,[class*="css"],button,input,textarea{font-family:BNazanin,Tahoma,sans-serif!important}
.block-container{padding-top:1.3rem;max-width:1500px}
.hero{background:linear-gradient(110deg,#12354a,#127c80);padding:1.3rem 1.7rem;border-radius:18px;color:white;margin-bottom:1.1rem}
.hero h1{font-size:2rem;margin:0}.hero p{opacity:.88;margin:.25rem 0 0}
.kpi{background:#f5f8fa;border:1px solid #e4ebef;border-radius:14px;padding:14px 18px;text-align:center;min-height:98px}
.kpi .v{font-size:1.8rem;font-weight:700;color:#12354a}.kpi .l{color:#536775;font-size:1rem}
div[data-testid="stMetric"]{background:#f5f8fa;padding:12px 16px;border:1px solid #e4ebef;border-radius:13px}
section[data-testid="stSidebar"]{direction:rtl}
</style>""", unsafe_allow_html=True)
st.markdown(f'<div class="hero" dir="rtl"><h1>{TITLE}</h1><p>داشبورد داده‌محور ساختار پست‌ها و حیطه نظارت</p></div>', unsafe_allow_html=True)

with st.sidebar:
    st.header("بارگذاری داده‌ها")
    m01_file = st.file_uploader("گزارش M01", type=["csv","xlsx","xls"], key="m01")
    org_file = st.file_uploader("گزارش Organizational Unit", type=["xlsx","xls"], key="org")
    dim_file = st.file_uploader("فایل Dimension", type=["xlsx","xls"], key="dim")
    standards_file = st.file_uploader("استاندارد حیطه نظارت (اختیاری، CSV)", type=["csv"], key="standards")
    st.caption("برای طبقه‌بندی کم/مجاز/زیاد، فایل استاندارد با ستون‌های Position Level، Min Span و Max Span لازم است.")

@st.cache_data(show_spinner=False)
def read_table(blob: bytes, name: str, sheet: Optional[str]=None) -> pd.DataFrame:
    low=name.lower()
    if low.endswith('.csv'):
        err=None
        for enc in ('utf-8-sig','cp1256','latin1'):
            try:
                return pd.read_csv(io.BytesIO(blob), dtype=str, encoding=enc, low_memory=False)
            except Exception as e: err=e
        raise ValueError(f"خواندن CSV ناموفق بود: {err}")
    xls=pd.ExcelFile(io.BytesIO(blob))
    if sheet and sheet in xls.sheet_names: chosen=sheet
    else:
        chosen=xls.sheet_names[0]
        for s in xls.sheet_names:
            cols=[str(c).strip() for c in pd.read_excel(io.BytesIO(blob),sheet_name=s,nrows=0).columns]
            if POS in cols or ORG in cols or 'Organizational unit' in cols:
                chosen=s; break
    return pd.read_excel(io.BytesIO(blob),sheet_name=chosen,dtype=str)

def clean_columns(df):
    df=df.copy(); df.columns=[str(c).strip() for c in df.columns]; return df

def norm_code(s):
    # Normalize common Excel/CSV representations while retaining missing separately.
    x=s.astype('string').str.strip()
    x=x.str.replace(r'\.0+$','',regex=True)
    return x

def zero_code(s):
    # Numeric conversion accepts textual/numeric zero and harmless whitespace.
    x=pd.to_numeric(s.astype('string').str.strip().str.replace(',','',regex=False),errors='coerce')
    return x.eq(0)

def unique_lookup(df,key,cols):
    if key not in df: return pd.DataFrame(columns=[key]+cols)
    keep=[c for c in [key]+cols if c in df.columns]
    x=df[keep].copy(); x[key]=norm_code(x[key]); x=x.dropna(subset=[key]).drop_duplicates(key,keep='first')
    return x

def load_standards(blob):
    z=read_table(blob,'standards.csv'); z=clean_columns(z)
    required=['Position Level','Min Span','Max Span']
    if not set(required).issubset(z.columns): raise ValueError('ستون‌های لازم: Position Level, Min Span, Max Span')
    z['Position Level']=norm_code(z['Position Level'])
    z['Min Span']=pd.to_numeric(z['Min Span'],errors='coerce'); z['Max Span']=pd.to_numeric(z['Max Span'],errors='coerce')
    return z.dropna(subset=['Position Level','Min Span','Max Span']).drop_duplicates('Position Level')

if not m01_file:
    st.info("برای شروع، سه فایل گزارش M01، گزارش Organizational Unit و فایل Dimension را در نوار کناری بارگذاری کنید.")
    st.stop()
try:
    raw=clean_columns(read_table(m01_file.getvalue(),m01_file.name))
    if POS not in raw or PERS not in raw: st.error(f"ستون‌های ضروری در گزارش M01 یافت نشدند: {POS} و {PERS}."); st.stop()
    raw['_position_key']=norm_code(raw[POS])
    missing_pos=raw['_position_key'].isna() | raw['_position_key'].eq('')
    no_pos_count=int(missing_pos.sum()); clean=raw.loc[~missing_pos].copy()
    clean['_person_norm']=norm_code(clean[PERS]); clean['_is_zero']=zero_code(clean[PERS]); clean['_person_missing']=clean[PERS].isna() | clean[PERS].astype('string').str.strip().eq('')
    # Position is the analysis grain. If rows disagree, only unanimous zero means vacant.
    groups=[]; dup_count=0; conflict_count=0
    for key,g in clean.groupby('_position_key',sort=False,dropna=False):
        if len(g)>1: dup_count+=len(g)-1
        codes=set(g.loc[~g['_person_missing'],'_person_norm'].dropna().tolist())
        conflict=(len(codes)>1)
        if conflict: conflict_count+=1
        rec=g.iloc[0].copy()
        rec['_duplicate_rows']=len(g)
        rec['_ambiguous']=conflict
        # Vacant if and only if every entry associated with this Position is zero.
        rec['_vacant']=bool(g['_is_zero'].all())
        rec['_unknown']=bool(conflict or g['_person_missing'].any())
        # span precomputed values can be sourced from any consistent row
        groups.append(rec)
    positions=pd.DataFrame(groups).reset_index(drop=True)
    positions['_state']=positions.apply(lambda r: 'خالی' if r['_vacant'] else ('نامشخص' if r['_unknown'] else 'اشغال‌شده'),axis=1)
    dim=None; orgdata=None
    if dim_file:
        try:
            xe=pd.ExcelFile(io.BytesIO(dim_file.getvalue()))
            sheet='HCM' if 'HCM' in xe.sheet_names else xe.sheet_names[0]
            d=clean_columns(read_table(dim_file.getvalue(),dim_file.name,sheet))
            if 'Org.Unit' in d: dim=unique_lookup(d,'Org.Unit',['Dim 1','Dim 2','Dim 3'])
            else: st.warning('در فایل Dimension شیت HCM با ستون Org.Unit پیدا نشد؛ فیلتر ابعاد غیرفعال است.')
        except Exception as e: st.warning(f'فایل Dimension خوانده نشد: {e}')
    if org_file:
        try: orgdata=clean_columns(read_table(org_file.getvalue(),org_file.name))
        except Exception as e: st.warning(f'گزارش Organizational Unit خوانده نشد: {e}')
    # Merge dimension labels and hierarchy using uploaded sources only.
    if ORG in positions: positions['_org_key']=norm_code(positions[ORG])
    if dim is not None and '_org_key' in positions:
        dim=dim.rename(columns={'Org.Unit':'_org_key'}); positions=positions.merge(dim,on='_org_key',how='left',suffixes=('','_dim'))
    if orgdata is not None and '_org_key' in positions:
        ok='Organizational unit' if 'Organizational unit' in orgdata else ORG if ORG in orgdata else None
        if ok:
            fields=[c for c in ['Org Unit Long Text','Org.Unit Short Text','Higher Org.Unit','Higher Org.Long Text','Org. Unit Layer'] if c in orgdata]
            orglookup=unique_lookup(orgdata,ok,fields).rename(columns={ok:'_org_key'})
            positions=positions.merge(orglookup,on='_org_key',how='left',suffixes=('','_org'))
except Exception as e:
    st.error(f"خطا در خواندن داده‌ها: {e}"); st.stop()

# Cascading dimensional filters
with st.sidebar:
    st.divider(); st.subheader('فیلترها')
    def options(col):
        return sorted(positions[col].dropna().astype(str).unique().tolist()) if col in positions else []
    f1=st.multiselect('Dim 1',options('Dim 1'))
    temp=positions[positions['Dim 1'].astype(str).isin(f1)] if f1 and 'Dim 1' in positions else positions
    f2=st.multiselect('Dim 2',sorted(temp['Dim 2'].dropna().astype(str).unique())) if 'Dim 2' in temp else []
    temp=temp[temp['Dim 2'].astype(str).isin(f2)] if f2 and 'Dim 2' in temp else temp
    f3=st.multiselect('Dim 3',sorted(temp['Dim 3'].dropna().astype(str).unique())) if 'Dim 3' in temp else []
    levels=sorted(positions['Position Level'].dropna().astype(str).unique()) if 'Position Level' in positions else []
    fl=st.multiselect('سطح پست',levels)
    states=st.multiselect('وضعیت کد پرسنلی',['خالی','اشغال‌شده','نامشخص'],default=['خالی','اشغال‌شده','نامشخص'])
filtered=positions.copy()
if f1 and 'Dim 1' in filtered: filtered=filtered[filtered['Dim 1'].astype(str).isin(f1)]
if f2 and 'Dim 2' in filtered: filtered=filtered[filtered['Dim 2'].astype(str).isin(f2)]
if f3 and 'Dim 3' in filtered: filtered=filtered[filtered['Dim 3'].astype(str).isin(f3)]
if fl and 'Position Level' in filtered: filtered=filtered[filtered['Position Level'].astype(str).isin(fl)]
filtered=filtered[filtered['_state'].isin(states)]

n=len(filtered); vacant=int(filtered['_vacant'].sum()); unknown=int(filtered['_unknown'].sum()); occupied=max(0,n-vacant-unknown)
a,b,c,d=st.columns(4)
for col,value,label in [(a,f'{n:,}','پست یکتا'),(b,f'{vacant:,}','پست خالی'),(c,f'{occupied:,}','پست اشغال‌شده'),(d,f'{unknown:,}','نامشخص / نیازمند بررسی')]:
    col.markdown(f'<div class="kpi"><div class="v">{value}</div><div class="l">{label}</div></div>',unsafe_allow_html=True)
st.caption(f'جمع‌بندی: {vacant:,} خالی + {occupied:,} اشغال‌شده + {unknown:,} نامشخص = {n:,} پست یکتا')

if no_pos_count or dup_count or conflict_count or int(positions['_person_missing'].sum()):
    with st.expander('کیفیت داده و موارد نیازمند بررسی',expanded=True):
        st.warning(f'ردیف‌های بدون Position و کنارگذاشته‌شده: {no_pos_count:,} | ردیف‌های تکراری فراتر از یک ردیف به‌ازای هر Position: {dup_count:,} | Positionهای دارای کد پرسنلی متعارض: {conflict_count:,} | Positionهای دارای کد پرسنلی مفقود: {int(positions["_person_missing"].sum()):,}')
        st.caption('تعارض یا کد مفقود به‌عنوان خالی شمرده نمی‌شود؛ فقط اگر تمام ردیف‌های یک Position کد پرسنلی صفر داشته باشند، آن Position خالی است.')

left,right=st.columns([1,1])
with left:
    st.subheader('ترکیب وضعیت پست‌ها')
    chart=pd.DataFrame({'وضعیت':['خالی','اشغال‌شده','نامشخص'],'تعداد':[vacant,occupied,unknown]})
    fig=px.pie(chart,values='تعداد',names='وضعیت',hole=.58,color='وضعیت',color_discrete_map={'خالی':'#e76f51','اشغال‌شده':'#2a9d8f','نامشخص':'#e9c46a'})
    fig.update_layout(margin=dict(t=10,b=10,l=10,r=10),legend_title_text='',font=dict(family='Tahoma'))
    st.plotly_chart(fig,use_container_width=True)
with right:
    st.subheader('وضعیت حیطه نظارت')
    span_candidates=['Span_Employee','Span_Position']
    span_cols=[x for x in span_candidates if x in positions.columns]
    if not span_cols:
        st.info('حیطه نظارت مستقیم در این گزارش محاسبه نمی‌شود؛ ستون‌های پیش‌محاسبه‌شده Span_Employee و/یا Span_Position در گزارش M01 موجود نیستند. برای محاسبه، فایل/جدول دارای این ستون‌ها یا الگوریتم دقیق Power Query M لازم است.')
    else:
        st.caption('مقادیر زیر از ستون‌های پیش‌محاسبه‌شدهٔ موجود در گزارش M01 خوانده شده‌اند.')
        for colname in span_cols:
            vals=pd.to_numeric(filtered[colname],errors='coerce').dropna()
            st.metric('میانگین '+('کارمند' if colname=='Span_Employee' else 'پست'),f'{vals.mean():.2f}' if len(vals) else '—')

st.divider()
st.subheader('نمای سازمانی')
# Display actual hierarchy fields where supplied; do not infer thresholds/categories.
show_cols=[c for c in ['Dim 1','Dim 2','Dim 3','Higher Org.Long Text','Org Unit Long Text','Org.Unit Text',ORG,POS,'Position Text','Position Level','Personnel No.','_state'] if c in filtered.columns]
if not show_cols: show_cols=[POS,'_state']
st.dataframe(filtered[show_cols].rename(columns={'_state':'وضعیت کد پرسنلی','Position Text':'عنوان پست','Position Level':'سطح پست'}),use_container_width=True,hide_index=True)

if span_cols:
    with st.expander('پست‌های دارای حیطه نظارت صفر'):
        chosen=st.selectbox('ستون حیطه نظارت',span_cols)
        z=pd.to_numeric(filtered[chosen],errors='coerce').eq(0)
        st.dataframe(filtered.loc[z,show_cols],use_container_width=True,hide_index=True)
        st.caption(f'تعداد ردیف‌های دارای {chosen} برابر صفر: {int(z.sum()):,}')

if standards_file and span_cols:
    try:
        std=load_standards(standards_file.getvalue())
        span_col=st.selectbox('ستون برای طبقه‌بندی با استاندارد',span_cols,key='std_span')
        if 'Position Level' in filtered:
            classified=filtered.merge(std,on='Position Level',how='left')
            val=pd.to_numeric(classified[span_col],errors='coerce')
            classified['طبقه‌بندی حیطه نظارت']=None
            ok=val.notna() & classified['Min Span'].notna() & classified['Max Span'].notna()
            classified.loc[ok & (val<classified['Min Span']),'طبقه‌بندی حیطه نظارت']='کمتر از حداقل'
            classified.loc[ok & (val>classified['Max Span']),'طبقه‌بندی حیطه نظارت']='بیشتر از حداکثر'
            classified.loc[ok & val.between(classified['Min Span'],classified['Max Span']),'طبقه‌بندی حیطه نظارت']='در بازه استاندارد'
            st.subheader('طبقه‌بندی طبق استاندارد بارگذاری‌شده')
            display=[c for c in ['Position Level',span_col,'Min Span','Max Span','طبقه‌بندی حیطه نظارت',POS,'Position Text'] if c in classified]
            st.dataframe(classified[display],use_container_width=True,hide_index=True)
        else: st.warning('برای تطبیق استاندارد، ستون Position Level لازم است.')
    except Exception as e: st.error(f'فایل استاندارد قابل استفاده نیست: {e}')
elif standards_file:
    st.info('فایل استاندارد پس از در دسترس بودن دادهٔ واقعی حیطه نظارت قابل اعمال است.')

csv_data=filtered.drop(columns=[c for c in filtered.columns if c.startswith('_')],errors='ignore').to_csv(index=False).encode('utf-8-sig')
st.download_button('دانلود CSV داده‌های فیلترشده',data=csv_data,file_name='solico_od_filtered.csv',mime='text/csv')
st.caption('تعریف پست خالی در این داشبورد: Personnel No. برابر صفر. سایر ستون‌ها در این تصمیم دخالت ندارند. عنوان و سلسله‌مراتب سازمانی فقط از فایل‌های بارگذاری‌شده نمایش داده می‌شوند؛ حدود استاندارد بدون فایل استاندارد تعیین نشده‌اند.')
