import numpy as np
from scipy.io.wavfile import read
from scipy.signal import find_peaks
sr,w=read('audio.wav')
n=1024
s=np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(w,n)[::24]*np.hanning(n)))
features=np.maximum(np.diff(np.log1p(s[:,1:245]/12000),axis=0),0).sum(axis=1)
p=find_peaks(features,distance=150,prominence=features.max()*.27)[0]
k=np.arange(0,22)
beats=.112782+np.arange(22)*120/133
print(np.round(beats,3));print(np.round(beats*30,2))
print([(round(float(i/1000+.02),3),int(features[i]/features.max()*100)) for i in p])
