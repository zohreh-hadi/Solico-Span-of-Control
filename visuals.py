"""Lightweight, responsive HTML charts. No client-side plotting libraries."""
from html import escape
import pandas as pd
from engine import P, E, LEVEL, TITLE, NAME, BLUE, TEAL, GOLD, RED, GRAY, digits, num, ratio


def safe(x):
    return '—' if pd.isna(x) else escape(str(x))


def mast(title,subtitle):
    return f'<div class="mast"><div><div class="eyebrow">توسعه سازمانی &nbsp; / &nbsp; گروه سولیکو</div><strong>{safe(title)}</strong><small>{safe(subtitle)}</small></div><div class="brand">SOLICO<span>PEOPLE ANALYTICS</span></div></div>'


def cards(items):
    body=''.join(f'<div class="metric" style="--tone:{color}"><div class="label">{label}</div><b>{val}</b><div class="muted">{note}</div></div>' for label,val,note,color in items)
    return f'<div class="metrics">{body}</div>'


def dot(c):
    return f'<i class="dot" style="background:{c}"></i>'


def ring(title,items,center,caption):
    total=sum(n for _,n,_ in items)
    stops=[]; lines=[]; start=0
    for name,n,color in items:
        end=start+(n*100/total if total else 0)
        stops.append(f'{color} {start}% {end}%'); start=end
        lines.append(f'<div class="line"><div>{dot(color)}{safe(name)}</div><div><b>{num(n)}</b><em>{ratio(n,total)}</em></div></div>')
    grad='conic-gradient('+','.join(stops)+')' if total else '#ebf1f8'
    return f'<div class="panel"><div class="ptitle">{title}</div><div class="ringwrap"><div class="ring" style="background:{grad}"><div class="core"><b>{center}</b><div class="muted">{caption}</div></div></div></div>{"".join(lines)}</div>'


def hist(u):
    names=['0','1','2','3–4','5–7','8–10','11–15','16+']
    def counts(k):
        v=u[k].dropna().astype(int)
        return pd.cut(v,[-1,0,1,2,4,7,10,15,float('inf')],labels=False).value_counts().reindex(range(8),fill_value=0).tolist()
    a,b=counts('job'),counts('emp'); peak=max(1,max(a+b)); bins=[]
    for name,n,m in zip(names,a,b):
        tip=f'حیطه {digits(name)} | پستی: {num(n)} واحد، پرسنلی: {num(m)} واحد'
        bars=''.join(f'<div class="bar" style="height:{v*85/peak}%;background:{c}"><span>{num(v) if 0<v<1000 else ""}</span></div>' for v,c in [(n,BLUE),(m,TEAL)])
        bins.append(f'<div class="bin" title="{tip}">{bars}<small>{digits(name)}</small></div>')
    return f'<div class="panel"><div class="ptitle">توزیع واحدها بر اساس حیطه نظارت</div><div class="legend"><span>{dot(BLUE)}پستی</span><span>{dot(TEAL)}پرسنلی</span></div><div class="hist">{"".join(bins)}</div><div class="muted">محور افقی: تعداد گزارش‌دهندگان مستقیم · محور عمودی: تعداد واحدها<br>فاقد رئیس پستی: {num(len(u)-sum(a))} واحد · فاقد رئیس شاغل: {num(len(u)-sum(b))} واحد</div></div>'


def ranks(u):
    vals=u['job_'+LEVEL].value_counts(); total=vals.sum(); body=''
    for label,n in vals.items():
        body+=f'<div class="line"><span>{safe(label)}</span><span>{num(n)} <em>{ratio(n,total)}</em></span></div><div class="track"><div style="width:{100*n/total}%;background:{BLUE}"></div></div>'
    return '<div class="panel"><div class="ptitle">ردهٔ پست‌های فرماندهی</div>'+(body or '<div class="muted">پست فرماندهی یافت نشد.</div>')+'</div>'


def headcard(row):
    fields=[]
    for k,label in [('job','پست فرمانده'),('emp','رئیس شاغل')]:
        if pd.isna(row[k]):
            fields.extend([(label,'انتخاب نشده'),('حیطه نظارت','قابل محاسبه نیست')]); continue
        why='پرچم ریاست (X)' if row[k+'_flag'] else 'بالاترین رده'
        if row[k+'_tie']: why+=' · رفع تساوی'
        title=(safe(row[k+'_'+TITLE])+' · '+safe(row[k+'_'+LEVEL])+' · '+safe(row[k+'_person'])) if k=='job' else (safe(row[k+'_person'])+' · '+safe(row[k+'_'+E]))
        fields.extend([(label,title),('حیطه: '+num(row[k]),why)])
    fields.extend([('پست‌های خود واحد',num(row.total)),('شاغلان خود واحد',num(row.people))])
    grid=''.join(f'<div><b>{label}</b>{value}</div>' for label,value in fields)
    return f'<div class="panel"><div class="ptitle">{safe(row[NAME])}</div><div class="muted">کد واحد: {row.name}</div><div class="meta">{grid}</div></div>'


def pair(a,b):
    return f'<div class="panels">{a}{b}</div>'


def overview(u,people):
    def med(k):
        v=u.loc[u[k].gt(0),k]
        return digits(f'{v.median():.1f}') if len(v) else '—'
    total,filled,vacant=(int(u[c].sum()) for c in ['total','filled','vacant'])
    jp=u.job.count(); ep=u['emp_'+E].nunique()
    summary=cards([('کل پست‌ها',num(total),f'{num(len(u))} واحد · {num(vacant)} بلاتصدی',BLUE),('شاغلان فعال',num(people),f'{num(ep)} رئیس شاغل · {ratio(ep,people)} از نفرات',TEAL),('پست‌های فرماندهی',num(jp),f'{ratio(jp,total)} از کل پست‌ها',GOLD),('میانه حیطه پستی',med('job'),f'پرسنلی: {med("emp")} · فقط حیطه‌های مثبت','#8061D9')])
    occupancy=ring('وضعیت تصدی پست‌ها',[('دارای شاغل',filled,TEAL),('بلاتصدی',vacant,GOLD),('نامشخص',total-filled-vacant,GRAY)],ratio(filled,total),'نرخ تصدی')
    return summary,pair(hist(u),occupancy)
