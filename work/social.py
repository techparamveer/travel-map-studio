"""One final chorus, from the first Dover shot to the held last note."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from deliver import ROOT, render
from film import Film, TRACK, ramp

DEST = ROOT / "Travel Map 2026 - Social.mp4"
VERTICAL = ROOT / "Travel Map 2026 - Full Screen.mp4"
START = 137.54
LENGTH = 25.8
# Times in the original recording. Allow an extra beat to cross the Atlantic
# in each direction. All other photographs arrive on consecutive drum hits.
HITS = (
    START, 138.21, 138.85, 139.51, 140.17, 140.82, 141.46, 142.11,
    142.76, 143.41, 144.06, 144.70, 145.35,
    146.67, 147.32, 147.97, 148.63, 149.28, 149.94, 150.59, 151.24,
    151.88, 152.53, 153.19, 153.84,
    155.15, 155.80, 156.46, 157.12, 157.77, 158.41, 159.05,
)


class Social(Film):
    light_frames = 5
    settle_frames = 5
    takeoff = (.46, .41, .69)

    def __init__(self):
        super().__init__()
        self.name = 'Social'
        self.length = LENGTH
        self.N = round(self.length * self.fps)
        self.end = self.N + 10
        self.outro = 159.79 - START
        self.exact = [s - START for s in HITS]
        self.f = [round(s * self.fps) for s in self.exact]
        self.steps = [[f + i for i in range(6)] for f in self.f]
        flights = {13: 12, 24: 5, 25: 11}
        self.departures = {i: self.f[i] - flights.get(i, 4) for i in self.changes}
        if len(self.pic) != len(HITS) or any(
            self.departures.get(i, self.f[i]) < self.steps[i-1][-1]
            for i in range(1, len(self.pic))
        ):
            raise ValueError('A shot cannot settle before the next change')

    def phase(self, t):
        return float(np.interp(
            t + START,
            [START, 159.21, START + self.outro, 160.20, 160.54, 160.87,
             161.19, 161.58, 162.49, START + LENGTH],
            [-180, -.5, 0., 1.22, 1.84, 2.61, 3.38, 4.04, 5.65, 7.],
        ))

    def effects(self, t):
        b = self.phase(t)
        return ramp(b, .55, 2.8), ramp(t, self.length - .63, self.length - .08), b, 1.

    def label_opacity(self, t):
        flight = self.flight(t * self.fps)
        if flight:
            return 1. - ramp(flight[1], .38, .75)
        return super().label_opacity(t)


class FullScreen(Social):
    full_bleed = True

    def __init__(self):
        super().__init__()
        self.name = 'Full Screen'

    def effects(self, t):
        orbit, fade, phase, _ = super().effects(t)
        return orbit, fade, phase, 2.

    def rig(self, t):
        cam, sun, fog, scale = super().rig(t)
        # Leave space for the active pin between the photo and the location.
        hold = 1. - ramp(self.phase(t), 0., 2.16)
        cam[1] += 84. * hold
        return cam, sun, fog, scale * (1. + .21 * hold)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--full-screen', action='store_true')
    args = parser.parse_args()
    movie = FullScreen() if args.full_screen else Social()
    dest = VERTICAL if movie.full_bleed else DEST
    movie.audit()
    with TemporaryDirectory(dir=ROOT/'work'/'checks', prefix='social-') as tmp:
        song = Path(tmp) / 'chorus.wav'
        subprocess.run([
            'ffmpeg', '-v', 'error', '-nostdin', '-i', TRACK, '-map', '0:a:0',
            '-af', f'atrim=start={START}:duration={LENGTH},asetpts=PTS-STARTPTS,'
                   f'afade=t=in:d=0.012,afade=t=out:st={LENGTH-.47}:d=0.47',
            '-c:a', 'pcm_f32le', song,
        ], check=True)
        video = render(movie, Path(tmp), song=song, bitrate='10M' if movie.full_bleed else '8M')
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-i', video,
                        '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], check=True)
        video.replace(dest)
        print(dest, flush=True)


if __name__ == '__main__':
    main()
