from paper import *
def repeat():
    a=np.frombuffer(subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i','newref.mp4','-map','0:a:0','-f','s16le','-']),np.int16).reshape(-1,2)
    offset=round(LOOP*44100)
    out=np.empty((offset+len(a),2),np.int16)
    start=int(.008*44100)
    end=int(.061*44100)
    w=np.sin(np.linspace(0,pi*.5,end-start)[:,None])**2
    v0=a[offset+start:offset+end].astype(float)
    v1=a[start:end].astype(float)
    clean=v0*(1-w)+v1*w
    print('kick join',np.corrcoef(v0.ravel(),v1.ravel())[0,1],10*np.log10(np.mean(clean**2)/np.mean((v0**2+v1**2)/2.)))
    out[:offset+start]=a[:offset+start]
    out[offset+start:offset+end]=np.rint(clean).astype(np.int16)
    out[offset+end:]=a[end:]
    assert abs(len(out)/44100-LOOP-LEN)<.0001
    wavfile.write('audio/new-long.wav',44100,out)
def export(c,e):
    c.audit()
    dest=Path('../Travel Map 2026 - '+c.name+'.mp4')
    tmp='checks/'+c.name+'.tmp.mp4'
    music='audio/new-long.wav' if c.full else 'newref.mp4'
    audio=['-c:a','aac','-b:a','256k'] if c.full else ['-c:a','copy']
    opts=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-video_size','1080x1920','-pixel_format','rgba','-framerate',str(FPS),'-i','pipe:0','-i',music,'-map','0:v:0','-map','1:a:0','-map_metadata','-1',
    '-vf','scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=1','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-preset','fast','-tune','grain','-crf','16','-maxrate','27M','-bufsize','44M','-g','126','-threads','8','-profile:v','high','-level:v','4.1',*audio,'-movflags','+faststart','-metadata','title=My 2026 travel map – '+c.name,'-metadata','comment=Earth imagery from NASA Earth Observatory. Country boundaries from Natural Earth.',tmp]
    proc=subprocess.Popen(opts,stdin=subprocess.PIPE)
    start=time.time()
    paper=None
    for n in range(c.N):
        buf=c.render(e,n)
        if n==0:paper=buf[0:550].copy()
        assert np.array_equal(paper,buf[:550])
        proc.stdin.write(memoryview(buf))
        if n%120==0:print(c.name,n,round(time.time()-start,2),flush=True)
    proc.stdin.close()
    assert proc.wait()==0
    Path(tmp).replace(dest)
    print('done',dest,dest.stat().st_size,round(time.time()-start,2),flush=True)
if __name__=='__main__':
    repeat()
    e=makeEngine(1.)
    for full in (False,True):
        export(Cut(full),e)
