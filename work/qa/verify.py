"""Check a travel reel locally. Usage: .venv/bin/python work/qa/verify.py <file.mp4>"""
import argparse
from pathlib import Path
import subprocess as sub
import json, hashlib
from fractions import Fraction
import numpy as np

ref = Path(__file__).resolve().parents[1] / 'reference.mp4'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('candidate', type=Path)
file=parser.parse_args().candidate.resolve()

def probe(path):
    return json.loads(sub.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
def extract(path, *fmt):
    return sub.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-map','0:a:0',*fmt,'-'])
def sound(path):
    encoded=extract(path,'-c:a','copy','-f','data')
    pcm=extract(path,'-c:a','pcm_s16le','-f','s16le')
    return tuple(hashlib.sha256(x).hexdigest() for x in (encoded,pcm))
meta=probe(file)
v=next(s for s in meta['streams'] if s['codec_type']=='video')
a=next(s for s in meta['streams'] if s['codec_type']=='audio')
fps=float(Fraction(v['avg_frame_rate']))
width,height=v['width'],v['height']
seconds=float(v['duration'])
fail=[]
if width!=1080 or height!=1920 or v.get('sample_aspect_ratio','1:1') not in ['1:1','N/A']:fail.append('canvas')
if abs(seconds-19.6)>.5/fps:fail.append('duration')
ref_audio=sound(ref)
cand_audio=sound(file) if file!=ref else ref_audio
offset=float(a['start_time'])-float(v['start_time'])
if abs(offset)>.001:fail.append('start offset')
if cand_audio!=ref_audio:fail.append('audio')
print(f"{v['codec_name']} {width}x{height}, {fps:.3f}fps, {seconds:.3f}s, {a['codec_name']} stereo={a['channels']==2}, A/V offset={offset:.6f}s")
print(f"Exact AAC stream = {cand_audio[0]==ref_audio[0]}, decoded PCM = {cand_audio[1]==ref_audio[1]} ({cand_audio[1][:16]})", flush=True)
# Preserve every row while reducing horizontal samples to speed up range checks.
proc=sub.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(file),'-map','0:v:0','-vf','scale=128:1920:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-'],stdout=sub.PIPE)
hi=1920
n=128*hi
rows=[]; bars=[]; blank=[]; flashes=[]; jumps=[]; prev=None; older=None
while True:
    chunk=proc.stdout.read(n)
    if not chunk: break
    if len(chunk)!=n:raise ValueError('Frame cut short')
    g=np.frombuffer(chunk,np.uint8).reshape(hi,128).astype(np.float32)
    i=len(rows)
    bar=float(g[50:510:20].mean())
    rows.append(np.abs(g-bar).mean(axis=1))
    bars.append(max(rows[-1][:547].max(),rows[-1][1374:].max()))
    roi=g[555:1365:6,:]
    if roi.std()<2. or roi.mean()<=3 or roi.mean()>=252:blank.append(round(i/fps,3))
    if prev is not None:
        jumps.append((float(np.abs(roi-prev).mean()),i/fps))
    if older is not None:
        delta=prev-(older+roi)*.5
        if abs(delta.mean())>=35 and np.mean(np.abs(older-roi))<25 and (np.abs(delta)>45).mean()>.45:
            flashes.append(round((i-1)/fps,3))
    older,prev=prev,roi.copy()
if proc.wait()!=0:fail.append('decode')
if len(rows)!=round(fps*seconds):fail.append('frame count')
if blank:fail.append('blank frames')
if flashes:fail.append('one-frame flashes')
# Active rows differ from the continuous sky-coloured matte at some point in the reel.
activity=np.quantile(np.asarray(rows),.9,axis=0)
active=np.flatnonzero(activity>14)
if not len(active):raise ValueError('No image found')
start,end=int(active.min()),int(active.max())+1
if abs(start-555)>2 or abs(end-1365)>2 or max(bars)>10:fail.append('active area')
print(f"{len(rows)} frames decoded. Active rows [{start}, {end}) = 1080x{end-start}, matte deviation {max(bars):.2f}/255.")
print(f"Blank frames {blank[:10]}, isolated flashes {flashes[:10]}. Largest changes: "+' '.join(f'{t:.3f}s ({d:.1f})' for d,t in sorted(jumps,reverse=True)[:5]))
print('PASS' if not fail else 'REVIEW '+', '.join(fail))
raise SystemExit(int(bool(fail)))
