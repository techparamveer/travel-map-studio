"""Bridge and final chorus. All landing times refer to the source MP3."""
from math import exp, radians, sin, pi
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from deliver import ROOT, render
from film import Film, SCORE, TRACK
from paper import anchor, bump, illumination, journey, mix, mixlight, ramp, v

START = 123.845
LENGTH = 40
LANDINGS = (
    START, 124.83, 126.46, 128.09, 128.74, 129.39, 130.04, 130.69,
    132.33, 133.63, 134.29, 135.58, 136.90,
    139.51, 140.17, 140.82, 142.11, 142.76, 143.41, 144.39, 145.35,
    146.67, 147.32, 148.63, 150.59, 153.19, 153.84,
    155.15, 156.13, 157.12, 157.77, 158.41,
)
# Frames from the first movement of the outgoing print to the musical landing.
# Short local trips need less lift than the Channel or the Atlantic.
FLIGHTS = {2: 14, 3: 14, 8: 14, 9: 11, 11: 8, 12: 11, 13: 29,
           16: 9, 21: 9, 23: 8, 24: 18, 25: 26, 27: 9}
OCEAN = (13, 24, 25)
# Preserve the camera move for each destination when a stop is cut.
FLIGHT_BY_PHOTO = {SCORE[k][0]: k for k in FLIGHTS}
OUTPUTS = {True: ROOT / 'Travel Map 2026 - 40s Full Screen.mp4',
           False: ROOT / 'Travel Map 2026 - 40s Original Frame.mp4'}


def crossing(start, finish, k, u):
    # Pan continuously over a great circle. Most of the horizontal movement
    # happens at altitude so coastlines slow down naturally during descent.
    # Get over the landing site before zooming all the way down to street scale.
    p = ramp(u, .12 if k != 25 else .045, {13: .84, 24: .99, 25: .895}[k])
    a, b = np.radians(start[:2]), np.radians(finish[:2])
    def normal(pair):
        lon, lat = pair
        return v([np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)])
    src, dst = normal(a), normal(b)
    arc = np.arccos(np.clip(src @ dst, -1., 1.))
    point = (sin((1-p)*arc)*src + sin(p*arc)*dst) / sin(arc)
    lon, lat = np.degrees([np.arctan2(point[1], point[0]), np.arcsin(point[2])])
    # Angle a little south during the ocean pass to keep both coasts in view.
    lat -= {13: 7.2, 24: 3., 25: 3.4}[k] * sin(pi*p)
    rise = ramp(u, .035, .41 if k != 24 else .61)
    descent = ramp(u, .49 if k != 24 else .63, .975)
    altitude = mix(start[2], np.log({13: 715., 24: 865., 25: 744.}[k]), rise)
    return v([lon, lat, mix(altitude, finish[2], descent)])


class Journey40(Film):
    exposure = .030
    light_frames = 5
    settle_frames = 6

    def __init__(self, full_bleed):
        super().__init__()
        self.full_bleed = full_bleed
        self.name = OUTPUTS[full_bleed].stem
        self.length = LENGTH
        self.N = self.fps * LENGTH
        self.end = self.N + 10
        self.outro = 159.39 - START
        self.exact = [s-START for s in LANDINGS]
        self.f = [round(t*self.fps) for t in self.exact]
        self.steps = [[n+d for d in (0, 1, 2, 3, 5, 7)] for n in self.f]
        self.departures = {j: self.f[j]-frames for j, frames in FLIGHTS.items()}
        if len(self.f) != len(self.pic) or list(FLIGHTS) != self.changes:
            raise ValueError('The itinerary has changed')
        if any(self.departures.get(j, n) <= self.steps[j-1][-1]
               for j, n in enumerate(self.f) if j):
            raise ValueError('A print leaves before it has settled')

    def phase(self, t):
        return float(np.interp(
            t + START,
            [START, 158.65, self.outro + START, 159.88, 160.16, 160.49,
             160.82, 161.34, 162.88, START+LENGTH],
            [-160., -.5, 0., 1.22, 1.84, 2.61, 3.38, 4.04, 5.85, 7.]))

    def effects(self, t):
        b = self.phase(t)
        return ramp(b, .55, 2.8), ramp(t, 39.02, 39.94), b, 1. + self.full_bleed

    def takeoff_timing(self, k):
        # Keep the print visible as the map begins to move, then clear the map.
        span = FLIGHTS[k]
        return min(.49, 6.5/span), min(.32, 4./span), min(.55, 8.5/span)

    def place_index(self, t):
        # Illuminate the destination pin just before the print opens over it.
        return self.idx(t*self.fps+3)

    def label_opacity(self, t):
        n = t*self.fps
        trip = self.flight(n)
        if trip:
            k, u = trip
            if n >= self.f[k]-3:
                return ramp(n, self.f[k]-3, self.f[k])
            return 1. - ramp(u, .13, .48)
        return super().label_opacity(t)

    def rig(self, t):
        trip = self.flight(t*self.fps)
        if not trip:
            cam, sun, fog, width = super().rig(t)
        else:
            incoming, u = trip
            k = FLIGHT_BY_PHOTO[self.pic[incoming]]
            a, b = map(anchor, self.sites[incoming-1:incoming+1])
            sun = mixlight(illumination(self.pic[incoming-1]), illumination(self.pic[incoming]),
                           ramp(u, .08, .92))
            if k in OCEAN:
                q = crossing(a, b, k, u)
                # A descending bank and a rising bank leave clear air at altitude.
                travel = ramp(u, .055, .49) if u < .5 else ramp(u, .535, .96)
                density = .79 if k != 24 else .54
            else:
                p = ramp(u, .085, .955)
                q = mix(a, b, p)
                lift = {2: .28, 3: .36, 8: .28, 9: .19, 12: .33}.get(k, .14)
                q += v([.24*(-1)**k, .30, -lift]) * sin(pi*p)**2
                travel = ramp(u, .06, .94)
                density = {2: .58, 3: .41, 8: .46, 9: .30, 12: .56,
                           16: .28, 21: .27, 27: .34}.get(k, .14)
            fog = (density*bump(travel, 0., 1.), travel, (.13,.31,.54,.76)[k%4], (-1.)**k)
            cam = v([540., 960., exp(q[2]), 0., radians(q[0]), radians(q[1])])
            width = 1.
        if self.full_bleed:
            hold = 1. - ramp(self.phase(t), 0., 2.16)
            cam[1] += 84. * hold
            width *= 1. + .21 * hold
        return cam, sun, fog, width

    def pictures(self, t, proj, width):
        n = t*self.fps
        trip = self.flight(n)
        if not trip:
            return super().pictures(t, proj, width)
        k, u = trip
        remaining = self.f[k] - n
        opening = min(5., .34*FLIGHTS[k])
        if remaining > opening:
            return super().pictures(t, proj, width)
        # Unfold the next stack at its real projected pin, finishing on the beat.
        cards = super().pictures(self.f[k]/self.fps, proj, width)
        hero = cards[k]
        center = v([hero.x, hero.y])
        pin = proj(journey[self.sites[k]].at) - v([0., 64.])
        f = ramp(remaining, 0., opening)
        pos = mix(center, pin, f)
        size = 1. - .82*f
        for card in cards.values():
            card.x, card.y = pos + size*(v([card.x, card.y])-center)
            card.width *= size
            card.height *= size
            card.alpha *= 1. - ramp(remaining, .43*opening, opening)
        return cards


def main():
    with TemporaryDirectory(dir=ROOT/'work'/'checks', prefix='journey40-') as tmp:
        song = Path(tmp) / 'bridge-and-chorus.wav'
        # End on the natural reverb before the spoken tag.
        subprocess.run([
            'ffmpeg', '-v', 'error', '-nostdin', '-i', TRACK, '-map', '0:a:0',
            '-af', f'atrim=start={START}:duration={LENGTH},asetpts=PTS-STARTPTS,'
                   'afade=t=in:d=0.022,afade=t=out:st=38.85:d=0.49',
            '-c:a', 'pcm_f32le', song,
        ], check=True)
        for full, dest in OUTPUTS.items():
            movie = Journey40(full)
            movie.audit()
            video = render(movie, Path(tmp), song=song, bitrate='10M' if full else '8M')
            subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-xerror', '-i', video,
                            '-map', '0:v:0', '-map', '0:a:0', '-f', 'null', '-'], check=True)
            video.replace(dest)
            print(dest, flush=True)


if __name__ == '__main__':
    main()
