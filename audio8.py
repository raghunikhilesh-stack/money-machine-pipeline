import numpy as np, json, soundfile as sf
SR=44100
tl=json.load(open('timeline8.json'))
dur=tl[-1]['end']+3.0; n=int(dur*SR); t=np.arange(n)/SR
bpm=120; beat=60/bpm; rng=np.random.default_rng(3)
f=lambda m:440*2**((m-69)/12)
mix=np.zeros(n)
# progression Am F C G, 1 bar each (2s)
chords=[[57,60,64],[53,57,60],[48,52,55],[55,59,62]]; bass=[45,41,36,43]
bar=beat*4; nb=int(dur/bar)+1
def add(x,s):
    e=min(n,s+len(x)); 
    if s<n: mix[s:e]+=x[:e-s]
for b in range(nb):
    ch=chords[b%4]; s=int(b*bar*SR); L=int(bar*SR); tt=np.arange(L)/SR
    # soft saw-ish pad
    pad=sum(np.sin(2*np.pi*f(m)*tt)+0.5*np.sin(2*np.pi*f(m)*2*tt)*0.5 for m in ch)/6
    pad*=np.minimum(1,tt/0.15)*np.minimum(1,(bar-tt)/0.15); add(pad*0.35,s)
    # bass on 8ths with offbeat push
    for k in range(8):
        bs=s+int(k*beat/2*SR); bl=int(0.22*SR); tb=np.arange(bl)/SR
        m=bass[b%4]+(12 if k%4==3 else 0)
        add((np.sin(2*np.pi*f(m)*tb)+0.3*np.sin(2*np.pi*f(m)*2*tb))*np.exp(-tb*7)*0.55,bs)
    # arp 16ths
    for k in range(16):
        ps=s+int(k*beat/4*SR); pl=int(0.16*SR); tp=np.arange(pl)/SR
        m=ch[[0,1,2,1][k%4]]+12*(1+(k//8))
        add(np.sin(2*np.pi*f(m)*tp)*np.exp(-tp*18)*0.18,ps)
    # drums: kick 4-on-floor, clap on 2&4, hats 8ths + open hat offbeat
    for k in range(4):
        ks=s+int(k*beat*SR); kl=int(0.3*SR); tk=np.arange(kl)/SR
        add(np.sin(2*np.pi*(48+110*np.exp(-tk*30))*tk)*np.exp(-tk*10)*0.95,ks)
        if k in (1,3):
            cl=int(0.12*SR); add(rng.standard_normal(cl)*np.exp(-np.arange(cl)/SR*38)*0.22,ks)
        for h in (0,1):
            hs=ks+int(h*beat/2*SR); hl=int(0.05*SR if h==0 else 0.09*SR)
            add(rng.standard_normal(hl)*np.exp(-np.arange(hl)/SR*(90 if h==0 else 45))*(0.05 if h==0 else 0.08),hs)
mix/=np.max(np.abs(mix)); mix*=np.minimum(1,t/1.0)*np.minimum(1,(dur-t)/3.0)
# soft intro: first 2 beats drumless feel by ducking? keep punchy.
sfx=np.zeros(n)
def put(x,at):
    s=int(at*SR); e=min(n,s+len(x))
    if 0<=s<n: sfx[s:e]+=x[:e-s]
def whoosh(at,d=0.45):
    L=int(d*SR); x=rng.standard_normal(L); k=np.cumsum(x); k-=np.convolve(k,np.ones(300)/300,'same')
    put(k/np.max(np.abs(k))*np.sin(np.linspace(0,np.pi,L))**2*0.35,at)
def hit(at,fr=55):
    L=int(0.55*SR); tt=np.arange(L)/SR; put(np.sin(2*np.pi*(fr+70*np.exp(-tt*18))*tt)*np.exp(-tt*6)*0.9,at)
def ding(at,fr=1568):
    L=int(0.5*SR); tt=np.arange(L)/SR; put((np.sin(2*np.pi*fr*tt)+0.4*np.sin(2*np.pi*fr*2.01*tt))*np.exp(-tt*8)*0.22,at)
def riser(at,d=2.0):
    L=int(d*SR); tt=np.arange(L)/SR; fr=300+1800*(tt/d)**2; ph=np.cumsum(fr)/SR*2*np.pi
    put((np.sin(ph)*0.15+rng.standard_normal(L)*0.05)*(tt/d)**1.5,at)
def coin(at):
    L=int(0.3*SR); tt=np.arange(L)/SR; put((np.sin(2*np.pi*1318*tt)*(tt<0.06)+np.sin(2*np.pi*1975*tt)*(tt>=0.06))*np.exp(-tt*12)*0.25,at)
seen=None
for e in tl:
    a=e['start']; sc=e['scene']; txt=e['text']
    if sc!=seen: whoosh(a-0.35); hit(a); seen=sc
    else: ding(a, 1318 if e['i']%2 else 1568)
    if e['i'] in (3,38): riser(max(0,e['end']-2.0),2.0); hit(e['end'])
    if e['i'] in (0,21,32): hit(a,48)
    if e['i'] in (22,10): [coin(a+0.15*j) for j in range(6)]
sfx/=max(1,np.max(np.abs(sfx)))
sf.write('music8.wav',mix*0.9,SR); sf.write('sfx8.wav',sfx*0.8,SR); print(dur)
