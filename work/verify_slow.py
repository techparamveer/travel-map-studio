from slow import *
import json
from scipy.io import wavfile
f='../Travel Map 2026 - Slow Cut.mp4'
data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',f]))
video,audio=data['streams']
assert video['width']==1080 and video['height']==1920 and video['avg_frame_rate']=='24/1' and int(video['nb_frames'])==N
assert abs(float(audio['duration'])-float(video['duration']))<1/FPS
print(video['nb_frames'],video['duration'],audio['duration'],data['format']['size'])
fs,x=wavfile.read('audio/long.wav')
y=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',f,'-map','0:a:0','-f','s16le','-']),np.int16).reshape(-1,2)
for center in [1,15.25,29.68,44.12,58.55,75.9]:
 s=slice(int(fs*(center-.42)),int(fs*(center+.42)))
 corr=np.corrcoef(x[s].ravel().astype('float32'),y[s].ravel().astype('float32'))[0,1]
 print('audio',center,corr)
 assert corr>.973
err=[abs(snap(t)/FPS-ts(t)) for site in journey for t,k in site.hits]
print('max error (sec)',max(err))
assert max(err)<1/48+.00001
pipe=subprocess.Popen(['ffmpeg','-v','error','-xerror','-i',f,'-vf','scale=128:1920:flags=area,format=gray','-f','rawvideo','-'],stdout=subprocess.PIPE)
rows=[]
changes=[]
check()
for n in range(N):
 frame=np.frombuffer(pipe.stdout.read(1920*128),np.uint8).reshape(1920,128).astype(np.float32)
 roi=frame[555:1365:6]
 assert roi.std()>4 and 3<roi.mean()<250
 rows.append(np.abs(frame-frame[95:505].mean()).mean(axis=1))
 if n:changes.append((float(np.abs(roi-prev).mean()),n))
 prev=roi
assert not pipe.stdout.read() and pipe.wait()==0
ids=np.flatnonzero(np.quantile(np.array(rows),.9,axis=0)>14)
print('active',ids[0],ids[-1], 'fastest',sorted(changes,reverse=True)[:4])
assert (ids[0],ids[-1])==(555,1364)
cap=cv2.VideoCapture(f);tiles=[]
samples=[0,2.3,4.16,5.80,7.6,9.6,13.72,16.3,18.56,21.05,25.75,29.0,30.46,31.23,32.44,37.59,42.,48.04,51.35,55.75,57.32,59.,61.32,64.3,66.29,70.29,73.59,75.2,76.2,77.25]
for stamp in samples:
 cap.set(cv2.CAP_PROP_POS_FRAMES,round(stamp*FPS))
 ok,im=cap.read()
 assert ok
 tiles.append(cv2.resize(im[555:1365],(320,240),interpolation=cv2.INTER_AREA))
cv2.imwrite('checks/output.jpg',np.vstack([np.hstack(tiles[i:i+5]) for i in range(0,len(tiles),5)]))
print('PASS')
