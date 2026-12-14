"""Opening guitar riff into the first verse and chorus, with a split title."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from cinema import Cinema
from deliver import ROOT, render
from film import TRACK
from journey40 import FLIGHTS, Journey40
from paper import Cut, art, journey, mix, ramp, text, v, wh

OUTPUTS = {True: ROOT / 'Travel Map 2026 - Split Title.mp4',
           False: ROOT / 'Travel Map 2026 - Split Title Blue.mp4'}

# The matching snare hits overlap for 56 ms. No time stretching.
INTRO = .220
JOIN = 3.543
VERSE = 26.6302
OFFSET = INTRO + VERSE - JOIN
HITS = (1.587-INTRO, 2.225-INTRO) + tuple(t-OFFSET for t in (
    27.25, 28.85, 29.49, 30.14, 30.78, 31.42,
    33.03, 34.31, 34.96, 36.24, 37.54,
    40.15, 40.80, 41.44, 42.75, 43.39, 44.05, 45.03, 46.01,
    47.31, 47.96, 49.28, 51.24, 53.84, 54.48,
    55.79, 56.46, 57.09, 57.74, 58.41,
))


def soundtrack(dest):
    graph = (
        '[0:a:0]asplit=2[a][b];'
        f'[a]atrim=start={INTRO}:end={JOIN+.056:.6f},asetpts=PTS-STARTPTS[a1];'
        f'[b]atrim=start={VERSE}:end={40+OFFSET:.6f},asetpts=PTS-STARTPTS[b1];'
        '[a1][b1]acrossfade=d=0.056:c1=hsin:c2=hsin,'
        'afade=t=out:st=39.63:d=0.37[edit]'
    )
    subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', TRACK,
                    '-filter_complex', graph, '-map', '[edit]', '-c:a', 'pcm_f32le', dest],
                   check=True)


class SplitTitle(Journey40):
    def __init__(self, full_bleed):
        super().__init__(full_bleed)
        self.name = OUTPUTS[full_bleed].stem
        self.outro = 59.13 - OFFSET
        self.exact = HITS
        self.f = [round(t*self.fps) for t in HITS]
        self.steps = [[n+d for d in (0, 1, 2, 3, 5, 7)] for n in self.f]
        self.departures = {k: self.f[k]-frames for k, frames in FLIGHTS.items()}
        if len(self.f) != len(self.pic) or any(
            self.departures.get(j, n) <= self.steps[j-1][-1]
            for j, n in enumerate(self.f) if j
        ):
            raise ValueError('Photo timing overlaps a flight')

    def phase(self, t):
        return float(np.interp(
            t + OFFSET,
            [OFFSET, 58.57, self.outro+OFFSET, 59.70, 60., 60.32, 60.65,
             61.03, 62.59, 40+OFFSET],
            [-160., -.5, 0., 1.22, 1.84, 2.61, 3.38, 4.04, 5.85, 7.]))

    def effects(self, t):
        orbit, _, phase, mode = super().effects(t)
        return orbit, ramp(t, 39.49, 39.99), phase, mode

    @staticmethod
    def handheld(t):
        return v([0., 0.]), 1.

    def inset_size(self, k, n):
        # The outgoing image recedes once. No recoil or second zoom at rest.
        if k in self.departures:
            return .173
        return .173 + .592 * (1.-min(1., max(0., (n-self.f[k])/6.)))**2

    def label_opacity(self, t):
        return ramp(t, .99, self.f[0]/self.fps) * super().label_opacity(t)

    def pictures(self, t, proj, width):
        n = t*self.fps
        j = self.idx(n)
        trip = self.flight(n)
        size, alpha = 1., 1.
        if n < self.f[0]:
            # Let both words clear the photograph before revealing its edges.
            size = max(.001, ramp(n, 13., self.f[0]))
            alpha = ramp(n, 13., 16.)
        if trip:
            k, u = trip
            remaining = self.f[k]-n
            opening = min(5., .34*FLIGHTS[k])
            if remaining <= opening:
                j = k
                t = self.f[k]/self.fps
                size = 1.-.80*ramp(remaining, 0., opening)
                alpha = 1.-ramp(remaining, .43*opening, opening)
            else:
                shrink, start, end = self.takeoff_timing(k)
                size = 1.-.80*ramp(u, 0., shrink)
                alpha = 1.-ramp(u, start, end)
        # Leave a clear text column on either side, even for wide photos.
        width = min(width, 660./wh(self.pic[j])[0])
        if self.phase(t) >= 0.:
            return Cinema.pictures(self, t, proj, width)
        cards = Cut.pictures(self, t, proj, width*size)
        for photo in cards.values():
            photo.mag = 1.
            photo.alpha *= alpha
        return cards

    def draw_titles(self, e, t, j):
        sc = e.scale
        phase = self.phase(t)
        split = ramp(t, .72, self.f[0]/self.fps)
        join = ramp(phase, .79, 2.65)
        white = (255, 255, 255)
        color = tuple(round(c) for c in mix(v(white), v([255,185,202]), join))
        size = round(mix(72., 35., split) + (11. if self.full_bleed else 0.)*join)
        left, right = getattr(self, 'left_title', 'my 2026'), 'travel map'
        w = sum(art(s, size, -.044, 0, color, sc, False)[1]/sc for s in (left, right))
        centered = (1080. - w - .249*size)/2
        x = mix(centered, 34. if self.full_bleed else 40., split*(1.-join))
        # Move clear of the last photo before it travels to its globe position.
        y = mix(960., 327. if self.full_bleed else 1280., ramp(phase, -.28, 1.16))
        for word, at, side in ((left, x, 'left'), (right, 1080.-x, 'right')):
            text(e.hud, sc, word, at, y, size, 1., side, -.044, 0, color, outline=False)
        text(e.hud, sc, getattr(self, 'places', journey)[self.sites[j]].caption, 540, 1390 if self.full_bleed else 1306,
             54 if self.full_bleed else 44, self.label_opacity(t), 'center', -.035, 1,
             white, outline=False)


def main(movie_type=SplitTitle, outputs=OUTPUTS):
    with TemporaryDirectory(dir=ROOT/'work'/'checks', prefix='split-') as tmp:
        song = Path(tmp)/'riff-verse-chorus.wav'
        soundtrack(song)
        for full, dest in outputs.items():
            movie = movie_type(full)
            movie.audit()
            video = render(movie, Path(tmp), song=song, bitrate='10M' if full else '8M')
            subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-i', video,
                            '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], check=True)
            video.replace(dest)
            print(dest, flush=True)


if __name__ == '__main__':
    main()
