from slow import *
check()
e=makeEngine(1.)
def encode():
    name='../Travel Map 2026 - Slow Cut.mp4'
    path='checks/slow.tmp.mp4'
    proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-video_size','1080x1920','-pixel_format','rgba','-framerate','24','-i','pipe:0','-i','audio/long.wav','-map','0:v:0','-map','1:a:0','-map_metadata','-1','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','fast','-tune','grain','-crf','18','-maxrate','18M','-bufsize','28M','-g','48','-threads','8','-profile:v','high','-level:v','4.1','-c:a','aac','-b:a','256k','-ar','44100','-movflags','+faststart','-metadata','title=My 2026 travel map','-metadata','comment=Earth images from NASA Earth Observatory. Borders from Natural Earth.',path],stdin=subprocess.PIPE)
    start=time.time()
    for n in range(N):
        buf=renderSlow(e,n/FPS)
        proc.stdin.write(memoryview(buf))
        if n%240==0:print(n,round(time.time()-start,1),flush=True)
    proc.stdin.close()
    assert proc.wait()==0
    Path(path).replace(name)
    print('done',Path(name).stat().st_size,round(time.time()-start,1),flush=True)
encode()
