# -*- coding: utf-8 -*-
"""Solico | Organizational analytics. Run: python -m streamlit run app.py"""
from pathlib import Path
from io import BytesIO
from collections import defaultdict
from html import escape
import re
import pandas as pd
try:
    import python_calamine
    XLS = 'calamine'
except ImportError:
    XLS = 'openpyxl'

BASE = Path(__file__).resolve().parent
FILES = ['2026.11.03.csv', '2026.11.03.XLSX', '2026.10.19.xlsx']
DIMS = ['Dim 1','Dim 2','Dim 3']
U, P, E = 'Org.Unit', 'Position', 'Personnel No.'
NAME, LEVEL, TITLE = 'Org Unit Long Text', 'Position Level Text', 'Position Text'
LEVEL_ID = 'Position Level'
RANKS = ['مدیر عامل','معاونت','مدیر عالی','مدیر ارشد','مدیر','رئیس','سرگروه تخصصی','سرگروه','سرکارگر']
NAVY, BLUE, TEAL, GOLD, RED, GRAY = '#102C49','#2563DC','#009C88','#E69B25','#DA5967','#92A6BE'
FA = str.maketrans('0123456789,.%','۰۱۲۳۴۵۶۷۸۹٬٫٪')


def digits(x):
    return str(x).translate(FA)


def num(x):
    return '—' if pd.isna(x) else digits(f'{int(x):,}')


def ratio(a,b):
    return digits(f'{a/b:.1%}') if b else '—'


def rank(s):
    def norm(v):
        return re.sub(r'[\s\u200c/]+','',v.replace('ي','ی').replace('ك','ک').replace('ئ','ی'))
    text = norm(str(s))
    if text=='معاون': text='معاونت'
    for i,r in enumerate(RANKS):
        if norm(r) == text:
            return len(RANKS)-i
    return 0


def assign_levels(p, overrides):
    # Numeric codes are identifiers, not necessarily ordered by seniority.
    weights=p[LEVEL].map({v:rank(v) for v in p[LEVEL].unique()})
    known=p[LEVEL_ID].notna() & p[LEVEL].ne('نامشخص')
    ranges=weights[known].groupby(p.loc[known,LEVEL_ID]).agg(['min','max'])
    mapping=ranges.loc[ranges['min'].eq(ranges['max']),'min'].to_dict()
    # Use the supplied numeric dictionary first, never compare code magnitudes.
    codes = {69000025:'مدیر عامل',69000028:'مدیر ارشد',69000030:'مدیر',
             69000032:'رئیس',69000033:'سرگروه تخصصی',69000035:'سرگروه',69000039:'سرکارگر'}
    mapping.update({k:rank(v) for k,v in codes.items()})
    shared = p[LEVEL_ID].eq(69000026).fillna(False)
    mapping[69000026]=0
    mapping.update(overrides or {})
    numeric=p[LEVEL_ID].map(mapping)
    # The shared grade is not by itself proof of the role. Do not classify assistants.
    def normalized(col):
        return col.str.replace('ي','ی').str.replace('ك','ک').str.replace(r'[\s\u200c\u200f]+','',regex=True)
    job,title,grade=map(normalized,(p.Job,p[TITLE],p[LEVEL]))
    deputy = job.str.startswith(('قائممقام','قایممقام')) | title.str.startswith(('قائممقام','قایممقام')) | grade.isin(['قائممقام','قایممقام'])
    vice=job.str.startswith('معاون') | title.str.startswith('معاون') | grade.isin(['معاون','معاونت'])
    senior=job.str.startswith('مدیرعالی') | title.str.startswith('مدیرعالی') | grade.eq('مدیرعالی')
    if 69000026 not in (overrides or {}):
        numeric.loc[shared & senior]=rank('مدیر عالی')
        numeric.loc[shared & vice]=rank('معاونت')
    p['level_issue']=(p[LEVEL_ID].notna() & numeric.isna()) | (shared & ~deputy & numeric.eq(0))
    p['weight']=numeric.fillna(weights).mask(deputy,0).astype('int64')
    p['excluded']=deputy
    p['command']=p.weight.gt(0)
    labels={len(RANKS)-i:r for i,r in enumerate(RANKS)}
    p['source_level']=p[LEVEL]
    inferred=p.weight.gt(0)
    p.loc[inferred,LEVEL]=p.loc[inferred,'weight'].map(labels)


def code(s):
    v = pd.to_numeric(s,errors='coerce')
    return v.where(v.between(0, 2**53-1) & v.mod(1).eq(0)).astype('Int64')


def required(df,cols,source):
    missing = set(cols)-set(df)
    if missing:
        raise ValueError(str(source)+' | ستون‌های موجود نیستند: '+', '.join(sorted(missing)))


def read_sources(raw,org,dims,progress,overrides):
    progress(6,'خواندن ستون‌های ضروری پست‌ها')
    keep = {P,U,E,TITLE,LEVEL,LEVEL_ID,'First Name','Last Name','Is Head','Job'}
    for enc in ('utf-8-sig','utf-16','cp1256'):
        try:
            if enc=='utf-16' and raw[:2] not in (b'\xff\xfe',b'\xfe\xff'):
                continue
            sep = max([',',';','\t'],key=raw[:2048].decode(enc,errors='ignore').split('\n')[0].count)
            p = pd.read_csv(BytesIO(raw),encoding=enc,sep=sep,usecols=lambda c:c.strip() in keep,low_memory=False,dtype=str)
            break
        except UnicodeError:
            if enc=='cp1256': raise
    p.columns=p.columns.str.strip()
    required(p,[P,U,E],'CSV')
    for c in [U,P,E]: p[c]=code(p[c])
    for c in [TITLE,LEVEL,'First Name','Last Name','Is Head','Job']:
        if c not in p: p[c]=''
        p[c]=p[c].fillna('').str.strip()
    p['active']=p[E].gt(0).fillna(False).astype(bool)
    p['flag']=p.pop('Is Head').str.upper().eq('X')
    p['person']=(p.pop('First Name')+' '+p.pop('Last Name')).str.strip().replace('','نامشخص')
    p.loc[~p.active,'person']='پست خالی'
    p[LEVEL]=p[LEVEL].replace('','نامشخص')
    p[LEVEL_ID]=code(p[LEVEL_ID]) if LEVEL_ID in p else pd.Series(pd.NA,index=p.index,dtype='Int64')
    progress(30,'خواندن ساختار واحدها')
    def sheet(book,name,cols):
        t=book.parse(name,usecols=lambda c:str(c).strip() in cols)
        t.columns=t.columns.str.strip()
        required(t,cols,name)
        return t
    with pd.ExcelFile(BytesIO(org),engine=XLS) as book:
        u=sheet(book,'Sheet1' if 'Sheet1' in book.sheet_names else 0,['Organizational unit','Higher Org.Unit',NAME])
    u.columns=u.columns.str.strip()
    u[U]=code(u.pop('Organizational unit')).fillna(0).astype('int64')
    u['parent']=code(u.pop('Higher Org.Unit')).fillna(0).astype('int64')
    u=u[u[U]>0].drop_duplicates().copy()
    if u.empty: raise ValueError('کد واحد معتبر در فایل ساختار پیدا نشد.')
    if u[U].duplicated().any(): raise ValueError('برای یک کد واحد چند تعریف متفاوت وجود دارد: '+str(u.loc[u[U].duplicated(),U].iloc[0]))
    u[NAME]=u[NAME].astype('string').fillna(u[U].astype(str))
    u=u.set_index(U)
    u.loc[u.parent==u.index,'parent']=0
    progress(45,'اتصال ابعاد سازمانی')
    frames=[]
    with pd.ExcelFile(BytesIO(dims),engine=XLS) as book:
        for name,key in [('HRMS','MD_HR_ORGANIZATION_CODE'),('HCM',U)]:
            if name in book.sheet_names:
                d=sheet(book,name,[key,*DIMS]); d[U]=code(d[key])
                frames.append(d[[U,*DIMS]])
    if not frames: raise ValueError('شیت HRMS یا HCM در فایل ابعاد لازم است.')
    d=pd.concat(frames).drop_duplicates(U).set_index(U)
    for col in DIMS:
        u[col]=d[col].astype('string').str.strip().replace('',pd.NA).reindex(u.index).fillna('تعریف‌نشده')
    valid=p[U].isin(u.index)&p[P].gt(0).fillna(False)
    skipped=int((~valid).sum())
    # Preserve M01 row multiplicity for COUNTROWS, not for unique spans.
    p=p.loc[valid].reset_index(drop=True)
    if not len(p): raise ValueError('هیچ پست معتبری با کد واحدهای فایل ساختار تطابق ندارد.')
    p[[U,P]]=p[[U,P]].astype('int64')
    if p.groupby(P)[U].nunique().gt(1).any(): raise ValueError('یک کد پست به چند واحد نسبت داده شده است. فایل پست‌ها را بررسی کنید.')
    assign_levels(p,overrides)
    return p,u,skipped


def build_tree(u):
    parents=u.parent.to_dict(); children=defaultdict(list); seen=set()
    for node,parent in parents.items():
        if parent in parents: children[parent].append(node)
        path=set()
        while node in parents and node not in seen:
            if node in path: raise ValueError(f'در سلسله‌مراتب واحد {node} چرخه وجود دارد.')
            path.add(node); node=parents[node]
        seen.update(path)
    return parents,dict(children)


def spans(p,u,parents,staff):
    # Each post/person is assigned once to its nearest supervising unit.
    key='emp' if staff else 'job'
    rows=p.loc[p.active] if staff else p
    if not staff:
        candidates=p.loc[(p.flag | p.weight.gt(0)) & ~p.excluded].copy()
        # Resolve ambiguity once. Never re-elect a deputy for a vacant head.
        candidates=candidates.sort_values(['flag','weight','active',P,E],ascending=[False,False,False,True,True]).drop_duplicates([U,P])
        top=candidates.drop_duplicates(U).set_index(U)
        eligible=candidates.flag | (~candidates[U].map(top.flag) & candidates.weight.eq(candidates[U].map(top.weight)))
        pool=candidates.loc[eligible]
        u['job_tie']=pool.groupby(U).size().reindex(u.index,fill_value=0).gt(1)
        p['candidate']=p[P].isin(pool[P])
        best=top
    else:
        best=rows.loc[rows[P].eq(rows[U].map(u['job_'+P]))].sort_values(E).drop_duplicates(U).set_index(U)
        u['emp_tie']=u.job_tie & u.index.isin(best.index)
    heads=best[P].to_dict()
    for col in (P,E,LEVEL,TITLE,'person','flag','Job'):
        s=best[col]
        u[key+'_'+col]=s.astype('Int64') if col==P else s
    # Path compression: skip empty and headless branches, never rescan a subtree.
    cache={h:h for h in heads}
    def nearest(node):
        trail=[]
        while node in parents and node not in cache:
            trail.append(node); node=parents[node]
        target=cache.get(node)
        for x in trail: cache[x]=target
        return target
    destinations={node:nearest(par) for node,par in parents.items()}
    own=rows[U].map(best[E if staff else P])
    values=rows[E if staff else P]
    boss=rows[U].where(own.notna() & values.ne(own).fillna(False),rows[U].map(destinations)).astype('Int64')
    if staff:
        boss=boss.mask(values.eq(boss.map(best[E])).fillna(False))
    p[key+'_boss']=boss
    counts=values.groupby(boss).nunique()
    u[key]=counts.reindex(best.index,fill_value=0).astype('Int64')


def details(p,u,node,key):
    col=E if key=='emp' else P
    df=p.loc[p[key+'_boss'].eq(node),[U,P,TITLE,LEVEL_ID,LEVEL,E,'person']].drop_duplicates(col).copy()
    df[NAME]=df[U].map(u[NAME])
    df['علت شمارش']='فرمانده زیرمجموعه'
    df.loc[df[U].map(u[key]).isna(),'علت شمارش']='واحد فاقد فرمانده' if key=='job' else 'واحد فاقد فرمانده شاغل'
    df.loc[df[U].eq(node),'علت شمارش']='داخل واحد'
    df.insert(0,'پست فرمانده',u.at[node,key+'_'+P])
    return df.rename(columns={U:'کد واحد',NAME:'واحد',P:'کد پست',TITLE:'عنوان پست',LEVEL:'رده',LEVEL_ID:'کد رده',E:'کد پرسنلی','person':'شاغل'})


def process(raw,org,dims,progress=lambda *_:None,overrides=None):
    p,u,skipped=read_sources(raw,org,dims,progress,overrides)
    progress(60,'بررسی ارتباط والد و فرزند')
    parents,children=build_tree(u)
    progress(68,'انتخاب رئیس و محاسبهٔ حیطهٔ پستی')
    spans(p,u,parents,False)
    progress(83,'محاسبهٔ حیطهٔ پرسنلی')
    spans(p,u,parents,True)
    progress(94,'آماده‌سازی شاخص‌ها')
    occupied=set(p.loc[p.active,P]); vacant=set(p.loc[p[E].eq(0),P])-occupied
    p['vacant']=p[P].isin(vacant)
    for k,part,col in [('total',p,P),('people',p[p.active],E),('filled',p[p.active],P),('vacant',p[p.vacant],P)]:
        u[k]=part.groupby(U)[col].nunique().reindex(u.index,fill_value=0)
    u['parent_name']=u.parent.map(u[NAME]).fillna('—')
    return p,u,children,skipped
