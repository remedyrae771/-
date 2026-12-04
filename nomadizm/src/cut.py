import json,wave,numpy as np,sys
d=json.load(open('stt.json'));W=[x for x in d['words'] if x['type']=='word']
with wave.open('take1.wav') as f: sr=f.getframerate(); a=np.frombuffer(f.readframes(f.getnframes()),np.int16).astype(np.float32)/32768
env=np.convolve(np.abs(a),np.ones(480)/480,'same')
def tail(t0,t1):
    i0,i1=int(t0*sr),int(t1*sr);idx=np.where(env[i0:i1]>0.012)[0]
    return (i0+idx[-1])/sr if len(idx) else t0
def head(t0,t1):
    i0,i1=int(t0*sr),int(t1*sr);idx=np.where(env[i0:i1]>0.012)[0]
    return (i0+idx[0])/sr if len(idx) else t1
out=[np.zeros(int(0.35*sr))];segstart=head(0,W[0]['end'])-0.04
for i,w in enumerate(W):
    last=i==len(W)-1
    if not last:
        nxt=W[i+1];gap=nxt['start']-w['end'];txt=w['text']
        cap=0.72 if txt[-1] in '.?!:' else 0.40 if txt[-1]==',' or nxt['text']=='—' else 0.12
        if txt=='стены,':cap=0.75
        if gap<=cap+0.05: continue
        e=tail(w['start'],nxt['start'])+0.06
    else: e=min(len(a)/sr,tail(w['start'],len(a)/sr)+0.15)
    seg=a[int(segstart*sr):int(e*sr)].copy();fl=int(0.008*sr);seg[:fl]*=np.linspace(0,1,fl);seg[-fl:]*=np.linspace(1,0,fl);out.append(seg)
    if last: break
    ns=max(e,head(e,nxt['start']+0.3)-0.04)
    out.append(np.zeros(int(max(0,min(cap,ns-e))*sr)) if ns-e>cap else a[int(e*sr):int(ns*sr)]*0)
    segstart=ns
v=np.concatenate(out);print('dur',len(v)/sr)
with wave.open('voice.wav','w') as f:
    f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(v,-1,1)*32767).astype(np.int16).tobytes())
