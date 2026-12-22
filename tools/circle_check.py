# every circle frame in OLD and NEW: correlation with previous frame's circle + face detected
import cv2,numpy as np,sys
R=[(23.85,27.03),(31.85,43.38),(48.62,55.62),(66.95,71.35),(98.4,105.55)]
c=cv2.CascadeClassifier('/home/claude/haar.xml')
for p in sys.argv[1:]:
    v=cv2.VideoCapture(p);i=0;pr=None;sp=[];nf=0;n=0;tl=[]
    while True:
        ok,f=v.read()
        if not ok:break
        t=i/24
        if any(a<=t<b for a,b in R):
            q=cv2.cvtColor(f[80:440,674:1034],cv2.COLOR_BGR2GRAY);n+=1
            first=any(0<=t-a<.3 for a,_ in R)
            if pr is not None and not first:
                d=float(cv2.absdiff(q,pr).mean())
                if d>14:sp.append((round(t,2),round(d)))
            if not len(c.detectMultiScale(q,1.05,3,minSize=(110,110))):nf+=1;tl.append(round(t,2))
            if n%14==0:tl2=cv2.resize(f[70:450,660:1044],(130,130));globals().setdefault('S'+p,[]).append(tl2)
            pr=q
        i+=1
    print(p,'circle frames',n,'| jumps',sp[:40],'| no face detected',nf,tl[:30])
    S=globals()['S'+p];rows=[np.hstack((S[k:k+15]+[np.zeros((130,130,3),np.uint8)]*15)[:15]) for k in range(0,len(S),15)];cv2.imwrite('circ_'+p.split('.')[0]+'.jpg',np.vstack(rows))
