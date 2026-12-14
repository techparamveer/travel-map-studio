from paper import *
def signature(path):
    return subprocess.check_output(['ffmpeg','-v','error','-i',path,'-map','0:a','-c','copy','-f','hash','-'])
def verify(c):
    c.audit()
    path='../Travel Map 2026 - '+c.name+'.mp4'
    st=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',path]))
    v,a=st['streams']
    assert v['width']==1080 and v['height']==1920 and v['avg_frame_rate']=='18/1' and int(v['nb_frames'])==c.N
    print(c.name,v['duration'],a['duration'],v['bit_rate'],flush=True)
    assert abs(float(v['duration'])-float(a['duration']))<.5/FPS
    if not c.full:
        assert signature(path)==signature('newref.mp4')
        print('identical audio',signature(path))
    else:
        fs,x=wavfile.read('audio/new-long.wav')
        y=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',path,'-map','0:a','-f','s16le','-']),np.int16).reshape(-1,2)
        for sec in [.51,LOOP,LOOP+2.61,c.length-.39]:
            span=slice(round((sec-.3)*fs),round((sec+.3)*fs))
            corr=np.corrcoef(x[span].ravel().astype(float),y[span].ravel().astype(float))[0,1]
            assert corr>.98
            print('audio',sec,corr)
    cap=cv2.VideoCapture(path)
    deck=[]
    checkAt={0}|{f+11 for f in c.f[1:len(c.pic)]}
    stability=[]
    for n in range(c.N):
        ok,im=cap.read()
        assert ok
        assert im[555:1365:8,::8,1].std()>5
        grain=im[50:510:2,120:960:2,1].astype(np.float32)
        if n:stability.append(np.mean(abs(grain-prev)))
        prev=grain
        if n in checkAt:
            j=c.idx(n)
            cam,_,_,scale=c.rig(n/FPS)
            cards=c.pictures(n/FPS,Projection(cam),scale)
            assert cards[j].key==c.pic[j]
            deck.append(cv2.resize(im[555:1365],(288,216),interpolation=cv2.INTER_AREA))
    assert not cap.read()[0]
    print('grain mean change/max vs 255',np.mean(stability),max(stability),flush=True)
    assert np.mean(stability)<1.5
    assert len(deck)==len(c.pic)
    while len(deck)%4:deck.append(deck[-1])
    cv2.imwrite('checks/verified-'+c.name+'.jpg',np.vstack([np.hstack(deck[k:k+4]) for k in range(0,len(deck),4)]))
for mode in (False,True):verify(Cut(mode))
print('PASS')
