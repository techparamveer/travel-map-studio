"""Render the existing 18 fps edit to the supplied clip's 61:45 frame."""
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from bounce18 import Bounce18
from deliver import ROOT
from paper import makeEngine

SOURCE = Path(__file__).resolve().parent / 'audio' / 'Avalon.m4a'
SIZES = [(1464, 1080), (976, 720)]
OUTPUT = {size: ROOT / f'Travel Map 2026 - Avalon {size[1]}p.mp4' for size in SIZES}


def streams(path):
    return json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', path
    ]))['streams']


def main():
    movie = Bounce18(False)
    movie.name = 'Avalon'
    movie.audit()
    audio = next(s for s in streams(SOURCE) if s['codec_type'] == 'audio')
    assert (audio['codec_name'], audio['time_base']) == ('aac', '1/44100')
    assert float(audio['duration']) >= movie.length
    width, height = SIZES[0]
    engine = makeEngine(width/1080, photo_keys=movie.pic)
    top = round(960*engine.scale - height/2)
    # Only draw from the active map. Both cropped edges lie inside the paper.
    assert top > 555*engine.scale and top+height < 1365*engine.scale
    with TemporaryDirectory(prefix='avalon-', dir=ROOT/'work'/'checks') as tmp:
        args = ['ffmpeg', '-v', 'error', '-nostdin', '-f', 'rawvideo',
                '-pixel_format', 'rgba', '-video_size', f'{width}x{height}',
                '-framerate', str(movie.fps), '-i', 'pipe:0', '-i', SOURCE]
        for w,h in SIZES:
            # Preserve AAC packets, including the source encoder delay. Limit
            # the final packet to the exact end of picture before the app tag.
            args += [
                '-map','0:v:0','-map','1:a:0','-map_metadata','-1','-map_chapters','-1',
                '-t',str(movie.length),'-c:a','copy','-bsf:a',
                f"setts=duration='min(DURATION,{44100*movie.length}-PTS)'",
                '-vf', f'scale={w}:{h}:out_color_matrix=bt709:out_range=tv:'
                       'flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1',
                '-c:v','libx264','-preset','fast','-crf','16','-profile:v','high',
                '-g','72','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                '-movflags','+faststart','-metadata','title=My 2026 travel map – Avalon',
                '-metadata','comment=Music: chandol – Avalon. Earth imagery: NASA Earth Observatory. Boundaries: Natural Earth.',
                Path(tmp)/f'{h}.mp4']
        with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
            for n in range(movie.N):
                frame = movie.render(engine, n)
                encoder.stdin.write(memoryview(frame[top:top+height]))
                if n % 180 == 0:
                    print(n, movie.N, flush=True)
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('Encoding failed')
        for size, dest in OUTPUT.items():
            file = Path(tmp)/f'{size[1]}.mp4'
            vs, sound = streams(file)
            assert (vs['width'],vs['height']) == size and vs['display_aspect_ratio']=='61:45'
            assert vs['avg_frame_rate']=='18/1' and int(vs['nb_frames']) == movie.N
            assert float(vs['duration']) == float(sound['duration']) == movie.length
            assert float(vs['start_time']) == float(sound['start_time']) == 0
            file.replace(dest)
            print(dest, dest.stat().st_size, flush=True)


if __name__ == '__main__':
    main()
