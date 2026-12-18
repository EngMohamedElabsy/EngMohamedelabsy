import re
import json, random
import os as _os; _os.makedirs('build/assets',exist_ok=True)
g=json.load(open('build/grid.json'))
weeks=g['weeks']; total=g['total'] or 9098
random.seed(7)
L0,L1,L2,L3,L4='#161b22','#0e4429','#006d32','#26a641','#39d353'
def lev(l): return [L0,L1,L2,L3,L4][l]
MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
GLY='01{}[]=+*/;:$#01'

# ---------- C1: terminal window, rain behind the grid, typed total ----------
W,H=880,196; X0,Y0,C,G=44,54,11,3; ST=C+G
TY=Y0+7*ST+22
p=[]
p.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Mohamed Elabsy contributions in the last year: {total:,}">')
p.append(f'<rect width="{W}" height="{H}" rx="10" fill="#0b0f14"/>')
p.append(f'<path d="M0 10a10 10 0 0 1 10-10h{W-20}a10 10 0 0 1 10 10v16H0z" fill="#141b23"/>')
for i,c in enumerate(['#ff5f56','#ffbd2e','#27c93f']):
    p.append(f'<circle cx="{20+i*16}" cy="13" r="4.5" fill="{c}"/>')
p.append(f'<text x="{W-20}" y="17" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,\'DejaVu Sans Mono\',monospace" font-size="9" fill="#4d5560">synced 2026-12-17</text>')
p.append('<text x="76" y="17" font-family="ui-monospace,Menlo,Consolas,\'DejaVu Sans Mono\',monospace" font-size="10.5" fill="#7d8590">~/EngMohamedelabsy  &gt;  contributions --last-year</text>')
# rain, clipped so it never crosses the stats line
p.append(f'<clipPath id="rain1"><rect x="0" y="0" width="{W}" height="{TY-16}"/></clipPath>')
p.append('<g clip-path="url(#rain1)">')
for cx in range(X0-4, X0+53*ST, 17):
    o=round(random.uniform(.07,.17),3); n=13
    ys=[round(random.uniform(-40,120),1) for _ in range(n)]
    dur=round(random.uniform(7,13),1); beg=round(-random.uniform(0,12),1)
    p.append(f'<g opacity="{o}"><g><animateTransform attributeName="transform" type="translate" values="0 -240; 0 240" dur="{dur}s" begin="{beg}s" repeatCount="indefinite"/>')
    for k in range(n):
        ch=random.choice(GLY)
        p.append(f'<text x="{cx}" y="{round(ys[k]+k*13,1)}" font-family="ui-monospace,Menlo,Consolas,\'DejaVu Sans Mono\',monospace" font-size="10" fill="#39d353">{ch}</text>')
    p.append('</g></g>')
p.append('</g>')
# month labels + cells
last=None
for i,w in enumerate(weeks):
    d=w[0]['date'] if w[0] else None
    if d:
        m=int(d[5:7])
        if m!=last:
            p.append(f'<text x="{X0+i*ST}" y="{Y0-8}" font-family="ui-monospace,Menlo,Consolas,\'DejaVu Sans Mono\',monospace" font-size="9" fill="#7d8590">{MON[m-1]}</text>')
            last=m
    for r,cell in enumerate(w):
        if not cell: continue
        p.append(f'<rect x="{X0+i*ST}" y="{Y0+r*ST}" width="{C}" height="{C}" rx="2" fill="{lev(cell["level"])}"/>')
for r,lab in ((1,'Mon'),(3,'Wed'),(5,'Fri')):
    p.append(f'<text x="{X0-8}" y="{Y0+r*ST+9}" text-anchor="end" font-family="ui-monospace,Menlo,Consolas,\'DejaVu Sans Mono\',monospace" font-size="9" fill="#7d8590">{lab}</text>')
ty=TY
p.append('<clipPath id="t1"><rect x="40" y="%d" width="360" height="20"><animate attributeName="width" from="0" to="360" dur="1.6s" begin="0.3s" fill="freeze"/></rect></clipPath>'%(ty-13))
ACTIVE=sum(1 for w in weeks for c in w if c and c['level']>0)
p.append(f'<g clip-path="url(#t1)"><text x="44" y="{ty}" font-family="ui-monospace,Menlo,Consolas,\'DejaVu Sans Mono\',monospace" font-size="12" fill="#39d353">{total:,} contributions on {ACTIVE} active days</text></g>')
lx=W-44-152
p.append(f'<text x="{lx}" y="{ty}" font-family="ui-monospace,Menlo,Consolas,\'DejaVu Sans Mono\',monospace" font-size="9" fill="#7d8590">Less</text>')
for k in range(5):
    p.append(f'<rect x="{lx+30+k*13}" y="{ty-8}" width="10" height="10" rx="2" fill="{lev(k)}"/>')
p.append(f'<text x="{lx+30+5*13+4}" y="{ty}" font-family="ui-monospace,Menlo,Consolas,\'DejaVu Sans Mono\',monospace" font-size="9" fill="#7d8590">More</text>')
p.append('</svg>')
open('build/assets/curtain-top.svg','w').write('\n'.join(p))

# ---------- C2: a curtain of falling squares, no labels, transparent on the page ----------
W2,H2=880,150; C2,P2=13,16
q=[]
q.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W2}" height="{H2}" viewBox="0 0 {W2} {H2}" role="img" aria-label="Falling contribution squares">')
q.append('<linearGradient id="fade2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.85"/><stop offset="0.55" stop-color="#fff" stop-opacity="0.7"/><stop offset="1" stop-color="#000" stop-opacity="0"/></linearGradient>')
q.append(f'<mask id="m2"><rect x="0" y="0" width="{W2}" height="{H2}" fill="url(#fade2)"/></mask>')
q.append('<g mask="url(#m2)">')
def col(x,n,dur,beg,head,trail,go,span):
    out=[f'<g opacity="{go}"><g><animateTransform attributeName="transform" type="translate" values="0 -{span}; 0 {span}" dur="{dur}s" begin="{beg}s" repeatCount="indefinite"/>']
    for k in range(n):
        fill=head if k==0 else trail[k]
        op=1.0 if k==0 else round(max(.1,1-k*0.19),2)
        out.append(f'<rect x="{x}" y="{-k*P2}" width="{C2}" height="{C2}" rx="2" fill="{fill}" opacity="{op}"/>')
    out.append('</g></g>')
    return out
TR=['#39d353','#26a641','#006d32','#0e4429','#0a2f1c','#082416','#07200f','#061a0c','#05150a']
COLS=int((W2-24)//P2)+1
for c in range(COLS):
    x=10+c*P2
    n=random.choice([5,6,6,7,8]); span=H2+40
    q+=col(x,n,round(random.uniform(3.0,6.4),1),round(-random.uniform(0,7),1),
           random.choice(['#39d353','#39d353','#26a641']),TR[:n],round(random.uniform(.7,.95),2),span)
    if random.random()<0.75:
        q+=col(x+8,random.choice([3,4,5]),round(random.uniform(4.5,8.5),1),round(-random.uniform(0,9),1),
               '#26a641',TR[:5],round(random.uniform(.2,.42),2),span)
q.append('</g>')
q.append('</svg>')
open('build/assets/curtain-bottom.svg','w').write('\n'.join(q))
print('wrote both svgs')

# ---------- numbers panel: stats, language bars, complete tool chips ----------
def load_icon(slug):
    txt=open(f'build/icons/{slug}.svg').read()
    svgfill=re.search(r'<svg[^>]*fill="(#[0-9A-Fa-f]{3,6})"',txt)
    base=svgfill.group(1) if svgfill else '#e6edf3'
    out=[]
    for m in re.finditer(r'<path\b([^>]*)>',txt):
        attrs=m.group(1)
        d=re.search(r'\bd="([^"]+)"',attrs)
        if not d: continue
        f=re.search(r'fill="(#[0-9A-Fa-f]{3,6})"',attrs)
        out.append((d.group(1), f.group(1) if f else base))
    vb=re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"',txt)
    v=float(vb.group(1)) if vb else 24.0
    return out, v
def _lum(h):
    r_,g_,b_=[int(h[k:k+2],16)/255 for k in (1,3,5)]
    f=lambda c: c/12.92 if c<=0.03928 else ((c+0.055)/1.055)**2.4
    return 0.2126*f(r_)+0.7152*f(g_)+0.0722*f(b_)
def bright(hexc, minratio=2.0, bg='#111820'):
    """Keep the brand's own colour. Lift it toward white only when it would
    vanish against the chip background, and only as far as it has to go."""
    hexc=hexc.strip()
    if len(hexc)==4: hexc='#'+''.join(c*2 for c in hexc[1:])
    lb=_lum(bg)
    if (_lum(hexc)+0.05)/(lb+0.05)>=minratio: return hexc
    r_,g_,b_=int(hexc[1:3],16),int(hexc[3:5],16),int(hexc[5:7],16)
    for k in range(5,90,5):
        f=k/100.0
        c='#%02x%02x%02x'%(int(r_+(255-r_)*f),int(g_+(255-g_)*f),int(b_+(255-b_)*f))
        if (_lum(c)+0.05)/(lb+0.05)>=minratio: return c
    return '#e6edf3'
import json as _json
_lg=_json.load(open('build/langs.json'))
_tot=_lg['total']
LANGS=[]
_slug={'JavaScript':'javascript','HTML':'html5','CSS':'css','Jupyter Notebook':'jupyter','Python':'python'}
for name,b in _lg['langs']:
    if name not in _slug: continue
    lab={'Jupyter Notebook':'Jupyter','TSQL':'T-SQL'}.get(name,name)
    LANGS.append((_slug.get(name),lab,round(100.0*b/_tot,2)))
LANGS.append(('java','Java','19 files'))
# GitHub's own language colours, from github-linguist/linguist lib/linguist/languages.yml (fetched 17 Dec 2026).
# Two are lifted along their own hue where the published value fails 4.5:1 on this background:
#   CSS  #663399 -> #9865cc   (published value measured 2.25:1)
#   Python #3572A5 -> #3c81bb (published value measured 3.70:1)
LC={'JavaScript':'#f1e05a','HTML':'#e34c26','CSS':'#9865cc','Jupyter':'#DA5B0B',
    'Python':'#3c81bb','T-SQL':'#e38c00','Java':'#b07219'}
# ---- the stack, grouped, every entry traceable to one of his repos ----------
TOOLS=[('git','Git'),('githubactions','GitHub Actions'),('docker','Docker'),('playwright','Playwright'),
       ('streamlit','Streamlit'),('customtkinter','customtkinter'),('init:G','Pygame'),('Pillow','Pillow'),('init:P','python-chess')]
ML=[('scikitlearn','scikit-learn'),('XGBoost','XGBoost'),('init:S','SMOTE'),('pandas','pandas'),('numpy','NumPy'),
    ('init:M','Matplotlib'),('init:N','Seaborn'),('init:J','joblib')]
FRONT=[('html5','HTML'),('css','CSS'),('javascript','JavaScript')]
BACK=[('nodedotjs','Node.js'),('express','Express'),('mysql','MySQL'),('mongodb','MongoDB'),('init:A','REST API'),
      ('java','Java Swing'),('init:D','JDBC'),('microsoftsqlserver','SQL Server')]
# every item carries its own real mark: a brand icon from simple-icons, or the project's own logo file
# (file, width at 16px tall) - every one of these sits beside its name in the chip
MARKS={'XGBoost':('build/marks/mark-xgb-sq.png',16),
       'Pillow':('build/marks/mark-pillow.png',14),'customtkinter':('build/marks/mark-ctk.png',16),
       'Python':('build/marks/mark-python.png',16)}   # official two-tone mark, never tinted
import base64
def markuri(label):
    path,w=MARKS[label]
    b=base64.b64encode(open(path,'rb').read()).decode()
    return 'data:image/png;base64,'+b, w
MONOF="ui-monospace,Menlo,Consolas,'DejaVu Sans Mono',monospace"
W3=620
SHORT={'Pull requests':'PULL REQS','Repositories':'REPOS'}
_st=_json.load(open('build/stats.json'))
stats=[('Commits','{:,}'.format(_st['commits'])),('Pull requests','{:,}'.format(_st['prs'])),
       ('Issues','{:,}'.format(_st['issues'])),('Repositories','{}'.format(_st['repos']))]
SEC=[('LANGUAGES','bars',LANGS),
     ('MACHINE LEARNING AND DATA','chips',ML),
     ('FRONT END','chips',FRONT),
     ('BACK END','chips',BACK),
     ('TOOLS AND DEVOPS','chips',TOOLS)]
CH_H,CH_GAP=38,10
ADV=12.6
MS=30            # mark size in a chip
PAD=13
def chipw(label):
    if label in MARKS: iw=round(MARKS[label][1]*MS/16.0,2); return PAD+iw+8+len(label)*ADV+PAD
    if _has_mark(label): return PAD+MS+8+len(label)*ADV+PAD
    return PAD+len(label)*ADV+PAD
def _slugof(label):
    for slug,lab in TOOLS+ML+FRONT+BACK:
        if lab==label: return slug
    return None
def _has_mark(label):
    if label in MARKS: return True
    return True
def icon(slug,label,cx,cy,size=MS):
    out=[]
    if label in MARKS:
        uri,w0=markuri(label)
        w=round(w0*size/16.0,2)
        out.append(f'<image x="{round(cx,2)}" y="{round(cy,2)}" width="{w}" height="{size}" href="{uri}"/>')
    elif slug and slug.startswith('init:'):
        t=slug[5:]
        out.append(f'<rect x="{round(cx,2)}" y="{round(cy,2)}" width="{size}" height="{size}" rx="{round(size*0.24,2)}" fill="#1b2530" stroke="#2b3a4a" stroke-width="1"/>')
        fs=round(size*(0.72 if len(t)<=1 else 0.50),2)
        out.append(f'<text x="{round(cx+size/2,2)}" y="{round(cy+size/2+fs*0.36,2)}" text-anchor="middle" font-family="{MONOF}" font-size="{fs}" fill="#c9d1d9">{t}</text>')
    elif slug:
        paths,vb=load_icon(slug)
        k=size/vb
        out.append(f'<g transform="translate({round(cx,2)},{round(cy,2)}) scale({round(k,4)})">')
        for d,fl in paths: out.append(f'<path d="{d}" fill="{bright(fl)}"/>')
        out.append('</g>')
    return out
BARP=62.0          # row pitch in the languages block
IBAR=30            # mark size there
F_LAB=21.0; F_PCT=21.0; H_BAR=14
PCTX=594.0; BARX=26.0; BARW=568.0
y=104.0; plan=[]
for cap,kind,items in SEC:
    y+=46
    if kind=='bars':
        plan.append((cap,kind,items,y-10,y))
        y+=len(items)*BARP+22
    else:
        flat=[(it,chipw(it[1])) for it in items]
        rows=[]; cur=[]; x=26.0
        for it,w in flat:
            if x+w>W3-26 and cur:
                rows.append(cur); cur=[]; x=26.0
            cur.append((it,w)); x+=w+CH_GAP
        if cur: rows.append(cur)
        planrows=[]
        for r in rows:
            x=26.0; row=[]
            for it,w in r:
                row.append((it,x,w)); x+=w+CH_GAP
            planrows.append(row)
        plan.append((cap,kind,planrows,y-10,y))
        y+=len(planrows)*CH_H+(len(planrows)-1)*CH_GAP+2
H3=int(y+18)
o=[]
o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W3}" height="{H3}" viewBox="0 0 {W3} {H3}" role="img" aria-label="{_st["commits"]:,} commits, {_st["prs"]:,} pull requests, {_st["issues"]:,} issues, {_st["repos"]} repositories; languages by share of code, then the machine learning and data, front end, back end, tools and devops in the public repos">')
o.append('<style>'
         '@media (prefers-reduced-motion: no-preference){'
         '.bar{animation:barfill 1.1s cubic-bezier(.25,.8,.25,1) both}'
         '@keyframes barfill{from{width:0px}}'
         '}'
         '</style>')
o.append(f'<rect width="{W3}" height="{H3}" rx="10" fill="#0b0f14"/>')
for i,(lab,val) in enumerate(stats):
    x=26+i*142
    o.append(f'<text x="{x}" y="60" font-family="{MONOF}" font-size="30" fill="#e6edf3">{val}</text>')
    o.append(f'<text x="{x}" y="84" font-family="{MONOF}" font-size="19" letter-spacing="1.0" fill="#8b949e">{SHORT.get(lab,lab).upper()}</text>')
o.append(f'<rect x="26" y="100" width="{W3-52}" height="1" fill="#1c242e"/>')
mx=max(p for _,_,p in LANGS if not isinstance(p,str))
for cap,kind,items,capy,cy in plan:
    o.append(f'<text x="26" y="{capy}" font-family="{MONOF}" font-size="19" letter-spacing="1.2" fill="#7c8590">{cap}</text>')
    if kind=='bars':
        # the whole split at a glance, in the same colours as the rows below
        sx=26.0; SW=W3-52.0
        o.append(f'<rect x="26" y="{cy-6}" width="{SW}" height="14" rx="7" fill="#161b22"/>')
        for slug,label,pct in items:
            if isinstance(pct,str): continue
            w=SW*pct/100.0
            o.append(f'<rect x="{sx:.1f}" y="{cy-6}" width="{max(1.5,w):.1f}" height="14" fill="{LC.get(label,"#39d353")}"/>')
            sx+=w
        cy+=24; capy+=24
        for k,(slug,label,pct) in enumerate(items):
            by=cy+k*BARP+26
            o+=icon(slug,label,26,by-IBAR/2+2,IBAR)
            o.append(f'<text x="70" y="{by+6}" font-family="{MONOF}" font-size="{F_LAB}" fill="#c9d1d9">{label}</text>')
            if isinstance(pct,str):
                o.append(f'<text x="{W3-26}" y="{by+6}" text-anchor="end" font-family="{MONOF}" font-size="{F_PCT}" fill="#8b949e">{pct}</text>')
            else:
                o.append(f'<text x="{W3-26}" y="{by+6}" text-anchor="end" font-family="{MONOF}" font-size="{F_PCT}" fill="#8b949e">{pct:.2f}%</text>')
                o.append(f'<rect x="26" y="{by+16}" width="{W3-52}" height="{H_BAR}" rx="{H_BAR/2}" fill="#161b22"/>')
                fw=max(2.0,(W3-52)*pct/100.0)
                o.append(f'<rect class="bar" x="26" y="{by+16}" width="{round(fw,1)}" height="{H_BAR}" rx="{H_BAR/2}" fill="{LC.get(label,"#39d353")}" style="animation-delay:{k*90}ms"/>')
    else:
        for ri,row in enumerate(items):
            for (slug,label),cx,w in row:
                cyy=cy+ri*(CH_H+CH_GAP)
                o.append(f'<rect x="{round(cx,1)}" y="{round(cyy,1)}" width="{round(w,1)}" height="{CH_H}" rx="9" fill="#111820" stroke="#1f2a35" stroke-width="1"/>')
                tx=cx+PAD
                if _has_mark(label):
                    o+=icon(slug,label,cx+PAD,cyy+(CH_H-MS)/2,MS)
                    iw=round(MARKS[label][1]*MS/16.0,2) if label in MARKS else MS
                    tx=cx+PAD+iw+8
                o.append(f'<text x="{round(tx,1)}" y="{round(cyy+CH_H/2+5,1)}" font-family="{MONOF}" font-size="21" fill="#c9d1d9">{label}</text>')
o.append('</svg>')
open('build/assets/numbers.svg','w').write('\n'.join(o))
print('panel', W3, H3)
