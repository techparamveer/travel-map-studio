from textures import *
x=cv2.imread('maps/clouds2.jpg',0).astype('float32')/255.
base=cv2.resize(x,(8192,4096),interpolation=cv2.INTER_CUBIC)
base=np.clip(base,0,1)
noise=np.tile(x-cv2.GaussianBlur(x,(0,0),4),(4,4))
noise+=.45*np.tile(cv2.resize(x-cv2.GaussianBlur(x,(0,0),7),(1024,512)),(8,8))
base*=1.+.89*noise
save('clouds',np.clip(base*283,0,255).astype(np.uint8))
