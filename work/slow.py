from scene import *
from dataclasses import dataclass
import screen,subprocess
from bisect import bisect_right
from functools import lru_cache
import wave,sys
from pathlib import Path
FPS=24
DURATION=77.340544218
N=round(DURATION*FPS)
B=60/133
OFF=.117
def ts(b):return OFF+b*B
def beat(t):return (t-OFF)/B
def snap(b):return round(ts(b)*FPS)
sizes.update(json.load(open('original/sizes.json')))
sizes.update({'7424':4/3,'7451':4/3})
assert len(sizes)==32 and not set(sizes).intersection({'1766','7894','7895','friends','cheque'})
db['7451']=db['7046']
db['7424']=db['7046']
def makeEngine(scale, *, photo_keys=None):
    screen.FOLDER='original'
    return Engine(scale, photo_keys=photo_keys)
@dataclass
class Visit:
    name:str
    country:str
    xy:tuple
    hits:list
    zoom:float
    pick:str
    end:float
    def __post_init__(self):
        self.at=coord(self.xy)
        self.b0=self.hits[0][0]
        self.caption=self.name+(', '+self.country if self.country else '')
        self.angle=np.array([self.xy[0],self.xy[1]+math.degrees(math.asin(111./self.zoom)),math.log(self.zoom)])
    def index(self,b):return max(0,bisect_right([u-.47 for u,k in self.hits],b)-1)
    def photo(self,b):return self.hits[self.index(b)][1]
D=(1.315,51.128)
journey=[
 Visit('dover','uk',D,[(0,'7451'),(4,'7424')],5750,'7424',8.55),
 Visit('ghent','belgium',position('7057'),[(12,'7057')],12800,'7057',15.64),
 Visit('amsterdam','netherlands',position('7173'),[(18,'7173'),(22,'7186'),(26,'7202'),(30,'7221'),(34,'7227')],14480,'7221',37.65),
 Visit('kranenburg','germany',position('7257'),[(40,'7257')],13375,'7257',43.65),
 Visit('macharen','netherlands',position('7288'),[(46,'7288'),(50,'7300')],14600,'7288',53.65),
 Visit('south holland','netherlands',position('7345'),[(56,'7345')],11850,'7345',59.65),
 Visit('calais','france',position('7407'),[(62,'7407')],10350,'7407',65.64),
 Visit('new york','usa',position('7733'),[(70,'7725'),(74,'7733'),(78,'7756')],15100,'7733',85.58),
 Visit('ancram','usa',position('7781'),[(88,'7781'),(92,'7865'),(96,'7886'),(100,'7905'),(112,'7939')],14850,'7886',115.58),
 Visit('newark','usa',position('8037'),[(118,'8037'),(122,'8033')],13800,'8037',124.92),
 Visit('new york','usa',position('8084'),[(126,'8084')],10200,'8084',128.78),
 Visit('north atlantic','',position('8101'),[(130,'8101')],1560,'8101',132.50),
 Visit('geneva','switzerland',position('1662'),[(136,'1662'),(140,'1669')],11850,'1662',143.65),
 Visit('lausanne','switzerland',position('1703'),[(146,'1703'),(150,'1706'),(154,'mtn'),(158,'1740'),(162,'1764')],12900,'mtn',165.04)]
assert {k for site in journey for t,k in site.hits}==set(sizes)
def view(lon,lat,r):return np.array([lon,lat,math.log(r)])
def interpolate_cam(keys,b):
    for (t0,c0),(t1,c1) in zip(keys,keys[1:]):
        if b<t1:return mix(c0,c1,ramp(b,t0,t1))
    return keys[-1][1]
def camera(t):
    b=beat(t)
    drift=0.
    if b<8.6:
        cam=interpolate_cam([(0,view(-4,54.9,3880)),(7.94,view(-3.8,54.60,4080)),(8.6,journey[0].angle)],b)
    elif b>165.04:
        cam=interpolate_cam([(165.04,journey[-1].angle),(167.49,view(-28,47,833)),(171.5,view(-37,48,689))],b)
        drift=-bump(b,165.04,167.49)*48
    else:
        cam=journey[0].angle
        for j in range(1,len(journey)):
            a=journey[j-1];d=journey[j]
            start=a.end
            stop=d.b0-.59
            if b<start:break
            if b>=stop:
                cam=d.angle.copy()
                cam[2]+=.028*bump(b,stop,d.end)
                continue
            if j==7:
                path=[(start,a.angle),(66.39,view(-1,52,4420)),(67.44,view(-19,48,896)),(68.35,view(-55,42,841)),(stop,d.angle)]
                cam=interpolate_cam(path,b)
            elif j==11:
                cam=interpolate_cam([(start,a.angle),(stop,d.angle)],b)
            elif j==12:
                cam=interpolate_cam([(start,a.angle),(133.55,view(-18,44,827)),(134.05,view(-7,49,918)),(134.84,view(-.43,51.68,4100)),(stop,d.angle)],b)
            else:
                cam=mix(a.angle,d.angle,ramp(b,start,stop))
                cam+=np.array([.64*(-1)**j,.69,-.535 if j!=10 else -.18])*bump(b,start,stop)
            drift=29*(-1)**j*bump(b,start,stop)
            break
    lng,lat,lr=cam
    # Small handheld movement on the map. Every photograph stays level.
    lx=lambda f,phase:sin(2*pi*(t*f+phase))
    move=1.-.70*ramp(b,166,169.5)
    dx=move*(6.8*lx(.61,0)+3.0*lx(1.31,.31)+1.7*lx(2.8,.8)+lx(4.53,.35))
    dy=move*(5.6*lx(.47,.4)+2.9*lx(1.13,.31)+1.9*lx(2.5,.2)+lx(4.79,.45))
    return np.array([540+dx+drift,960+dy+.27*abs(drift),exp(lr)*(1+.00143*lx(1.11,.03)),0,rad(lng),rad(lat)])
def light_table():
    cue=[]
    for j,s in enumerate(journey):
        if j==7:
            cue.extend([(66.51,illumination('7677')),(68.91,illumination('7698'))])
        if j==12:
            cue.extend([(133.7,illumination('1614')),(134.84,illumination('1622'))])
        for k,(start,photo) in enumerate(s.hits):
            sunval=illumination(photo)
            cue.append((start,sunval))
            if k+1<len(s.hits):cue.append((s.hits[k+1][0]-1.65,sunval))
        cue.append((s.end-.05,sunval))
    cue.extend([(166.,illumination('1780')),(167.8,v([rad(-91),rad(-16)])),(171.45,v([rad(-57),rad(-16)]))])
    assert all(a[0]<b[0] for a,b in zip(cue,cue[1:]))
    return cue
lighting=light_table()
def light(b):
    for (t0,p0),(t1,p1) in zip(lighting,lighting[1:]):
        if b<t1:
            diff=p1-p0
            diff[0]=(diff[0]+pi)%(2*pi)-pi
            return p0+diff*ramp(b,t0,t1)
    return lighting[-1][1]
def make_card(k,x,y,w,h=None,alpha=1.):
    return Card(k,x,y,w,w if h is None else h,0,alpha,0)
def opening(b):
    cards={}
    travel=ramp(b,3.49,4)
    shrink=ramp(b,3.44,3.97)
    if b>3.49:
        pull=ramp(b,7.44,8.16)
        cards['ship']=make_card('7424',540+1090*(1-travel),960+19*pull,1080-887*pull,810-617*pull,1-ramp(b,8.85,9.76))
    if b<7.70:
        f=mix(1,.202,shrink)
        cards['cliffs']=make_card('7451',540-333*shrink,960-296*shrink,1080*f,810*f,1-ramp(b,7.29,7.62))
    return cards
def thumbnail(j,proj,b):
    site=journey[j]
    pin=proj(site.at)
    return v([pin[0],pin[1]-107])
def big(b,hit,until):
    # Two distinct steps on either side of a long, still hold.
    if b<hit:
        return .344*ramp(b,hit-.61,hit-.48)+.656*ramp(b,hit-.16,hit)
    return 1.-.656*ramp(b,until-.52,until-.375)-.344*ramp(b,until-.16,until)
def photos(t,proj):
    b=beat(t)
    cards={}
    if b<9.76:
        cards=opening(b)
        if 'ship' in cards and b>8.16:
            pos=thumbnail(0,proj,b)
            cards['ship'].x,cards['ship'].y=mix(v([540,979]),pos,ramp(b,8.16,8.46))
    # Pinned images stay in the map when the camera moves to the next stop.
    for j,s in enumerate(journey[:-1]):
        if j in [9,10,11]:continue
        if b<s.end+.38 or b>journey[j+1].end+.52:continue
        xy=proj(s.at)
        dim=169 if j else 159
        if not -90<xy[0]<1170 or not 512<xy[1]<1544:continue
        # Clear the previous thumbnail before the next caption appears.
        arrival=journey[j+1].b0
        fade=ramp(b,s.end+.54,s.end+1.36)*(1-ramp(b,arrival-1.32,arrival-.87))
        fade*=ramp(proj.cam[2],2950,5360)
        if fade>.01:
            cards[('pinned',j)]=make_card(s.hits[-1][1],xy[0],xy[1]-dim/2-10,dim,alpha=fade)
    for j,s in enumerate(journey[1:],1):
        if b<s.b0-1.34 or b>s.end+1.48:continue
        index=max(0,bisect_right([hit-.796 for hit,key in s.hits],b)-1)
        hit,key=s.hits[index]
        end=s.hits[index+1][0]-.803 if index<len(s.hits)-1 else s.end
        peak=big(b,hit,end)
        w=mix(193,696,peak)
        pos=thumbnail(j,proj,b)
        wide=key=='7939'
        h=w
        if wide:
            w=mix(193,696,peak)
            h=mix(193,522,peak)
        if key=='mtn':h=mix(193,578,peak)
        x,y=mix(pos,v([540,950]),peak)
        alpha=ramp(b,s.b0-1.34,s.b0-1.12)*(1.-ramp(b,s.end+.6,s.end+1.43))
        if alpha<=.001:continue
        cards[('focus',j)]=make_card(key,x,y,w,h,alpha)
    if b>165.46:
        for idx,(j,offx,offy,w) in enumerate([(7,0,108,165),(2,12,-132,154),(8,67,-124,156),(13,59,99,168),(1,-99,78,142)]):
            start=166.74+idx*.247
            a=ramp(b,start,start+.52)
            if a<=.001:continue
            site=journey[j]
            p=proj(site.at)
            anchor=p+v([offx,offy])*a
            anchor[0]=np.clip(anchor[0],w*.5+21,1059-w*.5)
            anchor[1]=np.clip(anchor[1],575+w*.5,1302-w*.5)
            cards[('last',j)]=make_card(site.pick,*anchor,w*(.53+.47*a),alpha=a)
    return cards
def labels(e,t,proj,cards):
    b=beat(t)
    sc=e.scale
    tray=e.lines
    tray.fill(0)
    hud=e.hud
    hud.fill(0)
    def drawdot(xy,r=7,alpha=1.):
        if xy[0]<-11 or xy[0]>1091 or xy[1]<550 or xy[1]>1370:return
        for rr,col in ((r+2.6,(255,255,255,255)),(r,(19,20,24,255))):
            cv2.circle(tray,tuple(np.rint(16*sc*xy).astype(np.int32).tolist()),round(rr*sc*16),tuple(int(x*alpha) for x in col),-1,cv2.LINE_AA,4)
    if 8.12<b<166.9:
        for j,s in enumerate(journey):
            if b<s.b0-1.28:continue
            if j in [10,11] and b>s.end+.6:continue
            xy=proj(s.at)
            room=max(abs(xy[1]-1329)-32,abs(xy[0]-540)-266)
            drawdot(xy,7 if proj.cam[2]>3000 else 4.6,ramp(room,0,24))
        if 66<b<68 or 134.5<b<135.5:drawdot(proj(coord(uk)),9)
    for tag,c in cards.items():
        if not isinstance(tag,tuple):continue
        kind,j=tag
        site=journey[j]
        if kind=='last':
            if c.alpha>.92:drawdot(proj(site.at),6)
            text(hud,sc,site.name,c.x,c.y+c.height*.5+23,31,ramp(c.alpha,.28,.92),'center',-.044,1)
    for j,s in enumerate(journey):
        alpha=(ramp(b,s.b0-1.18,s.b0-.76) if j else 1.)*(1-ramp(b,s.end+.22,s.end+.64))
        if alpha<.009:continue
        card=cards.get(('focus',j),cards.get('ship') if j==0 else None)
        if card and b>s.end-.2:
            if b>s.end+.185:alpha*=1.-ramp(b,s.end+.185,s.end+.55)
        if j==0:alpha*=1.-ramp(b,8.52,9.22)
        if j==9:alpha*=1-ramp(b,124.77,125.05)
        if j==10:alpha*=ramp(b,125.05,125.42)*(1.-ramp(b,128.55,128.85))
        if j==11:alpha*=ramp(b,128.88,129.14)
        # Keep the full location in view during every image change at a stop.
        text(hud,sc,s.caption,540,1329,43,alpha,'center',-.036,1)
    merge=ramp(b,165.27,167.40)
    y=mix(960,1268,merge)
    sz=35
    fg=tuple(round(a) for a in mix(v([255,255,255]),v([255,142,184]),ramp(b,166.6,167.75)))
    lw=art('my 2026',sz,-.044,0,fg,sc)[1]/sc
    rw=art('travel map',sz,-.044,0,fg,sc)[1]/sc
    a=(1080-lw-rw-9)*.5
    text(hud,sc,'my 2026',mix(40,a,merge),y,sz,1.,'left',-.044,0,fg)
    text(hud,sc,'travel map',mix(1040,1080-a,merge),y,sz,1.,'right',-.044,0,fg)
def renderSlow(e,t):
    b=beat(t)
    q=e.p
    dt=.021
    proj=Projection(camera(t));nproj=Projection(camera(t+dt))
    cards=photos(t,proj);later=photos(t+dt,nproj)
    q[0]=proj.cam[:4];q[1]=[*proj.cam[4:],*light(b)]
    q[2]=nproj.cam[:4];q[3]=[*nproj.cam[4:],t,e.scale]
    q[4]=[max([0]+[c.alpha for c in cards.values()]),len(cards),1,0]
    q[5]=0
    q[6]=[1,1,1,0]
    for begin,end,strength,off,sgn,color in [
        (9.7,11.02,.55,.36,1,[.93,.96,1]),
        (68.30,69.37,.91,.76,-1,[1.,1.,1.]),
        (128.78,129.54,.58,.29,1,[.46,.58,.82]),
        (134.23,135.37,.79,.695,1,[.78,.83,.98])]:
        if begin<b<end:
            q[5]=[bump(b,begin,end)*strength,sat((b-begin)/(end-begin)),off,sgn]
            q[6,:3]=color
    for idx,(tag,c) in enumerate(cards.items()):
        assert c.key in sizes and c.tilt==0 and c.border==0
        n=8+idx*4
        q[n]=[c.x,c.y,c.width*.5,c.height*.5]
        q[n+1]=[0,c.alpha,e.photolist.index(c.key),0]
        q[n+2]=c.uv()
        d=later.get(tag,c)
        if d.key!=c.key:d=c
        q[n+3]=[(d.x-c.x)*.72,(d.y-c.y)*.72,(d.width/max(c.width,1.)-1)*.39,0]
        q[n+3,:2]=np.clip(q[n+3,:2],-68.,68.)
        q[n+3,2]=np.clip(q[n+3,2],-.16,.16)
    labels(e,t,proj,cards)
    return e.render()
def check():
    seen=set()
    with open('checks/slow-cues.tsv','w') as f:
        for place in journey:
            for b,key in place.hits:
                print(key,place.caption,b,snap(b),snap(b)/FPS,file=f,sep='\t')
    for n in range(N):
        t=n/FPS
        b=beat(t)
        cards=photos(t,Projection(camera(t)))
        for tag,c in cards.items():
            assert c.key in sizes and not c.tilt and not c.border
            assert c.key not in BLOCKED
            seen.add(c.key)
    assert seen==set(sizes)
    assert abs(DURATION-N/FPS)<1/FPS
    print(len(seen),'distinct original photos',N,'frames',flush=True)
def overview(e):
    from itertools import chain
    frames=[]
    for b in [0,2.8,4.3,8.61,10.,11.34]+[u+.55 for s in journey[1:] for u,k in s.hits]+[67.77,68.81,134.,166.65,168.7,171.26]:
        img=cv2.cvtColor(renderSlow(e,ts(b)),cv2.COLOR_RGBA2BGR)
        cv2.imwrite('checks/b'+str(round(b,2))+'.jpg',img)
        frames.append(cv2.resize(img[555:1365],(360,270),interpolation=cv2.INTER_AREA))
    cv2.imwrite('checks/slow.jpg',np.vstack([np.hstack(frames[i:i+5]) for i in range(0,len(frames),5)]))
if __name__=='__main__':
    check()
    overview(makeEngine(1.))
