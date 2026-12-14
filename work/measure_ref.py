import cv2, numpy as np, subprocess
from scipy import signal
a=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i','newref.mp4','-ac','1','-ar','24000','-f','f32le','-']),np.float32)
print('length',len(a)/24000)
for lo,hi in [(32,158),(1800,9600)]:
 f=signal.sosfilt(signal.butter(5,[lo,hi],fs=24000,btype='bandpass',output='sos'),a)
 e=np.sqrt(np.mean(np.pad(f,(0,-len(f)%120)).reshape(-1,120)**2,axis=1))
 p=signal.find_peaks(e,distance=46,prominence=.18*np.quantile(e,.99))[0]
 print(lo, 'peak times',[(round(i*.005,3),int(e[i]*100)) for i in map(int,p)])
 r=signal.correlate(e-e.mean(),e-e.mean())[len(e)-1:]
 print('corr',[(round(i*.005,3),round(float(r[i]/r[0]),2)) for i in sorted(list(map(int,signal.find_peaks(r,distance=15)[0])),key=lambda i:-r[i])[:8]])
cap=cv2.VideoCapture('newref.mp4')
frames=[];delta=[]; rows=[]
for i in range(430):
 ok,im=cap.read()
 assert ok
 f=cv2.resize(im,(160,120),interpolation=cv2.INTER_AREA)
 if i:delta.append(np.abs(f.astype(float)-last).mean())
 last=f.copy()
 if i%3==0:
  cv2.putText(f,str(i),(2,114),cv2.FONT_HERSHEY_PLAIN,.95,(0,0,0),3)
  cv2.putText(f,str(i),(2,114),cv2.FONT_HERSHEY_PLAIN,.95,(255,255,255),1)
  frames.append(f)
cv2.imwrite('checks/ref2.jpg',np.vstack([np.hstack(frames[i:i+12]) for i in range(0,len(frames),12)]))
print('motion',[(int(i+1),round((int(i)+1)/30,3),int(delta[i])) for i in signal.find_peaks(delta,distance=15,height=10)[0]])
print('all motion',' '.join(str(round(a)) for a in delta[:115]))
