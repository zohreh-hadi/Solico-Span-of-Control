"""Solico OD dashboard — python -m streamlit run app.py"""
from base64 import b64encode
from time import perf_counter
import pandas as pd
import streamlit as st
from engine import BASE, DIMS, FILES, U, P, NAME, LEVEL, TITLE, E, BLUE, TEAL, GOLD, RED, GRAY, num, ratio, process
from visuals import safe, mast, overview, headcard, ranks, pair, ring, cards

st.set_page_config(page_title='سولیکو | تحلیل ساختار سازمانی', page_icon='📊', layout='wide')
s = st.session_state
html = st.html
css = (BASE/'style.css').read_text(encoding='utf8')
for folder in [BASE, BASE/'static']:
    font = next((folder/n for n in ['Vazir.ttf','B Nazanin.TTF','B-Nazanin.ttf'] if (folder/n).exists()),None)
    if font:
        css += '@font-face{font-family:Solico;src:url(data:font/ttf;base64,' + b64encode(font.read_bytes()).decode() + ')}'
        break
html('<style>'+css+'</style>')


def reset():
    s.clear()
    s['manual'] = True


def load(files,source):
    bar = st.progress(0,text='آماده‌سازی داده‌ها')
    start = perf_counter()
    try:
        blobs = [f.read_bytes() if hasattr(f,'read_bytes') else f.getvalue() for f in files]
        s['data'] = process(*blobs, progress=lambda n,t: bar.progress(n,text=t))
    except Exception as error:
        s['manual'] = True
        st.error(f'بارگذاری انجام نشد. {error}')
        return
    finally:
        bar.empty()
    s['source'] = source
    s['seconds'] = perf_counter()-start
    st.rerun()


def start_screen():
    html(mast('تحلیل ساختار سازمانی و حیطه نظارت','سه فایل گزارش را وارد کنید یا با داده‌های نمونه شروع کنید.'))
    if not s.get('manual'):
        paths = [next((d/file for d in [BASE/'data', BASE] if (d/file).is_file()),None) for file in FILES]
        if all(paths): load(paths,'فایل‌های محلی')
    with st.form('upload'):
        files=[]
        for col,label,ext in zip(st.columns(3),['پست‌های سازمانی','ساختار واحدها','نگاشت ابعاد'],['csv','xlsx','xlsx']):
            files.append(col.file_uploader(label,type=[ext]))
        if st.form_submit_button('پردازش و نمایش داشبورد', type='primary', width='stretch'):
            if all(files): load(files,'فایل‌های بارگذاری‌شده')
            else: st.warning('هر سه فایل را انتخاب کنید.')
    if st.button('مشاهده با داده‌های نمونه'):
        load([BASE/'sample'/n for n in FILES],'دادهٔ نمونه')
    with st.expander('ستون‌های مورد نیاز'):
        st.write('پست‌ها · CSV')
        st.code('Org.Unit | Position | Personnel No.\nPosition Level Text | Is Head | Position Text | First Name | Last Name')
        st.caption('سه ستون سطر اول الزامی هستند. برای شناسایی رئیس، رده یا علامت X را وارد کنید.')
        st.write('ساختار واحدها · Sheet1 یا اولین شیت')
        st.code('Organizational unit | Higher Org.Unit | Org Unit Long Text')
        st.write('ابعاد · حداقل یکی از شیت‌های زیر')
        st.code('HCM: Org.Unit | Dim 1 | Dim 2 | Dim 3\nHRMS: MD_HR_ORGANIZATION_CODE | Dim 1 | Dim 2 | Dim 3')


def section(title):
    html(f'<div class="section">{safe(title)}</div>')


def table(frame,name):
    if frame.empty:
        st.info('ردیفی برای نمایش وجود ندارد.')
        return
    pages = (len(frame)+99)//100
    a,b = st.columns([2,1])
    a.caption(f'{num(len(frame))} ردیف · هر صفحه حداکثر ۱۰۰ ردیف')
    page = b.number_input('صفحه',1,pages,1,key=f'{name}_{pages}') if pages>1 else 1
    st.dataframe(frame.iloc[(page-1)*100:page*100],hide_index=True,width='stretch',height='auto')
    if st.checkbox('آماده‌سازی خروجی CSV همهٔ نتایج',key='csv_'+name):
        st.download_button('دریافت CSV',frame.to_csv(index=False).encode('utf-8-sig'),name+'.csv','text/csv',on_click='ignore')


@st.fragment
def posts(p,u):
    if not st.toggle('نمایش جدول پست‌ها و جست‌وجو'): return
    mode=st.radio('دامنه جدول',['تمام پست‌ها','فرماندهان با حیطه پستی صفر','پست‌های بلاتصدی'],horizontal=True)
    mask=p[U].isin(u.index)
    if mode.startswith('فرماندهان'): mask &= p[P].isin(u.loc[u.job.eq(0),'job_'+P].dropna())
    if mode.startswith('پست‌های'): mask &= p.vacant
    q=st.text_input('جست‌وجو با نام، کد، شرح پست، واحد، رده یا ابعاد').strip()
    df=p.loc[mask,[P,TITLE,LEVEL,U,'person',E]].copy()
    df[NAME]=df[U].map(u[NAME])
    if q:
        found=pd.Series(False,index=df.index)
        for c in df:
            found |= df[c].astype('string').str.contains(q,case=False,regex=False,na=False)
        for c in DIMS:
            found |= df[U].isin(u.index[u[c].str.contains(q,case=False,regex=False,na=False)])
        df=df.loc[found].copy()
    for col in ['job','emp']: df[col]=df[U].map(u[col])
    table(df.rename(columns={P:'کد پست',TITLE:'شرح پست',LEVEL:'رده',U:'کد واحد',NAME:'نام واحد','person':'شاغل',E:'شماره پرسنلی','job':'حیطه پستی واحد','emp':'حیطه پرسنلی واحد'}),'positions')


def navigate(uid):
    s['unit']=uid


def explorer(p,u,scope,children):
    choices=set(scope.index)
    names=u[NAME].to_dict()
    if s.get('unit') not in choices: s['unit']=0
    label=lambda i: f'{names[i]} · {i}' if i else 'همهٔ واحدهای فیلترشده'
    curr=st.selectbox('جست‌وجوی واحد با نام یا کد',[0,*scope.index.tolist()],format_func=label,key='unit')
    if curr:
        chain=[]; walk=curr
        while walk in names:
            chain.append(walk); walk=int(u.at[walk,'parent'])
        html('<div class="path">'+' &nbsp; ‹ &nbsp; '.join(safe(names[i]) for i in reversed(chain))+'</div>')
        a,b,c=st.columns(3)
        ancestor=next((i for i in chain[1:] if i in choices),0)
        a.button('↑ والد در محدوده',disabled=not ancestor,on_click=navigate,args=(ancestor,),width='stretch')
        root=next(i for i in reversed(chain) if i in choices)
        b.button('ریشهٔ شاخه',disabled=root==curr,on_click=navigate,args=(root,),width='stretch')
        c.button('همهٔ واحدها',on_click=navigate,args=(0,),width='stretch')
        nodes=[curr]
        for i in nodes: nodes.extend(children.get(i,()))
        scope=scope.loc[scope.index.isin(nodes)]
    people=p.loc[p.active & p[U].isin(scope.index),E].nunique()
    for block in overview(scope,people): html(block)
    html(pair(headcard(u.loc[curr]),ranks(scope)) if curr else ranks(scope))
    kids=[i for i in children.get(curr,[]) if i in choices] if curr else scope.index[~scope.parent.isin(choices)].tolist()
    section(('زیرمجموعه‌های مستقیم' if curr else 'ریشه‌های محدوده')+' · '+num(len(kids)))
    if kids:
        pages=(len(kids)+8)//9
        page=st.number_input('صفحهٔ واحدها',1,pages,1,key=f'kids{curr}_{pages}') if pages>1 else 1
        for j,i in enumerate(kids[(page-1)*9:page*9]):
            if j%3==0: cols=st.columns(3)
            with cols[j%3]:
                row=u.loc[i]
                html(f'<div class="panel"><div class="ptitle">{safe(names[i])}</div><div class="muted">{i} · {safe(row[DIMS[2]])}</div><div class="line">حیطه پستی: {num(row.job)} · پرسنلی: {num(row.emp)}</div><div class="muted">شاغل: {num(row.people)} · بلاتصدی: {num(row.vacant)}</div></div>')
                st.button('مشاهدهٔ واحد',key=f'go{i}',on_click=navigate,args=(i,),width='stretch')
    posts(p,scope)


def status(scope):
    a,b,c=st.columns([2,1,1])
    key=a.selectbox('مبنای تحلیل',['job','emp'],format_func=lambda x:'حیطه پستی' if x=='job' else 'حیطه پرسنلی')
    lo=b.number_input('حد پایین',min_value=0,value=3)
    hi=c.number_input('حد بالا',min_value=0,value=7)
    if hi<lo:
        st.error('حد بالا نباید از حد پایین کوچک‌تر باشد.'); return
    labels=['کمتر از استاندارد','در بازه استاندارد','بالاتر از استاندارد','فاقد رئیس']
    v=scope[key]
    masks=[v.lt(lo),v.between(lo,hi),v.gt(hi),v.isna()]
    items=[(name,int(mask.sum()),color) for name,mask,color in zip(labels,masks,[GOLD,TEAL,RED,GRAY])]
    html(cards([(name,num(n),ratio(n,len(scope))+' از کل واحدها',color) for name,n,color in items]))
    valid=int(v.count())
    a,b=st.columns([1,1.35])
    with a: html(ring('وضعیت همهٔ واحدها',items,num(len(scope)),'واحد'))
    with b:
        section('انطباق با بازهٔ استاندارد')
        st.metric('سهم واحدهای داخل بازه از واحدهای دارای رئیس',ratio(items[1][1],valid))
        st.caption(f'از {num(valid)} واحد دارای رئیس، {num(items[1][1])} واحد بین {num(lo)} و {num(hi)} گزارش‌دهندهٔ مستقیم دارند. واحدهای فاقد رئیس در این نسبت محاسبه نمی‌شوند.')
        chosen=st.radio('نمایش جزئیات دسته',labels,index=1,horizontal=True)
    cols=[NAME,'parent','parent_name',*DIMS,key,key+'_'+P,key+'_person']
    df=scope.loc[masks[labels.index(chosen)],cols].sort_values(key,ascending=False).reset_index()
    section(chosen)
    table(df.rename(columns={U:'کد واحد',NAME:'واحد','parent':'کد والد','parent_name':'واحد والد',key:'حیطه نظارت',key+'_'+P:'کد پست رئیس',key+'_person':'متصدی'}),'span_'+key+str(labels.index(chosen)))


def main():
    if 'data' not in s:
        start_screen(); return
    p,u,children,skipped=s['data']
    scope=u
    with st.sidebar:
        logo=next((d/n for d in [BASE,BASE/'static'] for n in ['solico_group_logo.png','15c8faadc2414982b0d3c59d8aca305d.webp'] if (d/n).exists()),None)
        if logo: st.image(str(logo),width=125)
        section('گزارش‌ها')
        page=st.radio('صفحه',['ساختار سازمانی','وضعیت حیطه نظارت'],label_visibility='collapsed')
        section('فیلترهای سازمانی')
        for dim in DIMS:
            selected=st.selectbox(dim,sorted(scope[dim].unique().tolist()),index=None,placeholder='همه',key=dim)
            if selected is not None: scope=scope[scope[dim].eq(selected)]
        st.caption('فیلترها واحدهای گزارش را محدود می‌کنند. حیطهٔ هر رئیس بر اساس کل ساختار محاسبه شده است.')
        st.divider()
        st.caption(f"{s['source']} · زمان پردازش: {s['seconds']:.2f} ثانیه")
        if skipped: st.warning(f'{num(skipped)} ردیف با پست نامعتبر یا واحد ناموجود کنار گذاشته شد.')
        st.button('تغییر فایل‌ها',on_click=reset,width='stretch')
    html(mast(page, f"{s['source']} · {num(len(scope))} واحد در محدودهٔ فیلترها"))
    if scope.empty: st.info('فیلترها را تغییر دهید.'); return
    if page=='ساختار سازمانی': explorer(p,u,scope,children)
    else: status(scope)


if __name__=='__main__': main()
