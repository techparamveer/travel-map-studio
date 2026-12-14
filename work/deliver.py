"""Render the full track to a private staging file before replacing any result."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time
import numpy as np
from film import Film, TRACK, makeEngine
from exclude import BLOCKED

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "Travel Map 2026 - So American.mp4"
GAIN_DB = -9.0

def render(movie, scratch, *, song=TRACK, bitrate='13M'):
    video = scratch / 'render.mp4'
    opts = [
        'ffmpeg', '-hide_banner', '-nostdin', '-v', 'error', '-y',
        '-f','rawvideo','-video_size','1080x1920','-pixel_format','rgba',
        '-framerate',str(movie.fps),'-i','pipe:0','-i',str(song),
        '-map','0:v:0','-map','1:a:0','-map_metadata','-1',
        '-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=1',
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-c:v','h264_videotoolbox','-b:v',bitrate,
        '-g','135','-profile:v','high',
        '-af',f'volume={GAIN_DB}dB','-c:a','aac','-b:a','320k','-ar','44100','-movflags','+faststart',
        '-metadata','title=My 2026 travel map – so american',
        '-metadata','comment=Music: so american by Olivia Rodrigo. Earth imagery: NASA Earth Observatory. Boundaries: Natural Earth.',str(video)]
    engine=makeEngine(1.,photo_keys=movie.pic)
    if set(engine.photolist)!=set(movie.pic) or BLOCKED.intersection(engine.photolist):
        raise ValueError("Unapproved photo in renderer")
    started=time.monotonic()
    with subprocess.Popen(opts,stdin=subprocess.PIPE) as proc:
        for n in range(movie.N):
            raw=movie.render(engine,n)
            if not getattr(movie,'full_bleed',False):
                if n==0:stock=raw[:535].copy()
                if not np.array_equal(stock,raw[:535]):raise ValueError(f'Moving grain at {n}')
            proc.stdin.write(memoryview(raw))
            if n%300==0:print(n,movie.N,round(time.monotonic()-started,1),flush=True)
        proc.stdin.close()
        if proc.wait()!=0:raise RuntimeError("Encoder failed")
    print('Encoded',video.stat().st_size,round(time.monotonic()-started,1),flush=True)
    return video

def main():
    movie=Film()
    movie.audit()
    with TemporaryDirectory(dir=ROOT/'work'/'checks',prefix='delivery-') as tmp:
        video=render(movie,Path(tmp))
        subprocess.run(['ffmpeg','-v','error','-nostdin','-xerror','-i',video,'-map','0:v:0','-map','0:a:0','-f','null','-'],check=True)
        video.replace(DEST)
        print(DEST,flush=True)
if __name__=='__main__': main()
