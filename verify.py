"""Verify final deliverables using FFmpeg. No inputs except the encoded film."""
from pathlib import Path
from frame import lengths
import cv2 as cv,numpy as np,json,subprocess as sp,sys,os
os.chdir(Path(__file__).resolve().parent)
def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)],encoding='utf-8'))
def test(path):
    md=probe(path)
    v,a=md['streams']
    assert v['nb_frames']=='3600' and v['r_frame_rate']=='30/1' and v['codec_name']=='h264'
    assert a['codec_name']=='aac' and a['channels']==2 and a['sample_rate']=='48000'
    assert abs(float(a['duration'])-120)<.025 and abs(float(v['duration'])-120)<.001
    print(path, v['width'],v['height'],v['duration'],a['duration'],v['nb_frames'],flush=True)
    ed=np.cumsum([0]+lengths)*30
    proc=sp.Popen(['ffmpeg','-xerror','-hide_banner','-v','error','-i',str(path),'-map','0:a','-f','null','-','-map','0:v','-vf','scale=320:180:flags=fast_bilinear','-pix_fmt','bgr24','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
    frames=[];jump=[];dark=[];levels=[]
    for i in range(3600):
        raw=proc.stdout.read(320*180*3)
        frame=np.frombuffer(raw,np.uint8).reshape(180,320,3)
        levels.append(frame.mean())
        if levels[-1]<4:dark.append(i)
        if i>0:jump.append(float(cv.absdiff(last,frame).mean()))
        if i in set((ed[:-1]+(np.diff(ed)*.68).astype(int))):frames.append(frame)
        last=frame
    assert not proc.stdout.read(1) and proc.wait()==0
    print('dark frames',dark)
    jumps=np.array([0]+jump)
    shots=[]
    for i,(b,e) in enumerate(zip(ed,ed[1:])):
        dif=jumps[b+1:e]
        d={'shot':i+1,'frames':int(e-b),'start':int(b),'motion_med':round(float(np.median(dif)),3),'peak':round(float(dif.max()),3),'peak_at':int(dif.argmax()+b+1),'min_mean':round(min(levels[b:e]),3),'max_mean':round(max(levels[b:e]),3)}
        shots.append(d)
    print('largest within-shot changes',sorted(shots,key=lambda a:-a['peak'])[:5],flush=True)
    print('low motion',[x['shot'] for x in shots if x['motion_med']<.37])
    Path('work/qa-%s.json'%v['width']).write_text(json.dumps({'file':str(path),'frames':3600,'dark':dark,'shots':shots},indent=2))
    sheet=np.vstack([np.hstack(frames[j:j+5]) for j in range(0,30,5)])
    cv.imwrite('work/contact-%s.jpg'%v['width'],sheet,[1,96])
if __name__=='__main__':
    for f in sys.argv[1:] or list(Path('final').glob('*.mp4')):test(f)

