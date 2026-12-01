import json, time
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
B=json.load(open("beats8.json")); SR=24000; SPEED=1.12
k=Kokoro("/home/claude/video/models/kokoro-v1.0.onnx","/home/claude/video/models/voices-v1.0.bin")
audio=[];tl=[];t=0.0;prev=None
for i,(sc,txt) in enumerate(B):
    if prev is not None:
        g=0.34 if sc!=prev else 0.13
        audio.append(np.zeros(int(SR*g),dtype=np.float32)); t+=g
    s,_=k.create(txt,voice="am_michael",speed=SPEED,lang="en-us")
    d=len(s)/SR; audio.append(s.astype(np.float32))
    tl.append({"i":i,"scene":sc,"text":txt,"start":round(t,3),"end":round(t+d,3)}); t+=d; prev=sc
sf.write("narration8.wav",np.concatenate(audio),SR)
json.dump(tl,open("timeline8.json","w"),indent=1)
print("TOTAL",round(t,1))
