from score import decode
import numpy as np
from scipy import signal
a=decode('so american - full.mp3')
fs=12000
def band(lo,hi):
    return signal.sosfilt(signal.butter(4,[lo,hi],fs=fs,btype='bandpass',output='sos'),a)
f=band(140,320)
p=band(650,4900)
x=band(2800,5600)
e=np.sqrt(np.mean(np.pad(f,(0,-len(f)%24)).reshape(-1,24)**2,axis=1))
peak=signal.find_peaks(e,distance=95,prominence=.18)[0]
tt=peak/500
hits=tt[e[peak]>.45]
print('200 Hz',len(hits))
for i in range(0,165,5):
 print(i,' '.join('%.3f'%j for j in hits[(hits>=i)&(hits<i+5)]))
for start in [.94,2.21,12.5,42.18,102.8,149.95]:
 left=peak[np.argmin(abs(peak/500-start))]*24-360
 take=p[left:left+990]
 mix=signal.correlate(p,take,mode='valid')
 sim=mix/(np.sqrt(np.maximum(0,signal.fftconvolve(p**2,np.ones_like(take),'valid'))*(take@take))+.01)
 best=signal.find_peaks(sim,distance=2800,height=.3)[0]
 print('template',left/12000,'count',len(best),'examples',np.round(best[:14]/12000,3),np.round(best[-9:]/12000,3))
