"""Shanghai • A World in Motion / 叮，叮 — original score and foley.
Usage: python -B score.py       Dependencies: numpy, scipy
No samples, MIDI files or soundfonts are loaded. Time values are film seconds.
"""
from pathlib import Path
import numpy as np
from scipy import signal, ndimage
from scipy.io import wavfile
from functools import lru_cache

out=Path(__file__).resolve().parent
S=48000
N=S*120
r=np.random.default_rng(210312)
tau=2*np.pi
f32=np.float32
def timebase(d): return np.arange(round(S*d),dtype=f32)/S
def hz(key): return 440*2**((key-69)/12)
def env(x,*xy): return np.interp(x,xy[::2],xy[1::2]).astype(f32)
def unit(x): return x/max(1e-8,np.sqrt(np.mean(x*x)))
def fade(t,a,b):
    return np.minimum(1,t/a)*np.clip((t[-1]-t)/b,0,1)
def noise(t,lo,hi):
    y=r.standard_normal(len(t),dtype=f32)
    return unit(signal.sosfilt(signal.butter(2,[lo,hi],btype='bandpass',fs=S,output='sos'),y).astype(f32))
def sine(p): return np.sin(tau*p)
def accum(v): return (np.cumsum(v,dtype=np.float64)/S)
def keyframes(t,step,sigma):
    n=round(len(t)/S/step)+2
    return np.interp(t,np.arange(n)*step,r.normal(0,sigma,n)).astype(f32)
def stereo(): return np.zeros((N,2),dtype=f32)
dry=stereo(); hall=stereo(); close=stereo()
def put(at,x,g=1,p=0,h=.2,c=.16):
    k=int(round(S*at)); a=max(k,0); b=min(k+len(x),N)
    if b<=a: return
    y=np.asarray(x[a-k:b-k],dtype=f32)*f32(g)
    for j in (0,1):
        v=y*f32(np.sqrt(1+p*(2*j-1)))
        dry[a:b,j]+=v
        if h: hall[a:b,j]+=h*v
        if c: close[a:b,j]+=c*v

# Modal piano, independent detuning and decay of the strings per key.
@lru_cache(180)
def strings(k,kind):
    seed=np.random.default_rng(round(19*k)+111)
    F=hz(k); t=timebase(5.5)
    bass=kind=='b'; harp=kind=='h'
    T=(1.09 if bass else (.91 if harp else 1.46))*(260/F)**.33
    stiffness=.00009*(1+.13*(F/300)**1.75) if not bass else .000037
    y=np.zeros_like(t); shine=np.zeros_like(t)
    for j,g in enumerate(([1,.71,.42,.48,.36,.19,.17,.075,.06,.04,.035] if bass else
                          [1,.63,.38,.24,.07,.03,.12,.09,.035,.02,.06,.02] if harp else
                          [1.04,.82,.53,.285,.14,.085,.038,.073,.121,.091,.044,.029,.022,.017,.013,.009,.012,.014,.015,.008]),1):
        fq=F*j*(1+stiffness*j*j)**.5
        if fq>12800: break
        w=(.972+seed.uniform(-.11,.11))*T/(.77+.29*j**.91)
        if bass and j==1: w=.55
        if not (bass or harp): w*=.87 if j<4 else .85
        phase=seed.uniform(-.12,.12)
        p=fq*t+phase-(.005 if not bass else .053)*j*np.exp(-25*t)
        mode=sine(p)
        if not bass:
            mode=.56*mode+.27*sine(p+.00157*fq*t)+.17*sine(p-.00119*fq*t)
        (y if j<3 else shine)[:]+=g*mode*np.exp(-t/w)
    a=(1-np.exp(-t*(180 if bass else 500)))*fade(t,.001,.22)
    return y*a,shine*a

def pl(at,k,d=1,g=.35,p=0,kind='p',send=.29):
    n=round((d+.52)*S)
    base,bright=strings(k,kind)
    y=base[:n]+bright[:n]*(.59+g)
    t=timebase(len(y)/S)
    y*=np.exp(-np.maximum(0,t-d)*(14 if kind=='h' else 21))
    a=min(len(t),int(S*.12))
    y[:a]+=(.09 if kind=='b' else .052)*noise(t[:a],300,2750)*np.exp(-64*t[:a])*fade(t[:a],.00055,.01)
    if kind=='p':
        # soft hammer/board resonance, high key-release damper
        y[:a]+=.092*noise(t[:a],124,610)*np.exp(-47*t[:a])*fade(t[:a],.002,.015)
        y[:a]+=.019*noise(t[:a],1010,5490)*np.exp(-88*t[:a])*fade(t[:a],.001,.015)
    put(at,y,g*.88,p,send,.17)
def chord(at,ks,d=.7,g=.16,p=-.16,kind='p',sw=.014,send=.25):
    for i,k in enumerate(ks):
        pl(at+sw*i+r.uniform(-.004,.004),k,d,g*r.uniform(.82,1.1),p+.05*(i-1),kind,send)

# Oscillator tables for a string section, horns, solo muted trumpet, flute and a breathy pad.
@lru_cache(256)
def wavetable(k,kind,variant):
    F=hz(k); m=4096; t=np.arange(m+1)/m
    y=np.zeros_like(t)
    seed=np.random.default_rng(317*k+variant*31)
    for i in range(1,min(48,int(14800/F))+1):
        f=F*i
        if kind=='s':
            a=(.69+.95*np.exp(-((f-680)/285)**2)+1.18*np.exp(-((f-2450)/550)**2))*i**(-1.08)/(1+(f/4500)**4)
        elif kind=='t':
            a=(.43+1.5*np.exp(-((f-1050)/540)**2)+1.2*np.exp(-((f-1920)/470)**2))*i**(-.85)/(1+(f/3500)**5)
        elif kind=='o':
            a=(.63+1.12*np.exp(-((f-490)/250)**2))*i**(-.78)/(1+(f/1670)**4)
        elif kind=='f':
            a=[1,.35,.075,.04,.012,.009][i-1] if i<=6 else 0
        else: a=i**-1.45/(1+(f/1350)**4)
        if a<.0001: continue
        y+=a*seed.uniform(.79,1.22)*sine(i*t+seed.uniform(-.5,.5))
    return unit(y).astype(f32)
def osc(phase,w):
    v=phase*4096; m=v.astype(np.int32); frac=(v-m).astype(f32); m=m&4095
    return w[m]+frac*(w[m+1]-w[m])
def bow(at,k,d,g=.2,p=0,kind='s',attack=.14,rel=.25,sw=.23,send=.4):
    t=timebase(d+rel); F=hz(k)
    n={'s':7,'o':3,'t':1,'f':1,'a':4}[kind]
    solo=kind in ('t','f')
    a=min(attack,.46*d)
    e=env(t,0,0,a*.36,.29,a,.98, max(a,d*.46),1-sw, d*.87,.94,d,.69,d+rel*.32,.24,d+rel,0)
    for i in range(n):
        amount={'s':.0049,'o':.0021,'f':.0029,'t':.0034,'a':.001}[kind]
        vibrato=amount*sine(t*r.uniform(4.42,6.04)+r.random())*np.minimum(1,t*4.2)
        detune=(i-(n-1)/2)*(.00184 if kind=='s' else .00127)
        drift=keyframes(t,.082,amount*.29)
        if kind=='t':
            drift-=np.exp(-t*34)*.036+.017*np.maximum(0,(t-d+.075)/.17)**2
        elif kind=='f': drift-=np.exp(-t*41)*.01
        else: drift-=np.exp(-t*22)*r.uniform(0,.007)
        phase=accum(F*(1+vibrato+detune+drift))+r.random()
        w=wavetable(k,kind,i%3)
        y=osc(phase,w)
        # Dynamic envelope-linked lowpass blend for brass & strings (removes static electronic buzz)
        if kind in ('s','t','o'):
            fc_lo=720 if kind in ('t','o') else 980
            fc_hi=3900 if kind in ('t','o') else 5400
            y_lo=signal.sosfilt(signal.butter(2,fc_lo,fs=S,output='sos'),y).astype(f32)
            y_hi=signal.sosfilt(signal.butter(2,fc_hi,fs=S,output='sos'),y).astype(f32)
            bright=np.clip(e,0,1)**1.35
            y=y_lo*(1-bright)+y_hi*bright
        if kind in ('t','o'):
            y=y*(.55+.45*e)+.36*sine(phase)*(.9-.48*e)
        if solo:
            y+=noise(t,1450,6300)*(.049 if kind=='f' else .022)*(1+np.exp(-22*t)*4)
        if kind=='s': y+=.034*noise(t,1300,7300)
        pp=p if n==1 else np.clip(p+(i/(n-1)-.5)*.99,-.91,.91)
        put(at+(0 if solo else r.uniform(-.014,.023)),y*e*(1+keyframes(t,.12,.055)),g/np.sqrt(n),pp,send,.2)
def line(kind,g,notes,p=.06,send=.35):
    for at,k,d,*rest in notes:
        v=rest[0] if rest else 1
        if kind in ('p','h','b'): pl(at,k,d,g*v,p,kind,send)
        else: bow(at,k,d,g*v,p,kind,.046 if kind in ('t','f') else .13,.13 if kind=='t' else .24,.14,send)
def pad(at,notes,d=2,g=.09,kind='s',a=.32,rel=.38,sw=.27):
    for j,k in enumerate(notes):
        bow(at,k,d,g*(.84 if j==len(notes)-1 else 1),((j+1)%3-1)*.31,kind,a,rel,sw)
def bass(at,ks,g=.33,pace=.5):
    for j,k in enumerate(ks):
        if k: pl(at+pace*j+r.uniform(-.009,.009),k,pace*.77,g*(1 if j%2==0 else .86),-.03,'b',.09)

# Percussion, including brushes, chamber toms, rim and the electronic bridge.
def hiss(at,d,g=1,p=0,lo=2200,hi=12000,a=.003,z=.061,h=.12):
    t=timebase(d); y=noise(t,lo,hi)*np.exp(-np.maximum(t-a,0)/z)*fade(t,a,.02)
    put(at,y,g,p,h,.13)
def drum(at,g=.33,p=0,kind='kick'):
    fq,T,droop,slap={'kick':(60,.15,1.29,.043),'tom':(92,.28,.54,.114),'snare':(191,.084,.31,.29),'deep':(47,.45,1.62,.093),'rim':(506,.03,.25,.044)}[kind]
    t=timebase(T*5)
    phase=fq*(t-droop*.02*np.exp(-t/.02))
    y=(sine(phase)+.36*sine(1.52*phase+.2)*np.exp(-9*t)+.12*sine(phase*2.11))*np.exp(-t/T)
    if kind=='snare':
        y=.32*y+.62*noise(t,670,10900)*np.exp(-t/.085)
    if kind=='tom': y+=.18*noise(t,145,490)*np.exp(-t/.23)
    y+=slap*noise(t,580,7600)*np.exp(-t/.027)
    put(at,y*fade(t,.0018,.015),g,p,.46 if kind in ('deep','tom') else .086,.13)
def metallic(at,f,g=.15,p=0,d=.4,h=.19,ratios=(1,1.62,2.55,3.76,5.89)):
    t=timebase(4.5*d); y=np.zeros_like(t)
    for i,a in enumerate(ratios):
        if a*f<16000:
            y+=sine(t*f*a-.012*np.exp(-60*t))*np.exp(-t/d*(1+i*.66))/(1+.41*i)
    put(at,y*fade(t,.00085,.04),g,p,h,.15)
def cym(at,g=.066,p=.4,ride=False):
    hiss(at,1.49,g,p,5250,14600,.002,.17 if ride else .37,.27)
    hiss(at,1.64,g*.48,p,2320,10010,.021,.42,.32)
    if ride: metallic(at,1341,g*.67,p,.14,.26)
def sweep(at,d,g=.062,p=.35,lo=1300,hi=10300,h=.26):
    t=timebase(d)
    put(at,noise(t,lo,hi)*np.sin(np.pi*.5*t/d)**2*fade(t,.08,.022),g,p,h,.07)
def swing(a,b,g=1):
    for t in np.arange(a,b,.5):
        j=round(t*2)%4; at=t+r.uniform(-.012,.012)
        if j in (0,2):
            drum(at,.236*g,0,'kick')
            hiss(at,.44,.025*g,.31,4510,14690,.005,.107)
        else:
            hiss(at,.41,.05*g,.32,4730,14450,.004,.094)
            drum(at+.006,.115*g,-.09,'snare')
            hiss(at+.312,.25,.025*g,.3,4300,15800,.013,.076)
        if j==3: drum(at+.336,.055*g,-.16,'snare')
        hiss(at-.14,.5,.025*g,-.32,1150,9400,.159,.13)
        if j in (0,2): cym(at,.016*g,.48,True)
def riser(at,d,g):
    for p in (-.64,.64):
        sweep(at,d,g,p,390,7890,.18)
def sub(at,k,d,g=.18):
    t=timebase(d+.28)
    a=hz(k)*(t-.003*np.exp(-64*t))
    y=sine(a)+.26*sine(2*a)+.11*sine(3*a)
    put(at,y*env(t,0,0,.028,1,d,.78,d+.27,0),g,0,.09,.06)

# Cues 1–5. The bell's opening two taps turn into the repeated D in the melody.
def street():
    chord(4.29,[50,57,64,66,71],2.4,.139,-.21,sw=.046,send=.42)
    pl(4.5,74,.5,.25,.22)
    pl(5,74,.28,.21,.22)
    pl(5.27,78,1.2,.24,.21)
    pl(6,81,1.04,.245,.27)
    chord(6.48,[47,54,61,62,66],1.8,.139,-.23)
    line('p',.27,[(6.82,78,.44),(7.36,76,.37,.8),(7.82,74,1.3), (9.32,71,.47),(9.83,73,.48),(10,74,.42),(10.32,76,1.1)],.17)
    chord(8,[52,59,62,66,67],.98,.164,-.19)
    chord(9.42,[49,55,59,64],.89,.149,-.17)
    chord(10.81,[55,61,66,71],.61,.131,-.19)
    swing(9.5,19.7,.83)
    bass(11,[33,37,38,42,45,49,47,46,45,42,40,43,47,46,45,43,42,40],.394)
    for at,ks,d in [(12,[54,59,61,64],.67),(13.31,[61,64,66],.39),(14.31,[57,61,62,66],.79),(15.51,[57,60,63,66],.34),
                    (16,[55,59,62,66],.76),(17.32,[55,62,66],.35),(17.83,[55,61,64,71],.55),(19,[55,59,61,66],.45)]:
        chord(at,ks,d,.193,-.26)
    line('p',.353,[(11.34,69,.42,.76),(12,74,.36),(12.51,74,.21,.88),(12.79,78,.63),
                    (13.5,81,.62),(14.34,78,.34,.95),(14.82,76,.23),(15.01,74,.41),(15.48,71,.4,.89),
                    (15.84,69,.43,.79),(16.32,67,.42),(16.85,71,.49,.9),(17.5,74,.48),(18.32,73,.48),
                    (18.82,69,.39),(19.51,66,.25,.78),(19.78,62,2)],.19)
    pad(18,[45,55,61,66],1.96,.066,'a',.41)

# River, shadow puppet, tidal flats and ship. Sparse asymmetric lute ostinato.
def estuary():
    for at,k,ks in [(20,38,[54,57,62,64,69]),(22,35,[50,57,62,66,69]),(24,31,[50,59,62,69,74]),
                    (26,33,[52,57,62,66,71]),(28,38,[54,57,62,64,69]),(30,35,[54,57,62,66,71])]:
        pl(at,k,1.72,.278,-.13,'h')
        for j,x in enumerate([0,.75,1,1.5,1.75]):
            pl(at+x+r.uniform(-.01,.01),ks[j],1.1,.21*(1.31 if j==0 else 1-(j*.086)),(-1)**j*.34,'h',.4)
    pad(20,[50,57,66],2,.069,'a')
    pad(22,[47,54,62],2,.081,'a')
    pad(24,[43,50,59,67],2,.097)
    pad(26,[45,52,59,62],2,.096)
    pad(28,[42,50,57,62],2,.094)
    pad(30,[47,54,62],2.8,.075)
    line('f',.158,[(20.76,69,.62),(21.48,71,.46,.89),(22,74,1.04),(23.23,76,.31,.83),(23.56,74,.34),(24,71,1.28),
            (25.45,69,.43),(26,66,.64),(26.75,69,.49),(27.49,74,1.63)],.15,.55)
    line('s',.113,[(25,62,.81),(26,66,1.42),(27.5,69,.42),(28,64,1.3),(29.5,62,2.08)],-.21)
    bow(30,78,2.39,.094,.21,'f',.52,.82,.22,.57)
    metallic(30.5,hz(78),.062,.4,.62,.68)
    for t,k,d,g in [(32,40,1.7,.197),(33.25,64,.65,.168),(33.54,67,.88,.15),(34,71,1.7,.2),
                    (34.76,69,.58,.136),(35,67,1.22,.158),(35.46,64,.81,.16),(36,62,1,.182)]:
        pl(t,k,d,g,.13,'h',.34)
    pad(32,[52,59,62],3.75,.049,'a')
    for t,ks in [(36,[35,47,54,62]),(38,[31,43,59,62]),(40,[40,47,55,62]),(42,[33,45,57,64])]:
        pad(t,ks,1.91,.096 if t<42 else .108,'s',.24,.45)
        for j,pitch in enumerate((ks[1],ks[2],ks[3],ks[2]+12)):
            if t+.5*j<43: pl(t+.5*j,pitch,.59,.179,-.18,'h')
    line('f',.168,[(36.45,66,.44,.82),(37,71,.8),(37.81,74,1.48),(39.48,76,.44),(40,79,.81),(40.99,78,.55),(41.56,76,.3),(42,73,1.42)],.24,.45)
    riser(41.95,2.055,.056)
    for t in [41,42,42.75]: drum(t,.26,-.15,'tom')
    # The rolling first reveal.
    for t,k,ks in [(44,31,[43,50,59,66]),(46,33,[45,52,61,66]),(48,30,[42,49,57,64]),(50,35,[47,54,62,69])]:
        pad(t-.028,ks,2,.114,'s',.19)
        sub(t,k,1.91,.204)
        bow(t,ks[1],1.82,.118,-.14,'o',.13,.27)
        drum(t,.46,0,'deep' if t==44 else 'kick')
        drum(t+1.45,.183,.14,'tom')
        for j in range(8):
            x=[0,1,2,3,1,2,3,2][j]
            pl(t+j*.25,ks[x]+12,.46,.127 if j%2==0 else .094,(j%3-1)*.37,'h',.42)
    cym(44,.097)
    line('o',.199,[(44,62,.87),(45,62,.38,.93),(45.5,66,1.12),(47,69,.82),(48,68,.88),(49,64,.76),(50,66,1.59)],.16,.37)
    line('s',.127,[(44,74,1.42),(45.5,78,1.42),(47,81,.83),(48,80,.86),(49,76,.77),(50,78,1.73)],-.18,.42)
    riser(51,1,.033)

# Tailoring and big-band swing.
def club():
    swing(52,72,1.19)
    bass(52,[40,43,47,50,45,49,47,45,42,45,49,45,47,42,38,35,
              40,43,47,50,45,49,47,45,42,45,47,35,40,41,43,45,
              38,42,45,49,43,42,40,33],.45)
    comp=[(52,[55,59,62,66]),(54,[55,59,61,66]),(56,[54,57,61,64]),(58,[51,57,60,66]),
          (60,[55,59,62,66]),(62,[55,59,61,66]),(64,[54,57,61,64]),(65,[51,57,60,66]),
          (66,[52,55,59,62]),(67,[49,55,59,64]),(68,[50,57,61,66]),(70,[55,59,62,66]),(71,[49,55,59,64])]
    for j,(at,ks) in enumerate(comp):
        d=comp[j+1][0]-at if j+1<len(comp) else 1
        chord(at+(.0 if j%2==0 else -.151),ks,.46,.195,-.29,sw=.007)
        if d==2:
            chord(at+(1.32 if j%2 else .85),ks[1:]+[ks[1]+12],.27,.159,-.32,sw=.006)
    line('p',.31,[(52,71,.53),(52.78,74,.29,.8),(53,76,.51),(53.78,78,.54),
            (54.5,76,.27),(54.82,73,.29),(55,69,.26),(55.32,67,.38),(55.81,66,.69),
            (56.83,69,.26),(57,73,.31),(57.33,76,.44),(58,75,.42),(58.5,72,.26),(58.82,71,.56),
            (59.43,69,.29),(60,67,.65),(61.35,71,.47),(62,73,.66),(62.84,76,.53),
            (63.46,78,.29),(63.85,81,.45),(64.45,80,.43),(64.89,76,.47),(65.5,75,.31),
            (65.83,74,.3),(66,71,.38),(66.33,67,.29),(66.86,66,.55)],.21)
    for t in (55.5,59.5,63.50,67.50):
        drum(t+.285,.075,.26,'tom')
        drum(t+.39,.093,-.17,'tom')
        cym(t+.5,.036)
    line('t',.205,[(67.5,57,.27,.72),(68,62,.33),(68.5,62,.18,.86),(68.75,66,.52),(69.5,69,.61),
            (70.32,71,.26),(70.79,69,.17,.79),(71,66,.29),(71.44,64,1.48)],.04,.31)
    chord(71.76,[55,62,66,69],1.52,.127,-.17,sw=.026)
    bass(72,[35,42,47,49],.315,.83)
    pad(72,[47,54,57,62],2,.083)
    pad(74,[42,49,57,64],2,.089)
    line('p',.256,[(73.5,74,.49),(74,73,.83),(75,69,1.14),(76,67,1.79),
                   (77.48,66,.47),(78,64,1.78),(79,62,.78)],.15,.43)
    pad(76,[43,50,59,62],2,.108)
    pad(78,[40,47,55,59],2,.11)
    for t in (73,74,75):
        drum(t,.09,-.04,'rim')
    for t,k,ks in [(80,35,[54,57,62,66]),(82,31,[50,59,62,67]),(84,33,[52,57,62,64]),(86,33,[52,55,61,64])]:
        pad(t,ks,1.92 if t<86 else 1.24,.119 if t<84 else .09,'s',.28,.33)
        if t<86: sub(t,k,1.85,.175)
    for t,k in [(80,71),(80.75,74),(81.75,78),(82.5,74),(83,71),(83.5,69)]:
        pl(t,k,.98,.154,.18,'h',.46)
    bow(84,69,2.95,.085,.1,'s',.81,.36,.28,.39)

def bridge():
    # D • D/F# • Gmaj9 • A, articulated with a moving viola/harp figure.
    progression=[(88,26,[38,45,54,61,66]),(90,30,[42,49,54,61,69]),
                 (92,31,[43,50,59,66,69]),(94,33,[45,52,57,61,66]),
                 (96,35,[47,54,57,62,66]),(98,31,[43,50,55,59,62])]
    for at,k,ks in progression:
        pad(at-.035,ks,1.97,.119 if at<96 else .085,'s',.132,.365,.28)
        sub(at,k,1.79,.243)
        pl(at,k+12,1.63,.357,.16,'p',.19)
        drum(at,.49,0,'deep' if at in (88,96) else 'kick')
        for j,pitch in enumerate([ks[1],ks[2],ks[3],ks[4],ks[1]+12,ks[2],ks[3],ks[4]]):
            if not (at==98 and j>5):
                pl(at+j*.25,pitch+12,.35,.157 if j%2==0 else .126,(-1)**j*.41,'h',.34)
        if at<96:
            bow(at,ks[1],1.8,.107,-.19,'o',.135,.3,.16,.3)
            chord(at+.01,ks[1:],1.18,.165,.14,sw=.012)
            drum(at+.77,.231,.29,'tom')
            drum(at+1,.311,0,'kick')
            drum(at+1,.216,-.15,'snare')
            drum(at+1.5,.214,-.27,'tom')
        else:
            for j in range(16):
                t=at+j*.125
                if t>99.81: break
                if j%4==0 and j>0: drum(t,.322,0,'kick')
                if j%4==2: hiss(t,.22,.041,.31,4640,14960,.005,.055)
                tone=ks[[1,2,0,3,4,1,2,3][j%8]]+12
                x=timebase(.26)
                y=sine(x*hz(tone)+.11*sine(hz(tone)*x*2)*np.exp(-x*19))
                put(t,y*fade(x,.004,.05)*np.exp(-x*18),.115,.53*np.cos(j*.73),.22,.1)
    for t in (88,92,96): cym(t,.099)
    for j,k in enumerate([74,74,78,81]):
        pl(88+[0,.5,.75,1.5][j],k,1,.263,-.21)
    line('o',.203,[(88,62,.91),(89,62,.41),(89.5,66,1.32),(91,69,.84),
                   (92,71,.94),(93,69,.4),(93.5,66,.48),(94,64,1.62)],-.07,.29)
    line('s',.138,[(88,74,1.31),(89.46,78,1.34),(91,81,.91),(92,83,1.27),(93.5,81,1.03),
                   (94.75,76,.97),(96,78,1.42),(97.5,76,.4),(98,74,1.58)],.23,.4)
    line('t',.159,[(88,62,.37),(88.5,62,.22),(88.75,66,.63),(89.5,69,.68),(90.5,68,.4),
                   (91,69,.87),(92,71,1.15),(93.5,69,.42),(94,64,1.53)],.18,.35)
    drum(95.75,.303,0,'kick')
    riser(95,1.01,.041)
    # Starlight; high answer to the earlier telescope harmonic.
    pad(100,[47,54,57,62,66],1.79,.071,'a',.23,.65)
    pad(102,[45,52,55,62,66],1.91,.078,'a',.31,.57)
    chord(100.12,[54,57,62,66,71,78],1.75,.129,-.13,'h',.087,.57)
    bow(100.54,90,1.7,.052,.25,'f',.43,.76,.1,.61)
    metallic(100.52,hz(90),.049,.39,.44,.54)
    line('p',.235,[(101.5,76,.52),(102,74,.72),(102.79,73,.46),(103.5,69,.58)],.1,.41)
    drum(103.21,.193,.2,'tom')
    drum(103.52,.275,-.23,'tom')
    riser(102.77,1.24,.053)
    for at,k,ks,d in [(104,31,[43,50,59,62,67],2),(106,33,[45,52,57,61,66],2),(108,26,[38,45,54,61,66],3.36)]:
        pad(at-.024,ks,d,.131 if at<108 else .119,'s',.135,.45,.22)
        pad(at,ks[1:3],d,.132,'o',.146,.36,.13)
        sub(at,k,d-.08,.249)
        drum(at,.478,0,'deep')
        cym(at,.084,.55)
        chord(at,ks,d*.65,.142,-.13)
        if at<108:
            drum(at+1,.259,.15,'tom')
            drum(at+1.5,.27,-.14,'tom')
            for j in range(8):
                pl(at+.25*j,ks[1+j%4]+12+j//6*12,.62,.118,(-1)**j*.31,'h')
    rise=[(104,62,.89),(105,62,.4),(105.5,66,1.32),(107,69,.88),(108,74,2.91)]
    line('t',.194,rise,.09,.37)
    line('s',.132,[(104,71,.88),(105,74,1.06),(106.2,76,.68),(107,81,.97),(108,78,1.98),(110,76,1.25)],-.18,.42)
    line('o',.16,[(104,55,1.98),(106,57,1.79),(108,62,2.98)],-.15,.38)
    chord(108,[38,45,50,57,64,66,69],3.6,.207,-.05,sw=.045,send=.4)
    line('p',.232,[(109.5,74,1.29),(110,78,.84),(110.75,81,1.35),(111.5,76,1.67)],.14,.5)
    chord(116,[38,50,57,64,66],2.64,.15,-.2,sw=.021,send=.42)
    pl(116,74,2.65,.348,.21,'p',.51)

# Environmental sound design. Every event is synthesized specifically for the cut.
def bell(at,p=.09,g=.25,near=True):
    t=timebase(1.8)
    f=(1174.66 if near else 1460)
    y=np.zeros_like(t)
    for i,(a,weight,decay) in enumerate([(1,.91,.427),(1.0056,.61,.346),(1.92,.49,.26),
                                          (2.58,.52,.22),(2.591,.2,.19),(3.87,.51,.118),(4.27,.15,.128),(6.18,.176,.052)]):
        y+=weight*sine(t*f*a-.009*np.exp(-127*t))*np.exp(-t/decay)
    put(at,y*fade(t,.00064,.064),g,p,.19 if near else .59,.12)
    hiss(at-.005,.11,g*.43,p,1250,9500,.002,.012)
    clack(at-.017,553,g*.32,p,.019)
    metallic(at+.031,f*1.002,g*.41,p,.116,.15,(1,1.008,2.58,3.88))
    metallic(at+.041,660,g*.21,p,.029,.12)
    metallic(at-.043,587,g*.109,p,.021,.08)
def boat(at,k=38,g=.091,p=-.29,d=1.37):
    t=timebase(d+1.1); y=np.zeros_like(t)
    for off,wt in [(0,.95),(.052,.37),(7,.59),(12,.21)]:
        phi=hz(k+off)*(t+.0035*np.exp(-t*6.9))+.021*sine(1.12*t)
        y+=wt*(sine(phi)+.43*sine(2*phi)+.36*sine(3*phi)+.26*sine(4*phi)+.09*sine(5*phi))
    put(at,y*env(t,0,0,.14,.66,.37,1,d,.83,d+.33,.19,d+1.09,0),g,p,.74,.21)
def wind(at,d,g=.053,river=False):
    t=timebase(d)
    for p in (-.79,.79):
        y=noise(t,55,274)*.75+.42*noise(t,215,950)+.23*noise(t,710,3200)
        x=y*np.clip(.83+keyframes(t,.46,.32),.23,1.43)
        if river:
            v=(.5+.5*sine(t*r.uniform(.48,.68)+r.random()))**3
            x+=v*(noise(t,190,1880)+.38*noise(t,1800,5300))
        put(at,x*fade(t,.42,.41),g,p,.043,.03)
def clack(at,hz,g,p,z=.031):
    metallic(at,hz,g,p,z,.12,(1,1.25,2.45,3.56))
    hiss(at,.105,.21*g,p,425,7650,.0017,.02)
def squeak(at,d,g,p,base,octaves=1):
    t=timebase(d)
    f=base*(1+keyframes(t,.016,.051))*(1+octaves*.5*(1-np.cos(np.pi*t/d)))
    a=accum(f)
    y=(sine(a)+.46*sine(2*a)+.166*sine(3*a)+.22*noise(t,438,3800))
    put(at,y*fade(t,.022,.064),g,p,.17,.19)
def chirp(at,p=.36,g=.057,base=2200):
    for x,d,f in [(0,.115,1),(.15,.095,.9),(.284,.165,1.17)]:
        t=timebase(d)
        a=accum(base*f*env(t,0,.81,d*.55,1.13,d,.77)*(1+.012*sine(t*20)))
        put(at+x,(sine(a)+.15*sine(2*a))*np.sin(np.pi*t/d)**1.36,g,p,.4,.26)
def splash(at,g=.094,p=-.4):
    hiss(at,.77,g,p,200,2140,.081,.185,.27)
    hiss(at+.04,.65,.51*g,p,900,6100,.094,.135,.32)
    for j in range(30):
        t=timebase(r.uniform(.022,.091))
        phase=r.uniform(340,2000)*(t+.86*t*t)
        put(at+r.exponential(.102),sine(phase)*fade(t,.002,.014)*np.exp(-49*t),r.uniform(.13,.56)*g,p+r.uniform(-.16,.16),.21,.17)
def cloth(at,d,g,p):
    hiss(at,d,g,p,280,1980,d*.57,d*.19,.19)
    hiss(at+.014,d,.57*g,p,1400,4760,d*.58,d*.22,.17)
def seams(at):
    for j,t in enumerate([at,at+.75]):
        p=-.26+j*.4
        drum(t,.312,p,'tom')
        metallic(t,201,.125,p,.074,.27)
        clack(t+.014,438,.086,p)
        hiss(t,.25,.12,p,480,4900,.015,.028,.14)
def freewheel(at,p,g=.09):
    for j in range(6):
        clack(at+.058*j+j*j*.0035,1120+r.normal(0,37),g*(1-j*.1),p,.009)
def foley():
    wind(0,2.9,.056,True)
    boat(.14,38,.106,-.3,1.26)
    freewheel(1.83,.17,.096)
    cloth(2.4,.55,.097,.26)
    clack(2.77,289,.186,-.42)
    squeak(2.82,.24,.037,-.41,357,.47)
    wind(2.81,5.41,.049)
    bell(3,.12,.212); bell(3.5,.09,.194)
    clack(3.84,404,.127,-.48)
    cloth(3.97,.71,.089,-.29)
    chirp(4.9,-.44,.046)
    chirp(6.22,.31,.037,2780)
    freewheel(6.11,.14,.059)
    # Frying, spatula on the pan, then brushwork takes over.
    t=timebase(4.08)
    y=noise(t,3000,12600)*.72+noise(t,970,4730)*.43
    put(7.08,y*env(t,0,0,.66,.21,1,.83,2.43,1,3.6,.79,4.04,0),.053,.21,.09,.11)
    for j in range(170):
        hiss(8+r.random()*2.77,.032,r.uniform(.022,.111),r.uniform(-.42,.53),r.uniform(1300,3900),11900,.00061,.0036,.07)
    for a in (8.5,9):
        metallic(a,417,.185,-.08,.124,.17)
        metallic(a+.01,1243,.086,.05,.077)
    hiss(10.42,.88,.124,-.26,1550,9480,.214,.162)
    squeak(10.47,.29,.052,-.13,837,.31)
    wind(11.15,8.3,.039)
    freewheel(11.43,-.25,.075)
    chirp(14.22,.51,.037,2090)
    for at,p,g in [(16.53,-.18,.101),(17,.32,.128),(18.7,-.11,.071)]:
        metallic(at,1175,g,p,.153,.21,(1,1.73,2.42,4.01))
        clack(at+.035,567,g*.61,p)
    wind(19,9.2,.035,True)
    wind(28.1,5,.053)
    for t in [23.53,25.42,27.41]:
        squeak(t-.11,.19,.039,-.38,383,-.32);splash(t,.085,-.38)
    chirp(21.23,.36,.05,2450)
    clack(33,548,.28,.04,.073)
    for t in [33.34,34.49,34.68,35.45,36.26]:
        clack(t,713,.081,.2,.029)
    wind(36.43,11.9,.053,True)
    for i,t in enumerate((35.36,36.28,36.9,37.69,38.43,39.23)):
        cloth(t,.363,.042 if i<2 else .081,-.3+.126*i)
    splash(37.08,.112,.1)
    squeak(40.2,.41,.051,.3,296,.42)
    for t in [40.73,41,42.2]: clack(t,368,.109,-.3)
    for j in range(9): cloth(43.85+j*.127,.284,.034,-.55+.123*j)
    boat(48.19,30,.11,-.24,1.57)
    wind(48.04,7.26,.044,True)
    for t in np.arange(52.5,56,1):
        drum(t,.146,-.33,'rim')
        hiss(t,.21,.074,-.33,236,4687,.015,.041)
    for t in [56.86,57.85,58.86,59.47]:
        clack(t,237,.093,.24,.027)
    for at,delta,count in [(60.1,.14,5),(60.94,.102,8),(61.94,.066,10)]:
        for j in range(count):
            x=at+delta*j
            clack(x,480,.12,-.21,.017)
            clack(x+.028,1000,.063,.07,.009)
            hiss(x,.067,.046,-.12,470,3640,.012,.017)
    hiss(62.682,.21,.128,.11,3500,15000,.068,.023)
    clack(62.78,1650,.153,.04,.054)
    for j,t in enumerate([63.36,63.98,64.5,65,65.87,66.32,66.81,67.35]):
        p=.48-.1*j
        clack(t,347,.149,p,.022);clack(t+.086,220,.085,p,.027)
    wind(63,4.7,.033)
    for t in [69.51,70.48,70.75]: clack(t,260,.083,-.1,.023)
    wind(71.68,7.73,.055)
    for t in [72.48,73.85,75.28]: cloth(t,.25,.045,.34)
    metallic(76.85,146.83,.149,-.34,.815,.59,(.5,1,1.19,1.51,2,2.72,3.11))
    wind(79.48,18.1,.042,True)
    freewheel(80.32,-.27)
    seams(81)
    t=timebase(5.4)
    y=(sine(t*55)+.29*sine(t*110.25)+.17*sine(t*162.86)+.55*noise(t,60,150))*(1+.12*sine(t*7.3))
    put(82.63,y*fade(t,.32,.09),.073,0,.061,.09)
    clack(86.78,211,.109,.25)
    cloth(87.03,.46,.102,-.09)
    squeak(87.35,.31,.069,.07,262,-.38)
    hiss(87.46,.46,.087,.3,110,2160,.07,.103,.13)
    boat(88.01,38,.099,-.21,1.74)
    splash(92.7,.091,.42)
    seams(94)
    for j in range(6):
        cloth(96+j*.64,.7,.043,-.48+.18*j)
    wind(104.19,7.77,.046)
    wind(111.68,8.32,.028,True)
    freewheel(113.76,.19,.083)
    cloth(114.11,.45,.053,.26)
    bell(114.5,-.47,.132,False)
    bell(115,.14,.21);bell(115.5,.12,.185)
    clack(115.88,214,.108,.23)
    for j in range(22):
        clack(116.05+(.17-.002*j)*j,133+r.uniform(-22,25),.054*np.exp(-j/12),min(.69,.13+.024*j),.012)
    cloth(117.73,1.59,.028,.46)

# Stereo diffusion with three physical acoustic spaces: alley (dry-short), club (warm-mid), river (wide-long).
def space(bus,mode):
    # mode: 0=alley dry-short (0.62s), 1=river wide-long (3.85s), 2=club warm-mid (1.45s)
    seeds={0:258,1:417,2:619}
    secs={0:.62,1:3.85,2:1.45}
    lps={0:6800,1:4300,2:5200}
    hps={0:240,1:135,2:175}
    gains={0:.40,1:.94,2:.64}
    predel={0:.004,1:.021,2:.010}
    rng=np.random.default_rng(seeds[mode])
    seconds=secs[mode]
    t=timebase(seconds)
    result=stereo()
    lp=signal.butter(2,lps[mode],fs=S,output='sos')
    hp=signal.butter(2,hps[mode],'highpass',fs=S,output='sos')
    for j in (0,1):
        ir=rng.standard_normal(len(t),dtype=f32)
        ir=signal.sosfilt(lp,signal.sosfilt(hp,ir)).astype(f32)
        ir*=fade(t,.065 if mode==1 else (.035 if mode==2 else .018),.07)*np.exp(-t*7.8/seconds)
        ir=ir*gains[mode]/np.linalg.norm(ir)
        scale=.001 if mode==1 else (.00062 if mode==2 else .00035)
        for a,g in [(21,.14),(37,-.095),(43,.129),(82,-.083),(113,.053)]:
            ir[round((a+rng.uniform(-5,5))*S*scale)]+=g
        ir[:round(S*predel[mode])]=0
        result[:,j]=signal.oaconvolve(.69*bus[:,j]+.31*bus[:,1-j],ir)[:N]
    return result
def mix():
    # Route reverb space smoothly across scenes: alley(0-20s, 72-88s), club(48-72s), river(20-48s, 88-120s)
    t=timebase(120)
    w_club=env(t,0,0,47.5,0,48.5,1,71.5,1,72.5,0,120,0)[:,None]
    w_river=env(t,0,0,19.5,0,20.5,1,47.5,1,48.5,0,87.5,0,88.0,1,120,1)[:,None]
    w_alley=np.clip(1-w_club-w_river,0,1)
    rv=space(hall*w_river,1)+space(hall*w_club+close*w_club*.5,2)+space(close*w_alley,0)
    x=dry+rv
    x=signal.sosfilt(signal.butter(2,31,'highpass',fs=S,output='sos'),x,axis=0).astype(f32)
    # Broad presence correction to let small percussion and air through.
    mid=signal.sosfilt(signal.butter(1,[193,780],btype='bandpass',fs=S,output='sos'),x,axis=0)
    brightness=signal.sosfilt(signal.butter(1,4720,btype='highpass',fs=S,output='sos'),x,axis=0)
    return (x-.225*mid+.129*brightness).astype(f32)

def master(x,name):
    # Relaxed stereo-linked leveling preserving wide cinematic dynamic contrast for the 88s reveal.
    db=lambda x: 20*np.log10(np.maximum(.000001,x))
    gain=lambda d: np.power(10.,d/20)
    power=np.mean(x.reshape(-1,480,2)**2,axis=(1,2))
    rms=np.sqrt(ndimage.gaussian_filter1d(power,14.))
    gr=-.24*np.maximum(0,db(rms)+10.0)
    x=x*np.repeat(gain(gr),480)[:,None]
    # Preserve a natural dynamic range around the 88 s reveal.
    x*=.142/np.sqrt(np.mean(x*x))
    q=np.max(np.abs(x.reshape(-1,96,2)),axis=(1,2))
    pk=ndimage.maximum_filter1d(q,29)
    ratio=np.minimum(1,.828/np.maximum(pk,1e-4))
    lim=ndimage.gaussian_filter1d(ratio,4.2)
    x*=np.interp(np.arange(N),np.arange(len(lim))*96+48,lim).astype(f32)[:,None]
    x=np.clip(x,-.85,.85)
    x[-S//2:]*=np.linspace(1,0,S//2,dtype=f32)[:,None]
    x[:960]*=np.linspace(0,1,960,dtype=f32)[:,None]
    assert x.shape==(N,2) and np.isfinite(x).all()
    print(name,'peak dBFS',round(db(np.max(np.abs(x))),2),'RMS in 4s windows',np.round(db(np.sqrt(np.mean(x.reshape(-1,4*S,2)**2,axis=(1,2)))),1),flush=True)
    # Quantize after TPDF dither.
    rng=np.random.default_rng(88)
    y=x*32767+rng.random(x.shape,dtype=f32)-rng.random(x.shape,dtype=f32)
    wavfile.write(out/name,S,np.rint(y).astype(np.int16))


# Contrasting swells and tuned percussion. The shimmers are struck glass modes.
def glint(at,k,g=.072,p=.4):
    x=timebase(2.6)
    f=hz(k)
    y=np.zeros_like(x)
    for ratio,volume,sec in [(1,1,.448),(1.0017,.58,.339),(2,.26,.175),(3.02,.22,.14),(4.093,.13,.089),(5.72,.07,.06)]:
        if f*ratio<15500:
            y+=sine(f*x*ratio)*np.exp(-x/sec)*volume
    put(at,y*fade(x,.0041,.36),g,p,.64,.11)
def bloom(at,g=1):
    t=timebase(2.83)
    y=sine(40*t-1.42*np.exp(-19*t))+.57*sine(79.47*t-1.197*np.exp(-19*t))
    put(at,y*fade(t,.007,.32)*np.exp(-3.19*t),g*.421,0,.33,.05)
    for p in (-.39,.34):
        y=.61*noise(t,67,177)+.29*noise(t,150,650)+.14*noise(t,1020,4770)
        put(at,y*env(t,0,0,.015,1,.063,.57,.18,.29,.47,.185,.95,.036,2,0),g*.235,p,.38,.08)
        drum(at+r.uniform(.015,.034),.315*g,p,'tom')
        hiss(at+.023,1.84,g*.044,p,1908,11570,.037,.489,.4)
def orchestration():
    # Brief counterlines rise out of the sustained string chords.
    line('h',.127,[(23.82,79,1.5),(24.75,78,.5),(25.51,76,.72),(26.34,74,.81),(27,71,.93),
                    (31.45,78,1.33),(32.34,71,.9)],-.46,.47)
    for j,(t,k) in enumerate([(30.1,90),(44.04,86),(45.5,90),(47,93),(50,90),(88,86),(88.5,86),(89.5,90),(91,93),(92.02,95),(94.02,88),(100.7,93),(103.51,85),(108,86),(109.53,90),(110.79,93)]):
        glint(t,k,.047 if t<44 or 99<t<104 else .065,.39*(-1)**j)
    for t,g in [(44,.64),(88,1),(96,.51),(104,.73),(108,.94)]: bloom(t,g)
    # Restore short string pulses below the horn melody.
    for at,ks in [(44,[43,50,55,59]),(46,[45,52,57,61]),(48,[42,49,54,57]),(50,[47,54,59,62]),
                  (88,[38,45,50,54]),(90,[42,49,54,57]),(92,[43,50,55,59]),(94,[45,52,57,61]),
                  (104,[43,50,55,59]),(106,[45,52,57,61])]:
        for j in range(8):
            i=[0,2,1,3,0,2,1,2][j]
            bow(at+j*.25,ks[i],.138,.117 if at>=88 else .09,-.26,'s',.044,.116,.18,.22)
    line('p',.193,[(44.79,78,.64),(45.51,81,.57),(46.32,83,.71),(47.5,81,.51),
                    (48,80,.88),(48.77,76,.52),(49.5,73,.55),(50.06,74,1.5)],.34,.38)
    line('h',.216,[(96,78,.79),(96.74,81,.39),(97.02,86,.58),(97.75,85,.52),
                    (98,83,.72),(98.77,81,.41),(99.14,78,.51),(99.51,74,1.21)],.11,.47)
    for t in [45,47,49,51,89,91,93,95,105,107]:
        drum(t,.199,-.13,'tom')
        hiss(t,.43,.041,.21,446,9560,.005,.092,.23)
    for i,k in enumerate([59,62,66,69,71,74,78,81,83,86]):
        pl(107.187+i*.078,k,.744,.122,-.4+i*.096,'h',.47)
    chord(108,[66,69,74,78,81],1.28,.111,-.29,'p',.026,.46)
    # Quiet low piano figure before the boat doors slide open.
    line('h',.124,[(76.51,55,.48),(77.04,59,.63),(77.52,62,.62),(78.05,64,.44),(78.46,62,.48),(79,59,.67),(79.48,57,.57)],-.27,.26)
def droplets(at,duration,g=.06):
    for j in range(round(29*duration)):
        t=timebase(r.uniform(.022,.145))
        ph=r.uniform(450,2360)*(t+1.56*t*t)
        y=(sine(ph)+.18*sine(2.089*ph))*fade(t,.003,.022)*np.exp(-t*27)
        put(at+r.uniform(0,duration),y,g*r.uniform(.11,1),r.uniform(-.74,.74),.16,.12)
def detail():
    for t,d,g in [(.37,1.21,.026),(23.5,4.23,.023),(37.11,1.23,.029),(87.23,1.7,.029),(111.84,7.55,.022)]:
        droplets(t,d,g)
    for i in range(14):
        hiss(43.87+i*.084,.168,.033,-.58+i*.082,1460,5600,.054,.062,.18)
    for i in range(2):
        # A rider's chain engages as the bicycle sets off.
        clack(115.69+i*.078,544,.067,.17,.018)
    hiss(116.18,2.68,.026,.25,730,3600,.49,.78,.05)
    # Plate flex and brief resonant ring after the tires cross the edge.
    for t in [81,81.75,94,94.75]:
        metallic(t+.011,311,.174,.12,.125,.19,(1,1.42,2.19,3.17))
        hiss(t+.005,.31,.159,.06,810,5400,.01,.044,.22)

def render():
    print('Scoring...',flush=True)
    street(); estuary(); club(); bridge(); orchestration()
    music=mix()
    t=timebase(120)
    # Deliberate -6.5 dB dynamic dip during 01:20-01:27.5 ferry wait so 01:28.0 Lujiazui climax bursts open!
    music*=env(t,0,1,79.2,1,80.6,.47,87.15,.44,87.5,0,87.999,0,88.002,1.08,111.64,1,112.31,.55,115.41,.55,116,1)[:,None]
    master(music,'music.wav')
    print('Sound design...',flush=True)
    for bus in [dry,close,hall]: bus.fill(0)
    foley(); detail()
    fx=mix()
    master(music+fx,'soundtrack.wav')
if __name__=='__main__':
    render()
