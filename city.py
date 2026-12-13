from ink import *
from math import sin,cos,pi,tau,exp,sqrt
R=skia.Rect.MakeXYWH
sample=skia.SamplingOptions(skia.FilterMode.kLinear)
navy='0c1b32'; dark='08192b';white='fff1cc'; amber='ffb158'
def lamp(c,x,y,r=3,col='ffcc70',power=.8):
    halo(c,x,y,r*6,col,.45*power);dot(c,x,y,r,col,power);dot(c,x,y,r*.48,'fffce4',power)
@lru_cache(5)
def sky(phase=0):
    # blue hour, dusk, dawn, deep night
    im=skia.Surface(3840,2160);c=im.getCanvas();c.scale(2,2)
    pal=[('111c42','344e83','b37c8b','ffc792'),('334869','9094a8','f8ac7d','fff2b8'),('548a9a','a7c8ca','f8e3b4','ffebbf'),('050f25','122952','344879','955d7a')][phase]
    rect(c,0,0,1920,1080,grad(0,0,40,870,*pal))
    halo(c,410,720,820,['ff9883','ffab5e','ffffcb','e68087'][phase],.52)
    rng=random.Random(689)
    if phase in (0,3):
        for _ in range(590):
            x=rng.random()*1920;y=rng.random()*600
            dot(c,x,y,rng.uniform(.25,1.35),'fffcea',rng.uniform(.15,.9)*(1-y/680))
    if phase==1:halo(c,450,656,318,'ffe27a',.74);dot(c,450,656,54,'fff4cd')
    # Slender cirrus painted from many tapering translucent strokes
    for i in range(45):
        x=rng.uniform(-140,2120); y=rng.uniform(115,758); r=rng.uniform(32,420)
        h=rng.uniform(4,21);sl=rng.uniform(-.13,-.018)
        for k in range(24):
            u=rng.uniform(-1,1);v=rng.gauss(0,.45)
            l=r*rng.uniform(.2,1.15);b=y+v*h+sl*u*r
            a=x+u*r*.6;d=h*rng.random()*.45
            col=white if phase==2 or v>.14 else 'd48887' if phase!=3 else '576997'
            poly(c,[(a-l,b-l*sl),(a-l*.19,b-d-l*.19*sl),(a+l,b+l*sl),(a,b+d)],col,.012 if phase in (0,3) else .033)
    return im.makeImageSnapshot()
def heavens(c,phase=0,t=.5):
    c.drawImageRect(sky(phase),R(-90+70*t,-22,2040,1150),sample)
def mini(c,x,y,b,h,rng,fog=0):
    # block with sunlit cornice, shadow return and varied curtain wall
    top=y-h;side=b*rng.uniform(.17,.44)
    col=rng.choice(['324569','35415c','424763','273956','223b57','213250'])
    light=rng.choice(['ffc77d','a7ddff','ffca91','fcbb81','83c2ec'])
    poly(c,[(x,top+6),(x+side,top),(x+b,top+4),(x+b,y+1),(x,y+1)],grad(x,top,x,y,col,navy))
    rect(c,x,top+6,side,h-6,grad(x,top,x,y,'9b727e','505476','242f48'),.74)
    line(c,x+side,top,x+side,y,light,1.3,.5)
    if rng.random()>.52:
        rect(c,x+b*.18,top-7,b*.46,10,col)
        line(c,x+b*.2,top-8,x+b*.64,top-8,light,1.8,.85)
        if rng.random()>.55:line(c,x+b*.53,top,x+b*.53,top-21,col,2);dot(c,x+b*.53,top-21,1.6,'fc7256')
    if rng.random()<.64:
        for j in range(2,8):line(c,x+j*b/8,top+6,x+j*b/8,y,'081a30',.8,.55)
    for i in range(int((h-12)/8)):
        yy=top+10+i*8
        if rng.random()>.3:
            rect(c,x+2,yy,b-4,2.2,light,rng.uniform(.12,.48))
        for j in range(0,int(b/6)):
            if rng.random()>.6: rect(c,x+1+j*6,yy,3.4,2.6,light,rng.uniform(.22,1))
    if rng.random()>.57:line(c,x+b-4,top+6,x+b-4,y,light,1.8,.72)
def pearl(c,x,y,H=680):
    place(c,x,y,H/680)
    for offset in [-26,26,0]:
        dx=offset*.71
        line(c,offset,4,dx,-456,'141c39',19);line(c,offset-5,0,dx-5,-456,'b7a1b2',4)
        line(c,offset+5,0,dx+5,-456,'ff866a',1.8)
        line(c,offset,0,dx,-456,'537ab4',4.2)
    for q in (1,-1):
        line(c,q*86,0,q*23,-142,navy,17);line(c,q*86-5,0,q*23-5,-142,'ffd48d',3)
    for Y in (-246,-300,-354):
        for i in [-21,0,21]:dot(c,i,Y,10,rad(i-4,Y-5,15,white,'a9678b',navy))
    for h,r in [(201,14),(154,10),(85,6),(22,3)]:
        rect(c,-r,-473-h,r*2,h,grad(-r,0,r,0,'e56569','fff7c7','a24561','311d3e'))
    for i in range(21):line(c,-5,-565-i*5,5,-565-i*5,'ffd8b3',1.3)
    for Y,r in [(-151,69),(-466,57),(-556,20)]:
        halo(c,0,Y,r*2.2,'ff456c',.46)
        dot(c,0,Y,r,rad(-r*.47,Y-r*.5,r*1.55,'ffc798','d54c6c','9f284f','392445'))
        c.save();c.clipPath(skia.Path.Circle(0,Y,r))
        for j in range(-7,8):
            oval(c,0,Y-r*j*.136,r*(1-.004*j*j),r*.12,'ffa296',.55,1)
            a=pi*j/14
            path(c,f'M0 {Y-r} Q{2*r*sin(a)} {Y} 0 {Y+r}','4d254e',.7,1.3)
        for j in range(-2,3):
            yy=Y+j*r*.22
            rect(c,-r,yy-r*.042,2*r,r*.084,'241f3f',.9)
            for k in range(-10,11):rect(c,k*r*.11,yy-r*.024,r*.062,r*.045,'fff4c0',.9)
        c.restore();dot(c,0,Y,r,white,.75,1.7);lamp(c,-r*.8,Y-r*.54,3)
    lamp(c,0,-677,3.7,'ff6756');c.restore()
def skyscrapers(c,base=826,full=True):
    # world financial center
    place(c,1396,base)
    sil='M-92 0 L-52 -574 L67 -562 L98 0 Z M-32 -549 L-24 -483 L33 -480 L47 -542 Z'
    gate(c,sil)
    rect(c,-120,-580,240,590,grad(-95,0,98,0,'142748','28578a','659ac3','334875','172746'))
    for j in range(94):
        y=-j*6
        line(c,-97,y,97,y+5,'91e3ff',1.6,.39+.3*sin(j*.76))
    poly(c,[(65,-570),(-61,-14),(99,2)],'162440',.78)
    for i in range(34):
        x=i*5-84
        line(c,x,0,x*.76,-573,'15365f',1.3,.8)
    line(c,67,-562,-66,0,'89e9ff',3,.96)
    c.restore();path(c,sil,'81d6ff',.95,3);lamp(c,66,-562,3);c.restore()
    # Jin Mao telescoping crown
    place(c,1068,base)
    y=0
    for j in range(12):
        b=76*(1-j/14)**.68;h=66-j*4.64
        rect(c,-b,y-h,b*2,h+1,grad(-b,0,b,0,'936476','efa770','54425d','182545','694556'))
        for k in range(-6,7):
            x=b*k/7
            rect(c,x,y-h,b*.075,h,'202344',.88)
            for m in range(int(h/6)):line(c,x,y-4-m*6,x+b*.06,y-4-m*6,'ffe09f',1,.66+.28*sin(j*m+k))
        for k in [-1,-.62,0,.62,1]:
            rect(c,k*b-1.3,y-h,2.6,h,'ffcf80',.9)
        rect(c,-b-3,y-h,2*b+6,3,'ffde94')
        y-=h
    for b in [16,12,8]:
        rect(c,-b,y-10,b*2,11,amber);y-=11
    line(c,0,y,0,y-41,white,3);lamp(c,0,y-42,3.6);c.restore()
    if not full:return
    # Shanghai Tower: twisted glass ribs over an asymmetric tapered envelope
    place(c,1234,base)
    def hull(v):
        x=13*sin(v*6.1)-12*v;b=104-18*v-18*v*v
        return x-b,x+b
    def pt(u,v):
        L,H=hull(v);return (mix(L,H,u),-704*v+17*u*v-9*v*sin(pi*u))
    shape=[pt(0,k/80) for k in range(81)]+[pt(k/40,1) for k in range(41)]+[pt(1,k/80) for k in range(80,-1,-1)]
    poly(c,shape,grad(-118,0,112,0,'d08480','745574','122445','224372','679cc0','264374','11203b'))
    rng=random.Random(774)
    for i in range(128):
        v=i/128; L,H=hull(v)
        ribbon(c,[pt(j/8,v) for j in range(9)],'88d8ff',1,.33)
        for j in range(16):
            if rng.random()>.5:
                line(c,*pt(j/16,v),*pt((j+.8)/16,v),rng.choice(['ffe2ac','c1e5ff','91dbff']),2,rng.uniform(.15,.96))
    for j in range(-15,25):
        pts=[]
        for k in range(65):
            v=k/64;u=.5+.5*sin(j*.132-2*v+1.2)
            if cos(j*.132-2*v+1.2)>0:pts.append(pt(u,v))
        if len(pts)>1:ribbon(c,pts,'85e3ff' if j%7 else white,1.15 if j%7 else 3,.42 if j%7 else .98)
    poly(c,shape,'9bdbff',.8,2)
    ribbon(c,[pt(k/18,1) for k in range(19)],'d4faff',5)
    halo(c,23,-697,90,'7ddfff',.32);lamp(c,-76,-705,3.4);c.restore()
def flag(c,x,y,w):
    place(c,x,y,w/30)
    poly(c,[(0,0),(30,0),(30,20),(0,20)],'da3635')
    for x1,y1,r in [(5,5,3),(10,2,1),(12,4,1),(12,7,1),(10,9,1)]:
        a=math.atan2(5-y1,5-x1) if x1>6 else -pi/2
        poly(c,[(x1+cos(a+i*pi/5)*r*(.382 if i%2 else 1),y1+sin(a+i*pi/5)*r*(.382 if i%2 else 1)) for i in range(10)],'ffdb68')
    c.restore()
def clock(c,x,y,s=1):
    place(c,x,y,s)
    for b,h,yy in [(76,128,0),(60,34,128),(44,86,162),(35,24,248),(22,13,272)]:
        rect(c,-b,-yy-h,b*2,h,grad(-b,0,b,0,'5d3944','e49c59','ffc579','cd7941','643540'))
        rect(c,-b-4,-yy-h,b*2+8,5,white)
        rect(c,-b,-yy-h+6,b*2,5,'342238',.8)
        for k in range(-3,4):rect(c,k*b*.26-2,-yy-h+13,4,h-14,'523345',.8)
    for i in range(-4,5):
        for j in range(4):rect(c,i*15-3,-26-j*23,7,14,'231d31')
    dot(c,0,-203,34,'39213a');dot(c,0,-203,30,'fff5cd')
    for i in range(12):line(c,sin(i*pi/6)*23,-203+cos(i*pi/6)*23,sin(i*pi/6)*28,-203+cos(i*pi/6)*28,navy,2.3)
    line(c,0,-203,-6,-187,navy,3.5);line(c,0,-203,-18.2,-192.5,navy,2.4)
    line(c,0,-284,0,-316,white,2);flag(c,1,-315,20)
    halo(c,-2,-203,61,'ffe599',.28);c.restore()
def bund(c):
    rng=random.Random(407)
    for x in range(-160,2240,180):
        h=rng.uniform(84,135);b=174
        rect(c,x,-h,b,h,grad(x,-h,x,0,'edab61','be7551','f3a75a','6d4050'))
        for i in range(10):
            tx=x+9+16*i
            rect(c,tx,-h+5,10,h,'512d3d')
            rect(c,tx-3,-h+6,3,h-20,'fff2b2',.89)
            for j in range(int(h/19)):rect(c,tx,-h+j*19+9,8,9,rng.choice(['f0a759','e3a063','241c2c']))
        for j in [0,5,22,h-16]:rect(c,x-2,-h+j,178,3,'ffe5a0')
    for x in (190,670,1550):
        dot(c,x,-147,47,grad(x-50,0,x+52,0,'8e5352','ffe8a7','ad6940','49293b'))
        rect(c,x-53,-152,106,74,'c8874d')
        rect(c,x-6,-204,12,13,white)
        for i in range(-4,5):rect(c,x+i*11-4,-146,6,34,'724035')
        for i in range(-5,6):
            rect(c,x+15*i-7,-96,14,90,'522e3d')
            rect(c,x+15*i-6,-96,5,90,'ffce82')
        poly(c,[(x-102,-97),(x,-125),(x+102,-97)],'ffda86')
    clock(c,941,0,1.04)
    place(c,1256,0)
    rect(c,-80,-164,160,164,grad(-80,0,80,0,'ffd98a','bc7550','86484a'))
    for i in range(-5,6):
        rect(c,14*i-5,-150,9,146,'603943')
        for j in range(7):rect(c,14*i-5,-146+j*20,8,11,'ffdb81',.8 if (i+j)%3 else .21)
    poly(c,[(-72,-164),(-23,-244),(28,-244),(72,-164)],grad(-48,-202,69,-187,'519da0','2f706f','142537'))
    rect(c,-73,-165,146,5,white);line(c,3,-245,3,-272,white,2);c.restore()
@lru_cache(4)
def shore(kind):
    im=skia.Surface(4680,1750);c=im.getCanvas();c.scale(2,2);c.translate(210,840)
    rng=random.Random(312)
    for level in range(2):
        x=-210
        while x<2270:
            b=rng.uniform(32,105);h=rng.uniform(100,315) if kind=='east' else rng.uniform(56,152)
            if level:h*=.65
            mini(c,x,0,b,h,rng)
            x+=b*.78
        rect(c,-220,-450,2410,460,grad(0,-450,0,0,alpha('b598aa',0),'d5948c'),.54 if level==0 else .25)
    if kind in ('east','side'):
        skyscrapers(c,-15,kind=='east');pearl(c,445,-5,638)
        for i in range(30):
            x=rng.uniform(-188,2050)
            mini(c,x,0,rng.uniform(36,101),rng.uniform(67,154) if 380<x<1520 else rng.uniform(80,205),rng)
        # sinuous roofs
        for x in (640,750,866):
            oval(c,x,-46,64,49,grad(x-64,0,x+60,0,'684660','ffbc87','344478',navy))
            for i in range(9):oval(c,x,-46,64-i*6,49,'ffd389',.83,1.3)
        for x in range(-200,2150,104):mini(c,x,0,109,rng.uniform(27,75),rng)
    else: bund(c)
    rect(c,-220,-34,2380,40,navy)
    for i in range(320):
        x=rng.uniform(-216,2150);dot(c,x,-32,rng.uniform(5,18),'11223a')
        lamp(c,x,rng.uniform(-32,-12),rng.uniform(.65,3),rng.choice(['ffca6b','e39f65','61c2eb']))
    for y in (-10,-7,-4):rect(c,-210,y,2340,1.6,amber)
    for j in range(80):lamp(c,j*30-202,-9,2.9)
    return im.makeImageSnapshot()
def strip(c,kind='east',y=790,s=1,dx=0,water=True,t=.5):
    shorepic=shore(kind);X=960-1170*s+dx
    c.drawImageRect(shorepic,R(X,y-840*s,2340*s,875*s),sample)
    if water:
        rect(c,-88,y,2140,1180-y,grad(0,y,0,1120,'314665','142843','08172c'))
        # scan-line displaced mirror, compact near shore and broad at camera
        rng=random.Random(287)
        k=0;pp=skia.Paint(Alphaf=.66)
        while k<1170-y:
            d=k/(1130-y)
            h=1+int(3*d)
            wave=sin(.34*k+t*19)+.55*cos(.113*k-t*14)+.4*sin(.72*k+t*26)
            sy=min(1676,max(1,1679-(k*(1.6+.43*wave)+abs(rng.gauss(0,9+39*d)))*2/s))
            shift=(2+18*d)*(rng.uniform(-.7,.7)+wave)
            c.drawImageRect(shorepic,R(0,sy,4680,3+2*d),R(X+shift,y+k,2340*s,h+.3),sample,pp)
            k+=h
        for i in range(920):
            x=rng.uniform(-100,2050);yy=rng.random();Y=y+yy*(1140-y);v=sin(t*14+i*12)
            x+=22*yy*v
            w=rng.uniform(3,24)*(1+yy)
            line(c,x,Y,x+w,Y-.8,rng.choice([navy,navy,'9eb9db',navy,'ffb588']),.6+1.6*yy,.08+.15*(v*.5+.5))
def ferry(c,x,y,s,t):
    place(c,x,y+1.8*sin(t*9),s)
    for j in range(11):
        L=-330-230*j/11
        line(c,L,3+j*2,85-j*16,2+j*1.2,'afd1dc',1.6,.44-.03*j)
    c.rotate(.65*sin(7*t))
    poly(c,[(-122,-36),(129,-36),(103,0),(-112,0)],'101e34')
    line(c,-117,-12,112,-12,'b94a44',6)
    rect(c,-104,-69,198,35,'efb168');rect(c,-60,-93,118,24,'fff2cf')
    for i in range(14):rect(c,-100+i*13.6,-63,10,16,navy if i%3 else white)
    for i in range(9):rect(c,-55+i*12,-90,8,13,'30465a')
    rect(c,-111,-71,213,5,'f4eacc')
    line(c,20,-96,20,-123,white,2);lamp(c,20,-124,2,'ff6756')
    line(c,-114,-36,119,-36,white,3);lamp(c,102,-35,5)
    path(c,'M94 -1 Q115 -9 131 -2 L106 3 -41 4 Z','d1e0d5',.64)
    c.restore()

