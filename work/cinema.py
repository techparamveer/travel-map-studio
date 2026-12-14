"""A beat-timed climb from Lausanne into a sunlit Atlantic orbit."""
from math import cos, exp, log, radians, sin
import cv2
import numpy as np
from paper import (Cut, FPS, LOOP, Projection, anchor, art, bump, card, hand,
                   illumination, journey, makeEngine, mix, mixlight, ramp, text, v, view, wh)

BEAT = LOOP / 30


class Cinema(Cut):
    stillness=1.
    full_bleed=False
    def __init__(self, full):
        super().__init__(full)
        self.name = 'Cinematic' + (' - All Photos' if full else ' - Reel')
        self.outro = LOOP * (1 + int(full))
        self.length = self.outro + 7 * BEAT
        self.N = round(self.length * FPS)
        # The reference's half-second pullback is replaced by this longer orbit.
        self.end = self.N + 10

    def phase(self, t):
        return (t - self.outro) / BEAT

    def effects(self, t):
        b = self.phase(t)
        return (ramp(b, .55, 2.8), ramp(b, 5.95, 6.92), b, 1.)

    def rig(self, t):
        camera, sun, fog, scale = super().rig(t)
        n = t * self.fps
        # Fleeting wisps over short hops, low to high banks over the long flights.
        for j in self.changes:
            a, dest = self.sites[j-1:j+1]
            u = (n - self.f[j])
            ocean = (a, dest) in ((6,7), (9,11), (10,11), (11,12))
            if not -7.5 < u < 8: continue
            if ocean or (a,dest) in ((0,1),(1,2),(3,4),(5,6),(8,9),(12,13)):
                opacity = .92 if ocean else (.54 if dest in (1,4,9) else .33)
                p = ramp(u, -6.9 if ocean else -4.8, 7.7 if ocean else 5.7)
                fog = (opacity*bump(p,0.,1.),p,[.14,.38,.64,.81][j%4],(-1.)**j)
        b = self.phase(t)
        if b < -.19: return camera, sun, fog, scale
        lift = ramp(b,-.19,2.30)
        coast = 1. - (1.-ramp(b,1.1,7.4))**1.7
        center = mix(anchor(self.sites[-1]),view(-29.,37.,562.),lift)
        center += v([-6.4,-2.2,log(480./562.)])*coast
        center += v([3.3,2.6,0.])*bump(b,-.19,2.30)
        m,zoom = self.handheld(t)
        stability = self.stillness*(1.-.93*ramp(b,.0,2.45))
        camera = v([540+m[0]*stability,960+m[1]*stability+12*lift,
                    exp(center[2]+stability*(.023*sin(1.5*t+.28)+.008*cos(3.54*t)))*(1.+(zoom-1.)*stability),
                    0.,radians(center[0]),radians(center[1])])
        sun = mixlight(illumination(self.pic[-1]),v([radians(-86),radians(-6)]),lift)
        sun = mixlight(sun,v([radians(-145.),radians(23.)]),ramp(b,1.40,5.72))
        travel = ramp(b,-.16,2.09)
        fog = (.92*bump(travel,0.,1.),travel,.57,1.)
        return camera,sun,fog,scale

    def pictures(self,t,proj,width):
        cards = super().pictures(t,proj,width)
        b = self.phase(t)
        if b<0:return cards
        # Scale the entire nested photo stack about its center as it settles.
        root = cards[len(self.pic)-1]
        xy = v([root.x,root.y])
        f = ramp(b,0.,2.16)
        aim = proj(journey[13].at) + v([70.,92.])
        dest = mix(xy,aim,f)
        factor = mix(1.,.257,f)
        for item in cards.values():
            item.x,item.y = dest + factor*(v([item.x,item.y])-xy)
            item.width *= factor
            item.height *= factor
        # The last three prints arrive on the musical accents.
        for idx,(site,key,x,y) in enumerate([(7,'7725',-45.,101.), (2,'7221',53.,-123.), (8,'7886',18.,-114.)]):
            onset = 1.84 + .77*idx
            u = ramp(b,onset,onset+.66)
            if u<.01:continue
            at = proj(journey[site].at)
            dim = wh(key)*(.252*(.46+.54*u))
            image = card(key,at+v([x,y])*(.48+.52*u),dim)
            image.alpha = ramp(u,0.,.66)
            cards['return'+str(idx)]=image
        return cards

    def label_opacity(self,t):
        return 1.-ramp(self.phase(t),.0,.52)

    def place_index(self, t):
        return self.idx(t*self.fps)

    def draw(self,e,t,proj,cards):
        b = self.phase(t)
        j = self.place_index(t)
        e.lines.fill(0)
        e.hud.fill(0)
        sc=e.scale
        for site in dict.fromkeys(self.sites[:j+1]):
            point = proj(getattr(self, 'places', journey)[site].at)
            margin=-12 if self.full_bleed else 544
            if not (-12<point[0]<1092 and margin<point[1]<1921-margin):continue
            active=site==self.sites[j]
            opacity = (1. if active else .78)*ramp(abs(point[1]-(1390 if self.full_bleed else 1305)),30.,53.)
            if site not in (7,8,2,13):opacity *= 1-ramp(b,.55,1.86)
            if opacity<.04:continue
            radius=(7.9 if active else 5.)*mix(1.,.75,ramp(b,0.,2.4))
            xy=tuple(np.rint(point*16*sc).astype(np.int32).tolist())
            for ring,col in ((radius+2.5,(255,255,255,255)),(radius,((250,93,128,255) if active else (30,32,40,255)))):
                cv2.circle(e.lines,xy,round(16*sc*ring),tuple(round(opacity*x) for x in col),-1,cv2.LINE_AA,4)
        self.draw_titles(e, t, j)

    def draw_titles(self, e, t, j):
        b = self.phase(t)
        sc = e.scale
        # Pure antialiased type, no outline, backplate, feather or dark band.
        white=(255,255,255)
        join=ramp(b,.66,2.62)
        left,right='my 2026','travel map'
        if self.full_bleed:
            color=tuple(round(a) for a in mix(v(white),v([255,185,202]),join))
            text(e.hud,sc,left+' '+right,540,mix(485.,327.,join),46,1.,
                 'center',-.044,0,color,outline=False)
            text(e.hud,sc,journey[self.sites[j]].caption,540,1390,54,self.label_opacity(t),
                 'center',-.035,1,white,outline=False)
            return
        mid=(1080-sum(art(s,35,-.044,0,white,sc,False)[1]/sc for s in (left,right))-9)*.5
        x=mix(40.,mid,join)
        y=mix(960.,1280.,ramp(b,.14,1.75))
        color=tuple(round(a) for a in mix(v(white),v([255,185,202]),join))
        for word,at,alignment in ((left,x,'left'),(right,1080.-x,'right')):
            text(e.hud,sc,word,at,y,35,1.,alignment,-.044,0,color,outline=False)
        text(e.hud,sc,journey[self.sites[j]].caption,540,1306,44,self.label_opacity(t),
             'center',-.035,1,white,outline=False)


def samples():
    engine=makeEngine(1.)
    movie=Cinema(True)
    movie.audit()
    frames=[]
    for k in [0,1.54,2.56,5.97,6.96,7.65,9.83,10.57,10.82,11.18,16.55,17.81,19.08,20.73,21.39,25.37]+[movie.outro+BEAT*b for b in [0,.5,1,1.45,1.85,2.15,2.6,3.,3.5,4.,4.4,4.9,5.4,5.9,6.3,6.8]]:
        n=round(k*FPS)
        im=cv2.cvtColor(movie.render(engine,n),cv2.COLOR_RGBA2BGR)[555:1365]
        if n in [46,125,318,546,557,561]:cv2.imwrite(f'checks/cine{n}.png',im)
        frames.append(cv2.resize(im,(352,264),interpolation=cv2.INTER_AREA))
    cv2.imwrite('checks/cinematic.jpg',np.vstack([np.hstack(frames[i:i+4]) for i in range(0,len(frames),4)]))
if __name__=='__main__':samples()
