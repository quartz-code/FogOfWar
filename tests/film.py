import cv2 as cv,numpy as np,subprocess,sys
from pathlib import Path
cv.setNumThreads(1)
v=Path('../views')
idx=sys.argv[1]
p=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt bgr24 -s 1920x1080 -r 24 -i - -c:v libx264 -threads 2 -preset veryfast -crf 21 -pix_fmt yuv420p'.split()+['../part'+idx+'.mp4'],stdin=subprocess.PIPE)
def show(name,seconds,z=1):
 files=sorted(Path('../capture').glob(name[1:]+'-*.jpg')) if name.startswith('@') else [next(v.glob(name+'*.png'))]
 if not files:return
 last=-1
 for n in range(seconds*24):
    i=n*len(files)//(seconds*24)
    if i!=last:
        a=cv.imread(str(files[i]));last=i
        h,w=a.shape[:2]
        if w<h:
            a=cv.copyMakeBorder(a,0,0,(int(h*16/9)-w)//2,(int(h*16/9)-w)//2,cv.BORDER_CONSTANT,value=(29,29,29))
        if z==1:b=cv.resize(a,(1920,1080),interpolation=cv.INTER_AREA)
    if z!=1:
        t=n/(seconds*24);s=w/1920/(1+(z-1)*t*t*(3-2*t))
        b=cv.warpAffine(a,np.float32([[s,0,w/2-960*s],[0,s,h/2-540*s]]),(1920,1080),flags=cv.WARP_INVERSE_MAP|cv.INTER_LINEAR)
    p.stdin.write(b.tobytes())
if idx=='1':
 for name,d,z in [('18_',3,1),('04_',7,1.96),('07_',4,1.06),('02_',5,1.6),('05_',4,1.03),('03_',5,1.72),('06_',4,1.04),('11_',4,1.09)]:show(name,d,z)
else:
 for name in ['A_map','23_','B_map','24_','25_','27_','editor','clock','@clock','sunset','19_','@rain','20_','21_','@war','22_','26_']:show(name,2)
p.stdin.close()
assert not p.wait()
