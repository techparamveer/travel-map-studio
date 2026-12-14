"""Resolve the reel on a drum accent and let its own sound decay across the globe."""
from pathlib import Path
import subprocess
import numpy as np
from scipy import signal
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
FS = 44_100
LOOP = 625_985
BEAT = LOOP / 30
LENGTH = round(7 * BEAT)
FADE = round(.098 * FS), round(.143 * FS)


def ramp(t, begin, finish):
    u = np.clip((t - begin) / (finish - begin), 0., 1.)
    return np.sin(.5 * np.pi * u)**2


def low(source, cutoff):
    return signal.sosfiltfilt(signal.butter(4, cutoff, fs=FS, output='sos'), source, axis=0)


def arrangement(src):
    # Extend the original bass figure with the last two matching beats. The
    # next two beats come from its tonic figure, then one last downbeat.
    # Both phrases already contain their own drum transients and hi-hats.
    sec = np.arange(LENGTH)[:, None] / FS
    t = np.arange(LENGTH)[:, None] / BEAT
    old = src[LOOP-round(2*BEAT):][:LENGTH]
    t0 = round(2*BEAT)
    intro = np.zeros((LENGTH, 2))
    intro[:len(old)] = old
    resolve = np.zeros((LENGTH, 2))
    resolve[t0-round(.07*FS):] = src[t0-round(.07*FS):LENGTH]
    crossover = ramp(t, 1.87, 1.986)
    take = intro*(1.-crossover) + resolve*crossover

    # Keep the bass and airy stereo texture. Outside the drum attacks, dip
    # the vocal range so a repeated syllable never takes over the ending.
    bass = low(take, 285)
    top = take - low(take, 5400)
    strikes = sum(ramp(t, beat-.016, beat+.008)*(1.-ramp(t, beat+.109, beat+.248))
                  for beat in (1, 2, 3, 4))
    middle = take - bass - top
    bed = .96*bass + top*(.73+.20*strikes) + middle*(.14+.74*strikes)
    bed *= (1.-.14*ramp(t, 2., 3.8)+.18*ramp(t, 3.89, 4.))
    # Accentuate the landing with a quiet bright snap from the source snare.
    accent = src[round(3*BEAT):round(3*BEAT)+round(.18*FS)]
    accent = (accent-low(accent, 1300)) * .42
    x = np.arange(len(accent))[:, None] / FS
    accent *= ramp(x, 0., .007)*(1.-ramp(x, .105, .175))
    beat4 = round(4*BEAT)
    bed[beat4:beat4+len(accent)] += accent
    bed *= 1.-ramp(t, 4.20, 4.95)

    # Diffuse the existing tone into a stereo room. The seeded kernel is the
    # room response only: every audible component comes from the reference.
    seed = bed.copy()
    head = src[LOOP:]
    seed[:len(head)] = head*(1.-ramp(sec[:len(head)], .066, .14)) + seed[:len(head)]*ramp(sec[:len(head)], .066, .14)
    seed = low(seed, 7300) - low(seed, 185)
    ir_time = np.arange(round(1.53 * FS))[:, None] / FS
    impulse = np.random.default_rng(2608).normal(size=(len(ir_time), 2))
    impulse *= ramp(ir_time, .011, .058)*np.exp(-4.1*ir_time)
    impulse /= np.sqrt(np.sum(impulse**2, axis=0))
    room = signal.fftconvolve(seed, impulse, mode='full', axes=0)[:len(seed)]
    bed += (.33+.27*ramp(t, 3.8, 4.18))*room
    # Muted ping-pong repeats retain the pulse after the last drum.
    echo = low(seed, 4100)
    for tap, volume in enumerate((.23,.124,.073,.042,.026,.015), start=1):
        lag = round(tap*BEAT/2)
        feed = echo[:-lag, ::-1] if tap % 2 else echo[:-lag]
        bed[lag:] += volume*feed*([1.,.68] if tap%2 else [.68,1.])
    return bed*(1.-ramp(t, 6.48, 7.))


def write(prefix, offset, tail, name):
    a, b = FADE
    blend = ramp(np.arange(b-a)[:, None], 0, b-a-1)
    mix = tail.copy()
    dry = prefix[offset:offset+b].astype(float) / 32768.
    mix[:a] = dry[:a]
    mix[a:b] = dry[a:b]*(1.-blend) + mix[a:b]*blend
    result = np.concatenate((prefix[:offset], np.rint(mix*32768)))
    peak = np.max(np.abs(result))
    if peak >= 32767:
        raise ValueError(f'Clipping in {name}, peak {peak}')
    pcm = result.astype(np.int16)
    if not np.array_equal(pcm[:offset+a], prefix[:offset+a]):
        raise ValueError('Original prefix changed')
    if np.any(pcm[-1]):
        raise ValueError('Nonzero sample at end')
    rms = lambda samples: np.sqrt(np.mean(samples**2))
    db = lambda value: round(20*np.log10(max(1e-9, value)), 2)
    level = [db(rms(s)) for s in np.array_split(mix, 14)]
    if min(level[:-1]) < -65 or level[-1] > -47:
        raise ValueError(f'Unexpected decay: {level}')
    for edge in (a, b):
        if np.max(np.abs(mix[edge] - mix[edge-1])) > .1:
            raise ValueError('Discontinuous edit')
    path = HERE / name
    wavfile.write(path, FS, pcm)
    rate, check = wavfile.read(path)
    if rate != FS or not np.array_equal(check, pcm):
        raise ValueError('Readback mismatch')
    print(name, len(pcm)/FS, 'frames at 18 fps', round(18*len(pcm)/FS),
          'unaltered to', (offset+a)/FS, 'peak dBFS', db(peak/32768.), 'tail half-beats dBFS', level)


def main():
    raw = subprocess.check_output(['ffmpeg', '-nostdin', '-v', 'error', '-i',
        str(HERE.parent/'newref.mp4'), '-map', '0:a:0', '-f', 's16le', 'pipe:1'])
    original = np.frombuffer(raw, '<i2').reshape(-1,2)
    rate, extended = wavfile.read(HERE/'new-long.wav')
    if rate != FS or not np.array_equal(extended[2*LOOP:], original[LOOP:]):
        raise ValueError('All Photos exit differs from the reference')
    tail = arrangement(original.astype(float) / 32768.)
    write(original, LOOP, tail, 'reel-coda.wav')
    write(extended, 2*LOOP, tail, 'all-coda.wav')


if __name__ == '__main__':
    main()
