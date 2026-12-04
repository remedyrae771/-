import wave,numpy as np,subprocess
SR=48000;DUR=45.0;N=int(SR*DUR)
def load(p,ch=2):
    with wave.open(p) as f:
        a=np.frombuffer(f.readframes(f.getnframes()),np.int16).astype(np.float32)/32768
        c=f.getnchannels();a=a.reshape(-1,c)
    if c==1:a=np.repeat(a,2,1)
    return a
db=lambda x:10**(x/20)
G=[[[0,20.0],[3.5,22.6],[5.1,24.6]],[[5.1,2.6],[9.5,5.75],[18.3,14.29],[24.6,22.4],[30.2,27.6]],[[30.2,30.6],[35.25,34.25],[45.1,40]]]
def herm(K,x):
    n=len(K);d=[(K[i+1][1]-K[i][1])/(K[i+1][0]-K[i][0]) for i in range(n-1)];m=[d[0]]+[0 if d[i-1]*d[i]<=0 else 2/(1/d[i-1]+1/d[i]) for i in range(1,n-1)]+[d[-1]]
    i=0
    while i<n-2 and x>K[i+1][0]:i+=1
    h=K[i+1][0]-K[i][0];u=(x-K[i][0])/h
    return (2*u**3-3*u**2+1)*K[i][1]+(u**3-2*u**2+u)*h*m[i]+(-2*u**3+3*u**2)*K[i+1][1]+(u**3-u**2)*h*m[i+1]
def vt_of(st,g):
    lo,hi=G[g][0][0],G[g][-1][0]
    for _ in range(60):
        mid=(lo+hi)/2
        if herm(G[g],mid)<st:lo=mid
        else:hi=mid
    return lo
out=np.zeros((N,2),np.float32)
def put(a,t,gain=0,fi=0.005,fo=0.02,maxlen=None):
    a=a.copy()
    if maxlen:a=a[:int(maxlen*SR)]
    n=len(a);fi_=max(1,int(fi*SR));fo_=max(1,int(fo*SR))
    a[:fi_]*=np.linspace(0,1,fi_)[:,None];a[-fo_:]*=np.linspace(1,0,fo_)[:,None]
    s=int(t*SR)
    if s<0:a=a[-s:];s=0
    e=min(N,s+len(a));out[s:e]+=a[:e-s]*db(gain)
S={n:load(f'au/{n}.wav') for n in 'wind steps rope clicks knock whoosh night boom fold shimmer'.split()}
mus=load('au/music.wav')
voice=load('vo/voice_f.wav')
# --- голос: обработка ffmpeg (EQ, компрессия, деэссер)
subprocess.run(['ffmpeg','-loglevel','error','-y','-i','vo/voice_f.wav','-af','highpass=f=80,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=2,deesser=i=0.4,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=2,loudnorm=I=-16:TP=-2:LRA=7','-ar','48000','-ac','2','vo/voice_proc.wav'],check=True)
voice=load('vo/voice_proc.wav')
V=np.zeros((N,2),np.float32);V[:min(N,len(voice))]=voice[:N]
# --- музыка с огибающей и ducking под голос
M=np.zeros((N,2),np.float32);off=int(0.25*SR);L=min(N-off,len(mus));M[off:off+L]=mus[:L]
env=np.abs(V[:,0]);k=int(0.05*SR);env=np.convolve(env,np.ones(k)/k,'same');act=(env>0.01).astype(np.float32)
sm=int(0.25*SR);act=np.convolve(act,np.ones(sm)/sm,'same')
t=np.arange(N)/SR
mg=np.interp(t,[0,5.0,5.1,9.4,24.6,30.1,30.2,35.2,38.3,45],[-1,-1,1,0,-2,-2,0,2,0,0])
duck=-7*act
M*=db(mg+duck)[:,None]*db(-6)
# --- эмбиент
W=np.tile(S['wind'],(3,1))[:N]*db(-24);wn=np.interp(t,[0,24.0,25.2,29.8,30.6,45],[1,1,0.15,0.15,1,0.8]);W*=wn[:,None]
Nt=np.zeros((N,2),np.float32);s0=int(24.2*SR);ln=min(len(S['night']),N-s0);Nt[s0:s0+ln]=S['night'][:ln]
Nt*=np.interp(t,[0,24.2,25.2,29.6,30.3,45],[0,0,1,1,0,0])[:,None]*db(-22)
out+=W+Nt
# --- SFX по событиям сцены
put(S['boom'],0.0,-6);put(S['shimmer'],0.15,-16)
put(S['fold'],vt_of(22.86,0),-10)
put(S['whoosh'],5.0,-8);put(S['boom'],5.1,-5);put(S['shimmer'],5.2,-14)
put(S['whoosh'],vt_of(5.45,1)-0.15,-9)
# шаги: вырезаем фрагмент и кладём на участок ходьбы
a0,a1=vt_of(5.9,1),vt_of(14.0,1);st=S['steps'];seg=np.tile(st,(3,1))[:int((a1-a0)*SR)];put(seg,a0,-15,0.4,0.6)
put(S['rope'],vt_of(6.3,1),-12);put(S['rope'],13.3,-13)
put(S['clicks'],vt_of(14.6,1),-11);put(S['clicks'],vt_of(16.4,1),-12)
put(S['knock'],vt_of(14.29+4.6+0.55,1),-7)
put(S['fold'],vt_of(22.86,1),-8);put(S['whoosh'],vt_of(24.6,1),-14)
put(S['shimmer'],vt_of(24.8,1),-13)
put(S['whoosh'],30.05,-8);put(S['boom'],30.2,-7)
put(S['boom'],35.25,-5);put(S['whoosh'],35.1,-12)
put(S['shimmer'],41.2,-15)
mix=out+M+V
mix[-int(0.4*SR):]*=np.linspace(1,0,int(0.4*SR))[:,None]
print('peak',np.abs(mix).max())
with wave.open('mix_raw.wav','w') as f:
    f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((np.clip(mix/max(1,np.abs(mix).max()),-1,1)*32767).astype(np.int16).tobytes())
subprocess.run(['ffmpeg','-loglevel','error','-y','-i','mix_raw.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=9','-ar','48000','mix.wav'],check=True)
for x in['crown',]:print('knock at',vt_of(14.29+4.6+0.55,1),'fold0',vt_of(22.86,0),'fold1',vt_of(22.86,1),'blow',vt_of(5.45,1))
