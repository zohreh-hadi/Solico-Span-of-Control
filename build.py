"""Build a self-contained local OD report. No network access needed."""
import base64
import gzip
import json
import webbrowser
from engine import BASE, FILES, process, P, U, E, NAME, LEVEL, LEVEL_ID, TITLE, DIMS


def encode(blob):
    return base64.b64encode(blob).decode('ascii')


def render(result, label='', personal=False):
    p,u,_,skipped=result
    rows=p.copy()
    rows['head']=rows[P].eq(rows[U].map(u['job_'+P])).fillna(False)
    rows['personnel']=rows[E].where(rows.active) if personal else None
    rows['display']=rows.person if personal else None
    rows['repeat']=rows.duplicated(P)
    units=u.reset_index()[[U,NAME,'parent',*DIMS,'job','emp','job_tie']]
    posts=rows[[P,U,TITLE,LEVEL,'active','command','head','level_issue','excluded','job_boss','emp_boss',LEVEL_ID,'Job','personnel','display','flag','source_level','repeat']]
    payload='['+','.join([units.to_json(orient='values',force_ascii=False),posts.to_json(orient='values',force_ascii=False),str(skipped),json.dumps(label)])+']'
    def text(file): return (BASE/file).read_text(encoding='utf8')
    return (text('index.html').replace('@STYLE@',text('style.css')).replace('@SCRIPT@',text('dashboard.js'))
            .replace('@FONT@',encode((BASE/'assets/Vazirmatn.woff2').read_bytes()))
            .replace('@LOGO@',encode((BASE/'assets/solico.png').read_bytes()))
            .replace('@DATA@',encode(gzip.compress(payload.encode(),compresslevel=5))))


def build(paths,personal=False):
    data=process(*(path.read_bytes() for path in paths),progress=lambda n,msg:print(n,msg))
    dest=BASE/'OD4-private.html'
    dest.write_text(render(data,paths[0].stem,personal),encoding='utf8')
    return dest


if __name__=='__main__':
    import sys
    paths=[BASE/f for f in FILES]
    if len(sys.argv)==4:
        from pathlib import Path
        paths=list(map(Path,sys.argv[1:]))
    elif not all(f.exists() for f in paths):
        from tkinter import Tk, filedialog
        from pathlib import Path
        root=Tk(); root.withdraw()
        paths=[]
        for title,ext in [('پست‌های سازمانی','csv'),('ساختار واحدها','xlsx'),('ابعاد سازمانی','xlsx')]:
            f=filedialog.askopenfilename(title=title,filetypes=[(title,'*.'+ext),('All','*')])
            if not f: sys.exit()
            paths.append(Path(f))
        root.destroy()
    webbrowser.open(build(paths).as_uri())
