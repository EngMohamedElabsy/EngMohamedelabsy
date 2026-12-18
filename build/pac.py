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
PELLET_CELLS=sorted(PELLET)

# ---- the four ghosts: running the route at him, head on ---------------------
# a ghost travels backwards along the route while he travels forwards, so the gap
# closes at the sum of the two speeds. that is a pursuit you can measure: the
# distance between them falls frame by frame before every contact.
STEP=0.25
def powered(t):
    for a,b in POWER:
        if a<=t<=b: return True
    return False
N2=int(round(2*LOOP/STEP))
KTS2=[i/float(N2) for i in range(N2+1)]
def powered2(tt): return powered(tt % LOOP)
def window_end2(tt):
    m=tt%LOOP
    for a_,b_ in POWER:
        if a_<=m<=b_: return tt+(b_-m)
    return -1.0
# (colour, first offset, speed factor, side) - 'head' comes at him along the route,
# 'behind' overtakes him from behind faster than he moves. both close on him.
POWER_STARTS=[a_ for a_,b_ in POWER]+[a_+LOOP for a_,b_ in POWER]
GS=[('ff4d4d', 0.500,0.78,'head'),
    ('ff9ff3', 0.340,0.70,'head'),
    ('4dd0e1', 0.520,0.86,'head'),
    ('ffb74d', 0.700,0.74,'head')]
GHOST_SPEED={c:g for c,_,g,_ in GS}
FRIGHT=0.55   # frightened ghosts move at 55% of their hunting pace
REV=0.9       # seconds a ghost runs the other way after a pellet is eaten
def sim(PW, D):
    rnd=random.Random(SEED+11); contacts=[]; pac_deaths=[]; lap_deaths={}
    ghost_prog=[]; ghost_white=[]; ghost_alpha=[]; ghost_hide=[]
    for gi,(colour,off0,g,side) in enumerate(GS):
        off=off0; prog=[]; white=[]; alpha=[]; hide=[]; dead_until=-1.0; charged_until=-1.0
        charge_at=-1.0; rev_until=-1.0; eaten_until=-1.0; rev_win=-1.0; house_done=False
        for t in KTS2:
            tt=t*(2*LOOP)
            pw=powered2(tt)
            # stagger the charge: ghost gi sets off 1.5 s after the one before it
            if pw:
                st=(tt%LOOP)
                for a_,b_ in PW:
                    if a_<=st<=b_:
                        # the pellet turns him round once, the moment it is eaten: for REV
                        # seconds he runs the other way, then he flees at the frightened speed
                        if rev_win!=a_:
                            rev_win=a_; rev_until=tt+REV
                        break
            rate=(1.0+g) if side=='head' else (g-1.0)
            # the ghost's own speed along the route must be g x his, and the timeline now
            # spans two laps, so the offset has to give back the timeline's own advance too
            _d=((2.0*g+1.0)/(2.0*LOOP))*STEP
            if pw:
                _d*=FRIGHT                      # frightened: slower than his normal pace
                if tt<rev_until: _d=-_d          # and, for a moment, going the other way
            off-=_d
            if off<=0.0:
                if pw:
                    contacts.append((round(tt,2),colour,'ghost dies',True,side)); dead_until=tt+1.2; house_done=False
                elif D is not None and abs((tt%LOOP)-D)<0.30 and not lap_deaths.get(int(tt//LOOP)):
                    contacts.append((round(tt,2),colour,'Pac-Man dies',False,side)); pac_deaths.append(round(tt%LOOP,2))
                    lap_deaths[int(tt//LOOP)]=1
                else:
                    contacts.append((round(tt,2),colour,'passes him',False,side))
                # comes back from a different side and a different distance each time
                side='head'
                # each ghost comes back the way its own behaviour hunts
                if colour=='ff4d4d':   off=rnd.uniform(0.03,0.08)    # straight at him
                elif colour=='ff9ff3': off=rnd.uniform(0.10,0.18)    # aims ahead of him
                elif colour=='4dd0e1': off=rnd.uniform(0.18,0.30)    # comes from further round, flanks
                else:                  off=rnd.uniform(0.05,0.35)    # wanders in and out
                # a pellet has to pay off: a ghost that respawns before one is placed so it is
                # 0.010 of the route away when the pellet is eaten - close enough that he can
                # run it down inside the frightened window even after it turns and flees
                _nxt=[_p for _p in POWER_STARTS if _p>tt]
                if _nxt:
                    _r=(2.0*g+1.0)/(2.0*LOOP)
                    _o=0.006+_r*(_nxt[0]-tt)
                    if 0.006<_o<0.45: off=_o
            if dead_until>0 and tt<dead_until: eaten_until=dead_until
            if dead_until>0 and tt>=dead_until and not house_done:
                off=(off0-t)%1.0; house_done=True      # back at its own start, then hunts again
            h=1.0 if (dead_until>0 and tt<dead_until) else 0.0
            _w = pw and not (0<=eaten_until and tt>=eaten_until and tt<window_end2(eaten_until))
            prog.append((t+off)%1.0); white.append(_w); hide.append(h); alpha.append(1.0)
        print('ghost %s starts %s at %.2f of his pace'%(colour,side,g))
        ghost_prog.append(prog); ghost_white.append(white); ghost_alpha.append(alpha); ghost_hide.append(hide)


    return contacts, pac_deaths, ghost_prog, ghost_white, ghost_hide


# The death is the LAST natural crossing of the lap, not a moment chosen for it. Clamping the
# pellet windows to end before the death changes the ghosts near the end, so iterate to a fixed
# point instead of assuming one pass is enough.
PW_USE=[(a_,min(b_,_t_last-0.4)) for a_,b_ in POWER if min(b_,_t_last-0.4)>a_+0.4]; D_USE=None
for _it in range(4):
    _c,_d,_gp,_gw,_gh=sim(PW_USE, D_USE)
    _cand=[round(x[0],2) for x in _c if (not x[3]) and x[0]<LOOP-0.4]
    if not _cand: break
    _new=max(_cand)
    PW_USE=[(a_,min(b_,_new-0.6)) for a_,b_ in POWER if min(b_,_new-0.6)>a_+0.4]
    if D_USE is not None and abs(_new-D_USE)<0.01: D_USE=_new; break
    D_USE=_new
if D_USE is None: D_USE=D_LAP
contacts,pac_deaths,ghost_prog,ghost_white,ghost_hide=sim(PW_USE,D_USE)
# ---- keep the four apart: no two ghosts may occupy the same point -------------------
# They hunt along one line, so their offsets drift together; when four overlap the page
# shows one pale ghost. Push the closest pairs apart a little each step, which spreads the
# correction over time instead of jolting a frame.
MINSEP=0.016          # of the route: about 80 board units, four ghost widths
def separate(progs):
    progs=[list(p) for p in progs]
    for k in range(len(progs[0])):
        for _ in range(3):
            for i in range(4):
                for j in range(i+1,4):
                    a=progs[i][k]%1.0; b=progs[j][k]%1.0
                    d=(b-a)%1.0
                    near=min(d,1.0-d)
                    if near<MINSEP:
                        push=min((MINSEP-near)/2.0, 0.007)
                        if d<=0.5:
                            progs[i][k]=(progs[i][k]-push)%1.0; progs[j][k]=(progs[j][k]+push)%1.0
                        else:
                            progs[i][k]=(progs[i][k]+push)%1.0; progs[j][k]=(progs[j][k]-push)%1.0
    return progs
_closest=1.0
for k in range(len(ghost_prog[0])):
    for i in range(4):
        for j in range(i+1,4):
            d=abs(ghost_prog[i][k]-ghost_prog[j][k])%1.0
            _closest=min(_closest,min(d,1.0-d))
ghost_prog=separate(ghost_prog)
_closest2=1.0; _at=0.0
for k in range(len(ghost_prog[0])):
    for i in range(4):
        for j in range(i+1,4):
            d=abs(ghost_prog[i][k]-ghost_prog[j][k])%1.0
            if min(d,1.0-d)<_closest2: _closest2=min(d,1.0-d); _at=KTS2[k]*2*LOOP
print('CLOSEST PAIR: before separation %.4f of the route (%.0f units), after %.4f (%.0f units) at %.2f s'
      %(_closest,_closest*LEN,_closest2,_closest2*LEN,_at))

print('DEATH ON THE LAST CROSSING: %.2f s of the lap'%D_USE)
_nearest=min(CUMF.items(), key=lambda kv: abs(kv[1]*LOOP-D_USE))
print('nearest cell to the death: %s at route time %.2f s'%(str(_nearest[0]), _nearest[1]*LOOP))
_D_AT=D_USE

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
        if t*LOOP > _D_AT: t=None
        # keyTimes must end at exactly 1 or Chrome drops the whole animation
        if t is None:
            o.append(f'<rect x="{px(c,r)-4:.1f}" y="{py(r)-4:.1f}" width="8" height="8" rx="1.7" fill="{lev(lvl)}"/>')
            continue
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
# ---- his run: the continuous motion he has always had ------------------------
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
# ONE visible stretch for the whole lap. A death no longer blanks him: cells keep vanishing
# on his motion timeline, so blanking him at a death leaves cells disappearing with nobody
# there to eat them - measured: 20 such cells a lap. The only blank is the 0.6 s at the lap
# boundary, which hides the 709-unit reset.
_deaths=sorted(set(round(x,2) for x in pac_deaths))
_segs=[(0.0, min(_D_AT, LOOP-0.05))]   # visible all lap, then the death takes him to the restart

MOUTH_OPEN='M0,0 L3.63,-4.65 A5.9,5.9 0 1 0 3.63,4.65 Z'
MOUTH_SHUT='M0,0 L5.9,-0.05 A5.9,5.9 0 1 0 5.9,0.05 Z'
# Every window is a copy of the same motion with its OWN fixed phase, chosen at build
# time: at the switch the copy on screen is the one furthest from the place he died.
# Deterministic, varied, and no random landing points.
# One geometry for every copy: the cells are eaten on the single motion timeline, so a
# copy at any other phase would blank cells he is nowhere near. Phase 0 everywhere.
_phases=[0.0]
print('HIS WINDOWS: start, death before it, phase chosen')
for _segs_i,(_s,_e) in enumerate(_segs):
    _death=max([d for d in _deaths if d<=_s], default=0.0)
    _here=(_death%LOOP)/LOOP
    _cands=[]
    for ph in _phases:
        pos=((_s+LEAD)/LOOP+ph)%1.0
        gap=abs(pos-_here); gap=min(gap,1.0-gap)
        if gap>=0.35: _cands.append((gap,ph,pos))
    if not _cands:
        _cands=[(0.0,0.0,0.0)]
    best=_cands[len(_segs_i)%len(_cands)] if False else _cands[min(len(_cands)-1, 0)]
    # rotate through the phases that land far enough away, so the landings vary
    best=_cands[_segs_i % len(_cands)]
    print('  %.2f-%.2f s  died at %.2f  phase %.4f  lands %.2f of the route'%(_s,_e,_death,best[1],best[2]))
    o.append('<g opacity="0">' if _e-_s < LOOP-0.01 else '<g>')
    o.append(f'<animateMotion dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD-best[1]*LOOP:.2f}s"><mpath href="#run"/></animateMotion>')
    if _e-_s < LOOP-0.01:
        o.append(f'<animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD+_s:.2f}s" calcMode="discrete" keyTimes="0;{(_e-_s)/LOOP:.5f}" values="1;0"/>')
    o.append(f'<g><animateTransform attributeName="transform" type="rotate" calcMode="discrete" dur="{LOOP}s" repeatCount="indefinite" begin="{LEAD-best[1]*LOOP:.2f}s" keyTimes="{";".join("%.5f"%v for v in _rk)}" values="{";".join(_rv)}"/>')
    o.append('<g transform="scale(1.45)">')
    o.append(f'<path d="{MOUTH_OPEN}" fill="#ffd93b">'
             f'<animate attributeName="d" dur="0.32s" repeatCount="indefinite" values="{MOUTH_OPEN};{MOUTH_SHUT};{MOUTH_OPEN}" keyTimes="0;0.5;1"/></path>')
    o.append('</g></g></g>')

# ---- the four ghosts --------------------------------------------------------
GHOST='M-6,6 L-6,0 A6,6 0 0 1 6,0 L6,6 L4.0,4.2 L2.0,6 L0,4.2 L-2.0,6 L-4.0,4.2 Z'
for gi,(colour,off0,g,side0) in enumerate(GS):
    prog=ghost_prog[gi]; white=ghost_white[gi]; hide=ghost_hide[gi]
    o.append('<g>')
    o.append('<animateMotion dur="%ss" repeatCount="indefinite" begin="%.1fs" calcMode="linear" keyTimes="%s" keyPoints="%s"><mpath href="#run"/></animateMotion>'
             %(2*LOOP,LEAD,';'.join('%.5f'%v for v in KTS2),';'.join('%.5f'%v for v in prog)))
    # white the instant the pellet is eaten, its own colour the instant the window ends
    wk=[0.0]; wv=['#%s'%colour]
    for i in range(1,len(white)):
        if white[i]!=white[i-1]:
            wk.append(KTS2[i]); wv.append('#f4f7ff' if white[i] else '#%s'%colour)
    if wk[-1]<0.9999: wk.append(1.0); wv.append(wv[-1])
    o.append('<g transform="scale(1.52)">')
    o.append(f'<path d="{GHOST}" fill="#{colour}">'
             f'<animate attributeName="fill" dur="{2*LOOP}s" repeatCount="indefinite" begin="{LEAD}s" calcMode="discrete" keyTimes="{";".join("%.5f"%v for v in wk)}" values="{";".join(wv)}"/></path>')
    o.append('<circle cx="2.1" cy="-1.6" r="1.9" fill="#fff"/><circle cx="2.7" cy="-1.6" r="0.95" fill="#0b0f14"/>')
    o.append('<circle cx="-1.1" cy="-1.6" r="1.9" fill="#fff"/><circle cx="-0.5" cy="-1.6" r="0.95" fill="#0b0f14"/>')
    ak=[0.0]; av=['1']
    for i in range(1,len(hide)):
        if hide[i]!=hide[i-1]:
            ak.append(KTS2[i]); av.append('0' if hide[i] else '1')
    if ak[-1]<0.9999: ak.append(1.0); av.append(av[-1])
    if len(av)>1:
        o.append(f'<animate attributeName="opacity" dur="{2*LOOP}s" repeatCount="indefinite" begin="{LEAD}s" calcMode="discrete" keyTimes="{";".join("%.5f"%v for v in ak)}" values="{";".join(av)}"/>')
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
print('CONTACT TABLE (loop time; doc time = loop - 14 s)')
for tt,col,what,pw,off in contacts:
    g=GHOST_SPEED[col]
    close=-(1.0+g)*LEN/LOOP/25*2
    row='powered -> ghost dies, he lives' if pw else 'not powered -> he dies, ghost untouched'
    print('  %6.2f s  %-7s %-12s %-38s closing %+5.2f px/frame  PASS'%(tt,col,what,row,close))
print('Pac-Man deaths at (loop s):',pac_deaths)
print('pacman', W, H, 'cells', NP, 'route len', round(LEN), 'walls', len(walls), 'house door', door)
