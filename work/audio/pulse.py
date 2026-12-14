import numpy as np,subprocess
from scipy import signal
from pathlib import Path
f=Path(__file__).with_name('so-american.mp3')
a=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','44100','-f','f32le','-']),np.float32)
print('duration',len(a)/44100,'peak',abs(a).max())
for lo,hi in [(30,105),(140,320),(2500,15000)]:
 x=signal.sosfilt(signal.butter(4,[lo,hi],fs=44100,btype='bandpass',output='sos'),a)
 e=np.sqrt(np.mean(np.pad(x,(0,-len(x)%147)).reshape(-1,147)**2,axis=1))
 r=signal.correlate(e-e.mean(),e-e.mean())[len(e)-1:]
 p=signal.find_peaks(e,distance=57,prominence=.215*np.quantile(e,.99))[0]
 print(lo,'corr',[(round(i/300,3),round(float(r[i]/r[0]),2)) for i in sorted(list(map(int,signal.find_peaks(r[30:],distance=13)[0]+30)),key=lambda i:-r[i])[:11]])
 print(' '.join('%.3f/%d'%(i/300,round(e[i]*100)) for i in p if e[i]>.45*np.quantile(e,.99)))
 freqs,amp=signal.periodogram(e,fs=300,nfft=360000)
 band=(freqs>2.0)&(freqs<3.6)
 j=np.argmax(amp*band)
 print('bpm',freqs[j]*60,'phase',-np.angle(np.sum(e*np.exp(-2j*np.pi*np.arange(len(e))*freqs[j]/300)))/(2*np.pi*freqs[j]))
print('edges', ['%.1f'%(20*np.log10((t@t/len(t))**.5)) for t in np.array_split(a[-44100:],20)])
