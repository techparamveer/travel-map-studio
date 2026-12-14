import subprocess
from pathlib import Path
import numpy as np
from scipy import signal
def decode(name,fs=12000):
 return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',Path(__file__).parent/name,'-map','0:a:0','-ac','1','-ar',str(fs),'-f','f32le','-']),np.float32)
if __name__=='__main__':
 a=decode("so american - full.mp3")
 s=decode('so-american.mp3')
 print('length',len(a)/12000, 'peak',np.abs(a).max())
 r=signal.correlate(a,s,mode='valid')
 print('preview starts at',np.argmax(r)/12000,'correlation',r.max()/np.sqrt(np.sum(s**2)*np.sum(a[np.argmax(r):np.argmax(r)+len(s)]**2)))
 for lo,hi in [(42,122),(140,320),(3000,5500)]:
  f=signal.sosfilt(signal.butter(5,[lo,hi],fs=12000,btype='bandpass',output='sos'),a)
  e=np.sqrt(np.mean(np.pad(f,(0,-len(f)%40)).reshape(-1,40)**2,axis=1))
  print(lo)
  for start in range(0,160,20):
   y=e[start*300:(start+20)*300]
   freqs,amp=signal.periodogram(y,fs=300,nfft=180000)
   band=(freqs>3.0)&(freqs<3.13)
   j=np.argmax(amp*band)
   print('%.0f bpm %.2f phase %.4f rel %.4f'%(start,freqs[j]*60,(-np.angle(np.sum(y*np.exp(-2j*np.pi*(np.arange(len(y))/300+start)*184/60)))/(2*np.pi*184/60))%(60/184),abs(np.sum(y*np.exp(-2j*np.pi*(np.arange(len(y))/300)*184/60)))/np.sum(y)))
  p=signal.find_peaks(e,distance=65,prominence=.2*np.quantile(e,.99))[0]
  print(' '.join('%.3f/%d'%(i/300,round(e[i]*100)) for i in p if (i<300*6 or i>300*159) and e[i]>.37*np.quantile(e,.99)))
 print('dB',[(int(t),'%.1f'%(20*np.log10(np.std(a[t*12000:(t+1)*12000])+1e-7))) for t in range(153,170)])
