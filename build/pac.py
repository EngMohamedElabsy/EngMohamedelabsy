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
POWER.sort()
PELLET_CELLS=sorted(PELLET)

# ---- the pellets: one per day cell, coloured by that day's contribution level ----
BASE=14.0
LEAD=-BASE
back=BACK/LOOP
o.append('<g>')
for r in range(NR):
    for c in range(NC):
        wk=weeks[c] if c<len(weeks) else None
        cell=wk[r] if wk and r<len(wk) else None
        lvl=cell['level'] if cell else 0
        t=eaten(c,r)-LEAD_TOUCH
        # keyTimes must end at exactly 1 or Chrome drops the whole animation
        k1=min(max(t,0.0006),0.9990)
        k2=min(k1+0.0004,0.9992)
        k3=min(max(k1+back,k2+0.001),0.9985)
        k4=min(k3+0.0004,0.9995)
        an=(f'<animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD}s" '
            f'values="1;1;0;0;1;1" keyTimes="0;{k1:.4f};{k2:.4f};{k3:.4f};{k4:.4f};1"/>')
        o.append(f'<rect x="{px(c,r)-4:.1f}" y="{py(r)-4:.1f}" width="8" height="8" rx="1.7" fill="{lev(lvl)}">{an}</rect>')
o.append('</g>')

# ---- Pac-Man: path, facing, and a flash at every contact --------------------
o.append(f'<path id="run" d="{PATH}" fill="none" stroke="none"/>')

def eaten(c,r): return CUMF[(c,r)]
def powered(t):
    for a,b in POWER:
        if a<=t<=b: return True
    return False

STEP=0.25
N=int(round(LOOP/STEP))
KTS=[i/float(N) for i in range(N+1)]
RAD=20.0   # 17.1 of geometry plus about 3 units of visual slack at the size he sees it
def contact(g,k): return abs(g-k)*LEN<=RAD

GH=[('ff4d4d',[26.0,58.0],1.00,0.045),
    ('ff9ff3',[12.0,40.0,70.0],0.98,0.070),
    ('4dd0e1',[20.0,48.0,78.0],1.01,0.095),
    ('ffb74d',[34.0,64.0],0.99,0.120)]
# each ghost holds an offset along the route: negative = behind him, positive = ahead.
# the offset closes to zero at its scheduled contact times, then opens again.
# ---- the four ghosts: a steady pace, a little under his ---------------------
# each ghost runs the route at a constant fraction of his speed, so the gap closes
# at a steady rate instead of in bursts. it is caught when the gap reaches zero and
# then reappears ahead of him. white and frightened it runs at 0.55 of his pace.
GS=[('ff4d4d',0.020,0.78),
    ('ff9ff3',0.040,0.78),
    ('4dd0e1',0.060,0.78),
    ('ffb74d',0.080,0.78)]
AHEAD_FLASH=0.090               # where a ghost reappears after touching him
AHEAD_KILL=0.13                 # fallback only: the region rule below normally decides
# ---- where an eaten ghost comes back ----------------------------------------
# not a fixed distance along the route: a point in a different part of the board
# from where it was eaten, and ahead of him so it can be met again.
_frac=[CUMF[c] for c in PATHCELLS]
def pos_at(f):
    f%=1.0
    i=0
    while i+1<len(_frac) and _frac[i+1]<=f: i+=1
    return pts[i]
def respawn_offset(t_now, rnd):
    here=pos_at(t_now)
    best=None; bestd=-1.0
    for _ in range(500):
        f=rnd.random()
        rel=(f-t_now)%1.0
        if rel<0.02 or rel>0.55: continue
        p=pos_at(f)
        d=math.hypot(p[0]-here[0], p[1]-here[1])
        if d>300.0: return rel
        if d>bestd: bestd=d; best=rel
    return best if best is not None else AHEAD_KILL
EATEN_PAUSE=0.30                # seconds a caught ghost stays off the board
def window_end(tt):
    for a_,b_ in POWER:
        if a_<=tt<=b_: return b_
    return -1.0
rnd=random.Random(SEED+11); kill_respawns=[]
ghost_prog=[]; ghost_white=[]; ghost_hide=[]; flash_times=[]; kill_times=[]; contact_log=[]
for colour,off0,f in GS:
    off=off0; prog=[]; white=[]; hide=[]; eaten_until=-1.0; coloured_until=-1.0
    for t in KTS:
        tt=t*LOOP
        pw=powered(tt)
        pace=0.55 if pw else f
        off+=(pace-1.0)*STEP/LOOP           # the gap closes at a steady rate
        p=(t+off)%1.0
        h=0.0
        if abs(off)*LEN<=RAD and not (coloured_until>0 and tt<coloured_until):
            if pw:
                kill_times.append(tt); contact_log.append((round(tt,2),colour,'eaten'))
                eaten_until=tt+EATEN_PAUSE; coloured_until=window_end(tt)
                off=respawn_offset(tt, rnd); kill_respawns.append((round(tt,1), colour, round(off,3)))
            else:
                flash_times.append(tt); contact_log.append((round(tt,2),colour,'flash'))
                off=AHEAD_FLASH
            p=(t+off)%1.0
        if eaten_until>0 and tt<eaten_until: h=1.0
        white.append(pw and not (coloured_until>0 and tt<coloured_until))
        prog.append(p); hide.append(h)
    print('ghost %s speed %.2f x his, contacts %d'%(colour,f,sum(1 for c in contact_log if c[1]==colour)))
    ghost_prog.append(prog); ghost_white.append(white); ghost_hide.append(hide)

flash_times=sorted(set(round(x,3) for x in flash_times))
ev=[]
for t in flash_times:
    if not ev or t-ev[-1]>1.2: ev.append(t)

o.append('<g><animateMotion dur="%ss" repeatCount="indefinite" begin="%.1fs"><mpath href="#run"/></animateMotion>'%(LOOP,LEAD))
_cum=[0.0]
for _i in range(len(pts)-1):
    _cum.append(_cum[-1]+math.hypot(pts[_i+1][0]-pts[_i][0], pts[_i+1][1]-pts[_i][1]))
_ang=[]
for _i in range(len(pts)-1):
    _dx=pts[_i+1][0]-pts[_i][0]; _dy=pts[_i+1][1]-pts[_i][1]
    _ang.append(round(math.degrees(math.atan2(_dy,_dx))))
_rk=[0.0]; _rv=['%d'%_ang[0]]
for _i in range(1,len(_ang)):
    if _ang[_i]!=_ang[_i-1]:
        _rk.append(min(_cum[_i]/LEN,0.9995)); _rv.append('%d'%_ang[_i])
if _rk[-1]<0.9999: _rk.append(1.0); _rv.append('%d'%_ang[-1])
o.append('<g><animateTransform attributeName="transform" type="rotate" calcMode="discrete" dur="%ss" repeatCount="indefinite" begin="%.1fs" keyTimes="%s" values="%s"/>'
         %(LOOP,LEAD,';'.join('%.5f'%v for v in _rk),';'.join(_rv)))

# his flash: one reaction per contact, merged so the file stays small
_ok=[0.0]; _ov=['1']; _sk=[0.0]; _sv=['1']
for t in ev:
    a=min(t/LOOP,0.990)
    for off,op,sc in ((0.0,'1','1'),(0.0009,'0.4','1.35'),(0.0022,'0','0.2'),(0.0040,'0','0.2'),(0.0057,'1','1')):
        _ok.append(min(a+off,0.9975)); _ov.append(op)
        _sk.append(min(a+off,0.9975)); _sv.append(sc)
if _ok[-1]<0.9999: _ok.append(1.0); _ov.append('1')
if _sk[-1]<0.9999: _sk.append(1.0); _sv.append('1')
o.append(f'<g><animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD}s" values="{";".join(_ov)}" keyTimes="{";".join("%.4f"%v for v in _ok)}"/>')
o.append(f'<animateTransform attributeName="transform" type="scale" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD}s" values="{";".join(_sv)}" keyTimes="{";".join("%.4f"%v for v in _sk)}"/>')
o.append('<g transform="scale(1.45)">')
MOUTH_OPEN='M0,0 L3.63,-4.65 A5.9,5.9 0 1 0 3.63,4.65 Z'
MOUTH_SHUT='M0,0 L5.9,-0.05 A5.9,5.9 0 1 0 5.9,0.05 Z'
o.append(f'<path d="{MOUTH_OPEN}" fill="#ffd93b">'
         f'<animate attributeName="d" dur="0.32s" repeatCount="indefinite" values="{MOUTH_OPEN};{MOUTH_SHUT};{MOUTH_OPEN}" keyTimes="0;0.5;1"/></path>')
o.append('</g></g></g></g>')

# ---- the four ghosts --------------------------------------------------------
GHOST='M-6,6 L-6,0 A6,6 0 0 1 6,0 L6,6 L4.0,4.2 L2.0,6 L0,4.2 L-2.0,6 L-4.0,4.2 Z'
for gi,(colour,off0,f) in enumerate(GS):
    prog=ghost_prog[gi]; white=ghost_white[gi]; hide=ghost_hide[gi]
    o.append('<g><animate attributeName="opacity" dur="%ss" repeatCount="indefinite" begin="%.1fs" values="0;1;1;0" keyTimes="0;0.002;0.997;1"/>'%(LOOP,LEAD))
    o.append('<animateMotion dur="%ss" repeatCount="indefinite" begin="%.1fs" calcMode="linear" keyTimes="%s" keyPoints="%s"><mpath href="#run"/></animateMotion>'
             %(LOOP,LEAD,';'.join('%.5f'%v for v in KTS),';'.join('%.5f'%v for v in prog)))
    o.append('<g transform="scale(1.52)">')
    wk=[0.0]; wv=['#%s'%colour]
    for i in range(1,len(white)):
        if white[i]!=white[i-1]:
            wk.append(KTS[i]); wv.append('#f4f7ff' if white[i] else '#%s'%colour)
    if wk[-1]<0.9999: wk.append(1.0); wv.append(wv[-1])
    o.append(f'<path d="{GHOST}" fill="#{colour}">'
             f'<animate attributeName="fill" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD}s" calcMode="discrete" keyTimes="{";".join("%.5f"%v for v in wk)}" values="{";".join(wv)}"/></path>')
    o.append('<circle cx="2.1" cy="-1.6" r="1.9" fill="#fff"/><circle cx="2.7" cy="-1.6" r="0.95" fill="#0b0f14"/>')
    o.append('<circle cx="-1.1" cy="-1.6" r="1.9" fill="#fff"/><circle cx="-0.5" cy="-1.6" r="0.95" fill="#0b0f14"/>')
    hk=[0.0]; hv=['1']
    for i in range(1,len(hide)):
        if hide[i]:
            hk.append(max(0.0006,KTS[i])); hv.append('0')
            hk.append(min(KTS[i]+0.006,0.9985)); hv.append('1')
    if hk[-1]<0.9999: hk.append(1.0); hv.append('1')
    if len(hk)>2:
        o.append(f'<animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD}s" keyTimes="{";".join("%.5f"%v for v in hk)}" values="{";".join(hv)}"/>')
    o.append('</g></g>')

print('contacts that hit him:',len(ev),[round(x,1) for x in ev])
print('power windows:',len(POWER),'kills:',sum(sum(h) for h in ghost_hide));print('eaten and where it came back (route offset ahead of him):',kill_respawns)

ACTIVE=sum(1 for w in weeks for c in w if c and c['level']>0)
o.append(f'<text x="{X0}" y="{H-28}" font-family="{MONO}" font-size="12" fill="#39d353">{total:,} contributions on {ACTIVE} active days</text>')
o.append('</svg>')
svg='\n'.join(o)
if CLEAN:
    import re
    svg=re.sub(r'<g stroke="%s"[^>]*>.*?</g>\n?'%WALL,'',svg,flags=re.S)
os.makedirs(os.path.dirname(OUT) or '.',exist_ok=True)
open(OUT,'w').write(svg)
print('pacman', W, H, 'cells', NP, 'route len', round(LEN), 'walls', len(walls), 'house door', door)
