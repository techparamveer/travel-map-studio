from scene import *
import scene,subprocess,hashlib,threading
allowed=set('7939 8101 7057 7173 7186 7202 7221 7227 7257 7288 7300 7345 7407 7725 7733 7756 7781 7865 7886 7905 8037 8033 8084 1662 1669 1703 1706 mtn 1740 1764'.split())
shots=set(k for s in stops for a,k in s.shots)|{'7939','8101'}
assert allowed==shots and len(shots)==30
assert {s.hero for s in stops}<=allowed
seen=set()
for n in range(1176):
    t=n/60
    proj=Projection(world(t,True))
    cs=anim(t,True,proj)
    endcards(cs,t,proj,True)
    for k,c in cs.items():
        assert c.key in allowed and c.border==0 and c.tilt==0,(n,k)
        seen.add(c.key)
assert seen==allowed
print(len(seen),'pictures cleared for 1176 frames',flush=True)
e=Engine(1.)
def encode(name,titled):
    scene.show_title=titled
    opt=['ffmpeg','-nostdin','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size','1080x1920','-framerate','60','-i','pipe:0','-i','reference.mp4','-map','0:v:0','-map','1:a:0','-map_metadata','-1','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=1','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-c:v','libx264','-preset','fast','-tune','grain','-crf','16','-threads','8','-profile:v','high','-level:v','4.2','-g','120','-maxrate','38M','-bufsize','58M','-c:a','copy','-movflags','+faststart','-metadata','title=My 2026 travel map','-metadata','comment=Earth imagery from NASA Earth Observatory, Blue Marble and Black Marble. Boundaries from Natural Earth.',name]
    proc=subprocess.Popen(opt,stdin=subprocess.PIPE)
    begun=time.time()
    for n in range(1176):
        raw=render(e,n/60,True)
        proc.stdin.write(memoryview(raw))
        if n%180==0:print(name,n,round(time.time()-begun,1),flush=True)
    proc.stdin.close()
    assert proc.wait()==0
    print(name,Path(name).stat().st_size,round(time.time()-begun,2),flush=True)
encode('../Travel Map 2026.mp4',False)
if 'both' in sys.argv:encode('../Travel Map 2026 - Reference Title.mp4',True)
