import json, math, sys, random, datetime, os
g=json.load(open('build/grid.json'))
weeks=g['weeks']; total=g['total'] or sum(c['count'] for w in weeks for c in w if c)
MONO="ui-monospace,Menlo,Consolas,'DejaVu Sans Mono',monospace"

W,H=880,176
X0,DX=64,13.6
Y0,DY=48,13
NC,NR=53,7
LOOP=84.0          # seconds per full sweep
BACK=float(sys.argv[1]) if len(sys.argv)>1 else 6.0   # seconds before an eaten cell returns
OUT=sys.argv[2] if len(sys.argv)>2 else 'build/assets/pacman.svg'
SEED=int(sys.argv[3]) if len(sys.argv)>3 else 96
CLEAN=('--clean' in sys.argv)   # no maze walls, no ghost house: cells untouched
CHASE=56.0         # lap second at which the red ghost reaches him
GAP=3.2            # seconds it trails by before and after the catch
L0,L1,L2,L3,L4='#263340','#0e4429','#006d32','#26a641','#39d353'
LEV=[L0,L1,L2,L3,L4]
WALL='#1f3a5c'
def lev(l): return LEV[l]

def px(c,r): return X0+c*DX
def py(r): return Y0+r*DY

# ---- a wandering route that visits every cell exactly once -------------------
# start from the plain serpentine, then shuffle it with backbite moves: each move
# reconnects the tail end to a random neighbour and reverses the tail, so the route
# stays a single path through all 371 cells but stops looking like rows.
def wandering(seed):
    rnd=random.Random(seed)
    p=[]
    for r in range(NR):
        cs=list(range(NC)) if r%2==0 else list(range(NC-1,-1,-1))
        p+=[(c,r) for c in cs]
    idx={cell:i for i,cell in enumerate(p)}
    for _ in range(9000):
        c,r=p[-1]
        nbrs=[(c+dx,r+dy) for dx,dy in ((1,0),(-1,0),(0,1),(0,-1))
              if 0<=c+dx<NC and 0<=r+dy<NR]
        nbrs=[n for n in nbrs if n!=p[-2]]
        if not nbrs: continue
        t=rnd.choice(nbrs)
        i=idx[t]
        p[i+1:]=p[i+1:][::-1]
        for j in range(i+1,len(p)): idx[p[j]]=j
    return p

PATHCELLS=wandering(SEED)
NP=len(PATHCELLS)
AT={cell:i for i,cell in enumerate(PATHCELLS)}

pts=[(px(c,r),py(r)) for c,r in PATHCELLS]
PATH='M'+' L'.join('%.1f,%.1f'%(x,y) for x,y in pts)
LEN=sum(math.hypot(pts[i+1][0]-pts[i][0],pts[i+1][1]-pts[i][1]) for i in range(NP-1))

PR=5.9*1.45                      # his body radius in board units
SPEED=LEN/LOOP
LEAD_TOUCH=(PR+4.0)/SPEED/LOOP   # time before his centre arrives that his edge touches a cell

# his position at any moment is set by distance along the route, so the cell times must be
# measured the same way - using the cell's index instead drifts up to a third of a second
CUMF={}
_acc=0.0
for _i in range(NP):
    if _i: _acc+=math.hypot(pts[_i][0]-pts[_i-1][0], pts[_i][1]-pts[_i-1][1])
    CUMF[PATHCELLS[_i]]=_acc/LEN

def eaten(c,r):
    return CUMF[(c,r)]

# ---- maze walls: thin lines through the gaps the route does not use ----------
used_h=set(); used_v=set()
for i in range(NP-1):
    (c1,r1),(c2,r2)=PATHCELLS[i],PATHCELLS[i+1]
    if r1==r2: used_h.add((min(c1,c2),r1))
    else: used_v.add((c1,min(r1,r2)))
walls=[]
for c in range(NC-1):                       # uprights between side-by-side cells
    run=None
    for r in range(NR):
        if (c,r) in used_h:
            if run is not None: walls.append(('v',c,run,r-1)); run=None
        else:
            if run is None: run=r
    if run is not None: walls.append(('v',c,run,NR-1))
for r in range(NR-1):                       # walls between stacked cells
    run=None
    for c in range(NC):
        if (c,r) in used_v:
            if run is not None: walls.append(('h',r,run,c-1)); run=None
        else:
            if run is None: run=c
    if run is not None: walls.append(('h',r,run,NC-1))

o=[]
o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Pac-Man eating the contribution squares: {total:,} contributions on 39 active days">')
o.append(f'<rect width="{W}" height="{H}" rx="10" fill="#0b0f14"/>')
o.append(f'<path d="M0 10a10 10 0 0 1 10-10h{W-20}a10 10 0 0 1 10 10v16H0z" fill="#141b23"/>')
for i,c in enumerate(['#ff5f56','#ffbd2e','#27c93f']):
    o.append(f'<circle cx="{20+i*16}" cy="13" r="4.5" fill="{c}"/>')
o.append(f'<text x="76" y="17" font-family="{MONO}" font-size="10.5" fill="#7d8590">~/EngMohamedelabsy  &gt;  pacman --last-year</text>')
o.append(f'<text x="{W-20}" y="17" text-anchor="end" font-family="{MONO}" font-size="9" fill="#4d5560">synced {datetime.date.today().isoformat()}</text>')

# ---- maze ------------------------------------------------------------------
# keep only runs of 3+ cells, then cut every wall into pieces of at most 3 cells:
# a long run of unused route is not a wall, and a line across the board is what he keeps seeing
walls=[w for w in walls if (w[3]-w[2])>=2]
walls2=[]
for w in walls:
    if w[0]=='v' and (w[3]-w[2])>=3:
        r=w[2]
        while r<=w[3]:
            walls2.append(('v',w[1],r,min(r+1,w[3]))); r+=3
    elif w[0]=='h' and (w[3]-w[2])>=3:
        c=w[2]
        while c<=w[3]:
            walls2.append(('h',w[1],c,min(c+2,w[3]))); c+=3
    else:
        walls2.append(w)
walls=[]          # no walls: he asked for the cells and nothing drawn between them

# ---- ghost house around the cell the route starts from ----------------------
hc,hr=PATHCELLS[0]
nx,nr_=PATHCELLS[1]
door=('right' if nx>hc else 'left' if nx<hc else 'down' if nr_>hr else 'up')
G=2.6   # half the width of the doorway
# (the empty ghost house box is gone: it read as a stray frame in the corner)

# ---- level of a cell, from the contribution grid ----
def lvl_of(c,r):
    wk=weeks[c] if c<len(weeks) else None
    cell=wk[r] if wk and r<len(wk) else None
    return cell['level'] if cell else 0

# ---- power pellets: the brightest day in each window of the lap --------------
# one pellet per eighth of the route, so a power moment happens all the way round
# instead of all at the end. the pellet is the brightest cell in its window; a
# window with no active day at all gets no pellet.
MIN_GAP=12.0          # seconds between two power pellets, so power is never back to back
PWIN=6.0              # how long a pellet keeps the ghosts frightened
POWER=[]; PELLET={}
_bright=sorted([(eaten(c,r)*LOOP,lvl_of(c,r),(c,r)) for (c,r) in AT if lvl_of(c,r)>=3])
print('cells at level 3 or 4: %d, at route times %s'%(len(_bright),[round(t,1) for t,_,_ in _bright]))
_last=-1e9
for _t,_lv,_cell in _bright:
    if _t-_last < MIN_GAP:            # too close to the pellet before it, same streak
        continue
    _t0=_t-LEAD_TOUCH*LOOP
    POWER.append((_t0,_t0+PWIN)); PELLET[_cell]=_lv; _last=_t
    print('pellet: level %d day at %.1f s, cell %s'%(_lv,_t0,_cell))
if len(POWER)>1 and POWER[0][0]+LOOP-POWER[-1][0] < MIN_GAP:   # wrap-around check
    print('dropping the last pellet: it would sit on top of the first one across the loop')
    PELLET.pop(sorted(PELLET, key=lambda c: -(CUMF[c]*LOOP))[0]); POWER.pop()
_t_last=(max(CUMF.values())-LEAD_TOUCH)*LOOP      # the last cell of the route is eaten here
D_LAP=min(_t_last+0.12, LOOP-0.20)                # he dies once a lap, after the last cell
print('death at %.2f s of the lap (last cell eaten at %.2f)'%(D_LAP,_t_last))
POWER.sort()
# no pellet window may run into the death at the end of the lap, or the ghost that catches
# him there would be eaten instead of killing him
POWER=[(a_,min(b_,D_LAP-0.6)) for a_,b_ in POWER if min(b_,D_LAP-0.6)>a_+0.4]
# the first pellet goes on the corner he reaches soonest after ~8 s, so the ghost that lives
# there is close enough to be caught inside the white window
CORNERS0={'ff4d4d':(NC-1,0),'ffb74d':(0,0),'4dd0e1':(0,NR-1),'ff9ff3':(NC-1,NR-1)}
_cands=[(abs(CUMF[c]*LOOP-12.0), c) for c in CUMF]
_early=min(_cands)
PELLET_CELLS=sorted(set(list(PELLET)+[_early[1]]))
print('early pellet cell', _early[1], 'at %.1f s'%(CUMF[_early[1]]*LOOP))


# ---- the game: he runs the route, four ghosts hunt him from their own corners ---------
BASE=14.0
LEAD=-BASE
STEP=0.1
NST=int(round(LOOP/STEP))
CORNERS={'ff4d4d':(NC-1,0),'ffb74d':(0,0),'4dd0e1':(0,NR-1),'ff9ff3':(NC-1,NR-1)}
GS=[('ff4d4d',0.34),('ffb74d',0.28),('4dd0e1',0.38),('ff9ff3',0.25)]
PR_R=8.6                      # ghost radius in board units
TOUCH=PR+PR_R                 # his radius + a ghost's
RAD=24.0
def route_point(f):
    d=f*LEN; acc=0.0
    for i in range(len(pts)-1):
        seg=math.hypot(pts[i+1][0]-pts[i][0],pts[i+1][1]-pts[i][1])
        if acc+seg>=d:
            u=(d-acc)/seg
            return (pts[i][0]+(pts[i+1][0]-pts[i][0])*u, pts[i][1]+(pts[i+1][1]-pts[i][1])*u)
        acc+=seg
    return pts[-1]
# every ghost lives on the route as a fraction; its corner is the route point nearest its cell
def nearest_f(cell):
    tx,ty=px(*cell),py(cell[1])
    return min(((abs(route_point(i/400.0)[0]-tx)+abs(route_point(i/400.0)[1]-ty)), i/400.0) for i in range(400))[1]
LEAVE={'ff4d4d':0.0,'ff9ff3':7.0,'4dd0e1':14.0,'ffb74d':21.0}
gh=[]
for (c,g) in GS:
    cc=CORNERS[c]
    gh.append({'c':c,'g':g,'f':nearest_f(cc),'home':nearest_f(cc),'mode':'home','leave':LEAVE[c]})
his_f=0.0; prog_max=0.0; FIRST={}
runs=[]; run_start=0.0; deaths=[]; events=[]; windows=[]; blink=-1.0
track=[[],[],[],[]]; wtrack=[[],[],[],[]]
pellet_t=[(CUMF[cell]-LEAD_TOUCH, cell) for cell in PELLET_CELLS]
pellet_done=set()
MINS=80.0
for k in range(NST):
    t=k*STEP; m=t%LOOP
    for (pt,cell) in pellet_t:
        if cell not in pellet_done and prog_max>=pt-1e-9:
            pellet_done.add(cell); windows.append((t,t+9.0))

    pw=any(a<=t<=b for a,b in windows)
    if t>=blink:
        his_f=min(1.0,his_f+STEP/LOOP)
        if his_f>prog_max:
            for cell,f in CUMF.items():
                if cell not in FIRST and prog_max<f<=his_f: FIRST[cell]=t
            prog_max=his_f
    for i,g in enumerate(gh):
        if g['mode']=='home':
            g['f']=g['home']
            if t>=g['leave']: g['mode']='hunt'
        elif g['mode']=='back':
            d=(g['home']-g['f'])%1.0
            stepd=min(min(d,1.0-d), 1.8*STEP/LOOP)
            g['f']=(g['f']+(stepd if d<=0.5 else -stepd))%1.0
            if min((g['home']-g['f'])%1.0,(g['f']-g['home'])%1.0)<1e-5: g['f']=g['home']; g['mode']='home'; g['leave']=t+8.0
        else:
            d=(his_f-g['f'])%1.0
            sgn=1.0 if d<=0.5 else -1.0
            sp=(0.55 if pw else 1.45)*STEP/LOOP      # frightened: toward him, head on
            g['f']=(g['f']+sgn*sp)%1.0
            if t>=blink and min((his_f-g['f'])%1.0,(g['f']-his_f)%1.0)*LEN<=RAD:
                if pw:
                    events.append((round(t,2),g['c'],'eaten')); g['mode']='back'
                else:
                    events.append((round(t,2),g['c'],'death')); deaths.append(round(m,2))
                    runs.append((run_start,t)); blink=t+0.5; run_start=t+0.5
                    his_f=0.0
                    for g2 in gh:
                        g2['mode']='back'
                    break
    # separation along the route: push, never skip
    for _ in range(6):
        for i in range(4):
            for j in range(i+1,4):
                d=(gh[j]['f']-gh[i]['f'])%1.0
                near=min(d,1.0-d)*LEN
                if near<MINS:
                    push=(MINS-near)/2.0/LEN
                    if d<=0.5: gh[i]['f']=(gh[i]['f']-push)%1.0; gh[j]['f']=(gh[j]['f']+push)%1.0
                    else:      gh[i]['f']=(gh[i]['f']+push)%1.0; gh[j]['f']=(gh[j]['f']-push)%1.0
    for i in range(4):
        track[i].append(gh[i]['f']); wtrack[i].append(1 if pw else 0)
runs.append((run_start,min(LOOP,NST*STEP)))
for i in range(4):
    while len(track[i])<NST: track[i].append(track[i][-1]); wtrack[i].append(wtrack[i][-1])
print('RUNS:',[(round(a,1),round(b,1)) for a,b in runs])
print('DEATHS per lap:',[round(d,1) for d in deaths[:12]],'... total',len(deaths))
print('EVENTS:',[(e[0],e[2]) for e in events[:12]])
print('COVERAGE: %d of %d cells'%(len(FIRST),len(CUMF)))
# census: overlaps between him and each ghost at every step
ov=[]
for k in range(min(NST,len(track[0]))):
    t=k*STEP; f=0.0
    for (a,b) in runs:
        if a<=t<=b: f=min(1.0,(t-a)/LOOP); break
    for i,g in enumerate(gh):
        d=(track[i][k]-f)%1.0; d=min(d,1.0-d)*LEN
        if d<=RAD: ov.append((round(t,1),GS[i][0]))
runs_ov=[]
for t,c in ov:
    if not runs_ov or c!=runs_ov[-1][1] or t-runs_ov[-1][0]>0.6: runs_ov.append((t,c))
print('OVERLAP RUNS:',runs_ov[:14])

# ---- emission ------------------------------------------------------------------------
o.append('<g>')
for r in range(NR):
    for c in range(NC):
        wk=weeks[c] if c<len(weeks) else None
        cell=wk[r] if wk and r<len(wk) else None
        lvl=cell['level'] if cell else 0
        t=FIRST.get((c,r))
        if t is None:
            o.append(f'<rect x="{px(c,r)-4:.1f}" y="{py(r)-4:.1f}" width="8" height="8" rx="1.7" fill="{lev(lvl)}"/>'); continue
        k1=min(max(t/LOOP,0.0006),0.9990); k2=min(k1+0.0004,0.9992)
        k3=min(max(k1+BACK/LOOP,k2+0.001),0.9985); k4=min(k3+0.0004,0.9995)
        an=(f'<animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD}s" '
            f'values="1;1;0;0;1;1" keyTimes="0;{k1:.4f};{k2:.4f};{k3:.4f};{k4:.4f};1"/>')
        o.append(f'<rect x="{px(c,r)-4:.1f}" y="{py(r)-4:.1f}" width="8" height="8" rx="1.7" fill="{lev(lvl)}">{an}</rect>')
o.append('</g>')
o.append(f'<path id="run" d="{PATH}" fill="none" stroke="none"/>')
_cum=[0.0]
for _i in range(len(pts)-1):
    _cum.append(_cum[-1]+math.hypot(pts[_i+1][0]-pts[_i][0],pts[_i+1][1]-pts[_i][1]))
_ang=[round(math.degrees(math.atan2(pts[_i+1][1]-pts[_i][1],pts[_i+1][0]-pts[_i][0]))) for _i in range(len(pts)-1)]
_rk=[0.0]; _rv=['%d'%_ang[0]]
for _i in range(1,len(_ang)):
    if _ang[_i]!=_ang[_i-1]:
        _rk.append(min(_cum[_i]/LEN,0.9995)); _rv.append('%d'%_ang[_i])
if _rk[-1]<0.9999: _rk.append(1.0); _rv.append('%d'%_ang[-1])
MOUTH_OPEN='M0,0 L3.63,-4.65 A5.9,5.9 0 1 0 3.63,4.65 Z'
MOUTH_SHUT='M0,0 L5.9,-0.05 A5.9,5.9 0 1 0 5.9,0.05 Z'
for (a,b) in runs:
    if b-a<0.3: continue
    o.append('<g opacity="0">')
    o.append(f'<animateMotion dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD+a:.2f}s"><mpath href="#run"/></animateMotion>')
    o.append(f'<animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD+a:.2f}s" calcMode="discrete" keyTimes="0;{(b-a)/LOOP:.5f}" values="1;0"/>')
    o.append(f'<g><animateTransform attributeName="transform" type="rotate" calcMode="discrete" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD+a:.2f}s" keyTimes="{";".join("%.5f"%v for v in _rk)}" values="{";".join(_rv)}"/>')
    o.append('<g transform="scale(1.45)">')
    o.append(f'<path d="{MOUTH_OPEN}" fill="#ffd93b"><animate attributeName="d" dur="0.32s" repeatCount="indefinite" values="{MOUTH_OPEN};{MOUTH_SHUT};{MOUTH_OPEN}" keyTimes="0;0.5;1"/></path>')
    o.append('</g></g></g>')
GHOST='M-6,6 L-6,0 A6,6 0 0 1 6,0 L6,6 L4.0,4.2 L2.0,6 L0,4.2 L-2.0,6 L-4.0,4.2 Z'
for i,g in enumerate(GS):
    tr=track[i]
    kts=';'.join('%.5f'%(k/(len(tr)-1)) for k in range(len(tr)))
    kps=';'.join('%.5f'%v for v in tr)
    o.append('<g>')
    o.append(f'<animateMotion dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD}s" calcMode="linear" keyTimes="{kts}" keyPoints="{kps}"><mpath href="#run"/></animateMotion>')
    wk=[0.0]; wv=['#%s'%g[0]]
    for k in range(1,len(tr)):
        if wtrack[i][k]!=wtrack[i][k-1]:
            wk.append(k/(len(tr)-1)); wv.append('#f4f7ff' if wtrack[i][k] else '#%s'%g[0])
    if wk[-1]<0.9999: wk.append(1.0); wv.append(wv[-1])
    o.append('<g transform="scale(1.52)">')
    o.append(f'<path d="{GHOST}" fill="#{g[0]}"><animate attributeName="fill" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD}s" calcMode="discrete" keyTimes="{";".join("%.5f"%v for v in wk)}" values="{";".join(wv)}"/></path>')
    o.append('<circle cx="2.1" cy="-1.6" r="1.9" fill="#fff"/><circle cx="2.7" cy="-1.6" r="0.95" fill="#0b0f14"/>')
    o.append('<circle cx="-1.1" cy="-1.6" r="1.9" fill="#fff"/><circle cx="-0.5" cy="-1.6" r="0.95" fill="#0b0f14"/>')
    o.append('</g></g>')
ACTIVE=sum(1 for w in weeks for c in w if c and c['level']>0)
o.append(f'<text x="{X0}" y="{H-28}" font-family="{MONO}" font-size="12" fill="#39d353">{total:,} contributions on {ACTIVE} active days</text>')
o.append('</svg>')
svg='\n'.join(o)
if CLEAN:
    import re
    svg=re.sub(r'<g stroke="%s"[^>]*>.*?</g>\n?'%WALL,'',svg,flags=re.S)
os.makedirs(os.path.dirname(OUT) or '.',exist_ok=True)
open(OUT,'w').write(svg)
print('DISTANCE TO HIM, every 0.5 s across the first lap (board units; 20 = contact)')
for gi,(colour,off0,g,side0) in enumerate(GS):
    row=[]
    for k in range(0, int(LOOP*2), 1):
        pass
    # recompute from the recorded track: prog is the ghost's route fraction per step
    prog=ghost_prog[gi]
    step=2.0/ (len(prog)-1) * LOOP      # seconds per sample
    out=[]
    t=0.0; idx=0
    while t<LOOP and idx<len(prog):
        idx=int(t/ (2*LOOP) * (len(prog)-1))
        gf=prog[idx]; hf=(t/LOOP)%1.0
        d=abs(gf-hf); d=min(d,1-d)*LEN
        out.append((t,round(d)))
        t+=0.5
    print('  %s: %s'%(colour,' '.join('%d'%d for _,d in out)))
print('CONTACTS (animation s, colour, what):')
for c in contacts[:20]: print('  ',c)
print('Pac-Man deaths at (loop s):',pac_deaths)
print('pacman', W, H, 'cells', NP, 'route len', round(LEN), 'walls', len(walls), 'house door', door)
