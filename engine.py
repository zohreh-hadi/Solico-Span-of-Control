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
RANKS = ['مدیر عامل','معاونت/قائم مقام','مدیر ارشد','مدیر عالی','مدیر','رئیس','سرگروه تخصصی','سرگروه','سرکارگر']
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
    text = norm(s)
    for i,r in enumerate(RANKS):  # specific titles must precede مدیر and سرگروه
        if norm(r) in text:
            return len(RANKS)-i
    return 0


def code(s):
    v = pd.to_numeric(s,errors='coerce')
    return v.where(v.between(0, 2**53-1) & v.mod(1).eq(0)).astype('Int64')


def required(df,cols,source):
    missing = set(cols)-set(df)
    if missing:
        raise ValueError(str(source)+' | ستون‌های موجود نیستند: '+', '.join(sorted(missing)))


def read_sources(raw,org,dims,progress):
    progress(6,'خواندن ستون‌های ضروری پست‌ها')
    keep = {P,U,E,TITLE,LEVEL,'First Name','Last Name','Is Head'}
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
    for c in [TITLE,LEVEL,'First Name','Last Name','Is Head']:
        if c not in p: p[c]=''
        p[c]=p[c].fillna('').str.strip()
    p['active']=p[E].gt(0).fillna(False).astype(bool)
    p['flag']=p.pop('Is Head').str.upper().eq('X')
    p['person']=(p.pop('First Name')+' '+p.pop('Last Name')).str.strip().replace('','نامشخص')
    p.loc[p[E].eq(0),'person']='بلاتصدی'
    p[LEVEL]=p[LEVEL].replace('','نامشخص')
    p['weight']=p[LEVEL].map({v:rank(v) for v in p[LEVEL].unique()})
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
    p=p.loc[valid].drop_duplicates().reset_index(drop=True)
    if not len(p): raise ValueError('هیچ پست معتبری با کد واحدهای فایل ساختار تطابق ندارد.')
    p[[U,P]]=p[[U,P]].astype('int64')
    if p.groupby(P)[U].nunique().gt(1).any(): raise ValueError('یک کد پست به چند واحد نسبت داده شده است. فایل پست‌ها را بررسی کنید.')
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
    candidates=rows[rows.flag | rows.weight.gt(0)].copy()
    candidates['priority']=candidates.active & candidates.flag
    candidates=candidates.sort_values(['flag','priority','weight','active',P,E],ascending=[False]*4+[True,True]).drop_duplicates([U,P])
    best=candidates.drop_duplicates(U).set_index(U)
    heads=best[P].to_dict()
    ties=candidates.flag & candidates.groupby(U).flag.transform('sum').gt(1)
    ties |= (~candidates.flag & candidates.duplicated([U,'weight'],keep=False))
    u[key+'_tie']=candidates.assign(tie=ties).drop_duplicates(U).set_index(U).tie.reindex(u.index,fill_value=False)
    for col in (P,E,LEVEL,TITLE,'person','flag'):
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
    counts={node:set() for node in heads}
    for node,pos,value in zip(rows[U],rows[P],rows[E] if staff else rows[P]):
        target=node if node in heads and pos!=heads[node] else destinations[node]
        if target is not None: counts[target].add(value)
    if staff:
        for node,people in counts.items(): people.discard(best.at[node,E])
    u[key]=pd.Series({node:len(items) for node,items in counts.items()},dtype='Int64')


def process(raw,org,dims,progress=lambda *_:None):
    p,u,skipped=read_sources(raw,org,dims,progress)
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
