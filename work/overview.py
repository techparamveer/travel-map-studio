from scene import *
Path("preview").mkdir(exist_ok=True)
e=Engine(1)
frames=[]
samples=[.35,1.42,2.03]+[a+.101 for s in stops for a,k in s.shots]+[7.65,7.9,13.72,14.26,17.77,18.42,19.54]
print(len(samples),flush=True)
for t in samples:
    image=cv2.cvtColor(render(e,t),cv2.COLOR_RGBA2BGR)
    cv2.imwrite('preview/'+str(round(t,3))+'.jpg',image)
    frames.append(cv2.resize(image[555:1365],(320,240),interpolation=cv2.INTER_AREA))
while len(frames)%5:frames.append(frames[-1])
cv2.imwrite('preview/sheet.jpg',np.vstack([np.hstack(frames[i:i+5]) for i in range(0,len(frames),5)]))
