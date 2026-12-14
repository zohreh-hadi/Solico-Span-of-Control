"""Read the cached model only. Never execute M or connect to its sources."""
from engine import U, P, E, NAME, LEVEL, LEVEL_ID, DIMS, code, build_tree


def load_model(path):
    from pbixray import PBIXRay
    with PBIXRay(str(path)) as model:
        def read(name, cols):
            return model.get_table(name, columns=cols).copy()
        u=read('Organizational Unit',['Organizational unit','Higher Org.Unit',NAME])
        d=read('Dim',[U,*DIMS])
        p=read('M01',[U,LEVEL_ID,E])
        spans=read('Span of control',['OrgUnit','Final Head Position','Job',LEVEL,'Span of Control','Calculation Method','Span Status'])
    u[U]=code(u.pop('Organizational unit'))
    u['parent']=code(u.pop('Higher Org.Unit')).fillna(0).astype(int)
    d[U]=code(d[U]); p[U]=code(p[U]); p[LEVEL_ID]=code(p[LEVEL_ID])
    p['active']=code(p.pop(E)).gt(0).fillna(False)
    spans[U]=code(spans.OrgUnit)
    u=u.dropna(subset=[U]).set_index(U,verify_integrity=True)
    original=u.index
    u=u.reindex(original.union(spans[U].unique())).join(d.dropna(subset=[U]).set_index(U,verify_integrity=True))
    u['detached']=~u.index.isin(original)
    u['parent']=u.parent.fillna(0).astype(int)
    u.index=u.index.astype(int)
    u[NAME]=u[NAME].astype('string').fillna('—')
    u[DIMS]=u[DIMS].astype('string').fillna('تعریف‌نشده')
    _,children=build_tree(u[~u.detached])
    for k,method in [('job','Span Of Control (Position)'),('emp','Span of Control (Employee)')]:
        f=spans[spans['Calculation Method'].eq(method)].set_index(U,verify_integrity=True)
        if f.empty or not f.index.isin(u.index).all():
            raise ValueError('جدول حیطه با ساختار واحدها سازگار نیست.')
        u[k]=code(f['Span of Control'])
        for col in [LEVEL,'Job','Span Status']:
            u[k+'_'+col]=f[col].astype('string')
        u[k+'_'+P]=code(f['Final Head Position'])
    valid=p[U].isin(original)
    return p[valid].copy(),u,children,int((~valid).sum())
