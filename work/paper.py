"""Two map edits using the exact picture changes of the new reference."""
from slow import journey,makeEngine
from scene import *
from pathlib import Path
import subprocess
import json
from bisect import bisect_right
from scipy.io import wavfile

FPS=18
LOOP=625985/44100
LEN=14.348480725624
# Frames of the original 30 Hz clip on which the next picture becomes visible.
STEPS=[9,14,18,22,27,31,35,40,44,48,53,57,61,66,70,74,79,83,88,92,96,101,105,109,
       114,118,122,127,131,135,140,144,148,153,157,161,166,170,175,179,183,188,192,
       196,201,205,209,214,218,222,227,231,235,240,244,248,253,257,262,266,270,275,
       279,283,288,292,296,301,305,309,314,318,322,327,331,335,340,344,349,353,357,
       362,366,370,375,379,383,388,392,396,401,405,409,414,418,422,427]
SEQUENCE=[(i,k) for i,s in enumerate(journey) for _,k in s.hits]
BY_KEY={k:i for i,k in SEQUENCE}
assert len(SEQUENCE)==len(sizes)==32 and set(sizes).isdisjoint(BLOCKED)
SHORT='7451 7424 7057 7173 7221 7227 7257 7288 7345 7407 7725 7886 7939 8033 8101 1662 mtn'.split()
# Outgoing pictures tuck into negative space, away from faces and landmarks.
pockets={
 '7424':(.76,.27),'7057':(.76,.18),'7173':(.20,.74),'7186':(.20,.20),
 '7202':(.78,.21),'7221':(.80,.22),'7227':(.18,.76),'7257':(.22,.24),
 '7288':(.18,.17),'7300':(.77,.75),'7345':(.74,.75),'7407':(.19,.21),
 '7725':(.79,.78),'7733':(.22,.22),'7756':(.78,.81),'7781':(.79,.20),
 '7865':(.19,.21),'7886':(.75,.74),'7905':(.77,.20),'7939':(.78,.18),
 '8027':(.19,.82),'8033':(.74,.18),'8084':(.78,.21),'8101':(.18,.20),
 '1662':(.19,.76),'1669':(.23,.18),'1703':(.77,.78),'1706':(.79,.19),
 'mtn':(.78,.18),'1740':(.19,.73),'1764':(.19,.19)}
def wh(k):
    if k=='mtn':return v([622,456])
    if k=='1706':return v([590,458])
    if sizes[k]<1:return v([488,568])
    return v([614,460])
def mixlight(a,b,x):
    diff=b-a
    diff[0]=(diff[0]+pi)%(2*pi)-pi
    return a+diff*x
def view(lon,lat,r):return v([lon,lat,math.log(r)])
def anchor(j):
    place=journey[j]
    lon,lat=place.xy
    # A true projected location, just below the photograph, leaves the coasts visible.
    r=[4360,8280,8470,8610,9170,7700,7250,9130,10350,9170,5900,1140,8120,8550][j]
    return view(lon,lat+math.degrees(math.asin(284./r)),r)
def hand(t):
    # Independent irregular, band-limited x/y shake, shared by map and photographs.
    x,y,tiny=0.,0.,0.
    for h,a,b,p1,p2 in [(.39,9,5,.4,.14),(.84,5.9,7.7,.8,.36),(1.21,3.7,3.4,.48,.05),
                       (2.67,2.3,1.7,.11,.58),(3.97,1.17,1.35,.72,.23),(5.53,.65,.55,.66,.46)]:
        x+=a*sin(2*pi*(h*t+p1+.12*sin(1.66*t+p1*10.)))
        y+=b*sin(2*pi*(h*.923*t+p2+.095*sin(1.17*t+p2*10.)))
    k=.96+.105*sin(4.7*t+.53)+.13*cos(1.8*t+.4)
    return v([x*k,y*k]),1.+.004*sin(5.7*t)+.0017*cos(12.98*t+.8)
def colorAt(key):
    return illumination(key)
def card(k,xy,dim,mag=1.):
    return Card(k,*xy,*dim,0.,1.,0.,mag)
def shape(steps):
    return [.765,.524,.351,.249,.197,.173][steps]
class Cut:
    def __init__(self,full):
        self.full=full
        self.name='All Photos' if full else 'Reel'
        self.pic=[k for j,k in SEQUENCE] if full else SHORT
        if full:
            assert set(self.pic)==set(sizes)
        self.sites=[BY_KEY[k] for k in self.pic]
        self.length=LEN+(LOOP if full else 0.)
        self.N=round(self.length*FPS)
        self.steps=[[0]]
        # Each phrase contains sixteen six-step pullbacks. The long version's
        # last pullback resolves to the globe on the final downbeat.
        self.exact=[0]
        for start in ([0.,LOOP] if full else [0.]):
            for m in range(16):
                self.steps.append([round((start+r/30)*FPS) for r in STEPS[m*6:m*6+6]])
                self.exact.append(start+STEPS[m*6]/30)
        self.f=[s[0] for s in self.steps]
        self.changes=[i for i in range(1,len(self.pic)) if self.sites[i-1]!=self.sites[i]]
        self.end=self.f[-1] if full else self.N+10
        self.merge=self.end/FPS
        assert max(abs(s/FPS-t) for s,t in zip(self.f,self.exact))<=.5/FPS+.00001
    def idx(self,n):
        return min(len(self.pic)-1,bisect_right(self.f,n)-1)
    def rig(self,t):
        n=t*FPS
        j=self.idx(n)
        i=self.sites[j]
        q=anchor(i)
        speed=0.
        width=1.
        fog=(0.,0.,0.,0.)
        sunval=colorAt(self.pic[j])
        for k in range(max(1,j),min(j+2,len(self.pic))):
            at=self.f[k]
            a,b=self.sites[k-1:k+1]
            long=(a,b) in [(6,7),(9,11),(10,11),(11,12)]
            if a==b:
                if at-3<=n<=at+6:
                    sunval=mixlight(colorAt(self.pic[k-1]),colorAt(self.pic[k]),ramp(n,at-3,at+6))
                continue
            start=at-(5.2 if long else 3.2)
            finish=at+(7.2 if long else 5.6)
            if not start<=n<=finish:continue
            u=(n-start)/(finish-start)
            swing=bump(u,0.,1.)
            prev,nxt=anchor(a),anchor(b)
            speed=(-1)**k*24*swing
            if a==6 and b==7:
                west=view(-13.,52.,1048.)
                east=view(-57.,43.,1020.)
                if u<.33:q=mix(prev,west,ramp(u,0,.33))
                elif u<.67:q=mix(west,east,ramp(u,.33,.67))
                else:q=mix(east,nxt,ramp(u,.67,1))
            elif a==11 or b==11:
                q=mix(prev,nxt,sm(u))
                q[2]-=.51*swing
            else:
                q=mix(prev,nxt,sm(u))
                q+=v([.83*(-1)**k,.32,-.39])*swing
            width=1.-(.68 if long else .31)*swing
            sunval=mixlight(colorAt(self.pic[k-1]),colorAt(self.pic[k]),ramp(u,.04,.92))
            if (a,b) in [(0,1),(6,7),(11,12)]:
                travel=ramp(u,.15,.79)
                fog=(bump(u,.15,.79)*(.40 if a==0 else .76),travel,.534 if a==6 else .77,(-1.)**k)
        if n>=self.end-3:
            pull=ramp(n,self.end-3,self.end+9.)
            q=mix(anchor(self.sites[-1]),view(-31,50,741),pull)
            q+=v([-3.,-.5,-.031])*ramp(n,self.end+9.,self.N)
            sunval=mixlight(colorAt(self.pic[-1]),v([rad(-74),rad(-15)]),pull)
        movement,wob=hand(t)
        q[2]+=.023*sin(1.5*t+.28)+.008*cos(3.54*t)
        cam=v([540+movement[0]+speed,960+movement[1],exp(q[2])*wob,0.,rad(q[0]),rad(q[1])])
        return cam,sunval,fog,width
    def pictures(self,t,proj,width):
        n=t*FPS
        j=self.idx(n)
        movement,wob=hand(t)
        center=v([540.,932.])+movement*.88
        key=self.pic[j]
        base=wh(key)*width*wob
        if n>=self.end:
            u=ramp(n,self.end,self.end+9.)
            center=mix(center,proj(journey[self.sites[-1]].at)+v([40.,92.]),u)
            base=base*mix(1.,.246,u)
        cards={}
        xy=center
        dim=base
        mag=1.
        if j:
            stage=max(0,min(5,bisect_right(self.steps[j],n)-1))
            mag=[1.43,1.26,1.135,1.057,1.016,1.][stage]
        cards[j]=card(key,xy,dim,mag)
        for k in range(j,max(0,j-3),-1):
            key=self.pic[k]
            prior=self.pic[k-1]
            stage=max(0,min(5,bisect_right(self.steps[k],n)-1))
            sz=shape(stage)
            aim=v(pockets[key])
            ratio=wh(prior)/wh(key)
            child=dim*sz*ratio/max(1.,max(ratio)/1.15)
            half=child/(dim*2)
            inside=np.clip(.5+(aim-.5)*(1.-sz)/.827,half+.022,1.-half-.022)
            xy=xy+(inside-.5)*dim
            dim=child
            if min(dim)<5.:break
            cards[k-1]=card(prior,xy,dim)
        if n>=self.end:
            # The former nested image settles over Switzerland while earlier
            # stops return as small photos over their part of the globe.
            for idx,(sid,k,dx,dy) in enumerate([(7,'7725',-30.,108.),(2,'7221',60.,-101.),(8,'7886',45.,-108.)]):
                start=self.end+6+idx*1.5
                u=ramp(n,start,start+4.5)
                if u<.01:continue
                anchorPt=proj(journey[sid].at)
                pos=anchorPt+v([dx,dy])*u
                dim=wh(k)*(.251*u)
                cards['end'+str(idx)]=card(k,pos,dim)
        return cards
    def draw(self,e,t,proj,cards):
        n=t*FPS
        j=self.idx(n)
        sc=e.scale
        hud=e.hud
        hud.fill(0)
        tray=e.lines
        tray.fill(0)
        fade=ramp(n,self.end-1,self.end+9.)
        for site in dict.fromkeys(self.sites[:j+1]):
            pt=proj(journey[site].at)
            active=site==self.sites[j]
            if pt[0]<-12 or pt[0]>1092 or pt[1]<545 or pt[1]>1375:continue
            alpha=(1. if active else .79)*ramp(abs(pt[1]-1305),30.,53.)
            if alpha<.05:continue
            r=(7.9 if active else 5.)*mix(1.,.73,fade)
            for ring,col in [(r+2.5,(255,255,255,255)),(r,((248,95,132,255) if active else (30,32,40,255)))]:
                cv2.circle(tray,tuple(np.rint(pt*sc*16).astype(np.int32).tolist()),round(ring*sc*16),
                           tuple(round(alpha*v) for v in col),-1,cv2.LINE_AA,4)
        ink=(255,255,255)
        left='my 2026'; right='travel map'
        lw=art(left,35,-.044,0,ink,sc)[1]/sc
        rw=art(right,35,-.044,0,ink,sc)[1]/sc
        mid=(1080-lw-rw-9)*.5
        x=mix(40.,mid,fade)
        y=mix(960.,1293.,fade)
        fg=tuple(round(a) for a in mix(v(ink),v([255,159,194]),fade))
        text(hud,sc,left,x,y,35,1.,'left',-.044,0,fg)
        text(hud,sc,right,1080-x,y,35,1.,'right',-.044,0,fg)
        txt=journey[self.sites[j]].caption
        text(hud,sc,txt,540,1306,44,1.-ramp(n,self.end-2,self.end+2),'center',-.035,1)
    def render(self,e,n):
        t=n/FPS
        dt=.017
        cam,lit,fog,scale=self.rig(t)
        soon,_,_,next_scale=self.rig(t+dt)
        proj=Projection(cam)
        cards=self.pictures(t,proj,scale)
        later=self.pictures(t+dt,Projection(soon),next_scale)
        q=e.p
        q.fill(0)
        q[0]=cam[:4];q[1]=[*cam[4:],*lit]
        q[2]=soon[:4];q[3]=[*soon[4:],t,e.scale]
        q[4]=[1.,len(cards),1.,0.]
        q[5]=fog
        q[6]=[.94,.97,1.,0.]
        for idx,(tag,c) in enumerate(cards.items()):
            assert c.key in sizes and c.key not in BLOCKED and not c.border and not c.tilt
            off=8+idx*4
            q[off]=[c.x,c.y,c.width*.5,c.height*.5]
            q[off+1]=[0,c.alpha,e.photolist.index(c.key),0]
            q[off+2]=c.uv()
            d=later.get(tag,c)
            q[off+3]=[(d.x-c.x)*.6,(d.y-c.y)*.6,(d.width/max(c.width,1.)-1)*.28,0.]
            q[off+3,:2]=np.clip(q[off+3,:2],-40.,40.)
            q[off+3,2]=np.clip(q[off+3,2],-.10,.10)
        self.draw(e,t,proj,cards)
        return e.render()
    def audit(self):
        seen=set()
        with open('checks/'+self.name+'-cues.tsv','w') as f:
            for i,key in enumerate(self.pic):
                print(self.f[i],self.f[i]/FPS,journey[self.sites[i]].caption,key,file=f,sep='\t')
        for n in range(self.N):
            cam,_,_,scale=self.rig(n/FPS)
            cs=self.pictures(n/FPS,Projection(cam),scale)
            assert cs
            for tag,c in cs.items():
                assert c.key in self.pic and c.key not in BLOCKED and c.tilt==0 and c.border==0
                seen.add(c.key)
        assert seen==set(self.pic)
        print(self.name,len(seen),'images',self.N,'frames, maximum timing difference',round(1000*max(abs(s/FPS-t) for s,t in zip(self.f,self.exact)),2),'ms',flush=True)
def overview():
    e=makeEngine(1.)
    for full in (True,False):
        ed=Cut(full)
        ed.audit()
        def get(i):
            pic=cv2.cvtColor(ed.render(e,i),cv2.COLOR_RGBA2BGR)
            if i in [0,ed.f[4]+9,ed.f[-1]+10,ed.f[-1]+15,ed.f[20]+11 if full else ed.f[8]+10]:
                cv2.imwrite(f'checks/{full}-{i}.png',pic)
            return cv2.resize(pic[555:1365],(348,261),interpolation=cv2.INTER_AREA)
        grid=[get(0)]+[get(on+10) for on in ed.f[1:]]+[get(ed.N-1)]
        if full:grid.extend([get(ed.f[4]+9),get(ed.f[20]+11)])
        while len(grid)%4:grid.append(grid[-1])
        cv2.imwrite('checks/test'+str(full)+'.jpg',np.vstack([np.hstack(grid[i:i+4]) for i in range(0,len(grid),4)]))
        if full:
            grid=[get(n) for i in [2,4,13,21,25] for n in [ed.f[i]+f for f in [-2,0,3,5,8,12]]]
            cv2.imwrite('checks/motion.jpg',np.vstack([np.hstack(grid[i:i+6]) for i in range(0,len(grid),6)]))
if __name__=='__main__':overview()
