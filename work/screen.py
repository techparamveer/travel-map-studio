from exclude import BLOCKED, REMOVED_STOP_PHOTOS
import os,sys,ctypes as C,json,cv2,numpy as np,math,time
from pathlib import Path
from datetime import datetime
from math import pi,sin,cos,atan2,asin,sqrt,exp,radians as rad
os.chdir(Path(__file__).parent)
cv2.setNumThreads(2)
sizes=json.load(open('art/sizes.json')) if Path('art/sizes.json').exists() else {}
class Engine:
    def __init__(self,scale,photos=True,*,photo_keys=None,photo_dir=None):
        if not all((Path('art')/(k+'.bin')).exists() for k in ['world','bathy','america','europe','borders','clouds']):
            import subprocess
            for s in ['textures.py','cloud.py']:subprocess.run([sys.executable,s],check=True)
        self.scale=scale
        self.w,self.h=round(1080*scale),round(1920*scale)
        self.app=C.CDLL('./globe.dylib')
        self.app.upload.argtypes=(C.c_int,C.c_void_p,C.c_int)
        self.app.frame.argtypes=(C.c_void_p,)*4
        self.photolist=list(sizes if photo_keys is None else photo_keys) if photos else []
        if set(self.photolist) & (BLOCKED | REMOVED_STOP_PHOTOS):
            raise ValueError("This historical cut includes excluded photos. Use bounce18 or Avalon.")

        if not self.app.setup(self.w,self.h,max(len(self.photolist),2)):
            raise RuntimeError('Failed to initialize Metal. Check the GPU and the Earth textures.')
        for i,k in enumerate(self.photolist):
            file = Path(photo_dir or globals().get('FOLDER','graded')) / (k+'.jpg')
            image = cv2.imread(str(file))
            if image is None:
                raise ValueError(f'Cannot read {file}')
            data = cv2.cvtColor(image,cv2.COLOR_BGR2RGBA)
            if data.shape != (1280,1280,4):
                raise ValueError(f"Invalid texture dimensions for {k}")
            self.app.upload(i,data.ctypes.data,len(self.photolist))
        self.buf=np.empty((self.h,self.w,4),np.uint8)
        self.lines=np.zeros_like(self.buf)
        self.hud=np.zeros_like(self.buf)
        self.p=np.zeros((128,4),np.float32)
        self.p[3,3]=scale
    def render(self):
        self.app.frame(*(a.ctypes.data for a in [self.p,self.lines,self.hud,self.buf]))
        return self.buf
def sun(t):
    day=t.timetuple().tm_yday
    hr=t.hour+t.minute/60+t.second/3600
    k=2*pi/365*(day-1+(hr-12)/24)
    corr=229.18*(.000075+.001868*cos(k)-.032077*sin(k)-.014615*cos(2*k)-.040849*sin(2*k))
    decl=.006918-.399912*cos(k)+.070257*sin(k)-.006758*cos(2*k)+.000907*sin(2*k)-.002697*cos(3*k)+.00148*sin(3*k)
    return rad(180-15*hr-corr/4),decl
if __name__=='__main__':
    e=Engine(.5,False)
    samples=[(-30,35,501,17),(4,51,5700,11),(-74,41,6900,3),(-31,45,600,18),(4,52,10300,20),(-20,48,1100,21)]
    out=[]
    for j,(lon,lat,r,h) in enumerate(samples):
        e.p[0]=e.p[2]=[540,960,r,0]
        e.p[1]=[rad(lon),rad(lat),*sun(datetime(2026,8,12,h))]
        e.p[3,:2]=e.p[1,:2]
        out.append(cv2.cvtColor(e.render(),cv2.COLOR_RGBA2BGR))
    cv2.imwrite('test.jpg',np.vstack([np.hstack(out[:3]),np.hstack(out[3:])]))
