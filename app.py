# -*- coding: utf-8 -*-
"""Solico Group OD dashboard. Run: streamlit run app.py"""
import io, os, re, unicodedata
from collections import defaultdict
import pandas as pd

APP_DIR=os.path.dirname(os.path.abspath(__file__))
ALLOWED={'2026.11.03.csv','2026.11.03.XLSX','2026.10.19.xlsx'}
RANKS=['سرکارگر','سرگروه','سرگروه تخصصی','رئیس','مدیر','مدیر ارشد','مدیر عالی','معاونت/قائم مقام','مدیر عامل']

def norm(x):
    s='' if x is None else str(x)
    s=unicodedata.normalize('NFKC',s).replace('ي','ی').replace('ى','ی').replace('ك','ک').replace('ئ','ی')
    s=re.sub(r'[\u200c\u200d\s]+',' ',s).strip()
    return s

def rank(x):
    s=norm(x).replace('معاونت','معاونت/قائم مقام').replace('قائم مقام','معاونت/قائم مقام')
    aliases={'رئيس':'رئیس','مدير':'مدیر','سرگروه تخصصي':'سرگروه تخصصی','مدير ارشد':'مدیر ارشد','مدير عالي':'مدیر عالی','مدير عامل':'مدیر عامل'}
    s=aliases.get(s,s)
    return RANKS.index(s) if s in RANKS else -1

def person_id(x):
    s=str(x).strip()
    try:
        n=int(float(s))
        return n if n>0 else None
    except: return None

def read_inputs(files=None):
    files=files or {}
    csv=files.get('csv'); pos=None; units=None; dims=None
    if csv is None and os.path.exists(os.path.join(APP_DIR,'2026.11.03.csv')): csv=os.path.join(APP_DIR,'2026.11.03.csv')
    if csv is not None:
        pos=pd.read_csv(csv if isinstance(csv,(str,bytes)) else io.BytesIO(csv),encoding='utf-8-sig')
    xlsx=files.get('xlsx') or (os.path.join(APP_DIR,'2026.11.03.XLSX') if os.path.exists(os.path.join(APP_DIR,'2026.11.03.XLSX')) else None)
    if xlsx: units=pd.read_excel(xlsx,sheet_name='Sheet1')
    dx=files.get('dims') or (os.path.join(APP_DIR,'2026.10.19.xlsx') if os.path.exists(os.path.join(APP_DIR,'2026.10.19.xlsx')) else None)
    if dx: dims=pd.read_excel(dx,sheet_name=None)
    if pos is None: raise ValueError('CSV سازمانی بارگذاری نشده است')
    return prepare(pos,units,dims)

def prepare(pos,units=None,dims=None):
    p=pos.copy(); p.columns=[norm(c) for c in p.columns]
    for c in ['Position','Position Text','Position Level Text','Org.Unit','Is Head','Personnel No.','First Name','Last Name','Org.Unit Text']:
        if c not in p: p[c]=''
    p['Org.Unit']=p['Org.Unit'].map(norm); p['Position']=p['Position'].map(norm)
    p['Position ID']=p['Position'].replace('',pd.NA).fillna(p.index.astype(str)).astype(str)
    p['PID']=p['Personnel No.'].map(person_id); p['Employee_Name']=(p['First Name'].fillna('').astype(str)+' '+p['Last Name'].fillna('').astype(str)).str.strip()
    p['Explicit_X']=p['Is Head'].fillna('').astype(str).str.strip().str.upper().eq('X'); p['Rank']=p['Position Level Text'].map(rank)
    p['Vacancy']=p['PID'].isna() & p['Personnel No.'].astype(str).str.strip().ne('') & p['Personnel No.'].astype(str).str.strip().ne('0')
    p['Unknown Personnel']=p['PID'].isna() & ~p['Vacancy']
    u=pd.DataFrame() if units is None else units.copy(); u.columns=[norm(c) for c in u.columns]
    if not u.empty:
        u['Unit']=u.get('Organizational unit','').map(norm); u['Parent']=u.get('Higher Org.Unit','').map(norm); u['Long']=u.get('Org Unit Long Text','').fillna('').astype(str)
    else:
        u=pd.DataFrame({'Unit':p['Org.Unit'].drop_duplicates(),'Parent':'','Long':''})
    allu=set(p['Org.Unit'])|set(u['Unit']); parent={r.Unit:r.Parent for r in u.itertuples() if r.Unit}
    parent.update({x:'' for x in allu if x not in parent}); children=defaultdict(list)
    for x,y in parent.items():
        if y in allu and y!=x: children[y].append(x)
    if dims:
        dm=[]
        for source,key in [('HRMS','MD_HR_ORGANIZATION_CODE'),('HCM','Org.Unit')]:
            d=dims.get(source) if isinstance(dims,dict) else None
            if d is not None:
                d=d.copy(); d.columns=[norm(c) for c in d.columns]; d['Unit']=d.get(key,'').map(norm); d['Source']=source; dm.append(d[['Unit','Dim 1','Dim 2','Dim 3','Source']])
        if dm:
            z=pd.concat(dm).drop_duplicates('Unit',keep='first'); p=p.merge(z.drop(columns='Source'),how='left',left_on='Org.Unit',right_on='Unit').drop(columns='Unit',errors='ignore')
    for c in ['Dim 1','Dim 2','Dim 3']:
        if c not in p: p[c]='نامشخص'
        p[c]=p[c].fillna('نامشخص').astype(str)
    return {'p':p,'parent':parent,'children':children,'units':u,'audit':[]}

def choose_head(g, mode, audit):
    q=g[(g.Rank>=0) & ((g.PID.notna()) if mode=='personnel' else True)]
    if q.empty: return None
    ex=q[q.Explicit_X]
    pool=ex if not ex.empty else q[q.Rank==q.Rank.max()]
    occupied=pool[pool.PID.notna()]
    if not occupied.empty: pool=occupied
    pool=pool.sort_values(['Position ID','PID'],na_position='last'); w=pool.iloc[0]
    if len(pool)>1: audit.append({'mode':mode,'unit':g.iloc[0]['Org.Unit'],'winner':w['Position ID'],'candidates':' | '.join(pool['Position ID'].astype(str)),'reason':'X override' if not ex.empty else 'highest rank; occupied; smallest ID'})
    return w

def engine(d, mode='position'):
    p=d['p']; audit=[]; heads={}
    for unit,g in p.groupby('Org.Unit',dropna=False): heads[unit]=choose_head(g,mode,audit)
    # protect cycles and get descendants
    def descendants(u):
        out=[]; seen={u}; stack=list(d['children'].get(u,[]))
        while stack:
            x=stack.pop(0)
            if x in seen: continue
            seen.add(x); out.append(x); stack+=d['children'].get(x,[])
        return out
    rows=[]
    for u,h in heads.items():
        scope=[]
        if h is not None:
            scope += list(p[(p.Org.Unit==u)&(p['Position ID']!=h['Position ID']).index])
        for branch in d['children'].get(u,[]):
            path=[branch]; seen=set()
            while path:
                x=path.pop(0)
                if x in seen: continue
                seen.add(x); hh=heads.get(x)
                if hh is not None: scope.append(hh.name); continue
                scope += list(p[p.Org.Unit==x].index); path += d['children'].get(x,[])
        vals=p.loc[sorted(set(scope))] if scope else p.iloc[0:0]
        if mode=='personnel': vals=vals[vals.PID.notna()]
        rows.append({'Unit':u,'Head Position':None if h is None else h['Position ID'],'Head Name':None if h is None else h.Employee_Name,'Span':len(vals),'Reports':vals})
    return {'heads':heads,'rows':pd.DataFrame(rows),'audit':pd.DataFrame(audit)}

def detail_csv(df):
    cols=['Position ID','Position Text','Position Level Text','Org.Unit','Org Unit Long Text','Employee_Name','Dim 1','Dim 2','Dim 3']
    z=df.copy(); z['Org Unit Long Text']=z['Org.Unit'].map(dict(zip(z['Org.Unit'],z.get('Org Unit Long Text','')))) if 'Org Unit Long Text' not in z else z['Org Unit Long Text']
    return z.reindex(columns=cols,fill_value='').to_csv(index=False,encoding='utf-8-sig')
