"""So American • the entire recording, with landings on the actual drum transients."""
from math import cos, exp, radians, sin, pi
from pathlib import Path

import cv2
import numpy as np

from cinema import Cinema
from paper import (Cut, Projection, anchor, bump, hand, illumination, journey, makeEngine,
                   mix, mixlight, ramp, v, view)
from exclude import BLOCKED

TRACK=Path(__file__).resolve().parent/'audio'/'so american - full.mp3'
# Seconds from the first decoded sample. The verses and choruses differ in tempo.
# For a flight, the second time is the earlier hit that sends the previous print
# back down to its location. The next print opens on the first time.
SCORE = (
    ('7451', .943, None), ('7424', 5.438,None),
    ('7057', 9.290, 7.355), ('7173',13.786,11.855),
    ('7186',16.997,None), ('7202',20.198,None), ('7221',23.402,None), ('7227',26.607,None),
    ('7257',30.462,28.535), ('7288',34.306,32.392), ('7300',37.541,None),
    ('7345',41.441,39.481), ('7407',45.353,43.391),
    ('7725',51.240,47.957), ('7733',56.757,None), ('7756',62.962,None),
    ('7781',68.747,66.180), ('7865',72.595,None), ('7886',77.728,None),
    ('7905',82.860,None), ('7939',87.355,None),
    ('8037',92.548,89.930), ('8033',97.748,None), ('8084',102.978,100.353),
    ('8101',107.538,104.932), ('1662',114.050,110.136), ('1669',119.281,None),
    ('1703',125.481,122.545), ('1706',132.000,None), ('mtn',137.202,None),
    ('1740',144.059,None), ('1764',149.934,None),
)
class Film(Cinema):
    fps=15
    stillness=0.
    light_frames=12
    settle_frames=8
    takeoff=(.228,.235,.415)
    @staticmethod
    def handheld(t):
        # Only a slow float remains in the paper prints. The country stays fixed.
        return v([2.9*sin(.92*t)+.62*sin(2.05*t),2.15*cos(1.07*t)+.51*sin(1.67*t)]),1.
    def __init__(self):
        super().__init__(True)
        self.name='So American'
        self.length=169.77086
        self.N=round(self.length*self.fps)
        self.end=self.N+10
        if self.pic!=[k for k,_,_ in SCORE] or set(self.pic)&BLOCKED:
            raise ValueError('Photo order does not match the approved score')
        self.exact=[s for _,s,_ in SCORE]
        self.f=[round(t*self.fps) for t in self.exact]
        self.steps=[[f+d for d in (0,2,4,6,8,10)] for f in self.f]
        self.departures={i:round(t*self.fps) for i,(_,_,t) in enumerate(SCORE) if t is not None}
        if list(self.departures)!=self.changes:raise ValueError('Missing takeoff cue')
        # Lift off on the final vocal run. Photos land on the last hits, then
        # the globe holds through the spoken tag and the recording's room tone.
        self.outro=156.46

    def idx(self,n):
        return max(0,super().idx(n+1e-7))

    def phase(self,t):
        return float(np.interp(t,[0,155.80,156.46,157.76,158.41,159.05,159.86,160.55,161.65,164.5,167.2,169.50],
                   [-180,-.4,0,1.22,1.84,2.61,3.38,4.04,4.95,5.6,6.16,7.]))

    def effects(self,t):
        b=self.phase(t)
        return ramp(b,.55,2.8),ramp(t,167.20,169.55),b,1.

    def flight(self,n):
        nxt=self.idx(n)+1
        if nxt not in self.departures or n<self.departures[nxt]:return None
        return nxt,(n-self.departures[nxt])/(self.f[nxt]-self.departures[nxt])

    def takeoff_timing(self, k):
        return self.takeoff

    def label_opacity(self,t):
        n=t*self.fps
        flight=self.flight(n)
        if flight:return 1.-ramp(flight[1],.14,.36)
        return super().label_opacity(t)

    def rig(self,t):
        if self.phase(t)>=-.19:
            return super().rig(t)
        n=t*self.fps
        j=self.idx(n)
        place=self.sites[j]
        shot=self.pic[j]
        sun=illumination(shot)
        point=anchor(place)
        mist=(0.,0.,0.,0.)

        flight=self.flight(n)
        age=n-self.f[j]
        if j==0:
            point=mix(view(-4.9,55.,3160.),point,ramp(t,0.,min(.935,self.f[1]/self.fps)))
        if j and j not in self.departures and age<self.light_frames:
            sun=mixlight(illumination(self.pic[j-1]),sun,ramp(age,-4.,self.light_frames))
        if j+1<len(self.pic) and j+1 not in self.departures and n>self.f[j+1]-4:
            sun=mixlight(sun,illumination(self.pic[j+1]),ramp(n,self.f[j+1]-4,self.f[j+1]+self.light_frames))
        if flight:
            k,u=flight
            destination=self.sites[k]
            start=point
            finish=anchor(destination)
            drift=bump(u,.10,.985)

            sunset=illumination(self.pic[k])
            sun=mixlight(sun,sunset,ramp(u,.20,.93))
            if k==13:
                # Across the Atlantic, drift over the curve before dropping into Manhattan.
                exit=view(-9.,52.,830.)
                entry=view(-58.,43.,842.)
                if u<.37:point=mix(start,exit,ramp(u,.08,.37))
                elif u<.68:point=mix(exit,entry,ramp(u,.37,.68))
                else:point=mix(entry,finish,ramp(u,.68,.975))
                sun=mixlight(illumination('7677'),sunset,ramp(u,.23,.82)) if u>.23 else mixlight(illumination(shot),illumination('7677'),ramp(u,0,.23))
            elif k in (24,25):
                point=mix(start,finish,ramp(u,.11,.97))
                point[2]-=.59*drift
                if k==25:
                    if u<.55:sun=mixlight(illumination(shot),illumination('1622'),ramp(u,.12,.55))
                    else:sun=mixlight(illumination('1622'),sunset,ramp(u,.55,.98))
            else:
                point=mix(start,finish,ramp(u,.145,.963))
                arc=.36 if k not in (2,16,21,27) else .52
                point[2]-=arc*drift
            # Multiple fly-throughs retain gaps of clear geography.
            banks={2:.65,3:.49,8:.38,9:.53,11:.47,12:.43,13:.90,16:.54,21:.57,23:.47,24:.56,25:.91,27:.65}
            phase=ramp(u,.12,.935)
            if k in (13,25):
                phase=ramp(u,.10,.54) if u<.56 else ramp(u,.56,.98)
            mist=(banks[k]*bump(phase,0.,1.),phase,(.13,.31,.54,.76)[k%4],(-1.)**k)
        cam=v([540.,960.,exp(point[2]),
               0.,radians(point[0]),radians(point[1])])
        return cam,sun,mist,1.

    def pictures(self,t,proj,width):
        n=t*self.fps
        idx=self.idx(n)
        age=n-self.f[idx]
        if self.phase(t)>=0.:return super().pictures(t,proj,width)
        cards=Cut.pictures(self,t,proj,width)
        hero=cards[idx]
        # Gently push in during each hold. A short lens settle lands on each hit.
        until=self.departures.get(idx+1,self.f[idx+1] if idx+1<len(self.f) else self.outro*self.fps)
        hold=ramp(n,self.f[idx],until)
        drift=.062 if hero.key not in ('8037','7939','7905','7725') else .025
        hero.mag += drift*(hold if idx%2==0 else 1.-hold)
        scale=1.+.012*(1.-ramp(age,0.,4.))+.008*hold
        origin=v([hero.x,hero.y])
        dest=origin.copy()
        alpha=1.
        if idx==0 and age<0:
            scale=.18+.09*ramp(t,.14,.51)+.28*ramp(t,.61,.83)
            dest=mix(proj(journey[0].at)-v([0,95.]),origin,ramp(t,.06,.855))
            alpha=ramp(t,0.,.26)
        if idx in self.departures:
            # The arriving shot hits at full size after a clear stretch of map.
            # Keep its predecessor nested without masking the subject on impact.
            hero.mag=min(hero.mag,1.106)
            inset=cards[idx-1]
            at=v([inset.x,inset.y])
            pocket=np.array([.26 if inset.x<hero.x else .74,.26 if inset.y<hero.y else .74])-.5
            target=origin+pocket*v([hero.width,hero.height])
            settle=ramp(age,0.,self.settle_frames)
            arrival=mix(target,at,settle)
            for key in list(cards):
                if key==idx:continue
                old=cards[key]
                s=.43+.57*settle
                old.x,old.y=arrival+s*(v([old.x,old.y])-at)
                old.width*=s
                old.height*=s
        flight=self.flight(n)
        if flight:
            k,u=flight
            shrink_end,fade_start,fade_end=self.takeoff_timing(k)
            shrink=ramp(u,0.,shrink_end)
            alpha=1.-ramp(u,fade_start,fade_end)
            scale*=mix(1.,.216,shrink)
            dest=mix(origin,proj(journey[self.sites[idx]].at)-v([0.,64.]),shrink)
        for photo in cards.values():
            photo.x,photo.y=dest+scale*(v([photo.x,photo.y])-origin)
            photo.width*=scale
            photo.height*=scale
            photo.alpha*=alpha
        return cards

def sample():
    c=Film()
    c.audit()
    e=makeEngine(1.)
    times=[.35,.94,5.45,8.28,9.33,12.86,13.87,17.16,20.28,23.48,26.63,30.6,34.9,37.7,41.46,45.6,
           48.87,49.8,50.67,51.89,53.6,57.3,62.99,68.9,74,78.6,83.5,87.8,92.57,93.7,97.98,102.5,
           106.4,107.6,111.35,113.1,114.2,119.5,125.87,132.7,138.2,144.4,151.,156.9,157.34,158.3,159.2,160.4,
           161.7,164.9,167.25,169.1]
    out=[]
    for t in times:
        im=cv2.cvtColor(c.render(e,round(t*c.fps)),cv2.COLOR_RGBA2BGR)[555:1365]
        if t in (20.28,53.6,164.9,87.8,30.6):
            cv2.imwrite(f'checks/film{t}.png',im)
        out.append(cv2.resize(im,(320,240),interpolation=cv2.INTER_AREA))
    cv2.imwrite('checks/film.jpg',np.vstack([np.hstack(out[i:i+4]) for i in range(0,len(out),4)]))
if __name__=='__main__':sample()
