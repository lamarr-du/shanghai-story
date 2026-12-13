"""Render, encode and assemble. Run python -B make.py -h."""
from frame import *
from pathlib import Path
import cv2,subprocess,argparse,concurrent.futures as cf
cv2.setNumThreads(1)
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
for d in ('preview','work','final'):Path(d).mkdir(exist_ok=True)
os.environ['TMP']=os.environ['TEMP']=str(ROOT/'work')
STEM='Shanghai'
W=3840;fps=30
@lru_cache(None)
def cn(face):
    key='SH_FONT_CN' if face=='STZHONGS.TTF' else 'SH_FONT_EN'
    folder=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'
    path=Path(os.environ[key]) if os.getenv(key) else folder/face
    font=skia.Typeface.MakeFromFile(str(path)) if path.is_file() else None
    if font is None:
        raise RuntimeError(f'Cannot load {path}. Set {key} to a readable font file.')
    return font
@lru_cache(8)
def title(main,eng,large):
    w,h=(3000,750) if large else (1360,340)
    sur=skia.Surface(w,h);c=sur.getCanvas();c.clear(0)
    def text(s,f,size,x,y,space,col):
        ft=skia.Font(cn(f),size)
        ft.setEdging(skia.Font.Edging.kAntiAlias)
        widths=[ft.measureText(a) for a in s]
        if large:x-=(sum(widths)+space*(len(s)-1))/2
        for ch,wd in zip(s,widths):
            if ch=='·':
                dot(c,x+wd/2,y-size*.315,5 if size<60 else 9,col);x+=wd+space;continue
            c.drawString(ch,x+1,y+4,ft,paint('040e23',.74,0,7))
            c.drawString(ch,x,y,ft,paint(col));x+=wd+space
    if large:
        text(main,'STZHONGS.TTF',174,w/2,363,26,'fff3da')
        text(eng,'BASKVILL.TTF',51,w/2,485,12,'f8d8a6')
        for sign in (-1,1):line(c,w/2+sign*50,573,w/2+sign*225,573,'ffcb88',2,.78)
        dot(c,w/2,573,8,'ffe2b9',.85,2)
    else:
        line(c,32,78,32,218,'ffcf8e',5)
        text(main,'STZHONGS.TTF',77,74,141,9,'fff7e6')
        text(eng,'BASKVILL.TTF',34,78,213,7,'fff0cf')
    return sur.makeImageSnapshot()
labels={2:(5,7.5,'中国  上海','SHANGHAI, CHINA'),4:(12.5,15.5,'武康大楼','WUKANG MANSION'),7:(25.5,28.5,'朱家角 · 放生桥','FANGSHENG BRIDGE'),12:(45,47.5,'崇明东滩','CHONGMING DONGTAN'),30:(116,120,'上海·万象流转','SHANGHAI · A WORLD IN MOTION')}
@lru_cache(1)
def finish(W):
    H=W*9//16
    y,x=np.ogrid[-1:1:H*1j,-1:1:W*1j]
    falloff=np.uint8(np.minimum(255,255*(.99-.072*(x*x+y*y)**1.6)))
    noise=np.random.default_rng(1001).normal(0,1.85,(H+128,W+128))
    return cv2.merge([falloff]*3),np.uint8(np.clip(noise+7,0,14))
def develop(n,t,W,subs=True):
    H=W*9//16;timecode=sum(lengths[:n-1])+t*lengths[n-1]
    pic=shot(n,t,W)
    img=cv2.cvtColor(np.asarray(pic),cv2.COLOR_BGRA2BGR)
    sm=cv2.resize(img,(W//5,H//5),interpolation=cv2.INTER_LINEAR)
    sm=cv2.subtract(sm,(153,151,145,0))
    aura=cv2.GaussianBlur(sm,(0,0),W/620)
    bloom=cv2.resize(aura,(W,H))
    cv2.addWeighted(img,1.028,bloom,.32,-2,dst=img)
    vign,noise=finish(W)
    cv2.multiply(img,vign,dst=img,scale=1/255.)
    i=int(timecode*30);x=i*29%119;y=i*11%122
    grain=cv2.cvtColor(noise[y:H+y,x:W+x],cv2.COLOR_GRAY2BGR)
    cv2.addWeighted(img,1,grain,1,-7,dst=img)
    if subs and n in labels:
        st,en,name,enname=labels[n];lg=n==30
        op=ease(min(timecode-st,en-timecode)/(.5 if lg else .32))
        if op>0:
            tx=title(name,enname,lg)
            sc=W/3840
            x,y=(420,192+16*(1-op)) if lg else (194,1680+18*(1-op))
            tw,th=tx.width(),tx.height()
            sub=skia.Surface(W,H);c=sub.getCanvas();c.clear(0);c.scale(sc,sc)
            if not lg:rect(c,0,1170,3840,990,grad(0,1170,0,2160,alpha('071526',0),'091426'),op*.42)
            c.drawImage(tx,x,y,skia.SamplingOptions(skia.FilterMode.kLinear),skia.Paint(Alphaf=op))
            layer=np.asarray(sub.makeImageSnapshot())
            a=255-layer[:,:,3]
            cv2.multiply(img,cv2.cvtColor(a,cv2.COLOR_GRAY2BGR),scale=1/255,dst=img)
            cv2.add(img,cv2.cvtColor(layer,cv2.COLOR_BGRA2BGR),dst=img)
    f=min(ease(timecode/.44),ease((120-timecode-1/30)/.47))
    if f<1:cv2.convertScaleAbs(img,alpha=f,dst=img)
    return img
def clip(job):
    n,w,rate,preset,crf=job
    tic=time.perf_counter()
    path=Path(f'work/{w}_{rate}_{n:02}.mp4')
    tmp=path.with_suffix('.part.mp4')
    proc=None
    try:
        for i in range(lengths[n-1]*rate):
            a=develop(n,i/(rate*lengths[n-1]),w)
            if i==int(lengths[n-1]*rate*.58):
                cv2.imwrite(f'preview/{n:02}.jpg',cv2.resize(a,(1280,720),interpolation=cv2.INTER_AREA),[1,94])
            if proc is None:
                proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-threads','1','-filter_threads','1','-f','rawvideo','-pixel_format','bgr24','-video_size',f'{w}x{w*9//16}','-r',str(rate),'-i','-','-an','-vf','scale=out_color_matrix=bt709:flags=fast_bilinear,format=yuv420p','-c:v','libx264','-threads','3','-preset',preset,'-crf',str(crf),'-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709','-g',str(rate*2),str(tmp)],stdin=subprocess.PIPE)
            proc.stdin.write(a.data)
        proc.stdin.close()
        if proc.wait():raise RuntimeError(str(n))
        tmp.replace(path)
    finally:
        if proc and proc.poll() is None:proc.kill()
    print(n,round(time.perf_counter()-tic,2),'sec',flush=True)
def combine(w,rate):
    playlist=Path('work/edl.txt')
    playlist.write_text(''.join("file '%d_%d_%02d.mp4'\n"%(w,rate,i) for i in range(1,31)))
    name=f'final/{STEM}-{w}x{w*9//16}.mp4'
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','concat','-safe','0','-i',playlist.as_posix(),'-i','soundtrack.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','320k','-metadata','title=上海·万象流转 | Shanghai · A World in Motion','-movflags','+faststart',name],check=True)
if __name__=='__main__':
    par=argparse.ArgumentParser()
    par.add_argument('shots',nargs='*',type=int)
    par.add_argument('--width',type=int,default=3840)
    par.add_argument('--fps',type=int,default=30)
    par.add_argument('--jobs',type=int,default=5)
    par.add_argument('--crf',default='16')
    par.add_argument('--preset',default='veryfast')
    par.add_argument('--assemble',action='store_true')
    par.add_argument('--still',type=float)
    a=par.parse_args()
    shots=a.shots or range(1,31)
    if a.still is not None:
        for n in shots:
            img=develop(n,a.still,a.width)
            cv2.imwrite('work/shot%02d.jpg'%n,img,[1,96])
    elif a.assemble:combine(a.width,a.fps)
    else:
        with cf.ProcessPoolExecutor(a.jobs,max_tasks_per_child=2) as pool:
            list(pool.map(clip,[(n,a.width,a.fps,a.preset,a.crf) for n in shots]))
        if not a.shots:combine(a.width,a.fps)

