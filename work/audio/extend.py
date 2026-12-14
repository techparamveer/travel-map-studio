"""Extend the travel cut by complete 32-beat phrases without retiming audio."""
from pathlib import Path
import argparse, subprocess
from fractions import Fraction
import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent
FS = 44100
BEAT = Fraction(60, 133)
PHRASE = FS * BEAT * 32
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--long', action='store_true', help='Add four phrases and write long.wav.')
EXTRA = 4 if parser.parse_args().long else 3
intro = subprocess.check_output(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(ROOT.parent/'reference.mp4'),
                                 '-map', '0:a:0', '-ar', str(FS), '-ac', '2', '-f', 's16le', '-'])
src = np.frombuffer(intro, '<i2').reshape(-1, 2)
n = len(src) + round(EXTRA*PHRASE)
out = np.zeros((n, 2), np.int16)
out[:len(src)] = src
# Two nearly identical kick decays occur exactly 32 beats apart. Crossfade the
# coincident waveforms with complementary cosine weights to retain kick level.
start, end = round(.800 * FS), round(.835 * FS)
f = np.sin(np.linspace(0, np.pi/2, end-start)[:, None])**2
for i in range(1, EXTRA+1):
    offset = round(i*PHRASE)
    mix = out[offset+start:offset+end]
    a, b = mix.astype(float), src[start:end].astype(float)
    corr = np.corrcoef(a.ravel(), b.ravel())[0,1]
    assert corr > .98
    cross = a*(1-f) + b*f
    level_db = 10*np.log10(np.mean(cross**2)/(.5*np.mean(a*a+b*b)))
    mix[:] = np.rint(cross).astype(np.int16)
    out[offset+end:offset+len(src)] = src[end:]
    print(f'Join {i} from {(offset+start)/FS:.6f} to {(offset+end)/FS:.6f}s. Stereo correlation {corr:.5f}, level delta {level_db:+.3f} dB.')
assert np.array_equal(out[:round(PHRASE)+start],src[:round(PHRASE)+start])
assert np.array_equal(out[round(EXTRA*PHRASE)+end:],src[end:])
path = ROOT / ('long.wav' if EXTRA == 4 else 'extended.wav')
wavfile.write(path, FS, out)
fs, chk = wavfile.read(path)
assert fs == FS and np.array_equal(chk,out)
print(f'{n} frames, {n/FS:.9f}s. Peak {20*np.log10(np.max(np.abs(out))/32768):.2f} dBFS. Original intro and last phrase verified.')
print(f'{n*24/FS:.6f} frames at 24 fps, nearest {round(n*24/FS)} frames.')
