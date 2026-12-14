"""18 fps version of the split-title edit, with stepped photo reveals."""
from bisect import bisect_right
from dataclasses import dataclass

import numpy as np

from cinema import Cinema
from deliver import ROOT
from exclude import BLOCKED, REMOVED_STOPS, REMOVED_STOP_PHOTOS
from journey40 import FLIGHTS, FLIGHT_BY_PHOTO
from paper import Cut, journey, pockets, ramp, v, wh
from split40 import OFFSET, SplitTitle, main
from story import Card

OUTPUTS = {True: ROOT / 'Travel Map 2026 - 18fps.mp4',
           False: ROOT / 'Travel Map 2026 - 18fps Blue.mp4'}

# The first reference holds each intermediate size for four 30 fps frames.
SMALL, HALF = 193./696., 366./696.
# Magnification of the incoming background at each cut in the second reel.
REVEAL = (4.33, 2.59, 1.76, 1.29, 1.05, 1.)
INSET = .173


@dataclass
class RevealCard(Card):
    crop: tuple = ()

    def uv(self):
        return self.crop


class Bounce18(SplitTitle):
    fps = 18
    exposure = .026
    light_frames = 6

    def __init__(self, full_bleed):
        super().__init__(full_bleed)
        self.name = OUTPUTS[full_bleed].stem
        # Give the extra beats to Amsterdam, Kranenburg and South Holland.
        revised = {'7202': 30.46, '7221': 31.11, '7227': 32.07,
                   '7257': 33.67, '7345': 35.60}
        order = [(key, site, revised[key]-OFFSET if key in revised else cue)
                 for key, site, cue in zip(self.pic, self.sites, self.exact, strict=True)
                 if journey[site].name not in REMOVED_STOPS and key not in REMOVED_STOP_PHOTOS]
        self.pic, self.sites, self.exact = map(list, zip(*order))
        self.f = [round(t*self.fps) for t in self.exact]
        self.changes = [j for j in range(1, len(order)) if self.sites[j-1] != self.sites[j]]
        self.departures = {}
        for j in self.changes:
            key = self.pic[j]
            seconds = {'7345': 1., '7407': .96}.get(key, FLIGHTS[FLIGHT_BY_PHOTO[key]]/15.)
            self.departures[j] = self.f[j] - round(self.fps*seconds)
        self.steps = []
        for j, frame in enumerate(self.f):
            end = self.f[j+1] if j+1 < len(order) else round(self.outro*self.fps)
            hold = self.departures.get(j+1, end)-frame
            # Preserve a clear hold before the next beat, even in the quick sequences.
            steps = np.rint(np.linspace(0, min(11, hold-4), 6)).astype(int)
            if np.any(np.diff(steps) <= 0):
                raise ValueError(f'Too little time for {self.pic[j]}')
            self.steps.append((frame+steps).tolist())
        if len(order) != 30 or set(self.pic) & (BLOCKED | REMOVED_STOP_PHOTOS):
            raise ValueError('Unexpected photo selection')

    def stage(self, k, n):
        if k in self.departures:
            return 5
        return max(0, bisect_right(self.steps[k], n+1e-7)-1)

    def inset_size(self, k, n):
        return INSET*REVEAL[self.stage(k, n)]

    def reveal(self, cards, j, n):
        # Zoom the underlying photo around the same point as the receding
        # inset. Matching both scales keeps the small photo attached to it.
        hero = cards[j]
        hero.mag = 1.
        if j == 0:
            return
        zoom = REVEAL[self.stage(j, n)]
        if zoom == 1.:
            return
        old = cards[j-1]
        center = v([.5+(old.x-hero.x)/hero.width, .5+(old.y-hero.y)/hero.height])
        offset = np.clip(v(pockets[hero.key])-center/zoom, 0., 1.-1./zoom)
        x, y, w, h = hero.uv()
        crop = (x+w*offset[0], y+h*offset[1], w/zoom, h/zoom)
        cards[j] = RevealCard(**vars(hero), crop=crop)

    def pictures(self, t, proj, width):
        n = t*self.fps + 1e-7
        j = self.idx(n)
        if self.phase(t) >= 0.:
            return Cinema.pictures(self, t, proj, min(width, 660./wh(self.pic[j])[0]))
        size, alpha = 1., 1.
        flight = self.flight(n)
        if n < self.f[0]:
            remaining = self.f[0]-n
            size = SMALL if remaining > 2 else HALF
            alpha = float(remaining <= 5)
        elif flight:
            k, u = flight
            remaining = self.f[k]-n
            elapsed = n-self.departures[k]
            # A visible stretch of map separates the two thumbnail poses.
            opening = min(5, (self.f[k]-self.departures[k]-1)//2)
            if remaining <= opening:
                j = k
                t = self.f[k]/self.fps
                size = SMALL if remaining > 2 else HALF
            else:
                size = HALF if elapsed < 2 else SMALL
                end = min(9., .48*(self.f[k]-self.departures[k]))
                alpha = 1.-ramp(elapsed, end-1.8, end)
        width = min(width, 660./wh(self.pic[j])[0])
        cards = Cut.pictures(self, t, proj, width*size)
        self.reveal(cards, j, n)
        for card in cards.values():
            card.alpha *= alpha
        return cards


if __name__ == '__main__':
    main(Bounce18, OUTPUTS)
