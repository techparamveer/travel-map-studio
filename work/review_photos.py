from slow import *
f='../Travel Map 2026 - Slow Cut.mp4'
cap=cv2.VideoCapture(f)
rows=[]
seen=set()
for place in journey:
    for onset,key in place.hits:
        n=snap(onset)+12
        t=n/FPS
        cards=photos(t,Projection(camera(t)))
        item=max(cards.values(),key=lambda c:c.height*c.width*c.alpha)
        assert item.key==key and item.alpha>.99
        assert key not in seen
        cap.set(cv2.CAP_PROP_POS_FRAMES,n)
        ok,img=cap.read()
        assert ok
        tile=cv2.resize(img[555:1365],(320,240),interpolation=cv2.INTER_AREA)
        rows.append(tile)
        seen.add(key)
assert len(seen)==32
while len(rows)%5:rows.append(rows[-1])
cv2.imwrite('checks/hold-frames.jpg',np.vstack([np.hstack(rows[i:i+5]) for i in range(0,len(rows),5)]))
print('All',len(rows),'total photo holds checked')
