import numpy as np,cv2
cap=cv2.VideoCapture('../reference.mp4')
squares=[]
data=[]
candidates=[]
def detect(frame):
 g=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
 xedge=np.abs(np.diff(g.astype('float32'),axis=1))
 yedge=np.abs(np.diff(g.astype('float32'),axis=0))
 xe=np.cumsum(np.clip(xedge,0,20),axis=0)
 ye=np.cumsum(np.clip(yedge,0,20),axis=1)
 r=np.arange(18,405)
 H=(xe[404+r,539-r]-xe[404-r,539-r]+xe[404+r,539+r]-xe[404-r,539+r])/r/2
 V=(ye[404-r,539+r]-ye[404-r,539-r]+ye[404+r,539+r]-ye[404+r,539-r])/r/2
 scores=H+V
 return [(int(r[j]),round(float(scores[j]),1)) for j in np.argsort(-scores)[:5]]
for i in range(588):
 _,im=cap.read()
 im=im[555:1365]
 if i%25==0 or i in (27,51,100,493,515,538):
  cv2.imwrite('ref%03d.jpg'%i,im)
 if i%5==0:
  f=cv2.resize(im,(160,120));cv2.putText(f,str(i),(68,110),cv2.FONT_HERSHEY_SIMPLEX,.48,(20,20,255),1);squares.append(f)
 if i>=42 and i<510:
  c=detect(im)
  data.append([i,i/30,2*c[0][0],c[0][1],2*c[1][0],c[1][1]])
np.savetxt('widths.csv',np.array(data),fmt=['%d','%.3f','%d','%.1f','%d','%.1f'])
while len(squares)%10:squares.append(squares[-1])
cv2.imwrite('contact.jpg',np.vstack([np.hstack(squares[i:i+10]) for i in range(0,len(squares),10)]))
