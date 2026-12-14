import numpy as np,cv2,os,shapefile
from pathlib import Path
os.chdir(Path(__file__).parent)
def save(name,a):
    print(name,a.shape,flush=True)
    with open('art/'+name+'.bin','wb') as f:
        f.write(np.array([a.shape[1],a.shape[0],a.shape[-1] if a.ndim>2 else 1],np.int32).tobytes())
        a.tofile(f)
def world():
    day = cv2.imread('maps/day.jpg',cv2.IMREAD_REDUCED_COLOR_2)
    bath = cv2.imread('maps/bathy.jpg',cv2.IMREAD_REDUCED_COLOR_2)
    night = cv2.imread('maps/night.jpg',cv2.IMREAD_GRAYSCALE)
    night = cv2.resize(night,(10800,5400),interpolation=cv2.INTER_AREA)
    w=cv2.cvtColor(day,cv2.COLOR_BGR2RGBA)
    w[:,:,3]=night
    save('world',w)
    bs=cv2.cvtColor(bath,cv2.COLOR_BGR2GRAY)
    save('bathy',bs)
    save('clouds',cv2.imread('maps/clouds2.jpg',cv2.IMREAD_GRAYSCALE))
def load(panel,x0,x1,y0,y1):
    pic=np.zeros(((y1-y0)*240,(x1-x0)*240,4),np.uint8)
    for side,offset in [('B1',-90),('C1',0)]:
        left,right=max(x0,offset),min(x1,offset+90)
        if right<=left:continue
        reg=np.s_[(90-y1)*240:(90-y0)*240,(left-offset)*240:(right-offset)*240]
        data=pic[:,(left-x0)*240:(right-x0)*240]
        im=cv2.imread('maps/'+side+'.jpg')
        data[:,:,:3]=im[reg][:,:,::-1];del im
        ng=cv2.imread('maps/N'+side+'.jpg',cv2.IMREAD_GRAYSCALE)
        data[:,:,3]=ng[reg];del ng
    save(panel,pic)
    mini=cv2.resize(pic,(pic.shape[1]//12,pic.shape[0]//12),interpolation=cv2.INTER_AREA)
    cv2.imwrite('maps/'+panel+'-check.jpg',mini[:,:,:3][:,:,::-1])
    cv2.imwrite('maps/'+panel+'-lights.jpg',mini[:,:,3])
def borders():
    shp=shapefile.Reader('maps/ne_10m_admin_0_countries.shp')
    a=np.zeros((6400,15360),np.uint8)
    for s in shp.iterShapes(bbox=(-92,20,36,73)):
        points=np.array(s.points)
        paths=np.split(np.rint((points-[-92,73])*[120,-120]).astype(np.int32),list(s.parts)[1:])
        cv2.polylines(a,paths,True,255,1,cv2.LINE_AA)
    save('borders',a)
if __name__=='__main__':
    world()
    load('europe',-18,32,29,69)
    load('america',-90,-49,23,63)
    borders()
