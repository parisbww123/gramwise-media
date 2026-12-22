import cv2,numpy as np,onnxruntime as ort,subprocess,math,json,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W,H,F=1080,1920,24
SAF=(242,169,59);WH=(255,255,255);AUB=(42,21,51);MINT=(34,167,122);LIL=(201,184,216);MIST=(243,241,247)
ONLY=[int(float(x)*F) for x in sys.argv[1].split(',')] if len(sys.argv)>1 else None
T=json.load(open('t.json'));words=[(t,w) for t,w in T['words']];words.append((95.02,'These'));words.sort()
N=T['N'];B0,B1=T['bleep'];END=N+int(1.7*F)
fa=np.array(json.load(open('faces.json')),float);ks=np.arange(N)
def sm(c):
    y=np.interp(ks,fa[:,0],fa[:,c]);k=np.hanning(25);k/=k.sum();return np.convolve(np.pad(y,12,'edge'),k,'valid')
FX,FY,FW=sm(1),sm(2),sm(3)
def font(s,w=700):
    f=ImageFont.truetype('/home/claude/InstrumentSans.ttf',s);f.set_variation_by_axes([w]);return f
def serif(s):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf',s)
def ease(k):k=min(1,max(0,k));return 1-(1-k)**3
def pop(t,s,d=.18):return 0 if t<s else min(1,(t-s)/d)
def bl(dst,sp,x,y,a=1.):
    h,w=sp.shape[:2];x=int(x);y=int(y);x0,y0,x1,y1=max(0,x),max(0,y),min(W,x+w),min(H,y+h)
    if x1<=x0 or y1<=y0 or a<=0:return
    s=sp[y0-y:y1-y,x0-x:x1-x];m=s[...,3:4].astype(np.float32)*(a/255.);d=dst[y0:y1,x0:x1]
    dst[y0:y1,x0:x1]=(d*(1-m)+s[...,:3]*m).astype(np.uint8)
def ctr(dst,sp,cy,a=1.,cx=W/2):bl(dst,sp,cx-sp.shape[1]/2,cy-sp.shape[0]/2,a)
_c={}
def memo(fn):
    def g(*a,**k):
        q=(fn.__name__,a,tuple(k.items()))
        if q not in _c:_c[q]=fn(*a,**k)
        return _c[q]
    return g
@memo
def pill(t,s=46,bg=SAF,fg=AUB,tick=False):
    f=font(s);tw=int(f.getlength(t));p=int(s*.7);e=int(s*1.35) if tick else 0;h=int(s*1.75)
    im=Image.new('RGBA',((tw+2*p+e)*2,h*2),(0,0,0,0));d=ImageDraw.Draw(im);d.rounded_rectangle([0,0,im.width-1,im.height-1],h,fill=bg+(248,))
    if tick:
        r=s;cx=2*p+r;cy=h;d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=MINT+(255,));d.line([(cx-r*.42,cy+r*.02),(cx-r*.1,cy+r*.36),(cx+r*.46,cy-r*.32)],fill=WH,width=int(s*.24),joint='curve')
    im=im.resize((im.width//2,im.height//2),Image.LANCZOS);ImageDraw.Draw(im).text((p+e,h/2),t,font=f,fill=fg+(255,),anchor='lm');return np.array(im)
@memo
def cap(t,plate=False):
    f=font(80);ws=t.split(' ');sp=f.getlength(' ');tw=int(sum(f.getlength(w) for w in ws)+sp*(len(ws)-1));im=Image.new('RGBA',(tw+80,136),(0,0,0,0));d=ImageDraw.Draw(im)
    if plate:d.rounded_rectangle([0,0,tw+79,135],40,fill=(20,10,26,255))
    x=40
    for w in ws:
        key=any(k in w.lower() for k in('gramwise','month','free','600','moon','••','trademark','1,000'))
        d.text((x,68),w,font=f,fill=(SAF if key else WH)+(255,),anchor='lm',stroke_width=0 if plate else 8,stroke_fill=AUB+(240,));x+=f.getlength(w)+sp
    return np.array(im)
@memo
def txt(t,s,col,ser=False,w=700):
    f=serif(s) if ser else font(s,w);tw=int(f.getlength(t))+80;h=int(s*1.6)
    a=Image.new('RGBA',(tw,h),(0,0,0,0));ImageDraw.Draw(a).text((tw/2,h/2+4),t,font=f,fill=(20,10,25,190),anchor='mm');a=a.filter(ImageFilter.GaussianBlur(8))
    ImageDraw.Draw(a).text((tw/2,h/2),t,font=f,fill=col+(255,),anchor='mm');return np.array(a)
def ring(d,cx,cy,rr,wd):
    for a0,a1,c in[(250,355,SAF),(35,145,MINT),(172,208,LIL)]:
        d.arc([cx-rr,cy-rr,cx+rr,cy+rr],a0,a1,fill=c,width=int(wd))
        for an in(a0,a1):
            x=cx+(rr-wd/2)*math.cos(math.radians(an));y=cy+(rr-wd/2)*math.sin(math.radians(an));d.ellipse([x-wd/2,y-wd/2,x+wd/2,y+wd/2],fill=c)
    q=wd*.75;d.ellipse([cx-q,cy-q,cx+q,cy+q],fill=SAF)
def mklogo():
    f=font(80);tw=f.getlength('gramwise');im=Image.new('RGBA',(int(tw+270),168),(0,0,0,0));d=ImageDraw.Draw(im);d.rounded_rectangle([0,0,im.width-1,167],84,fill=AUB+(225,))
    ring(d,88,84,42,14);d.text((160,84),'gramwise',font=f,fill=WH,anchor='lm');d.text((166+tw,50),'™',font=font(36),fill=WH,anchor='lm');return np.array(im.resize((im.width//2,84),Image.LANCZOS))
LOGO=mklogo()
def canvas():
    im=Image.new('RGB',(W*2,H*2),AUB);return im,ImageDraw.Draw(im)
def fin(im):return np.array(im.resize((W,H),Image.LANCZOS))
def endcard():
    im,d=canvas();ring(d,W,1560,240,60);f=font(260);tw=f.getlength('gramwise');d.text((W,2040),'gramwise',font=f,fill=WH,anchor='mm');d.text((W+tw/2+12,1950),'™',font=font(88),fill=WH,anchor='lm')
    d.text((W,2270),'Free on the App Store and Google Play',font=font(92,500),fill=LIL,anchor='mm');o=fin(im);ctr(o,pill('Follow for month two',54),1330);return o
ENDC=endcard()
def tmcard():
    im,d=canvas();ring(d,W,1500,170,42);d.text((W,2560),'Trade mark applied for',font=font(92,500),fill=LIL,anchor='mm');return fin(im)
TMC=tmcard()
@memo
def word():
    f=font(156);im=Image.new('RGBA',(int(f.getlength('gramwise'))+20,240),(0,0,0,0));ImageDraw.Draw(im).text((10,120),'gramwise',font=f,fill=WH+(255,),anchor='lm');return np.array(im)
def procard():
    im,d=canvas();d.text((140,620),'New in',font=font(104,500),fill=LIL,anchor='lm');d.text((140,770),'Gramwise™ Pro',font=font(150),fill=WH,anchor='lm');return fin(im)
PRO=procard()
def reveal():
    im,d=canvas();d.text((W,2*545),'One month of Gramwise™',font=font(116),fill=MIST,anchor='mm');d.text((W,2*850),'downloads',font=font(120),fill=MIST,anchor='mm')
    def card(p,lab,x,y,w,h,crop=None):
        s=Image.open(p).convert('RGB');s=s.crop(crop) if crop else s;c=Image.new('RGB',(w*2,h*2),'white');k=min((w-50)*2/s.width,(h-36)*2/s.height);s=s.resize((int(s.width*k),int(s.height*k)),Image.LANCZOS)
        c.paste(s,((c.width-s.width)//2,(c.height-s.height)//2));m=Image.new('L',c.size,0);ImageDraw.Draw(m).rounded_rectangle([0,0,c.width-1,c.height-1],56,fill=255);im.paste(c,(x*2,y*2),m);d.text(((x+w/2)*2,(y-36)*2),lab,font=font(68,600),fill=LIL,anchor='mm')
    card('../ios_units.png','App Store',60,1030,470,340);card('../play.png','Google Play, 28 days',550,1030,470,340,(930,8,1120,116));return fin(im)
REV=reveal()
sess=ort.InferenceSession('/home/claude/ref/human.onnx',providers=['CPUExecutionProvider']);inp=sess.get_inputs()[0].name
def mask(rgb):
    x=cv2.resize(rgb,(320,320),interpolation=cv2.INTER_AREA).astype(np.float32)/255.;x=((x-[.485,.456,.406])/[.229,.224,.225]).transpose(2,0,1)[None].astype(np.float32)
    m=sess.run(None,{inp:x})[0][0,0];m=(m-m.min())/(m.max()-m.min()+1e-6);return cv2.GaussianBlur(np.clip((cv2.resize(m,(W,H),interpolation=cv2.INTER_CUBIC)-.55)/.35,0,1),(0,0),1.8)
# captions
FIX={'grandwise':'Gramwise™','gramwise':'Gramwise™','grandwise.co.uk':'gramwise.co.uk','program':'programme','1000':'1,000','app':'app'}
def fx(w):
    c=w.strip('.,?');l=c.lower()
    if l in FIX:return FIX[l]
    return c
caps=[];g=[]
for n,(t,w) in enumerate(words):
    x='••••' if (w=='1012' and t<10) else fx(w);
    if n+1<len(words) and x.lower()=='app' and words[n+1][1].startswith('Store'):x='App'
    if g and (len(g)==2 or t-g[-1][0]>.9):caps.append(g);g=[]
    g.append((t,x))
    if w[-1] in '.,?' :caps.append(g);g=[]
if g:caps.append(g)
C=[]
for i,q in enumerate(caps):
    e=caps[i+1][0][0] if i+1<len(caps) else N/F
    C.append((q[0][0],min(e,q[-1][0]+1.5),' '.join(x for _,x in q)))
HK=2.72;M2=(119.95,123.35);SC=[(23.85,27.03,'sA.mp4'),(48.62,52.0,'sB.mp4'),(52.0,55.62,'sC.mp4')];PC=(31.85,43.38);ME=(44.4,48.62);TM=(66.95,71.35);RV=(98.4,105.55)
NOCAP=[(0,HK),M2,(PC[0],PC[1]),ME,RV,(67.2,69.5)]
PL=[(32.6,'Ask Gramwise™'),(34.0,'Adaptive targets'),(35.4,'Weekly check-ins'),(36.8,'Gym programme'),(38.8,'Split shop'),(40.1,'Family mode'),(41.0,'Partner mode')]
CH=[(20.45,61.7,'The good',MINT,WH),(61.75,97.1,'The bad',LIL,AUB)]
# punch-ins
acc=0;tog=[]
for x,y in T['keep'][:-1]:acc+=y-x;tog.append(acc/F)
sent=[words[i+1][0]-.02 for i in range(len(words)-1) if words[i][1][-1]=='.']
ev=[];last=0
for t,kind in sorted([(t,0) for t in tog]+[(t,1) for t in sent]):
    if t-last>(1.1 if kind==0 else 4):ev.append(t);last=t
sc={}
def scr(path,k):
    if path not in sc:sc[path]=[cv2.VideoCapture(path),-1,None]
    s=sc[path]
    while s[1]<k:
        ok,f=s[0].read()
        if not ok:break
        s[2]=cv2.cvtColor(f,cv2.COLOR_BGR2RGB);s[1]+=1
    return s[2]
D=360;cm=np.zeros((D,D),np.uint8);cv2.circle(cm,(D//2,D//2),D//2-1,255,-1,cv2.LINE_AA)
CR=[(23.85,27.03),(31.85,43.38),(48.62,55.62),(66.95,71.35),(98.4,105.55)]
def wide(c):
    med=np.array([np.median(fa[max(0,q-4):q+5,c]) for q in range(len(fa))]);y=np.interp(ks,fa[:,0],med);k=np.hanning(61);k/=k.sum();return np.convolve(np.pad(y,30,'edge'),k,'valid')
GX,GY,GW=wide(1),wide(2),wide(3)
def cbox(i):
    t=i/F;r=next(((a,b) for a,b in CR if a-.05<=t<b+.05),None);w=np.median(GW[int(r[0]*F):int(r[1]*F)]) if r else GW[i]
    s=int(min(1060,w*1.6));x=int(min(max(GX[i]-s/2,0),W-s));y=int(min(max(GY[i]-s*.5,0),H-s));return x,y,s
def circ(ff,i):
    x,y,s=cbox(i);sp=np.zeros((D+20,D+20,4),np.uint8);cv2.circle(sp,(D//2+10,D//2+10),D//2+7,SAF+(255,),-1,cv2.LINE_AA)
    c=cv2.resize(ff[y:y+s,x:x+s],(D,D),interpolation=cv2.INTER_AREA);a=cm[...,None]/255.;sp[10:10+D,10:10+D,:3]=(sp[10:10+D,10:10+D,:3]*(1-a)+c*a);return sp
fd=subprocess.Popen('ffmpeg -v error -i face.mp4 -f rawvideo -pix_fmt rgb24 -'.split(),stdout=subprocess.PIPE)
if not ONLY:enc=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r {F} -i - -c:v libx264 -preset fast -crf 20 -maxrate 8M -bufsize 16M -pix_fmt yuv420p vid.mp4'.split(),stdin=subprocess.PIPE)
pm=None;ff=None
def depth(ff,t,t0,t1,beh,front,shift,i):
    global pm
    z=1+.05*(t-t0)/(t1-t0);M=np.float32([[z,0,W/2*(1-z)],[0,z,shift+H*.4*(1-z)]]);im=cv2.warpAffine(ff,M,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
    m=mask(im);pm=m if pm is None else .88*m+.12*pm
    fade=1-pop(t,t1-.12,.12);bg=cv2.convertScaleAbs(im,alpha=1-.2*fade)
    for s0,tx,sz,y in beh:ctr(bg,txt(tx,sz,WH,w=700),y+(1-ease(pop(t,s0,.2)))*26,ease(pop(t,s0,.2)))
    a=pm[...,None];o=(bg*(1-a)+im*a).astype(np.uint8)
    for s0,tx,sz,col,ser,y in front:k=ease(pop(t,s0,.2));ctr(o,txt(tx,sz,col,ser),y+(1-k)*26,k)
    return o
for i in range(END):
    if i<N:
        b=fd.stdout.read(W*H*3);ff=np.frombuffer(b,np.uint8).reshape(H,W,3) if len(b)==W*H*3 else ff
    if ONLY and i not in ONLY:continue
    t=i/F;j=min(i,N-1);circle=False;logo=True;plate=False
    src=ff
    if B0-.04<=t<=B1+.04 and i<N:
        src=ff.copy();x0,x1=int(FX[j]-FW[j]*.36),int(FX[j]+FW[j]*.36);y0,y1=int(FY[j]+FW[j]*.12),int(FY[j]+FW[j]*.62);r=src[y0:y1,x0:x1]
        q=cv2.GaussianBlur(cv2.resize(cv2.resize(r,(9,7),interpolation=cv2.INTER_AREA),(x1-x0,y1-y0),interpolation=cv2.INTER_CUBIC),(0,0),14);m=np.zeros(r.shape[:2],np.float32);cv2.ellipse(m,(m.shape[1]//2,m.shape[0]//2),(int(m.shape[1]*.42),int(m.shape[0]*.4)),0,0,360,1,-1);m=cv2.GaussianBlur(m,(0,0),16)[...,None];src[y0:y1,x0:x1]=(r*(1-m)+q*m).astype(np.uint8)
    act=next((s for s in SC if s[0]<=t<s[1]),None)
    if i>=N:
        k=ease((i-N)/6);o=cv2.addWeighted(ff,1-k,ENDC,k,0);logo=False
    elif t<HK:o=depth(src,t,0,HK,[(-1,'ONE MONTH',158,368)],[(-1,'on the App Store.',98,SAF,True,1440)],125,i);logo=False
    elif M2[0]<=t<M2[1]:
        if i==int(math.ceil(M2[0]*F)):pm=None
        o=depth(src,t,M2[0],M2[1],[(-1,'MONTH',250,300),(120.6,'TWO',250,520)] if False else [(-1,'MONTH TWO',158,415)],[(121.55,'even bigger.',120,SAF,True,1440)],0,i);logo=False
    elif act:
        s=scr(act[2],int((t-act[0])*F));k=ease((t-act[0])/.22);y=170;o=np.full((H,W,3),AUB,np.uint8);cw=920;ch=int(cw*(2348-y)/W);c=cv2.resize(s[y:2348],(cw,ch),interpolation=cv2.INTER_AREA)[:H-470]
        if 'cmk' not in _c:
            m=Image.new('L',(cw,H-470),0);ImageDraw.Draw(m).rounded_rectangle([0,0,cw-1,H],52,fill=255);_c['cmk']=np.array(m)[...,None]/255.
        m=_c['cmk'][:c.shape[0]];o[470:470+c.shape[0],80:80+cw]=(c*m+np.array(AUB)*(1-m)).astype(np.uint8);cv2.rectangle(o,(0,0),(0,0),AUB,-1);circle=True;plate=True
        if k<1 and act[2]!='sC.mp4':o=cv2.addWeighted(src,1-k,o,k,0)
    elif PC[0]<=t<PC[1]:
        o=PRO.copy();circle=True;logo=False
        for n,(s0,tx) in enumerate(PL):k=ease(pop(t,s0,.2));bl(o,pill(tx,56,MIST,AUB,True),70-(1-k)*60,520+n*128,k)
        if t<PC[0]+.2:o=cv2.addWeighted(src,1-pop(t,PC[0],.2),o,pop(t,PC[0],.2),0)
    elif TM[0]<=t<TM[1]:
        o=TMC.copy();circle=True;logo=False;w=word();ctr(o,w,1040);k=pop(t,67.35,.22);s=1+1.6*(1-ease(k))
        if k>0:
            q=txt('™',int(110*1),SAF);q=cv2.resize(q,None,fx=s,fy=s);ctr(o,q,985,k,W/2+w.shape[1]/2+38)
        plate=True
    elif RV[0]<=t<RV[1]:
        o=REV.copy();circle=True;logo=False;n=int(round(1012*ease((t-99.1)/1.6)));q=1+.08*max(0,1-abs(t-100.75)/.14)
        sp=txt(f'{n:,}',230,SAF);sp=sp if q<1.005 else cv2.resize(sp,None,fx=q,fy=q);ctr(o,sp,700,pop(t,99.05,.12))
        if t>=104.6:ctr(o,pill('Target was 1,000',56,MIST,AUB,True),1490,ease(pop(t,104.6,.2)))
    else:
        z=1.0 if sum(e<=t+1e-6 for e in ev)%2==0 else 1.13;o=src
        if z>1:
            cw,chh=int(W/z),int(H/z);x=int(min(max(FX[j]-cw/2,0),W-cw));y=int(min(max(FY[j]-chh*.42,0),H-chh));o=cv2.resize(src[y:y+chh,x:x+cw],(W,H),interpolation=cv2.INTER_CUBIC)
        else:o=src.copy()
        if 2.8<=t<8.2:ctr(o,pill('Real number at the end',50),1600,min(ease(pop(t,2.8,.2)),1-pop(t,8.0,.2)))
        if ME[0]<=t<ME[1]:
            if t<46.4:ctr(o,txt('200 meals',150,WH),1440,ease(pop(t,ME[0],.2)))
            else:n=int(200+400*ease((t-46.4)/.7));ctr(o,txt(f'{n}{"+" if n>=600 else ""} meals',165,SAF),1440)
    if circle:
        c=circ(src,j);t0=next(s for s in [x[0] for x in SC if x[0]!=52.0]+[PC[0],TM[0],RV[0]][::1] if s<=t and t-s<13 and True) if False else 0;bl(o,c,W-c.shape[1]-36,70)
    if HK<=t<N/F:
        if logo:bl(o,LOGO,40,110)
        if logo:
            for a,b,tx,bg,fg in CH:
                if a<=t<b:p=pill(tx,44,bg,fg);bl(o,p,40 if act else W-40-p.shape[1],220 if act else 112,ease(pop(t,a,.2)))
        if not any(a<=t<b for a,b in NOCAP):
            for a,b,tx in C:
                if a<=t<b:ctr(o,cap(tx,plate),1450 if not plate else 1480);break
    if ONLY:cv2.imwrite(f'c_{t:06.2f}.jpg',cv2.cvtColor(cv2.resize(o,(360,640),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2BGR))
    else:enc.stdin.write(o.tobytes())
if not ONLY:enc.stdin.close();enc.wait()
