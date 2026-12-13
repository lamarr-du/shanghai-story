from city import *
teal='1f625d'
def wheel(c,x,y,turn,tint):
    place(c,x,y,1,turn)
    for r,col,w in [(117,'101a26',14),(122,'27313a',3),(111,'b8b499',3),(108,'30444b',4),(106,'d6c4a7',1.6)]:
        dot(c,0,0,r,col,1,w)
    for j in range(32):
        a=tau*j/32
        line(c,8*sin(a+.92*(-1)**j),8*cos(a+.92*(-1)**j),108*sin(a),108*cos(a),tint,1.15,.96)
        line(c,121*sin(a),121*cos(a),124*sin(a+.012),124*cos(a+.012),'3f4848',1,.8)
    line(c,0,96,0,107,'1a2631',2)
    for r,col in [(11,'0c1622'),(8,'e3d5b2'),(5,'354353')]:dot(c,0,0,r,col)
    c.restore()
def tube(c,x,y,u,v,r,col,rim='d8c590'):
    line(c,x,y,u,v,'0f2031',r+3);line(c,x,y,u,v,col,r);line(c,x,y-r*.31,u,v-r*.31,rim,1.3,.8)
def cycle(c,x,y,s,dist,phase=0,rider=False,alt=False,coast=0,walk=False):
    place(c,x,y,s)
    col='923f39' if alt else teal
    angle=dist/124*180/pi
    oval(c,0,124,345,8,'041121',.58)
    if walk:
        def step(off):
            u=(dist/466+off)%1
            a=ease((u-.49)/.51)
            toe=112-(min(.49,u)*466)+a*228.34
            yy=106-35*sin(a*pi)
            k=-90+toe
            sock='2b3940' if off else '132133'
            knee=(-69+toe*.52+44*sin(a*pi),-47)
            line(c,-116,-183,*knee,sock,63)
            line(c,*knee,k,yy-7,sock,36)
            line(c,*knee,k+16,yy-15,'736360',1.5)
            place(c,k,yy,1,8*sin(pi*a))
            path(c,'M-20 -11 L13 -10 Q20 -1 48 2 Q58 6 56 15 L-20 16Z','593737')
            line(c,-19,16,55,16,'be8c60',4);c.restore()
        step(.5);step(0)
        bob=sin(dist/466*4*pi)*5
        path(c,'M-168 -447 Q-125 -490 -72 -448 L-33 -392 L-49 -178 Q-115 -169 -185 -180Z',grad(-177,-320,-45,-335,'586378','d3bca6'))
        line(c,-89,-398,1,-284+bob,'a1a6a4',51)
        line(c,1,-284+bob,73,-241,'cec4b6',39)
        line(c,-70,-398,15,-297+bob,'fae1b7',3)
        line(c,15,-297+bob,81,-258,'fff0c8',3)
    def leg(f,far):
        a=phase+f*pi
        ankle=(-32+57*cos(a),-1+57*sin(a))
        if far and coast>0:
            ankle=(mix(ankle[0],-95,coast),mix(ankle[1],106,coast))
        hip=(-76,-209)
        dx,dy=ankle[0]-hip[0],ankle[1]-hip[1]
        d=math.hypot(dx,dy);k=sqrt(max(0,141**2-d*d*.25))
        knee=(hip[0]+dx*.5+dy*k/d,hip[1]+dy*.5-dx*k/d)
        shade='0d1726' if far else '222d3d'
        line(c,*hip,*knee,shade,47);line(c,*knee,*ankle,shade,34)
        if not far:line(c,knee[0]+15,knee[1],ankle[0]+15,ankle[1],'aa8972',1.7)
        place(c,*ankle,1,10*sin(a))
        path(c,'M-16 -11 Q0 -5 17 -10 L43 1 Q49 4 45 12 L-18 12Z','58372d')
        line(c,-17,12,45,12,'d7ad7f',4)
        line(c,-8,16,32,16,dark,8);c.restore()
    if rider:leg(1,True)
    for wx in (-196,196):
        wheel(c,wx,0,angle,'91988e')
        path(c,f'M{wx-122} -50 Q{wx-78} -165 {wx+47} -123 Q{wx+94} -107 {wx+119} -59',dark,1,10)
        path(c,f'M{wx-122} -50 Q{wx-78} -165 {wx+47} -123 Q{wx+94} -107 {wx+119} -59','d9b383',1,2)
    for e in [(-196,0,-71,-173),(-196,0,-19,15),(-19,15,-76,-195),(-19,15,153,-121),(-70,-159,140,-160),(196,0,135,-182)]:
        tube(c,*e,9,col)
    tube(c,135,-182,120,-235,9,'788885')
    tube(c,120,-235,81,-229,8,'3f555b')
    line(c,81,-229,107,-233,'523937',14)
    path(c,'M91 -229 Q206 -200 149 -137','1d2431',1,2)
    path(c,'M-122 -211 Q-120 -222 -87 -217 L-41 -207 Q-31 -199 -48 -197 L-103 -194 Q-122 -193 -122 -211','301f26')
    line(c,-113,-214,-51,-205,'ac7557',4)
    dot(c,124,-248,10,rad(122,-253,14,white,'b09676',navy))
    dot(c,157,-177,13,'283334');dot(c,166,-177,8,white);halo(c,172,-177,39,'ffe2a0',.4)
    line(c,-196,-14,-19,-16,navy,4);line(c,-196,14,-19,45,navy,4)
    dot(c,-19,15,31,'213038');dot(c,-19,15,29,'c9a979',.77,2)
    line(c,-19,15,-19+57*cos(phase),15+57*sin(phase),'bdab8e',7)
    if walk:
        path(c,'M72 -258 L96 -249 Q119 -249 120 -236 L117 -224 Q109 -212 90 -214 L77 -223 L60 -227 Z',grad(75,-260,79,-210,'f5ba78','99533f'))
        for q in range(3):line(c,95+7*q,-231,97+7*q,-217,'824334',1.3)
        line(c,-19,15,-19-57*cos(phase),15-57*sin(phase),'858780',6)
        for j in [-1,1]:line(c,-19+j*57*cos(phase)-17,15+j*57*sin(phase),-19+j*57*cos(phase)+17,15+j*57*sin(phase),navy,7)
    if rider:
        leg(0,False)
        shirt='ba5943' if alt else 'bfc3ba'
        path(c,'M-110 -210 Q-126 -261 -86 -336 Q-59 -383 -11 -355 Q6 -341 -16 -299 L-36 -213 Q-68 -203 -110 -210',grad(-94,-330,-39,-213,shirt,'793b3c' if alt else '657b83'))
        path(c,'M-105 -231 Q-87 -252 -80 -273 L-87 -217','152839',.45)
        line(c,-35,-354,-28,-381,'a47155',34)
        oval(c,-20,-402,39,48,'bf8561')
        poly(c,[(14,-407),(27,-391),(13,-390)],'bf8561')
        path(c,'M-46 -358 Q-93 -442 -27 -458 Q17 -461 26 -422 L-3 -415 L-17 -396 Q-34 -415 -34 -389 L-30 -364 Z','111a29')
        path(c,'M-68 -390 Q-85 -451 -26 -456 Q5 -456 24 -423','eeaa63',.68,3)
        if not alt:
            dot(c,-70,-424,21,'0b192c')
            path(c,'M-60 -359 Q-112 -346 -163 -365 Q-148 -335 -70 -335 Z','af4438')
        line(c,-8,-400,14,-403,navy,5)
        line(c,-33,-337,3,-264,shirt,35);line(c,3,-264,82,-236,shirt,29)
        line(c,-16,-340,16,-275,'eac495',2)
        line(c,72,-237,89,-232,'c58961',18)
    c.restore()
def bell_bg(c,t):
    rect(c,0,0,1920,1080,grad(0,0,0,1080,'142442','5d5264','203452','091629'))
    rng=random.Random(731)
    for i in range(165):
        x=rng.random()*2090-80+26*t
        y=rng.gauss(430,154)+4*sin(t*5+i)
        v=rng.uniform(5,51)
        col=rng.choice(['ffb159','ffc583','ffdd9e','8cb5db','ff9b64'])
        dot(c,x,y,v,col,.22+.06*sin(6*t+i));dot(c,x,y,v,col,.29,2)
        if i%5==1:halo(c,x,y,v*4,col,.38)
@lru_cache(1)
def enamel():
    import cv2
    surface=skia.Surface(4080,1800)
    c=surface.getCanvas();c.scale(2,2);c.translate(60,0)
    heavens(c,3);strip(c,'west',566,1.45,0,True)
    img=np.asarray(surface.makeImageSnapshot())
    # Curved chrome cap: height field normal reflected towards panoramic bank
    y,x=np.mgrid[-1:1:1960j,-1:1:2744j].astype('f')
    rr=x*x+y*y
    k=1/np.sqrt(np.maximum(.09,1.20-rr))
    u=2010+2100*x*k
    v=865+1550*(y+.14+.35*x*x)*k
    reflection=cv2.remap(img,u,v,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    return skia.Image.fromarray(reflection,colorType=skia.ColorType.kBGRA_8888_ColorType)
def bell(c,t,early=False):
    bell_bg(c,t)
    f=ease((t-.11)/.8)
    place(c,960-52*t,573+65*t, (3.37-.48*t if early else 1.47-.63*f),-6+4*t)
    metal=grad(-400,-31,392,-26,'222838','ffa65b','fff3cc','687081','111729','465877','ffcf90','ffeda9','233851')
    path(c,'M-146 278 L-126 555 Q-115 634 -820 516 L-1170 451 L-1203 283 Q-673 366 -280 368 L-286 276 Z',grad(0,289,0,547,'b49b69','2a7770','1c4444','081f28'))
    path(c,'M-39 377 Q774 546 1092 261','0a1126',1,173)
    path(c,'M-39 377 Q774 546 1092 261',grad(0,315,0,594,'7b9389','264e4d','081f23'),1,135)
    line(c,668,417,1200,302,'351c1c',163)
    for j in range(17):line(c,650+23*j,343-j*5,698+j*23,487-j*5,'8e5f46',5)
    path(c,'M249 224 L467 270 L584 445','0a101f',1,48)
    line(c,469,271,558,403,'bfab92',7)
    oval(c,0,100,414,282,'040c1c')
    oval(c,0,79,414,274,metal)
    oval(c,0,45,408,283,navy)
    oval(c,0,19,409,278,metal)
    cap=skia.Path.Oval(skia.Rect.MakeLTRB(-402,-281,402,281))
    gate(c,cap)
    c.drawImageRect(enamel(),R(-428+19*t,-293+9*t,842,593),sample)
    oval(c,0,0,410,294,grad(0,-281,0,277,'d5dfed',alpha('162646',.14),alpha('f6b476',0),alpha('0e1c2e',.51),'c38d59'))
    for q in [1,-1]:
        path(c,f'M{q*376} 165 Q{q*438} -12 {q*290} -202 Q{q*365} -105 {q*365} 115Z','ffdfb1',.62)
    for i in range(42):
        oval(c,0,0,399-i*.89,279-i*.72,'fffded',.14 if i%2==0 else .05,.61)
    path(c,'M144 98 Q180 152 238 145 Q187 160 144 98','ffefc9',.89)
    path(c,'M151 109 Q185 164 250 146','361b19',.7,1.6)
    c.restore()
    path(c,'M-374 -110 Q-314 -248 -86 -274','fff1cb',.76,5)
    halo(c,-306,-181,117,'ffd991',.54)
    # sleeve sweeps past lens, then settles on the right grip
    hand=ease((t-.60)/.34)
    if hand:
        place(c,1200-550*hand,831-495*hand,1,-4)
        path(c,'M258 -67 Q200 -172 96 -140 Q42 -133 25 -81 L-78 -54 Q-144 -42 -118 -5 Q-102 17 -44 10 L12 19 Q62 125 195 85 L349 36Z',grad(0,-140,0,78,'e5a974','b36b43','693844'))
        path(c,'M156 -138 L216 147 L1438 481 L1410 -135Z',grad(286,-141,247,298,'bdb3a4','6e7c85','263752'))
        line(c,190,-125,245,152,'ffcc92',7,.6)
        c.restore()
    c.restore()
    if early:
        k=ease((t-.68)/.265)
        if k>0:
            x=1940-2330*k
            poly(c,[(x,1100),(x+316,-40),(2222,-44),(2191,1166)],grad(x,0,x+620,0,'3d4754','0c1727','070f1b'))

