import numpy as np,cv2
cap=cv2.VideoCapture('../reference.mp4')
def bbox(im,rect):
 x0,y0,x1,y1=rect
 roi=im[y0:y1,x0:x1]
 m=(roi.max(axis=2)<106)
 row,col=np.nonzero(m)
 if len(row)>2:return (min(col)+x0,max(col)+x0,min(row)+y0,max(row)+y0)
for i in range(588):
 _,im=cap.read()
 if i in (61,66,86,100,180,191,200,202,220,268,279,306,325,370,404,482,493,496,500,509,516,529,551,580):
  print(i,[tuple(map(int,b)) if b else None for b in [bbox(im,rect) for rect in [(8,925,187,1001),(890,925,1060,1001),(10,927,360,1000)]]])
 if i in (56,60,64,68,72,84,88,92,96,100,104,108,112,124,128,145,148,152,164,168,203,207,219,247,303,342,382,394,422,462,474,478,482,486,490,494,498,502,506,510,514,518,522,526,530,534):
  sub=im[555:1365]
  x=348;y=405
  g=cv2.cvtColor(sub,cv2.COLOR_BGR2GRAY)
  v=np.abs(np.diff(g.astype("float32"),axis=1))
  h=np.abs(np.diff(g.astype("float32"),axis=0))
  def ext(a):return ','.join(str(int(q)+1) for q in np.argsort(-a)[:4])
  print(i,'boundaries',ext(np.clip(v,0,40).sum(axis=0)),ext(np.clip(h,0,40).sum(axis=1)))
  if i in (60,64,96,108,112,382,422,486,494,502,510,518,526,534):cv2.imwrite('dt%03d.jpg'%i,sub)
