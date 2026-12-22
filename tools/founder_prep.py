import subprocess,re,json,numpy as np,soundfile as sf
S='../src/cut.mov';F=24;SR=48000
o=subprocess.run(['ffmpeg','-i',S,'-vn','-af','silencedetect=noise=-42dB:d=0.4','-f','null','-'],capture_output=True,text=True).stderr
st=[float(x) for x in re.findall(r'silence_start: ([\d.]+)',o)];en=[float(x) for x in re.findall(r'silence_end: ([\d.]+)',o)]
NF=3392
drop=[(2365,2420)]
for a,b in zip(st,en):
    a+=.15;b-=.13
    if b-a>.12: drop.append((int(np.ceil(a*F)),int(b*F)))
drop.sort();m=[]
for a,b in drop:
    if b<=a: continue
    if m and a<=m[-1][1]: m[-1][1]=max(m[-1][1],b)
    else: m.append([a,b])
keep=[];p=0
for a,b in m:
    keep.append((p,a));p=b
keep.append((p,NF)); keep=[k for k in keep if k[1]>k[0]]
a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',S,'-vn','-ac','2','-ar',str(SR),'-f','s16le','-'],capture_output=True).stdout,np.int16).reshape(-1,2).astype(np.float32)/32768
spf=SR//F;out=[];n=int(.012*SR);r=np.linspace(0,1,n)[:,None]
for x,y in keep:
    s=a[x*spf:y*spf].copy()
    if len(s)<(y-x)*spf: s=np.vstack([s,np.zeros(((y-x)*spf-len(s),2),np.float32)])
    s[:n]*=r;s[-n:]*=r[::-1];out.append(s)
A=np.vstack(out);sf.write('raw.wav',A,SR)
def mp(t):
    f=t*F;acc=0
    for x,y in keep:
        if f<x: return acc/F
        if f<y: return (acc+f-x)/F
        acc+=y-x
    return acc/F
w=json.load(open('../src/cut.json'));W=[]
for t,s in w:
    f=(t-.1)*F
    if 2365<=f<2420: continue
    W.append([round(mp(max(0,t-.12)),3),s])
b0,b1=mp(3.13),mp(4.78)
B=A.copy();i,j=int(b0*SR),int(b1*SR);tt=np.arange(j-i)/SR;e=np.ones(j-i);k=int(.008*SR);e[:k]=np.linspace(0,1,k);e[-k:]=np.linspace(1,0,k)
B[i:j]=(0.11*np.sin(2*np.pi*1000*tt)*e)[:,None];sf.write('bleep.wav',B,SR)
json.dump(dict(keep=keep,words=W,bleep=[b0,b1],N=len(A)//spf),open('t.json','w'))
print(len(keep),'pieces',len(A)/SR)
sel='+'.join(f'between(n,{x},{y-1})' for x,y in keep)
g="curves=r='0/0 0.25/0.30 0.6/0.65 1/0.98':g='0/0 0.25/0.29 0.6/0.62 1/0.96':b='0/0 0.25/0.32 0.6/0.71 1/0.98',eq=contrast=1.04:saturation=1.02,unsharp=5:5:0.4"
subprocess.run(['ffmpeg','-v','error','-y','-i',S,'-an','-vf',f"select='{sel}',setpts=N/24/TB,{g}",'-r','24','-c:v','libx264','-preset','veryfast','-crf','14','face.mp4'],check=True)
