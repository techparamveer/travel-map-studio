"""Check the song, the locked-off countries, and the final decoded photo cues."""
import json
from pathlib import Path
import subprocess
import cv2
import numpy as np
from deliver import Film, DEST, TRACK, BLOCKED, GAIN_DB
from paper import Projection

def audio(path, gain):
    raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',path,'-map','0:a:0',
                                 '-af',f'volume={gain}dB','-ac','1','-ar','12000','-f','f32le','-'])
    return np.frombuffer(raw,np.float32)

def check():
    film=Film()
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',DEST]))['streams']
    video,sound=streams
    print(video['width'],video['height'],video['avg_frame_rate'],video['duration'],sound['duration'],DEST.stat().st_size)
    assert (video['width'],video['height'],video['avg_frame_rate'],int(video['nb_frames']))==(1080,1920,'15/1',film.N)
    assert abs(float(sound['duration'])-film.length)<1/film.fps
    assert abs(float(sound['start_time'])-float(video['start_time']))<.001
    reference=audio(TRACK,GAIN_DB)
    src=audio(DEST,0.)
    sz=min(len(src),len(reference))
    correlation=np.corrcoef(reference[:sz],src[:sz])[0,1]
    print('full track correlation',correlation)
    assert correlation>.993
    errors=[]
    seen=set()
    for n in range(film.N):
        t=n/film.fps
        cam,_,_,w=film.rig(t)
        proj=Projection(cam)
        cards=film.pictures(t,proj,w)
        for c in cards.values():
            assert c.key not in BLOCKED and c.tilt==0 and c.border==0
            seen.add(c.key)
        if n in film.f:
            j=film.f.index(n)
            assert cards[j].key==film.pic[j]
            errors.append(abs(film.exact[j]-t))
        if 1.0<t<156. and not film.flight(n):
            assert np.max(np.abs(proj(__import__('timeline').journey[film.sites[film.idx(n)]].at)-[540,1244]))<.01
    assert seen==set(film.pic) and max(errors)<.5/film.fps
    assert '8037' in seen and '8027' not in seen
    print(len(seen),'photos, worst timing error',round(max(errors)*1000,2),'ms, all stationary map samples checked')
    cap=cv2.VideoCapture(str(DEST)); samples=[]
    for sec in (1.44,14.9,23.96,30.91,49.5,51.29,88.23,92.54,94.2,98.85,102.99,109.43,114.37,138.,151.4,159.02,161.61,165.5,167.21,169.1):
        cap.set(cv2.CAP_PROP_POS_FRAMES,round(sec*film.fps))
        ok,bgr=cap.read()
        assert ok
        samples.append(cv2.resize(bgr[555:1365],(320,240),interpolation=cv2.INTER_AREA))
        if sec==94.2:cv2.imwrite('checks/airport-now.jpg',bgr[555:1365])
    cap.release()
    cv2.imwrite('checks/final-film.jpg',np.vstack([np.hstack(samples[j:j+4]) for j in range(0,len(samples),4)]))
    print('PASS')
if __name__=='__main__':check()
