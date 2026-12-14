from story import *
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from functools import lru_cache
uk=(-.44,51.477)
dover=(1.31,51.12)
show_title=False
def textbitmap(txt,px,spacing=-.038,weight=0):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',round(px*3))
    p=Image.new('L',(int(px*3*(len(txt)+2)),int(px*5)))
    d=ImageDraw.Draw(p)
    for j,c in enumerate(txt):
        d.text((px+font.getlength(txt[:j])+spacing*px*3*j,px*3.3),c,255,font,'ls',stroke_width=weight)
    return p.crop(p.getbbox())
@lru_cache(None)
def art(txt,px,spacing,weight,color,scale,outline=True):
    p=textbitmap(txt,px,spacing,weight)
    w,h=round(p.width*scale/3),round(p.height*scale/3)
    pad=int(22*scale)
    q=Image.new('L',(w+pad*2,h+pad*2))
    q.paste(p.resize((w,h),Image.Resampling.LANCZOS),(pad,pad))
    a=np.float32(q)[:,:,None]/255
    contour=cv2.dilate(a[:,:,0],np.ones((3,3),np.uint8))[:,:,None]
    shadow=.66*contour if outline else 0.
    layers=np.concatenate([np.minimum(255.,np.array(color)*a),255*(a+(1-a)*shadow)],axis=2)
    return np.uint8(layers+.5),w,h
def text(img,scale,txt,x,y,sz,opacity=1.,anchor='center',tracking=-.038,weight=1,col=(255,255,255),outline=True):
    if opacity<.01:return
    bitmap,w,h=art(txt,sz,tracking,weight,col,scale,outline)
    if anchor=='left':x+=w/scale*.5
    elif anchor=='right':x-=w/scale*.5
    H,W=img.shape[:2]
    h,w=bitmap.shape[:2]
    xl,yl=round(x*scale-w*.5),round(y*scale-h*.5)
    l=max(xl,0);r=min(xl+w,W);u=max(yl,0);b=min(yl+h,H)
    if l>=r or u>=b:return
    over=bitmap[u-yl:b-yl,l-xl:r-xl]
    dest=img[u:b,l:r]
    if opacity>.996 and not dest.any():
        dest[:]=over
    else:
        top=over.astype('float32')*opacity
        dest[:]=np.uint8(top+(1.-top[:,:,3:]/255.)*dest+.5)
def endcards(out,t,proj,classic):
    if t<17.21:return
    x,y,r,a,_,_=proj.cam
    pts=[(6,0,111,174),(1,9,-143,163),(7,66,-134,154),(10,57,93,160),(0,-98,71,140)]
    for n,(idx,xx,yy,w) in enumerate(pts):
        start=17.455+.116*n
        val=ramp(t,start,start+.254)
        if val<.01:continue
        s=stops[idx]
        pin=proj(s.at)
        end=pin+v([xx,yy])
        end[0]=max(w*.5+24,min(1056-w*.5,end[0]))
        center=mix(pin,end,val)
        dim=w*(.31+.69*val)*(1.+.055*bump(t,start+.22,start+.42))
        out['final'+str(idx)]=Card(s.hero,*center,dim,dim,0.,val,0.)
    return out
def paint(e,t,proj,cards,classic):
    scale=e.scale
    under=e.lines
    hud=e.hud
    under.fill(0);hud.fill(0)
    def point(xy):return tuple(np.rint(xy*scale*16).astype('int32').tolist())
    def circle(at,r,color):
        cv2.circle(under,point(at),max(1,round(r*scale*16)),color,-1,cv2.LINE_AA,4)
    def dot(at,sz):
        circle(at,sz*1.3,(15,17,28,226));circle(at,sz,(255,255,255,255));circle(at,sz*.63,(241,56,113,255))
    x,y,r,angle,l,m=proj.cam
    if 2.1<t<17.45:
        home=proj(coord(uk if t>7.08 else dover))
        if -12<home[0]<1092 and 545<home[1]<1375:
            dot(home,8 if r>1300 else 5)
    for j,s in enumerate(stops):
        if t<s.first-.17 or t>17.5:continue
        xy=proj(s.at)
        if -18<xy[0]<1098 and -18<xy[1]<1938:
            delta=t-s.first+.17
            if delta<.39:
                cv2.circle(under,point(xy),round(scale*16*(19+146*sm(delta/.39))),(122,91,113,142),max(1,round(3*scale)),cv2.LINE_AA,4)
            dot(xy,(5 if r<2600 else 8) if delta>.42 else 14)
    for j in (6,1,7,10,0):
        card=cards.get('final'+str(j))
        if not card:continue
        if card.alpha>.96:dot(proj(stops[j].at),6.8)
        below=card.y+card.width*.5+24
        text(hud,scale,stops[j].name,card.x,below,31,ramp(card.alpha,.32,.93))
    if show_title:
        # The two title halves move together as the camera pulls back.
        merge=ramp(t,17.04,17.78)
        ty=mix(960,1281,merge)
        titlepx=35
        left='my 2026'
        right='travel map'
        lw=art(left,titlepx,-.044,0,(255,255,255),scale)[1]/scale
        rw=art(right,titlepx,-.044,0,(255,255,255),scale)[1]/scale
        mid=540-(rw-lw)*.5
        col=tuple(round(c) for c in mix(v([255,255,255]),v([255,148,186]),merge))
        text(hud,scale,left,mix(40,mid-lw-5,merge),ty,titlepx,1.,'left',-.044,0,col)
        text(hud,scale,right,mix(1040,mid+rw+5,merge),ty,titlepx,1.,'right',-.044,0,col)
    for j,s in enumerate(stops):
        alpha=ramp(t,s.first-.07,s.first+.04)*(1-ramp(t,s.close-.052,s.close+.065))
        if alpha<.008:continue
        name=s.name
        if j==8 and t>=12.65:name='new york'
        text(hud,scale,name,540,1304+9*(1-alpha),40,alpha,'center',-.036,1)
def render(e,t,classic=True):
    dt=.0134
    cam=world(t,classic)
    aux=world(t+dt,classic)
    proj=Projection(cam)
    nxt=Projection(aux)
    cards=anim(t,classic,proj)
    endcards(cards,t,proj,classic)
    later=anim(t+dt,classic,nxt)
    endcards(later,t+dt,nxt,classic)
    q=e.p
    q[0]=cam[:4];q[1]=[*cam[4:],*sunlight(t)]
    q[2]=aux[:4];q[3]=[*aux[4:],t,e.scale]
    q[4]=[max([0]+[c.alpha for c in cards.values()]),len(cards),int(classic),0]
    q[5]=0
    q[6]=[1,1,1,0]
    for begin,end,strength,off,sgn,color in [
            (2.15,2.47,.75,.36,1,[.93,.96,1]),
            (7.69,8.11,.94,.76,-1,[1.,1.,1.]),
            (13.18,13.55,.75,.29,1,[.46,.58,.82]),
            (14.02,14.43,.88,.695,1,[.78,.83,.98])]:
        if begin<t<end:
            phase=sat((t-begin)/(end-begin))
            q[5]=[bump(t,begin,end)*strength,phase,off,sgn]
            q[6,:3]=color
    assert not any(c.key in ("7894","7895","1766","friends","cheque") for c in cards.values())
    assert all(c.tilt==0 and c.border==0 for c in cards.values())
    for j,(tag,c) in enumerate(cards.items()):
        n=8+4*j
        q[n]=[c.x,c.y,c.width*.5,c.height*.5]
        q[n+1]=[c.tilt,c.alpha,e.photolist.index(c.key),c.border]
        q[n+2]=c.uv()
        d=later.get(tag,c)
        q[n+3]=[d.x-c.x,d.y-c.y,(d.width/max(c.width,1.))-1,d.tilt-c.tilt]
        q[n+3,:2]=np.clip(q[n+3,:2],-98.,98.)
        q[n+3,2]=np.clip(q[n+3,2],-.32,.32)
    paint(e,t,proj,cards,classic)
    return e.render()
