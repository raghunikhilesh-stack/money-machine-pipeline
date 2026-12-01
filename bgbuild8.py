import json, subprocess, sys, numpy as np
from PIL import Image, ImageFilter
W,H,FPS=1920,1080,24
U="/mnt/user-data/uploads/"
TL=json.load(open("timeline8.json")); TOTAL=TL[-1]["end"]+3.0
IMG={1:"258c8c70",2:"cd2a1769",3:"d033765b",4:"ecacdfdc",5:"b95e3eb9",6:"10dcc38e",7:"b07775a8",8:"587ac345",9:"32c5502d",10:"f527163c",11:"67bb7f09",12:"b2e3fd19",13:"c4e275fc",14:"5d666c76",19:"f5e6ad49",20:"da19a90a",22:"6acbd391",15:"2c65a3fb",16:"2d757eac",17:"151fb495",18:"2d78bd1d"}
ANCH={15:0.1,18:0.1,17:0.3,16:0.3}
VID={"v1":"12731888-uhd_3840_2160_30fps","v2":"27a408e2-mixkit-business-people-at-work-meeting-4809-hd-ready","v3":"66ea8ed3-mixkit-man-on-a-rooftop-231-hd-ready","v4":"713ea462-mixkit-traffic-in-an-underground-tunnel-4067-hd-ready","v5":"7fde4a85-12231436-uhd_1440_1920_30fps","v6":"5f52b437-15006308_1080_1920_30fps"}
PORT=set()
# (first beat, last beat, asset, video start offset)
SEGS=[(0,3,13,0),(4,5,20,0),(6,6,12,0),(7,8,22,0),(9,10,9,0),(11,12,3,0),(13,13,2,0),(14,15,12,0),(16,17,"v1",8),(18,19,13,0),(20,20,"v4",0),(21,22,7,0),(23,24,"v5",0),(25,25,14,0),(26,29,8,0),(30,31,"v3",10),(32,33,"v6",0),(34,35,"v4",0),(36,37,10,0),(38,38,"v1",3)]
import glob
def path_img(k):
    return glob.glob(U+IMG[k]+"*")[0]
def prep(k):
    im=Image.open(path_img(k)).convert("RGB"); w,h=im.size; CW,CH=2240,1260
    s=max(CW/w,CH/h); bg=im.resize((int(w*s)+1,int(h*s)+1),Image.BILINEAR); l=(bg.width-CW)//2; t=(bg.height-CH)//2
    t=int(max(0,bg.height-CH)*ANCH[k]) if k in ANCH else t
    bg=bg.crop((l,t,l+CW,t+CH))
    return bg
    bg=bg.filter(ImageFilter.GaussianBlur(28)); fg=im.resize((int(w*CH/h),CH),Image.LANCZOS); bg.paste(fg,((CW-fg.width)//2,0)); return bg
def kb(img,p,k):
    z=1.0+0.08*p; cw,ch=2240/z,1260/z; dx=[(-1,0),(1,0),(0,-1),(0,1)][k%4]
    cx=1120+dx[0]*(2240-cw)/2*(p-0.5)*1.6; cy=630+dx[1]*(1260-ch)/2*(p-0.5)*1.6
    return img.resize((W,H),Image.BILINEAR,box=(cx-cw/2,cy-ch/2,cx+cw/2,cy+ch/2))
class Seg:
    def __init__(s,k,a,b,asset,off,end):
        s.k=k;s.a=a;s.dur=end-a;s.asset=asset;s.off=off;s.p=None;s.img=None
    def open(s):
        if isinstance(s.asset,int): s.img=prep(s.asset); return
        f=VID[s.asset]; fp=glob.glob(U+f+"*.mp4")[0]
        if s.asset in PORT:
            vf=f"fps={FPS},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:5[bg];[b]scale=-2:{H}[fg];[bg][fg]overlay=(W-w)/2:0"
        else: vf=f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
        s.p=subprocess.Popen(["ffmpeg","-loglevel","error","-stream_loop","-1","-ss",str(s.off),"-i",fp,"-t",str(s.dur+1.2),"-vf",vf,"-f","rawvideo","-pix_fmt","rgb24","-"],stdout=subprocess.PIPE)
    def get(s,t):
        if s.img is None and s.p is None: s.open()
        if s.img is not None: return kb(s.img,min(1.05,max(0,(t-s.a)/s.dur)),s.k)
        raw=s.p.stdout.read(W*H*3)
        if len(raw)<W*H*3: return s.last
        s.last=Image.frombytes("RGB",(W,H),raw); return s.last
    def close(s):
        if s.p: s.p.kill(); s.p=None
starts=[0.0 if k==0 else TL[sg[0]]["start"] for k,sg in enumerate(SEGS)]
ends=starts[1:]+[TOTAL+2]
segs=[Seg(k,starts[k],None,SEGS[k][2],SEGS[k][3],ends[k]) for k in range(len(SEGS))]
NAVY=Image.new("RGB",(W,H),(7,17,31)); DARK=0.58
def ease(x): x=min(1,max(0,x)); return x*x*(3-2*x)
out=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","16","-pix_fmt","yuv420p","bg_full.mp4"],stdin=subprocess.PIPE)
N=int(TOTAL*FPS); cur=0
for n in range(N):
    t=n/FPS
    while cur+1<len(segs) and t>=starts[cur+1]: cur+=1
    if cur>0 and t-starts[cur]<0.4 and n>0:
        pv=segs[cur-1].get(t); nw=segs[cur].get(t); im=Image.blend(pv,nw,ease((t-starts[cur])/0.4))
    else:
        im=segs[cur].get(t)
        if cur>0: segs[cur-1].close()
    out.stdin.write(Image.blend(im,NAVY,DARK).tobytes())
    if n%500==0: print(n,N,flush=True)
out.stdin.close(); out.wait(); print("done")
