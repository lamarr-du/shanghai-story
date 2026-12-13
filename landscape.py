"""Scenes 06–12. Layered matte paintings, moving water and articulated wings.
All distances are in the 1920x1080 layout plane. Persistent scenic layers are
generated from a seed in memory. They require no scene files or textures.
"""
import math, random, skia
from functools import lru_cache
from math import sin,cos,pi,exp,sqrt
import numpy as np
from contextlib import contextmanager

def sat(x): return min(1,max(0,x))
def sm(x):
    x=sat(x);return x*x*(3-2*x)
def mix(x,y,t):return x+(y-x)*t
@lru_cache(2048)
def rgb(s):return int(s,16) if isinstance(s,str) else s
def col(s,a=1):return (int(255*sat(a))<<24)|(rgb(s)&0xffffff)
def interp(a,b,t):
    k=sat(t); l=1-k
    return sum(int(l*((rgb(a)>>i)&255)+k*((rgb(b)>>i)&255))<<i for i in [0,8,16])
def grad(x,y,X,Y,*cl):
    return skia.GradientShader.MakeLinear([(x,y),(X,Y)],[col(*q) if type(q)==tuple else col(q) for q in cl])
def gl(x,y,r,*cl):
    return skia.GradientShader.MakeRadial((x,y),r,[col(*q) if type(q)==tuple else col(q) for q in cl])
def paint(s,a=1,w=0,b=0):
    p=skia.Paint(AntiAlias=True)
    if isinstance(s,skia.Shader):p.setShader(s);p.setAlphaf(sat(a))
    else:p.setColor(col(s,a))
    if w:
        p.setStyle(skia.Paint.kStroke_Style);p.setStrokeWidth(w)
        p.setStrokeCap(skia.Paint.kRound_Cap);p.setStrokeJoin(skia.Paint.kRound_Join)
    if b:p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,b))
    return p
def box(c,x,y,w,h,s,*p):c.drawRect(skia.Rect.MakeXYWH(x,y,w,h),paint(s,*p))
def ov(c,x,y,w,h,s,*p):c.drawOval(skia.Rect.MakeXYWH(x-w,y-h,w*2,h*2),paint(s,*p))
def ln(c,x,y,X,Y,s,w=1,a=1):c.drawLine(x,y,X,Y,paint(s,a,w))
def poly(c,v,s,*p):
    q=skia.Path();q.addPoly(v,True);c.drawPath(q,paint(s,*p))
def cur(c,v,s,a=1,w=0,b=0):
    g=skia.Path();g.moveTo(*v[0])
    for pts in v[1:]:
        if len(pts)==2:g.lineTo(*pts)
        elif len(pts)==4:g.quadTo(*pts)
        else:g.cubicTo(*pts)
    c.drawPath(g,paint(s,a,w,b))
@contextmanager
def at(c,x=0,y=0,z=1,r=0,ys=None):
    c.save(); c.translate(x,y); c.rotate(r);c.scale(z,ys if ys is not None else z)
    try:yield
    finally:c.restore()
S=skia.SamplingOptions(skia.FilterMode.kLinear)
@lru_cache(maxsize=6)
def cache(f,w,h,k,*args):
    sf=skia.Surface(int(w*k),int(h*k));c=sf.getCanvas();c.clear(0);c.scale(k,k);f(c,*args)
    return sf.makeImageSnapshot()
def put(c,im,x=0,y=0,z=1,b=0,a=1):
    p=None
    if b or a<1:
        p=paint("ffffff",a)
        if b: p.setImageFilter(skia.ImageFilters.Blur(b,b))
    c.drawImageRect(im,skia.Rect.MakeXYWH(x,y,im.width()*z,im.height()*z),S,p)
def sky(c,x,y,r=52,top='63969f',sun='fff4c9',haze='ffe1a7',floor=930):
    box(c,-100,-130,3300,2000,grad(0,0,0,floor,top,'acc6bc',haze,'ffe6b9'))
    g=gl(x,y,r*11,('fffce6',1),('ffdc94',.44),('ffdbb1',.18),('ffe9ba',0))
    ov(c,x,y,r*11,r*11,g)
    ov(c,x,y,r,r,sun)
    rng=random.Random(49)
    for i in range(60):
        u=rng.uniform(-200,2750);v=rng.uniform(20,610);w=rng.uniform(60,510)
        cur(c,[(u,v),(u+w*.62,v-rng.uniform(1,14),u+w,v-18),(u+w*.53,v+7,u,v)],'fffce4',rng.uniform(.025,.14))
def trees(c,rng,x,y,w,h,cl1,cl2,twig=False):
    if twig:
        ln(c,x,y,x+4,y-h*.65,cl1,4)
    for k in range(9):
        a=k*2.39; d=0.29+(k%3)*.1
        u=x+sin(a)*w*d;v=y-h*.5+cos(a)*h*d*.68
        r=(w+h)*rng.uniform(.07,.15)
        tone=interp(cl1,cl2,rng.uniform(0,.48)+.5*(y-v)/h)
        ov(c,u,v,r*1.1,r,tone)
        for j in range(17):
            t=rng.uniform(0,6.28)
            ov(c,u+cos(t)*r,v+sin(t)*r*.89,r*rng.uniform(.1,.36),r*rng.uniform(.1,.34),tone)
        for j in range(14):
            ov(c,u+r*rng.uniform(-1,1),v-r*rng.uniform(.05,1.12),r*.12,r*.082,cl2,rng.uniform(.2,.7))
def hills(c,y,rng,cl,a,phase=0):
    pts=[(-6,y+90)]
    for x in range(-6,2880,4):
        z=.42+.26*sin(.007*x+phase)+.15*sin(x*.012+phase)+.09*cos(x*.032-1)+.029*cos(x*.140)+rng.random()*.06
        pts.append((x,y-a*z))
    poly(c,pts+[(2880,y+90)],cl)

# Glints, small wakes and the water reflected in strips of unequal width.
def water(c,t,im,h,f,x0=1320,H=2020,shade='1e5760',warm='d9c8a2',wid=2560):
    box(c,0,h,wid,H-h,grad(0,h,0,H,warm,'739b94',shade))
    y=0;r=random.Random(567);k=im.width()/wid
    pa=paint('ffffff',.62)
    while h+y<H and y<h*f-12:
        d=2.4+y*.010;dy=d*r.uniform(.61,1.44); yy=h-y/f
        dx=(sin(y*.102+t*12)+.32*sin(y*.033-t*24)+.26*sin(y*.356+t*31))*(2+y*.028)
        sy=(1.7+y*.013)*sin(y*.09+t*15)
        dst=skia.Rect.MakeXYWH(dx,h+y,wid,dy+.55)
        src=skia.Rect.MakeXYWH(0,(yy-dy/f+sy)*k,im.width(),(dy/f+1)*k)
        c.drawImageRect(im,src,dst,S,pa)
        y+=dy
    box(c,0,h,wid,H-h,grad(0,h,0,H,('649497',0),('2b707a',.13),(shade,.53)))
    box(c,0,h,wid,H-h,grad(x0-300,0,x0+300,0,('ffd575',0),('ffd77c',.16),('fff5cd',.29),('ffe7a7',.15),('ffdf98',0)))
    for j in range(750):
        q=r.random();u=r.uniform(-10,wid) if j<533 else r.gauss(x0,69+q*63); v=h+q*(H-h)
        z=1+q*2.9
        w=r.uniform(1,46)*z*.44
        sun=j>=533 or abs(u-x0)<120
        a=(.5+.5*sin(t*r.uniform(6,22)+j))
        ln(c,u+7*sin(8*t+j),v,u+7*sin(8*t+j)+w,v-r.random(),('fff6cc' if sun or j%2 else '274955'),z*r.uniform(.24,.98),(.82*a**2 if sun else .04+.17*a))
def lantern(c,x,y,r):
    ln(c,x,y-r*2,x,y+2*r,'45262b',1.6)
    ov(c,x,y,r,r*1.24,grad(x-r,0,x+r,0,'8c342d','ffb566','c75031','762e24'))
    for k in [-.55,.48]:ov(c,x+r*k,y,r*.13,r,'ffe9aa',.42,.65)
    for k in [-1,1]:box(c,x-r*.52,y+k*1.14*r,r*1.04,r*.22,'673a29')
    ln(c,x,y+r*1.3,x,y+r*1.88,'ac431c',r*.22)
def eave(c,y,w,h,s='263f44',hilite='e2bb80'):
    cur(c,[(-w,y-h*.5),(-w*.56,y,-w*.43,y-h),(w*.38,y-h),(w*.6,y,w,y-h*.5),(w*.91,y-h*.05,w*.4,y+.2*h,0,y+.18*h),(-w*.7,y+.18*h,-w,y-h*.5)],grad(0,y-h,0,y+h*.12,s,'172e36'))
    for j in range(-19,20):
        t=j/20
        ln(c,w*t*.48,y-h+h*abs(t)**6*.65,w*t,y+h*(.1-.5*abs(t)**4),hilite,.84,.27)
    cur(c,[(-w,y-h*.5),(-w*.72,y+h*.44,w*.67,y+h*.44,w,y-h*.5)],hilite,.9,2.7)
    for i in [-1,1]:
        cur(c,[(w*i*.55,y-h*.45),(w*i*.93,y-h*.1,w*i,y-h*.68)],s,1,3)
        ov(c,w*i,y-.64*h,2.9,3.5,s)
def pagoda(c,x,y):
    with at(c,x,y):
        for i in range(7):
            w=165-i*10;h=103-i*6; y0=-i*103+i*(i-1)*3
            box(c,-w*.64,y0-h,w*1.28,h+2,grad(-w*.65,0,w*.65,0,'385453','754438','d5814a','ffdea0'))
            for j in range(-5,6):
                q=j*w*.114
                box(c,q-3,y0-h,w*.043,h,'552e29')
                if j<5:
                    box(c,q+5,y0-h*.79,w*.072,h*.54,'223841')
                    for m in [0,1]:ln(c,q+7,y0-h*(.64-m*.16),q+w*.094,y0-h*(.64-m*.16),'dc9355',.9)
            box(c,-w*.74,y0-9,w*1.48,11,'533430')
            ln(c,-w*.74,y0-9,w*.74,y0-9,'ffc47c',3)
            for m in range(23):
                xx=(-.72+m*.065)*w
                ln(c,xx,y0-9,xx,y0-26,'df955b',2)
            ln(c,-w*.74,y0-26,w*.74,y0-26,'713c2d',3)
            eave(c,y0-h,w,48 if i<6 else 76)
        ln(c,0,-658,0,-799,'61423b',4)
        for m in range(8):
            ov(c,0,-659-m*13,17-m*1.7,6,grad(-12,0,12,0,'4b3934','845538','ffe199'))
        ov(c,0,-778,4,7,'815539')
def house(c,rng,x,y,w,h,gable=False):
    with at(c,x,y):
        wall=rng.choice(['ecdab3','f6e5c9','dcc3a0','d7ceb2'])
        box(c,0,-h,w,h,grad(0,-h,0,0,'81725f',wall,wall))
        if gable:
            poly(c,[(-7,-h),(w*.54,-h-31),(w+7,-h),(w*.86,-h*.74),(w/2,-h*.9),(0,-h*.81)],wall)
            for X in [0,w]:
                ln(c,X,-h,w*.54,-h-31,'253b3f',8)
            box(c,w*.45,-h-4,w*.11,w*.09,'4f4336')
        else:
            poly(c,[(-11,-h+5),(8,-h-35),(w*.93,-h-35),(w+9,-h+5)],grad(0,-h-35,0,-h+5,'657573','1c3439'))
            for i in range(int(w//5)):
                ln(c,7+i*4.5,-h-33,-8+i*5.5,-h+4,'bcc3ae',.8,.6)
            ln(c,-11,-h+5,w+9,-h+5,'1c3033',6)
        n=max(2,int(w/38))
        for i in range(n):
            xx=(i+.12)*w/n; ww=.73*w/n; ht=h*.26
            box(c,xx,-h*.8,ww,ht,'6b4834')
            box(c,xx+3,-h*.8+2,ww-6,ht-4,'213e42' if i%5 else 'db9657')
            for j in range(4):ln(c,xx+j*ww/4,-h*.80,xx+j*ww/4,-h*.54,'85644d',1.5)
            ln(c,xx,-h*.69,xx+ww,-h*.69,'b99567',1.6)
            box(c,xx,-h*.37,ww,h*.37,'183339')
            ln(c,xx,-h*.37,xx,-1,'62382a',4)
        box(c,-8,-h*.46,w+16,h*.097,'27373b')
        ln(c,-8,-h*.46,w+8,-h*.46,'d7b482',2)
        if rng.random()<.7:lantern(c,w*.77,-h*.25,7)
def jiading(c):
    sky(c,1530,308,65)
    r=random.Random(131)
    hills(c,755,r,'a0b3a4',170)
    for x in range(3,2660,71):trees(c,r,x,788,150,r.uniform(110,260),'4e7a76','96ad90')
    pagoda(c,1130,918)
    box(c,0,400,2600,440,grad(0,400,0,820,('fae3af',0),('f2d9b3',.38)))
    for x in [120,500,745,1360,1480,1820,2040,2390]:trees(c,r,x,862,300,r.uniform(240,350),'365a5b','819570')
    x=-24
    while x<2650:
        w=r.randint(120,235);house(c,r,x,875,w,r.uniform(125,249),r.random()<.35);x+=w
    for i in range(4):
        for j in range(32):
            x=j*95-(i%2)*44
            box(c,x,871+i*19,95,20,interp('355153','b7a386',r.uniform(0,.73)))
            ln(c,x,871+i*19,x+94,871+i*19,'233f41',1.5)
            ln(c,x,872+i*19,x,890+i*19,'17343b',2)
    for j in range(6):
        box(c,1190-j*6,864+j*14,128+j*12,14,'4e574e')
        box(c,1190-j*6,864+j*14,128+j*12,4,'c0ac88')
    for x in [251,617,1848,2306]:
        ln(c,x,881,x+18,651,'3e4232',15)
        trees(c,r,x,756,335,265,'233f40','72885d')
    box(c,0,941,2560,5,'1c3536')
    box(c,0,0,2560,948,gl(1540,348,650,('fff6bc',.24),('ffdf94',0)))
def river(c,t):
    im=cache(jiading,2560,950,1.5)
    y=-1030+sm((t+.10)/1.08)*993
    z=1+.14*(1-t)
    with at(c,-236+74*t,y,z):
        put(c,im,z=1/1.5)
        water(c,t,im,945,1.22,1510,2170)
        for j in range(5):
            radius=40+310*t+j*48
            ov(c,1080,1340,radius,radius*.32,'ffecc8',(.54-.09*j)*(1-sm(t*1.9)),2.5)
    with at(c,0,-980+sm((t+.045)/1.05)*1020):
        poly(c,[(-120,-200),(580,-200),(316,-6),(-120,163)],'183138')
        for i in range(14):
            ln(c,-44+i*34,120-i*13,-214+i*40,-50-i*12,'353d37',18)
        ln(c,103,0,103,147,"614021",3)
        lantern(c,103,182,54)

def traveler(c,x,y,s):
    with at(c,x,y,s):
        ov(c,0,-24,3,3.3,'34292a')
        poly(c,[(-3,-20),(3,-20),(6,-8),(-4,-8)],'883f2e')
        for i in [-1,1]:ln(c,i*1.4,-9,i*2.6,0,'233a3f',2.5)
def bridge(c):
    r=random.Random(89)
    sky(c,1640,345,57,'518892','fffedc','fbe1bc')
    hills(c,680,r,'a3b2a4',156,.7)
    for j in range(42):trees(c,r,j*66,691,141,r.uniform(40,115),'567873','cfc895')
    for i in range(38):
        x=r.uniform(0,2650);house(c,r,x,675,r.uniform(66,109),r.uniform(41,78),r.random()<.35)
    box(c,0,370,2570,315,grad(0,370,0,680,('ffe4b8',0),('ffe3b4',.54)))
    box(c,0,674,2560,80,grad(0,674,0,762,'899e98','f5d7a0','89a1a0'))
    for j in range(370):
        x=r.random()*2560;y=r.uniform(675,749)
        ln(c,x,y,x+r.uniform(4,70),y,'fdf2c4',r.uniform(.5,2),r.uniform(.15,.58))
    for x in [-20,178,278,2000,2190,2380]:
        house(c,r,x,692,r.uniform(148,220),r.uniform(134,223),r.random()<.5)
        trees(c,r,x+25,688,234,r.uniform(146,265),'355354','919d6f')
    # Stone ring bridge: fill the spandrels and piers using a shared clipping path.
    def top(x):
        return 376+min(217,max(0,(abs(x-1280)-85)*.275))
    shape=skia.Path()
    shape.addPoly([(x,top(x)) for x in range(270,2291,10)]+[(2290,755),(270,755)],True)
    shape.setFillType(skia.PathFillType.kEvenOdd)
    arches=[(1280,188,277),(898,157,207),(1662,157,207),(568,135,128),(1992,135,128)]
    for x,w,h in arches:shape.addOval(skia.Rect.MakeXYWH(x-w,749-h,w*2,h*2))
    c.save();c.clipPath(shape,True)
    box(c,270,350,2020,410,grad(0,376,0,746,'b4a88f','8c8d7d','555d5b'))
    for i in range(23):
        for j in range(38):
            x=278+j*58+(i%2)*29;y=368+i*18
            box(c,x,y,56,17,r.choice(['f8dcaa','264042','3f4546','ffe7bf']),r.random()*.35)
            ln(c,x,y,x+56,y,'eddab1',.8,.53)
    for x,w,h in arches:
        for i in range(29):
            q=[];f=i*pi/29
            for a,v in [(f,0),(f,.9),(f+pi/29,1),(f+pi/29,0)]:
                q.append((x+(w-1+v*25)*cos(a),749-(h-1+v*29)*sin(a)))
            poly(c,q,interp('6a7169','eedbb2',r.uniform(.2,.95)))
            poly(c,q,'6e6459',.8,1.4)
        ov(c,x,749,w+26,h+29,'635949',.94,3)
        ov(c,x,749,w+27,h+32,'f2dda8',.8,2)
    c.restore()
    for x,w,h in arches:
        q=[(x+w*cos(t*pi/70),749-h*sin(t*pi/70)) for t in range(71)]
        q+=[(x+(w-22)*cos(t*pi/70)+20,749-(h-19)*sin(t*pi/70)) for t in range(70,-1,-1)]
        poly(c,q,grad(x-w,0,x+w,0,'6c6452','293d40','18383e'))
    for x in range(415,2146,9):
        for j,color,w in [(0,'4e5e5d',13),(-7,'ceb995',7),(-38,'9a8967',8),(-41,'e7ce97',3)]:
            ln(c,x,top(x)+j,x+10,top(x+10)+j,color,w)
    for x in range(420,2151,35):
        t=top(x);ln(c,x,t-9,x,t-49,'7f7a63',9)
        ln(c,x+3,t-9,x+3,t-48,'e7c997',3)
        ov(c,x,t-52,6.2,6.6,'c4b490')
    for x in [982,1012,1484,1532,1891,1256,1299]:traveler(c,x,top(x)-9,1.53)
    for x in [391,741,1080,1478,1832,2170]:
        box(c,x-24,727,48,24,'616661')
        box(c,x-25,725,50,4,'c7b990')
    for x in [-49,162,2208,2404]:
        house(c,r,x,742,215,r.uniform(165,221),r.random()<.4)
        trees(c,r,x+8,733,253,r.uniform(171,345),'25494d','839471')
    box(c,0,0,2560,752,gl(1580,362,750,('ffdf99',.32),('ffeda7',0)))
def boat(c,t):
    cur(c,[(-133,-27),(-69,-15,100,-18,142,-35),(116,0,99,4),(0,9,-107,2),(-133,-27)],grad(0,-37,0,3,'cb9a58','4e4536','1c3438'))
    cur(c,[(-134,-27),(-60,-15,100,-19,142,-35)],'f9cb79',1,3)
    for x in [-70,35,68]:ln(c,x,-21,x,-62,'44352a',4)
    cur(c,[(-80,-59),(-69,-97,39,-87,76,-60),(80,-55),(-78,-52)],grad(0,-92,0,-50,'ffe3a2','cc985e','8f5736'))
    for j in range(14):ln(c,-73+j*11,-57,-64+j*9,-65-13*sin(j*.231),'aa683c',1.7)
    ln(c,-77,-52,78,-55,'2e3837',4)
    for x in [-28,25]:
        ov(c,x,-40,5,6,'243839')
        box(c,x-6,-34,12,11,'a05232')
    traveler(c,-93,-24,1.75)
    poly(c,[(-107,-67),(-93,-76),(-79,-67)],'e6b664')
    a=sin(t*pi*4)
    ln(c,-89,-57,-158+26*a,8+9*cos(t*pi*4),'5e402a',4)
    ln(c,-90,-52,-104,-45,'392f2b',6)
    lantern(c,74,-40,6)
def zhujia(c,t):
    im=cache(bridge,2560,752,1.5)
    u=sm((t+.12)/1.08)
    z=mix(1.44,.865,u)
    with at(c,960-z*1280+120*(1-u),mix(590,613,u)-750*z,z):
        put(c,im,z=1/1.5)
        water(c,t,im,750,.78,1620,1540,'26545b','98b7ab')
        with at(c,1260+290*t,756+101*t+2*sin(16*t),.62+.35*t):
            for i in range(27):
                x=79-i*(9+5*t)
                for j in [-1,1]:
                    ln(c,x+8,4+j*i*1.15,x-22,4+j*(i+1)*1.15,'f9e9be',2,.52*(1-i/27))
            ov(c,-15,7,141,18,'203e43',.44,0,7)
            for i in range(19):
                ln(c,-71+3*sin(t*12+i),9+2.7*i,50,9+2.7*i,'875734',2,.35)
            boat(c,t)
    # Near-bank terracotta and black tiles enter/expose the camera.
    with at(c,-960*t,1430*t,1.1):
        poly(c,[(-30,323),(674,768),(730,1100),(-65,1100)],'172f36')
        for i in range(24):ln(c,-30,330+24*i,662,761+24*i,'638284',5,.41)
        ln(c,-30,328,667,763,'edb76d',13)
    with at(c,1920+1500*t,870*t,-1,0,1):
        poly(c,[(-180,621),(477,988),(537,1250),(-100,1155)],'1c3b40')
        for j in range(16):ln(c,-28,697+j*26,483,984+j*26,'66786a',9)
        ln(c,-31,695,487,986,'e3b375',11)

def rice(c,x,y,s,r,a,seed):
    with at(c,x,y,s,r):
        cur(c,[(0,0),(-16,-122,8,-177,26,-200)],a,1,2.2)
        cur(c,[(26,-200),(69.5,-250,113,-175)],a,1,1.5)
        cur(c,[(0,-42),(-57,-123,-63,-150,-65,-179),(-12,-99,0,-42)],a)
        cur(c,[(2,-62),(90,-190,109,-129),(98,-149,7,-41)],a)
        if seed:
            for j in range(15):
                f=j/15;xx=26+87*f;yy=-200-100*f+125*f*f
                ln(c,xx,yy,xx+1,yy+10,a,1.1)
                ov(c,xx+1,yy+10,2.1,5.4,a)
                ov(c,xx+3,yy+7,1,2.7,'ffd581',.52)
def dish(c):
    # Truss, elevation bearing and white parabolic reflector.
    sky(c,1614,408,68,'437986','fff9d3','ffdeb4',855)
    r=random.Random(457);hills(c,785,r,'91a69a',115,1)
    for j in range(38):
        x=j*72
        if r.random()<.25:house(c,r,x,782,int(r.uniform(80,167)),r.uniform(40,106))
        else:trees(c,r,x,790,130,r.uniform(67,112),'658883','a4b397')
    with at(c,1280,530,1.1):
        box(c,-165,190,330,73,grad(-165,0,165,0,'4a6466','afc4b9','efedcf'))
        for i in range(-148,165,23):box(c,i,198,8,17,'365964')
        box(c,-192,193,384,9,'305465')
        for x in [-150,-94,40,82]:
            poly(c,[(x,190),(x+36,190),(x*.52+37,3),(x*.52,-15)],grad(-130,0,120,0,'4d727e','acc4c4','f8f5dc'))
            ln(c,x+4,186,x*.52,2,'34515f',5.5)
        for x in [-143,149]:
            for i in [0,1,2,3]:
                y=i*44.7
                ln(c,x*(.55+y*.0021),y,-x*(.55+(y+43)*.0021),y+43,'6a8688',5)
        box(c,-90,18,179,89,'729792')
        box(c,-90,18,109,89,'46656b')
        for j in range(11):ln(c,-95,24+j*7.4,15,24+j*7.4,'9cae9f',1)
        with at(c,0,-22,1,24):
            for x in [-253,-150,0,144,253]:
                ln(c,0,15,x,-77-.0012*x*x,'385c67',10)
            for j in range(33):
                x=-334+j*20.9;y=-80-.00108*x*x
                ln(c,x,y,x*.38,y*.25+11,'497380',3)
                ln(c,x,y,x*.965-11,y+29,'f3f0d7',2.8)
                if j:ln(c,px,py,x*.965-11,y+29,'a6babc',3.5)
                px,py=x*.965-11,y+29
            for m in [.45,.72,.9]:
                cur(c,[(-334*m,-174*m),(-74,77*(1-m)-23,334*m,-174*m)],'6d8d8f',1,4)
            cur(c,[(-338,-213),(0,64,338,-213)],grad(-341,-140,340,-141,'426370','9db9bf','d8e2cf','f9f6d9'))
            ov(c,0,-212,338,69,grad(-300,-245,280,-169,'e6ebdf','f8fbf3','fff8db','eaddc1'))
            for i in range(64):
                q=i*pi/32
                ln(c,0,-165,338*cos(q),-212+68*sin(q),'6f8e95',.85,.44)
            for j in range(1,10):ov(c,0,-167-45*(j/10)**2,33.8*j,6.8*j,'8fa8a3',.7,.8)
            ov(c,0,-212,338,69,'fffef2',1,4)
            for x in [-255,220,-96,130]:
                y=-212+(48 if abs(x)>155 else -61)
                ln(c,x,y,-5,-379,'345664',8);ln(c,x+2,y,-3,-379,'faf9e1',3.5)
            box(c,-29,-385,54,23,'adc3c0');ov(c,-2,-386,38,9,'faf5d9')
            ov(c,-2,-363,31,7,'3a5964')
            ov(c,0,-169,16,4,'7c9393')
            ov(c,1,13,33,32,'466a72')
            ov(c,6,12,26,26,'c2cec0')
            ov(c,7,12,10,10,'365861')
    for i in range(32):trees(c,r,i*86,812,133,r.uniform(44,105),'2e5859','95a974')
    box(c,0,588,2560,218,grad(0,588,0,801,('ffe6b3',0),('fff5cb',.28)))
    box(c,0,782,2560,298,grad(0,786,0,1078,'b2a653','c7ad55','6f772b','404e2c'))
    for j in range(5200):
        x=r.uniform(0,2560);y=r.uniform(776,990)
        ov(c,x,y,r.uniform(1,8),1.25,r.choice(['ffe788','516e34','faaf47']),.52)
    box(c,0,839,2560,11,'756b36')
    traveler(c,1565,840,1.36)
def stalks(c):
    r=random.Random(87)
    for i in range(309):rice(c,r.uniform(0,3142),r.uniform(260,346),r.uniform(.5,1.26),r.uniform(-27,14),r.choice(['8b7a31','af8031','db9e41','eabe58','68662c']),True)
def tianma(c,t):
    put(c,cache(dish,2560,1080,1.5),-250-130*t,0,1/1.5)
    im=cache(stalks,3120,380,1.5)
    put(c,im,-670*t+9*sin(10*t),824+4*sin(7*t),1/1.5)
    put(c,im,-54-1140*t+13*sin(10*t),893+7*sin(6*t),1/1.5)
    r=random.Random(2)
    for i in range(23):
        x=210*i-1650*t
        with at(c,x,1276+60*sin(i*1.8)):
            rice(c,0,0,r.uniform(1.62,2.03),-15+10*sin(10*t+i),r.choice(['674e21','825d29','bf8738']),True)
    with at(c,3000-1900*t,1250,3.9,-38+7*sin(t*6)):
        rice(c,0,0,1,0,'84612f',True)

# A backlit, jointed shadow figure. Amber perforations are lit by the stage lamp.
def screen(c):
    r=random.Random(46)
    box(c,0,0,2510,1450,gl(1230,698,1314,'fff5c0','ffdf85','d58246','6a251e'))
    for i in range(6000):
        x=r.uniform(0,2490);y=r.uniform(0,1430)
        ln(c,x,y,x+r.uniform(-53,53),y+r.uniform(-21,21),r.choice(['ffdaa6','562c19']),r.random()+.35,r.random()*.066)
    for i in range(0,2510,5):
        ln(c,i,0,i,1440,'472320',r.random(),.08)
    for i in range(0,1450,5):
        ln(c,0,i,2510,i,'fff8d5',1.5,.1)
    for rot in [0,180]:
        with at(c,1250,727,1,rot):
            box(c,-1250,-737,2500,165,'492320')
            box(c,-1250,-550,2500,7,'58221f')
            for i in range(-16,17):
                with at(c,82*i,-578):
                    poly(c,[(-38,0),(-3,38),(35,0)],'733326')
                    cur(c,[(-27,0),(-2,18),(12,7),(-3,0)],'ffc16f',1,4)
                    ov(c,-3,27,3,3,'ffaf63')
    for x in [168,2310]:
        box(c,x-137,0,210,1450,'441917');box(c,x+92,0,13,1450,'592323')
        for i in range(34):poly(c,[(x+70,i*48-30),(x+124,i*48),(x+70,i*48+29)],'773329')
    for i in range(34):
        x=int(r.uniform(275,2250));y=r.uniform(860,1300)
        stem=r.uniform(-200,200)
        cur(c,[(x,1320),(x,y+130,x+stem,y)],'a34722',.4,4)
        for k in range(4):
            s=(-1)**k
            h=y+130+k*70
            cur(c,[(x,h),(x+72*s,h-102,x+131*s,h-129),(x+33*s,h-93,x,h)],'9c371e',.23)
def shaft(c,x,y,a):
    with at(c,x,y,1,a):
        ln(c,0,0,0,1430,'4d2417',9)
        ln(c,2,10,2,1320,'a95d28',2)
        for i in range(6):ln(c,-7,9+4*i,7,9+4*i,'ac5327',2)
def wingpart(c,far):
    dark='572616';light='ffe9a1';core='c64022' if not far else '843021'
    for i in range(11):
        with at(c,-5,0,1,-65+i*7.95):
            r=263+122*cos((i-3)*.208)
            for inset,fill in [(0,dark),(4,core),(12,'e97d2f'),(17,light)]:
                v=37-inset
                cur(c,[(0,2),(-44,-r*.36,-v*1.76,-r*.91,-9,-r+inset),
                       (9,-r+inset,v*1.36,-r*.61,0,2)],fill)
            ln(c,-13,-r*.51,-11,-r*.925,'96301f',3)
            for j in range(5):
                v=r*(.60+.048*j);ln(c,-15,-v,-27,-v-8,dark,2)
    for a,s in [(1,dark),(.97,core),(.84,'eda13a'),(.79,dark),(.75,'107271' if not far else '793728')]:
        with at(c,0,0,a):
            cur(c,[(4,19),(-137,-26,-211,-131,-148,-215),(-48,-307,91,-159,4,19)],s)
    for k in range(8):
        with at(c,-60,-110,1,k*45.):
            cur(c,[(0,-17),(-39,-30,-12,-67,0,-70),(14,-66,23,-32,0,-17)],light)
            ov(c,0,-49,4,9,'b54722')
    ov(c,-60,-110,15,15,light)
    ov(c,-60,-110,9,9,core)
def puppet(c,t):
    im=cache(screen,2500,1450,1.25)
    put(c,im,-160-115*t,-132-.036*t,1/1.25)
    # A reed tip under the feet gives way as the bird springs up.
    z=1+.13*t; lift=sm((t-.61)/.37)
    xx=858+278*lift+34*t
    yy=638+54*sin(sm(t/.64)*pi)-130*lift
    for i in range(5):
        with at(c,644-i*136,1150,1,17-i*6-4*sin(t*5+i)):
            h=385-i*47
            cur(c,[(0,62),(-20,-h*.3,1,-h*.81,40,-h)],'572116',1,8)
            cur(c,[(0,-h*.24),(-56,-202,-123,-249,-244,-238),(-111,-287,-42,-251,0,-h*.24)],'8b341e')
            cur(c,[(5,-h*.45),(43,-h*.88,100,-h,179,-h*.97),(87,-h*.96,55,-h*.59,5,-h*.45)],'983923')
            ov(c,42,-h-7,21,64,'8c2c1c')
            ov(c,45,-h-9,14,54,'dfa137')
    cur(c,[(720,1184),(798,866,910-21*lift,803,1123,792-57*lift)],'702c1d',1,11)
    for k in [0,1]:
        cur(c,[(805,956),(885,804-k*96,1040,790-k*96),(952,806-k*96,805,956)],'753818')
    phi=sin(3.55*pi*t+1.29)*sm((t-.1)/.28)
    a=30+35*phi
    a=mix(a,48,sm((t-.74)/.26))
    bend=sm(t/.64)
    perchY=786+5.5*sin(bend*pi)-69*lift
    cur(c,[(697,1180),(723,895,749,perchY,826,perchY),(954,perchY,1071,perchY-12)],'682719',1,11)
    cur(c,[(736,974),(673,769,590,743),(681,732,736,974)],'ad4722')
    theta=-29+8*sin(3*t)
    with at(c,xx,yy,z,-7*lift):
        shaft(c,33,21,theta)
        # Far wing and filigree tail.
        with at(c,23,-10,1.05,a-40+6*sin(t*9)):wingpart(c,True)
        for j in range(6):
            with at(c,-134,2,1,(-28+j*10)+12*lift):
                cur(c,[(0,0),(-132,13,-218,69,-273,8),(-188,-11,-72,-42,0,0)],'602315')
                cur(c,[(-25,0),(-141,3,-209,51,-250,9),(-166,-8,-114,-27,-25,0)],'bb4721')
                cur(c,[(-30,2),(-145,-11,-199,38,-237,10)],'ffc561',1,5)
                ov(c,-199,9,12,6,'ffdf8e')
        for k in [-1,1]:
            hip=k*35;ank=(786+5.5*sin(bend*pi)-yy-3)/z*(1-lift)+(108-29*lift)*lift
            cur(c,[(hip,49),(hip+31,83), (hip+4-lift*145,ank)],'512314',1,9)
            ln(c,hip-lift*145,ank,hip+40-lift*124,ank+4,'622414',8)
        # Head, bill, scalloped breast, crest and eye.
        for z0,co in [(1,'5e2113'),(.976,'cf451f'),(.918,'ffa640'),(.88,'b44322')]:
            with at(c,0,0,z0):
                cur(c,[(-221,0),(-149,93,51,153,154,24),(196,-16,171,-97,224,-117),
                     (281,-103,301,-162,258,-202),(227,-242,151,-220,118,-142),
                     (81,-64,-5,-121,-221,0)],co)
        for i in range(4):
            with at(c,229,-196,1,-41+i*14):
                cur(c,[(0,0),(-98,-23,-103,-92,-133,-67),(-103,-111,-59,-55,0,0)],'88231c')
                ov(c,-118,-69,16,8,'d3581f')
        for k in range(9):
            with at(c,144-k*12,-48+k*16,1,42+k*5):
                ov(c,0,0,10,18,'ffcb64');ov(c,0,0,5,12,'943221')
        ov(c,231,-168,25,22,'532116');ov(c,232,-168,19,17,'fff0ac')
        ov(c,239,-169,11,13,'371713');ov(c,243,-174,3,4,'fff7bd')
        poly(c,[(267,-165),(427,-177),(283,-128)],'512513')
        poly(c,[(278,-157),(396,-174),(278,-145)],'f09c40')
        # Pin and rod drive the wing independently of the body rod.
        with at(c,9,5,.94,a-56):
            shaft(c,-134,-126,57-a+33)
            wingpart(c,False)
            ov(c,-134,-126,8,9,'5f3222');ov(c,-134,-126,4,4,'ffcd65')
        ov(c,10,0,21,21,'471912');ov(c,10,0,14,14,'ffb951');ov(c,10,0,6,6,'702d1d')
    # Silhouette at the screen's lower edge.
    handy=1050-32*sin(8*t)
    rot=math.radians(-7*lift)
    rodx=xx+(33*cos(rot)-21*sin(rot))*z
    rody=yy+(33*sin(rot)+21*cos(rot))*z
    handx=rodx-(handy-rody)*math.tan(math.radians(theta-7*lift))
    with at(c,handx+14,handy+24,.92,-12):
        cur(c,[(11,140),(-140,26,-92,-63,-42,-83),(20,-108,87,-48,108,-14),(128,48,202,108,237,159)],'562318')
        for j in range(4): ov(c,-49+j*22,-65-j*6,23,34,'5d281b')
def swampbg(c):
    r=random.Random(73)
    sky(c,1609,340,100,'688f97','fffdec','ffd9a6')
    for i in range(180):
        x=r.uniform(-40,2900);h=r.uniform(230,920)
        ln(c,x,780,x+r.uniform(-35,35),780-h,'396c71',r.uniform(3,18),r.uniform(.14,.37))
    for i in range(111):
        x=i*27;z=r.uniform(6,21)
        treepole(c,r,x,773,z,'61827d','adac75',False)
    box(c,0,725,2860,66,grad(0,725,0,789,('3b6661',0),('254847',1)))
    box(c,0,0,2830,790,grad(0,0,0,760,('ddedd2',.11),('ebdfb5',.52)))
    for j in range(45):
        x=r.uniform(-20,2800);w=r.uniform(16,37)
        treepole(c,r,x,789,w,'2e5b57','648857',True)
    for j in range(1830):
        x=r.random()*2810;h=12+r.random()**2*51
        if abs(2050-x)<136:continue
        ln(c,x,788,x+12*sin(7*x),789-h,r.choice(['23494d','638260','b29b54']),r.uniform(1,3),.85)
    box(c,0,0,2850,790,gl(1650,250,910,('fff9cb',.97),('ffdc92',.5),('ffc571',.17),('ffe49c',0)))
    for i in range(15):
        x=r.uniform(0,2080)
        poly(c,[(1620,210),(x,795),(x+r.uniform(30,290),795)],grad(1450,302,1090,650,('fff8bd',.3),('fff6ba',.033)))
def treepole(c,r,x,y,w,s,k,detail=False):
    s2=interp(s,'173b43',.61)
    X=x+r.uniform(-28,28)
    cur(c,[(x-2*w,y),(x-w*.46,y-58,X-w*.3,-73),(X+w*.3,-73),(x+w*.43,y-72,x+2*w,y)],
        grad(x-w,0,x+w,0,s2,s,k))
    for i in range(5 if detail else 2):
        d=(i-2)*w*.081
        cur(c,[(x+d*4.5,y),(x+d*1.5,y-95,X+d,-39)],'152e34',.29,w*.045)
    for i in range(9 if detail else 6):
        t=r.uniform(.03,.74)
        u= X*(1-t)+x*t
        xx=u+r.choice([-1,1])*r.uniform(39,205)
        yy=t*y-r.uniform(7,139)
        cur(c,[(u,y*t),((u+xx)/2,t*y-36,xx,yy)],s2,.82,w*.17)
        if detail:
            trees(c,r,xx,yy+36,132,102,s,k)
        else:
            ov(c,xx,yy,80,41,k,.58)
def feathers(c,p,far):
    # The wrist leads the long primary feathers at each change of direction.
    tone='b0c6c2' if far else 'ffedca'
    edge='8daeb0' if far else 'fffef4'
    def arc(f):
        ph=p-.89*f
        bend=sin(ph)
        x=36-82*f-144*f*f+cos(ph)*54*f
        y=-13-(364-41*f)*bend*f
        return (x,y)
    pts=[arc(i/22) for i in range(23)]
    shadow='85a7a6' if far else 'd0d3b9'
    for j in range(22,0,-1):
        f=j/22
        x,y=pts[j]
        q=sin(p-.89*f)
        L=(154+28*sin(f*pi))*(1-.32*f)
        tx=x-L*(1-.64*f*f)
        ty=y-q*(77*f*f)+26*(1-f)
        d=13+7*abs(q)
        ax,ay=pts[max(j-3,0)]
        cur(c,[(ax,ay),(x,y),(x-.62*L,y+(ty-y)*.42-d,tx,ty),
               (tx+13,ty+d,x-L*.46,y+.35*(ty-y)+d,ax,ay)],grad(x,y,tx,ty,edge,tone,interp(shadow,tone,.62+.22*cos(j))))
        cur(c,[(x,y),((x+tx)*.5,(y+ty)*.5,tx,ty)],shadow,.45,.84)
    back=[(x-(116-79*(i/22)**2),y+24*(1-i/22)) for i,(x,y) in enumerate(pts)]
    poly(c,pts+back[::-1],grad(0,0,*pts[-1],edge,tone,edge))
    for j in range(22):
        x,y=pts[j];tx,ty=back[j+1]
        cur(c,[(x,y),(x-42,y+12,tx,ty),(x-40,y+27,x,y)],tone,.46)
    for j in range(22):ln(c,*pts[j],*pts[j+1],edge,3)
def egret(c,t):
    fly=sm(t*6);p=t*2*pi*5.35+2.19
    with at(c,1240-136*sm(t*.98),586-201*sm(t*1.89)+13*cos(p)+38*t*t, .94-.32*t,-7+6*fly):
        with at(c,0,0,.84,-2):feathers(c,p+.43,True)
        for k in range(2):
            footX=-100-235*fly-k*36;footY=201-171*fly+k*13
            jointX=-78-149*fly; jointY=133-97*fly
            cur(c,[(-97+k*24,9),(jointX,jointY),(footX,footY)],'364b4a',1,7-k)
            for d in range(3):ln(c,footX,footY,footX-47+45*(1-fly)*d,footY+13-d*7,'b38845',3.8)
        cur(c,[(-217,7),(-147,-24,-12,-79,70,-37),(139,-19,117,42,12,51),(-119,62,-137,29,-217,7)],
            grad(0,-56,0,58,'fffde8','fffced','b8c9bd'))
        for i in range(11):
            cur(c,[(-65,2),(-135,-9+i*4,-166,12+i*1.7),(-199,12+i*2,-251,17+i*1.6)],'fff9df',.85,2.5)
        cur(c,[(37,5),(179,58,132,-47,91,-80),(64,-116,137,-125,221,-89)],grad(20,-156,49,79,'fffcea','f0f3dd','c9d2bd'),1,39)
        ov(c,212,-95,52,31,'fffdec')
        for i in [0,1]:
            cur(c,[(195,-118+6*i),(149,-135,105,-146,83+i*20,-156)],'fffbe4',1,2.6)
        poly(c,[(225,-103),(379,-91),(245,-72)],'d09a4b')
        poly(c,[(245,-95),(380,-91),(248,-86)],'563e21')
        ov(c,224,-103,8.6,8.6,'da9245')
        ov(c,225,-103,5.6,6.6,'23393f')
        ov(c,227,-106,2,2,'fffbd8')
        with at(c,0,0,.95):feathers(c,p,False)
def wetlands(c,t):
    im=cache(swampbg,2840,790,1.5)
    with at(c,-56-728*t):
        put(c,im,z=1/1.5)
        water(c,t,im,789,.82,1530,1110,'244f4e','689486',2840)
    r=random.Random(383)
    for j in range(72):
        v=r.uniform(0,1080)
        u=(r.uniform(0,2320)-t*(120+v*.27))%2200
        ov(c,u,v+34*sin(j+t*4),r.uniform(.8,3.6),r.uniform(.8,3.9),'ffedb1',.59+.39*sin(t*7+j))
    for j in range(2):
        a=t+j*.035;u=1107-1920*t+38*j
        for k in range(4):
            w=(8+315*a)*(1-k*.14)
            ov(c,u,789+17*j,w,w*.15,'fff7ce',sat(1-t*1.75)*.73,2)
        for k in range(22):
            f=r.random();v=sat(a*(2.61+f)-.083)
            if 0<v<1:
                ov(c,u+a*r.uniform(-337,245),790-200*f*sin(v*pi),1+3*f,2+r.random()*4,'fffdc5',.89-v*.5)
    egret(c,t)
    for x0,w in [(237,113),(2960,108),(5180,306)]:
        x=x0-t*4070
        if -w-130<x<2000+w:
            cur(c,[(x-w*.5,-64),(x+w*.47,-64),(x+w*1.3,1150),(x-w*.48,1150)],grad(x-w*.4,0,x+w*.7,0,'0f3239','193b3c','335341'),1,0,10)

# Gold on Hangzhou Bay seen through a mended fishing net.
def moored(c,x,y,z,rot):
    with at(c,x,y,z,rot):
        ov(c,-7,9,157,15,'245252',.4)
        ln(c,25,-4,25,-175,'403629',5)
        ln(c,-104,-24,24,-170,'534431',1.6)
        ln(c,28,-166,93,-26,'52462d',1.6)
        ln(c,-72,-24,23,-116,'51422a',1.1)
        poly(c,[(23,-176),(-56,-160),(-23,-156),(24,-161)],'b83c28')
        box(c,-89,-76,85,51,'384b42')
        box(c,-95,-81,92,8,'342b1d')
        for xx in [-81,-53,-26]:box(c,xx,-70,17,14,'dac58f')
        box(c,32,-45,29,25,'313a36')
        cur(c,[(-133,-37),(24,-26,140,-56),(119,-3,98,2),(-106,2),(-133,-37)],grad(0,-50,0,2,'333b34','283d3c','5d3421'))
        cur(c,[(-132,-31),(24,-20,138,-50)],'c16d3e',1,5)
        cur(c,[(-132,-36),(24,-25,138,-55)],'f1bc6e',1,2)
        for i in range(6):
            ov(c,i*29-73,-22,9,9,'182f30',1,4.2)
            ln(c,i*29-76,-19,i*29-72,-35,'372e25',2)
def bay(c):
    r=random.Random(38)
    sky(c,1420,470,85,'437a89','fffde0','ffbc78',717)
    for a,w,y,h in [(137,278,624,77),(885,201,623,85),(1720,310,631,58),(2180,137,633,49)]:
        pts=[(a-w,y)]
        for i in range(100):
            x=i*.02-1
            pts.append((a+x*w,y-h*(1-x*x)*(.95+.1*sin(i*.27)+.19*cos(i*.12)+.04*r.random())))
        poly(c,pts+[(a+w,y)],'627d7d',.61)
    box(c,0,613,2600,590,grad(0,610,0,1200,'eed5a0','98b8a4','486e71','2e5960'))
    for i in range(3600):
        x=r.random()*2450;y=r.uniform(620,1131)
        ln(c,x,y,x+r.uniform(6,90),y-r.uniform(-1.5,1.5),r.choice(['1f4d4e','ffe9a8','ffb836']),1+(y-610)*.004,r.uniform(.12,.37))
    box(c,0,0,2500,1200,gl(1420,502,1050,('fff7c8',.55),('ffd78f',.16),('ffea93',0)))
    for i in range(1120):
        y=r.uniform(615,1156);x=r.gauss(1420,63+.35*(y-615))
        ln(c,x,y,x+r.uniform(1,52),y,'fffcb3',1+r.random()*5,r.uniform(.12,.88))
    # Old stone breakwater shore.
    poly(c,[(0,698),(491,754),(110,909),(0,910)],'50554a')
    for j in range(24):
        x=15+j*19;y=702+j*2.1
        ov(c,x,y,26,r.uniform(9,22),interp('6e5e40','483b30',r.random()))
    for x in [77,373,415]:
        ln(c,x,704+x*.1,x-8,603+x*.1,'413932',10)
    for x,y,s in [(684,679,.45),(1875,653,.27),(2058,663,.34),(129,876,1.44),(2000,831,1.2)]:
        moored(c,x,y,s,-r.random()*1.5)
    box(c,0,608,2290,67,grad(0,615,0,670,('ffdda2',.23),('ffdda2',0)))
def cord(c,x,y,X,Y,D,r,bright=False):
    dx=X-x;dy=Y-y
    rot=math.degrees(math.atan2(dy,dx));length=math.hypot(dx,dy)
    with at(c,x,y,1,rot):
        ln(c,0,0,length,0,'352b23',D)
        ln(c,0,-D*.23,length,-D*.23,'c19766' if bright else '8c6141',D*.36)
        for i in range(int(length/(D*.63))):
            a=i*D*.63
            cur(c,[(a,-D*.46),(a+D*.56,0,a+D*.46,.44*D)],'3e2a1a',.78,D*.1)
            ln(c,a+D*.12,-D*.42,a+D*.34,-D*.12,'ffd789',D*.10,.62)
            if i%3==0:
                cur(c,[(a,-D*.13),(a+D*.8,-D*r.uniform(.35,1.31),a+2*D,-.3*D)],'f8bc72',.68,1.05)
def diamond(r,i,j):
    return (i*310+(j%2)*155+13*cos(3*i+5*j),j*122+11*sin(1.16*i+j*1.42))
def mesh(c):
    r=random.Random(21)
    for j in range(-1,16):
        for i in range(-1,12):
            x,y=diamond(r,i,j)
            for k in [j%2-1,j%2]:
                X,Y=diamond(r,i+k,j+1)
                cord(c,x,y,X,Y,r.uniform(6.5,12.2),r,k==0)
            for m in range(3):cord(c,x-3+m*5,y-9,x-8+m*5,y+10,9,r)
    # A repaired knot, its loose strands, and a hand-painted cork float.
    x,y=diamond(r,4,7)
    for i in range(6):
        cur(c,[(x,y),(x-28,y+55,x+r.uniform(16,52),y+90,x-8+i*7,y+187+i*4)],'b17649' if i%2 else '43281b',1,4)
    for j in range(7):
        cord(c,x-26,y-12+j*5,x+21,y-11+j*4,6.5,r,True)
    with at(c,x+117,y-84,1,-32):
        ov(c,6,6,130,66,'362218')
        ov(c,0,0,123,63,gl(51,-48,162,'ffac5e','db4e30','932b21','551c17'))
        for i in range(1600):
            u=r.uniform(-120,120);v=r.uniform(-62,62)
            if (u/121)**2+(v/62)**2<.95:
                ov(c,u,v,r.uniform(1,4),r.uniform(.2,1),'ffe9aa' if i%3 else '371713',r.uniform(.05,.23))
        ov(c,38,-47,39,6,'fff9cc',.53,0,3)
        for i in [-1,1]:
            cur(c,[(i*36,-61),(i*14,0,i*41,60)],'f3be78',.79,8)
        for j in [-1,1]:
            for m in range(3):cord(c,j*(103+m*5),-28,j*(112+m*3),28,8,r)
def net(c,t):
    # The knot enters very close. Focus racks onto the boats and the horizon.
    a=sm((t-.15)/.56);r=random.Random(810)
    sea=cache(bay,2450,1200,1.5)
    put(c,sea,-136-90*t,-40,1/1.5,12*(1-a))
    with at(c,-136-90*t,-40):
        for i in range(211):
            x=r.gauss(1430,156);y=r.uniform(675,1190)
            w=r.uniform(1,19)
            ln(c,x,y,x+w,y,'ffffd9',r.uniform(2,5),a*(.42+.4*sin(16*t+i)))
        with at(c,0,0,1):
            moored(c,943+144*t,812+4*sin(9*t),1.25+.03*t,-1+1.7*cos(8*t))
        for i in range(7):
            with at(c,700+i*59+245*t,523-20*i+33*sin(i)+12*sin(t*3+i),.66+i*.10):
                d=10*sin(19*t+i)
                cur(c,[(-20,d-8),(-6,d-7,0,0),(7,d-10,21,d-9)],'624e3d',.78*a,2)
    fg=cache(mesh,3190,1700,1.25)
    b=sm((t-.25)/.76)
    with at(c,766-b*1030-244*t,591+52*sin(t*pi*2.2)+411*b,1.34+.18*t+sin(7*t)*.03,-7+3*sin(6*t)-11*b):
        put(c,fg,-1400,-863,.8,2.8*a)
    x0=1200-6000*t
    if x0>-150:box(c,x0-136,-219,240,1610,grad(x0-180,0,x0+160,0,'193739','2e372f','684a2e'),1,0,10)
    box(c,0,0,1920,1080,gl(1322,432,720,('fff7c1',.12),('ffd396',.06),('ffeab1',0)))
def snaking(r,p0,p1,width,depth):
    if not depth:return [p0,p1]
    x0,y0=p0;x1,y1=p1
    x=(x1+x0)*.5+r.uniform(-1,1)*width
    y=(y1+y0)*.5+r.uniform(-.5,.5)*width
    return snaking(r,p0,(x,y),width*.50,depth-1)[:-1]+snaking(r,(x,y),p1,width*.50,depth-1)
def mudflat(c):
    r=random.Random(417)
    # Atmospheric perspective tints the most distant salt flats.
    sky(c,1634,91,64,'95b1ac','fff9da','ffc678',350)
    box(c,0,227,2900,1077,grad(0,220,0,1300,'fce3ae','a3b8af','537e80','2a555c'))
    for j in range(11200):
        x=r.uniform(-5,2700);y=r.uniform(218,1216)
        z=(y-185)*.002
        ln(c,x,y,x+r.uniform(5,75)*(.6+z),y+sin(x*.002)*z,'fffbc3' if j%2 else '143d42',r.uniform(.51,1.6),r.uniform(.02,.2))
    for i in range(1900):
        y=r.uniform(217,1110);x=r.gauss(1628,42+(y-206)*.42)
        ln(c,x,y,x+r.uniform(1,32),y,'fffac6',r.uniform(.8,3.3),r.uniform(.05,.84))
    # Branched estuary contours. The elongated shapes hint at the near-to-far
    # compression of the nearly horizontal plain below an aerial camera.
    def sandbar(x,y,w,h,rot,cl):
        with at(c,x,y,1,rot):
            major=r.uniform(.04,.23)
            pts=[]
            for j in range(190):
                a=2*pi*j/190;v=sin(a)*h
                m=(1-.13*cos(a*3)+.091*sin(8*a)+.033*cos(12*a))
                pts.append((cos(a)*w+r.uniform(-4,4),v*m+sin(3*cos(a))*h*major))
            base=interp(cl,'ffc17d',.29)
            for scale,b in [(1.065,'bbad87'),(1.014,'806f51'),(1,cl)]:
                poly(c,[(x0*scale,y0*scale) for x0,y0 in pts],b,.97)
            for i in range(200):
                a=r.uniform(0,6.28);k=sqrt(r.random())*.88
                xx=w*k*cos(a);yy=h*k*sin(a)*.8
                ln(c,xx,yy,xx+r.uniform(.01,.15)*w,yy+h*.02,base,h*.032,.48)
    for i in range(13):
        sandbar(r.uniform(-60,2540),r.uniform(256,408),r.uniform(103,487),r.uniform(4,23),r.uniform(-3,5),'958154')
    sandbar(577,477,615,63,-3,'8d8259')
    sandbar(2038,549,633,92,-9,'8c754e')
    sandbar(1243,672,406,74,-24,'766b47')
    sandbar(1911,930,678,178,-8,'a58650')
    sandbar(1761,1127,531,81,-23,'856a3b')
    sandbar(423,859,538,120,-21,'96703b')
    sandbar(179,1190,865,166,-13,'625934')
    # Channels erode the upstream edges and split into tributaries.
    def channel(x,y,a,b,w,depth):
        pts=snaking(r,(x,y),(a,b),math.hypot(x-a,y-b)*.127,5)
        for m,cl in [(1.34,'ccb27a'),(1,'739490')]:
            for j in range(len(pts)-1):
                d=w*(1-j/(len(pts)-1))
                ln(c,*pts[j],*pts[j+1],cl,d*m,.99)
        if depth>0:
            for k in [7,19,24]:
                xx,yy=pts[k];dx=a-x;dy=b-y
                s=r.choice([-.41,.24])
                channel(xx,yy,xx+.25*dx+dy*s,yy+.24*dy-dx*.35*s,w*.34,depth-1)
    channel(1130,644,1314,681,13,2)
    channel(1273,905,1970,946,27,2)
    channel(699,877,321,839,16,2)
    channel(653,1010,303,1172,26,2)
    channel(757,436,301,469,13,2)
    # Fine grass along the flats.
    for j in range(10560):
        x=r.uniform(-30,2710);y=r.uniform(230,1270)
        if y<410 or (x<740 and y>1130) or (1420<x<2430 and abs(y-(942-.15*(x-1800)))<104) or (x<713 and abs(y-(881-.35*(x-370)))<91):
            h=1+7*r.uniform(.1,.94)*(y/1080)**2
            ln(c,x,y,x+3,y-h,r.choice(['fad082','d99546','795328','534931']),1.6,r.uniform(.15,.47))
    box(c,0,208,2670,618,grad(0,208,0,826,('ffdfb2',.87),('f4ce8f',.36),('ffd472',0)))
    box(c,0,0,2650,1200,gl(1628,229,993,('fff8d2',.62),('fff2c5',.23),('ffac4c',0)))
def gull(c,x,y,s,p,bank,t,shadow=False):
    # Each bird has a near and a far wing. Lateral foreshortening and
    # upper/lower surface contrast vary while banking through the sunlight.
    b=sin(bank);co=cos(bank)
    body=interp('385050','fff5d0',t)
    cl='193238' if shadow else body
    with at(c,x,y,s,-7+5*sin(p*.34)):
        for j in [-1,1]:
            wave=sin(p)
            Y=(b*j-.13*co)*18*wave+j*29*co
            X=-6+12*wave*co+12*j*b
            tipY=(b*j-.13*co)*23*sin(p-.47)+j*54*co
            tipX=-25+14*cos(p-.53)*co+j*26*b
            tone=interp(body,'fff5d4',.16*j*wave) if not shadow else cl
            cur(c,[(7,0),(10+X,Y*.88,X,Y),(X-1,Y*1.25,tipX,tipY),
                  (X-14,Y*.87,-6,3)],tone,.17 if shadow else 1)
        ov(c,2,0,17,3.7,cl,.18 if shadow else 1)
        poly(c,[(-7,0),(-23,-5),(-20,3)],cl)
        poly(c,[(13,-1),(26,0),(14,2)],cl)
def tidal(c,t):
    bg=cache(mudflat,2630,1300,1.5)
    put(c,bg,-451+341*t,-32-33*t,1/1.5)
    r=random.Random(831)
    # Three sinuous flight formations, interleaved in depth.
    for layer,count in [(0,94),(1,130),(2,57)]:
        for i in range(count):
            u=(i+r.random()*.92)/count; z=r.random()
            x=(u-.52)*2010+1200+mix(-365,479,t)+z*36-310*(1-sm(t/.45))
            y=370+layer*176+sin(u*8+layer*.88-t*2.6)*(69+layer*34)+r.gauss(0,31+layer*14)-61*t
            y+=22*sin(u*22+4*t)
            s=(.2+.15*layer)*(.78+.3*z)
            p=2*pi*t*r.uniform(7,10)+r.random()*6
            bank=sm((t-.174-.43*u-.019*layer+r.uniform(-.038,.03))/.16)
            if i%17==0: bank=sm((t-.27-.41*u)/.19)
            a=bank*.82*cos(4.42*t+u*8+layer)+.23*sin(i+t*6.28)
            if not -60<x<2025:continue
            if layer>0:gull(c,x-39,y+54,s,p,a,bank,True)
            gull(c,x,y,s,p,a,bank)
    for j in range(6):
        u=2520*t-1600+j*193
        if -220<u<2200:
            gull(c,u,787+sin(j*3.7)*79-210*t,1.6+.33*sin(j),t*49+j,.57+.48*sin(t*18+j),sm((t-.35)/.19))

def draw(c,n,t):
    (river,zhujia,tianma,puppet,wetlands,net,tidal)[n-6](c,t)
