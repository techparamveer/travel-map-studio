from screen import *
from functools import lru_cache
from dataclasses import dataclass
from bisect import bisect_right
db=json.load(open('trips.json'))
db['mtn']=db['1712']
def sat(x):return max(0.,min(1.,x))
def sm(v):v=sat(v);return v*v*(3.-2*v)
def ramp(t,b,e):return sm((t-b)/(e-b))
def mix(a,b,u):return a+(b-a)*u
def bump(t,l,r):return sin(pi*sat((t-l)/(r-l)))**2
def interpolate(t,keys):
    if t<=keys[0][0]:return keys[0][1]
    for (start,a),(stop,b) in zip(keys,keys[1:]):
        if t<=stop:return mix(a,b,ramp(t,start,stop))
    return keys[-1][1]
def position(k):
    f=db[k]
    return (f['lon'],f['lat'])
def coord(ll):
    x,y=map(rad,ll)
    return np.array([cos(x)*cos(y),sin(x)*cos(y),sin(y)])
def clock(k):
    f=db[k]
    return datetime.fromisoformat(f['localtime'])
def illumination(k):return np.array(sun(datetime.fromisoformat(db[k]['utc'])))
@dataclass
class Stop:
    name:str
    country:str
    first:float
    close:float
    zoom:float
    shots:list
    hero:str
    def __post_init__(self):
        self.xy=position(self.shots[0][1])
        self.at=coord(self.xy)
        self.shots=[(self.first if t==0 else t,k) for t,k in self.shots]
stops=[
 Stop('ghent','belgium',2.58,2.945,11300,[(0,'7057')],'7057'),
 Stop('amsterdam','netherlands',3.195,4.465,13700,[(0,'7173'),(3.47,'7186'),(3.735,'7202'),(3.985,'7221'),(4.23,'7227')],'7221'),
 Stop('kranenburg','germany',4.72,5.10,11700,[(0,'7257')],'7257'),
 Stop('macharen','netherlands',5.355,5.91,11400,[(0,'7288'),(5.65,'7300')],'7288'),
 Stop('south holland','netherlands',6.14,6.45,10500,[(0,'7345')],'7345'),
 Stop('calais','france',6.70,7.115,10100,[(0,'7407')],'7407'),
 Stop('new york','usa',8.135,9.16,12300,[(0,'7725'),(8.40,'7733'),(8.68,'7756')],'7733'),
 Stop('ancram','usa',9.42,11.465,14800,[(0,'7781'),(9.755,'7865'),(10.07,'7886'),(10.42,'7905')],'7886'),
 Stop('newark','usa',11.74,13.105,11100,[(0,'8027'),(12.225,'8033'),(12.67,'8084')],'8027'),
 Stop('geneva','switzerland',14.49,15.095,11400,[(0,'1662'),(14.81,'1669')],'1662'),
 Stop('lausanne','switzerland',15.365,17.035,12400,[(0,'1703'),(15.68,'1706'),(15.995,'mtn'),(16.335,'1740'),(16.66,'1764')],'mtn')]
def v(s):return np.array(s,dtype=float)
def loc(key):return np.array([*position(key),0.])
def world(t,classic):
    def place(stop):
        return v([*stop.xy,math.log(stop.zoom*1.23)])
    def globe(lon,lat,r):
        return v([lon,lat,math.log(r)])
    def span(a,b,t0,t1,route=None):
        q=sat((t-t0)/(t1-t0))
        c=mix(a,b,sm(q))
        if route:
            c+=bump(t,t0,t1)*v(route)
        return c
    base=1.37
    if t<2.51:
        if t<1.89:
            cam=span(globe(-61,23,1050*base),globe(-25,44,545*base),-.15,1.89)
        elif t<2.12:cam=span(globe(-25,44,545*base),globe(-14,47,615*base),1.89,2.12)
        else:cam=span(globe(-14,47,615*base),place(stops[0]),2.12,2.51,(-.5,1.7,.15))
    elif t>=16.99:
        if t<17.69:cam=span(place(stops[-1]),globe(-30,47,569*base),16.99,17.69,(-1,5.4,-.28))
        else:cam=span(globe(-30,47,569*base),globe(-37,48,499*base),17.69,19.85)
    else:
        cam=place(stops[0])
        for j,s in enumerate(stops):
            arrival=s.first-.07
            if t>=arrival:
                cam=place(s)
                cam[2]+=.049*bump(t,arrival,s.close-.05)
                if t<s.close-.05:break
                continue
            prev=stops[j-1]
            depart=prev.close-.05
            if t<depart:break
            if j in [6,9]:
                a,b=(7.46,7.76) if j==6 else (13.58,14.02)
                midA,midB=(globe(-21,46,660*base),globe(-43,41,627*base)) if j==6 else (globe(-49,39,558*base),globe(-22,45,615*base))
                if t<a:cam=span(place(prev),midA,depart,a,(2,3,-.15))
                elif t<b:cam=span(midA,midB,a,b)
                else:cam=span(midB,place(s),b,arrival,(-3,2.8,.0))
            else:
                cam=span(place(prev),place(s),depart,arrival,(((-1)**j)*1.4,1.24,-.72))
            break
    lon,lat,lr=cam
    # A slight handheld drift follows the zoom.
    move=0
    for j,s in enumerate(stops):
        enter=s.first-.09
        move+=(-1)**j*.88*bump(t,enter-.36,enter+.025)
        move+=(-1)**j*.18*bump(t,enter+.045,enter+.42)
    move+=1.45*bump(t,7.08,7.89)-1.25*bump(t,13.18,14.20)+.9*bump(t,17.01,17.63)
    settle=1-.66*ramp(t,17.27,18.75)
    wiggle=lambda x:sin(2*pi*x)
    shakeX=(9*wiggle(.87*t)+5*wiggle(1.81*t+.3)+2.4*wiggle(4.0*t)+1.4*wiggle(7.5*t+.72))*settle
    shakeY=(8*wiggle(.63*t+.3)+5.5*wiggle(1.63*t+.87)+2.9*wiggle(3.65*t)+1.1*wiggle(8.35*t-.6))*settle
    rot=0.
    x=540+shakeX+move*51
    y=960+shakeY+43*abs(move)+29*bump(t,2.31,2.68)
    r=exp(lr)*(1+.005*wiggle(1.76*t)*settle)
    return np.array([x,y,r,rot,rad(lon),rad(lat)])
def sunlight(t):
    keys=[(0,illumination('7939')),(.66,illumination('7939')),(1.06,illumination('8098')),(1.68,illumination('8098')),(2.07,illumination('7046'))]
    for j,s in enumerate(stops):
        if j==6:keys.extend([(7.43,illumination('7677')),(7.83,illumination('7698'))])
        if j==9:keys.extend([(13.63,illumination('8101')),(13.92,illumination('1614')),(14.23,illumination('1622'))])
        for a,k in s.shots:
            keys.append((a+.028,illumination(k)))
        keys.append((s.close-.045,illumination(s.shots[-1][1])))
    keys.extend([(17.42,illumination('1780')),(17.81,v([rad(-98),rad(-16)])),(19.59,v([rad(-57),rad(-16)]))])
    for (ta,va),(tb,vb) in zip(keys,keys[1:]):
        if t<=tb:
            diff=vb-va
            diff[0]=(diff[0]+pi)%(2*pi)-pi
            return va+diff*ramp(t,ta,tb)
    return keys[-1][1]
class Projection:
    def __init__(self,cam):
        self.cam=cam
        x,y,r,a,l,m=cam
        right=v([-sin(l),cos(l),0.])
        front=v([cos(m)*cos(l),cos(m)*sin(l),sin(m)])
        down=-np.cross(front,right)
        self.mat=np.array([right*cos(a)-down*sin(a),right*sin(a)+down*cos(a)])*r
        self.front=front
    def __call__(self,xyz):
        return xyz@self.mat.T+self.cam[:2]
@dataclass
class Card:
    key:str
    x:float
    y:float
    width:float
    height:float
    tilt:float
    alpha:float
    border:float
    mag:float=1.
    def uv(self):
        ratio=sizes[self.key]
        wh=self.width/max(.01,self.height)
        sw=min(1.,wh/ratio)/self.mag
        sh=min(1.,ratio/wh)/self.mag
        fx,fy={'8101':(.5,.39),'8027':(.48,.19),'7733':(.56,.72),'7257':(.5,.61),'7289':(.51,.84),'7939':(.54,.58),'7057':(.52,.46),'8098':(.52,.5),'7781':(.5,.25),'7288':(.5,.54),'1706':(.34,.5),'1764':(.53,.5),'7725':(.5,.82),'7202':(.26,.5),'1703':(.51,.50),'1662':(.37,.46),'8084':(.58,.6),'7339':(.50,.52)}.get(self.key,(.5,.5))
        return [(1.-sw)*fx,(1.-sh)*fy,sw,sh]
def anim(t,classic,proj):
    out={}
    x,y,r,a,l,m=proj.cam
    if t<2.13:
        pull=ramp(t,1.68,2.005)
        swap=ramp(t,.732,.963)
        if t>=.732:
            w=mix(1080,122,pull)
            h=mix(810,122,pull)
            out['window']=Card('8101',540+1088*(1.-swap),960-21*pull,w,h,0.,1-ramp(t,1.937,2.09),0.,1.+.015*sat(t-.87))
        if t<1.87:
            shrink=ramp(t,.677,.898)
            f=mix(1.,.202,shrink)
            out['opening']=Card('7939',540-333*shrink,960-296*shrink,1080*f,810*f,0.,1-ramp(t,1.59,1.78),0.,1.+.009*sat(t))
    for j,s in enumerate(stops):
        if t<s.first-.118 or t>s.close+.32:continue
        drop=ramp(t,s.close-.115,s.close+.072)
        stoppos=proj(s.at)
        for k,(hit,key) in enumerate(s.shots):
            if t<hit-.115:continue
            pop=ramp(t,hit-.102,hit+.04) if k==0 else ramp(t,hit-.065,hit+.032)
            if pop<.002:continue
            follow=sum(ramp(t,beat-.065,beat+.032) for beat,name in s.shots[k+1:])
            opacity=(1-sm((follow-1.23)/.75))*(1-ramp(t,s.close+.094,s.close+.281))
            if opacity<.002:continue
            side=-1 if k%2==0 else 1
            grow=1+.012*bump(t,hit+.041,hit+.186)
            size=mix(138 if k==0 else 460,658,pop)*grow
            size*=1-.13*min(2,follow)
            size=mix(size,135.,drop)
            tx=540+side*min(1.,follow)*72
            ty=927-min(1.,follow)*75
            if k>0:
                tx+=side*(1-pop)*208
                ty+=(1-pop)*72
                opacity*=sm(pop*1.53)
            else:
                tx=mix(stoppos[0],tx,pop)
                ty=mix(stoppos[1]-81,ty,pop)
            tx=mix(tx,stoppos[0],drop)
            ty=mix(ty,stoppos[1]-81,drop)
            out[(j,k)]=Card(key,tx,ty,size,size,0.,opacity,0.,1.+.012*sat((t-hit+.05)/.7))
    return out
