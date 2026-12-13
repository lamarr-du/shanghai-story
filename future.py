from city import *
def car(c,x,y,a,warm=False,k=1):
    place(c,x,y,k,a)
    light='ff724c' if warm else 'c8e5ff'
    for d in [-2.6,2.6]:
        line(c,-37,d,6,d,grad(-37,0,7,0,alpha(light,0),light),1.8,.87)
        dot(c,7,d,1.7,light)
    rect(c,-8,-3.8,15,7.6,'78879e' if not warm else 'c6875f')
    rect(c,-1,-3.8,5,7.6,'13243e')
    halo(c,7,0,16,light,.64)
    c.restore()
@lru_cache(1)
def neighbourhood():
    surface=skia.Surface(4480,2840);c=surface.getCanvas();c.scale(2,2)
    rect(c,0,0,2240,1420,'091827')
    r=random.Random(350)
    for j in range(8):
        for k in range(14):
            x=168*k+6;y=191*j+5
            rect(c,x,y,147,158,'263546')
            for i in range(14):
                X=x+r.uniform(0,91);Y=y+r.uniform(0,113);W=r.uniform(18,52);H=r.uniform(15,43)
                rect(c,X+8,Y+9,W,H,'091524')
                rect(c,X,Y,W,H,grad(X,Y,X+W,Y+H,'3c4651','132738'))
                rect(c,X+W*.27,Y+5,W*.6,8,'27334a')
                for b in range(int(H/6)):rect(c,X+1,Y+5*b+1,2,3,r.choice(['feb767','152340','e39e54']))
            for u in range(5):
                lamp(c,x+u*31,y+164,1.9)
                lamp(c,x+151,y+u*33,1.6,'ffc367')
    return surface.makeImageSnapshot()
def spiral(c,t):
    f=.55*t+.45*ease(t)
    zoom(c,1.63-.68*f,947,527,124*(1-f),76*(1-f))
    c.drawImageRect(neighbourhood(),R(-160,-170,2240,1420),sample)
    rng=random.Random(156)
    for j in range(6):
        for i in range(16):
            x=((i+2*rng.random())*157+t*241)%2300-161;y=189*j+4
            car(c,x,y,0,i%3,.54)
    oval(c,930,596,577,453,rad(945,458,572,'1a4548','112d32','0b2030'))
    for i in range(460):
        a=i*2.4;r=562*sqrt(rng.random())
        x=925+r*cos(a);y=590+.77*r*sin(a)
        dot(c,x,y,rng.uniform(7,25),rng.choice(['143639','163338','1d4042','265052']))
        if i%8==0:lamp(c,x,y,1.55)
    # continuous climbing helical roadway, increasing altitude with each turn
    def road(a,d=0):
        r=514-17*a+d
        return 932+r*cos(a),654+.80*r*sin(a)-a*15.7
    def highway(fn,start,end,count,w,details=True):
        def ribbon(c,points,col,w,a=1):
            p=paint(col,a,w);p.setStrokeCap(skia.Paint.kButt_Cap)
            c.drawPath(skia.Path().addPoly(points,False),p)
        pts=[fn(mix(start,end,i/count)) for i in range(count+1)]
        ribbon(c,[(x+5,y+21) for x,y in pts],'020918',w+23,.63)
        for wi,col in [(w+13,'141c31'),(w+6,'d8a15f'),(w+1,'354152'),(w-8,'29344a'),(2.3,'efb379')]:
            ribbon(c,pts,col,wi)
        for k in range(count):
            x,y=pts[k];X,Y=pts[k+1];u=math.atan2(Y-y,X-x)
            if k%2==0:
                for q in [-1,1]:
                    dx=-sin(u)*q;dy=cos(u)*q
                    line(c,x+dx*21,y+dy*21,mix(x,X,.7)+dx*21,mix(y,Y,.7)+dy*21,'f0d7ab',1,.85)
                    if k%6==0:lamp(c,x+dx*w/2,y+dy*w/2,2.65,'ffb659')
    def mainroad(a):return (140+a*1650,1196-1375*a)
    highway(mainroad,-.3,1.36,185,86)
    for j in range(53):
        a=(j*.023+rng.random()*.013+(-1 if j%2 else 1)*.17*t)%1.2
        x,y=mainroad(a);car(c,x+(j%2*2-1)*14,y+(j%2*2-1)*17,-40+(j%2)*180,j%2)
    def stretch(a):
        if a<0:return (1446-17*a,654+395*a)
        if a>4.5*pi:
            x,y=road(4.5*pi)
            return x-(a-4.5*pi)*348,y-(a-4.5*pi)*28
        return road(a)
    # split by depth so overpasses occlude the vehicles below
    for j,(start,end) in enumerate([(-2.4,1.53),(1.53,5.8),(5.8,10.5),(10.5,18.2)]):
        highway(stretch,start,end,int((end-start)*33),82)
        for i in range(244):
            sign=1 if i%2 else -1
            a=-2.6+(i*.089+sign*t*.84+rng.uniform(-.014,.014))%21.6
            if start<=a<end:
                x,y=stretch(a);X,Y=stretch(a+.01)
                u=math.atan2(Y-y,X-x)
                d=sign*(12 if i%5<3 else 30)
                car(c,x-sin(u)*d,y+cos(u)*d,math.degrees(u)+(180 if sign<0 else 0),sign>0,.92)
    c.restore()
def orbit(c,t):
    heavens(c,3,t)
    rng=random.Random(29)
    for i in range(1360):
        x=rng.uniform(0,1930);y=rng.uniform(0,1080)
        dot(c,x,y,rng.uniform(.25,1.52),'e5f7ff',.55+.37*sin(i+4*t))
    for x,y,r in [(1128,231,3.2),(979,315,2.9),(1298,581,4.7),(580,205,3.6)]:
        lamp(c,x,y,r,'eaefff');line(c,x,y-r*4,x,y+r*4,white,1,.6);line(c,x-r*4,y,x+r*4,y,white,1,.6)
    halo(c,856,534,568,'4394cb',.33)
    # Oculus on the projecting wing, viewed from under the cantilever
    u=t*.74+.26*ease(t)
    place(c,1106-415*u,515-94*u,1.11-.21*u,-18+24*u)
    c.scale(1,.87-.23*u)
    p=skia.Path();p.addRect(skia.Rect.MakeLTRB(-2700,-2400,2620,2350));p.addCircle(38,-26,513);p.setFillType(skia.PathFillType.kEvenOdd)
    path(c,p,grad(-550,0,483,100,'131e3c','7186a0','dab583','fbdb9e','b38f65','2d3450'))
    for k in range(9):dot(c,38,-26,513+k*6,'fbe1ae',.65 if k%2 else .24,1.8)
    q=skia.Path();q.addRect(skia.Rect.MakeLTRB(-2700,-2400,2620,2350));q.addCircle(0,0,564);q.setFillType(skia.PathFillType.kEvenOdd)
    path(c,q,grad(-810,-653,640,821,'aeb9c7','f6dfb6','8190aa','414863','171f38','c68a5a'))
    for j in range(178):
        a=tau*j/178
        line(c,566*cos(a),566*sin(a),1950*cos(a),1950*sin(a),'15223d',1.34,.45)
        if j%4==0:dot(c,605*cos(a),605*sin(a),4,'fff2ce')
    for j in range(17):dot(c,0,0,573+62*j,'10223c',.44,1.6)
    for r in (565,587,779):dot(c,0,0,r,'ffe6ae',.93,3)
    c.restore()
    path(c,f'M-70 {681+201*t} Q617 {1225+126*t} 2067 {634-235*t} L2067 1141 L-70 1141 Z',grad(0,720,0,1080,'b7916b','203453','101930'))
    for j in range(9):
        path(c,f'M-70 {681+201*t+15*j} Q617 {1225+126*t+15*j} 2067 {634-235*t+15*j}','fce9c4' if not j else '0b1e31',.82,5 if not j else 1.5)
    halo(c,1472-415*u,718-132*u,330,'ffbc6d',.37)
def rising(c,t):
    # y-axis cylindrical facade, angular camera orbit
    heavens(c,3,t)
    zoom(c,1.31,900,590,166*t,-82+313*t)
    strip(c,'side',849,1.01,-350+42*t,True,t)
    c.restore()
    rect(c,0,0,1920,1080,grad(0,0,0,1080,alpha('11233f',0),'183563'),.21)
    k=ease(t*.86+.09)
    def pt(a,h):
        th=a-1.52*k+.83*h
        r=(714-h*294)*(1+.081*sin(3*th+4*h))
        z=1889-r*cos(th)
        return (904+1036*k)+r*sin(th)*1424/z,190+624*k+(1-h)*2142*1530/z-551
    rng=random.Random(144)
    for j in range(68):
        # front-facing sector follows the rounded triangular tower
        b0=-1.295+2.533*j/68;b1=b0+2.533/68
        def wall(a,h):
            return pt(a+1.52*k-.83*h,h)
        edge=[wall(b0,i/18) for i in range(19)]+[wall(b1,i/18) for i in range(18,-1,-1)]
        poly(c,edge,grad(812,0,1913,503,'63425e','243459','113052','396c93','142339'))
    # continuous glass, curtain-wall floors and a traveling reflection on twisted ribs
    for row in range(95):
        h=row/95
        if wall(0,h)[1]>1340:continue
        rng=random.Random(2343+row)
        pts=[wall(-1.295+2.533*j/68,h) for j in range(69)]
        ribbon(c,pts,'88bfde',1,.74)
        for j in range(0,68):
            if rng.random()<.53:
                line(c,*pts[j],*pts[j+1],rng.choice(['eab777','99e6ff','fcd59b','51b2fb']),rng.uniform(2,6),rng.uniform(.17,.77))
    for j in range(-70,90):
        a=j*pi/66
        pts=[]
        for i in range(28):
            h=i/27
            u=a-1.52*k+.83*h
            if -1.295<=u<=1.238:pts.append(pt(a,h))
        if len(pts)>1:
            ribbon(c,pts,'0e1d32',6,.64)
            ribbon(c,pts,'c4f3ff' if j%9 else 'ffcf87',1.65 if j%9 else 5,.79)
    rim=[wall(-1.295+2.533*j/85,1) for j in range(86)]
    ribbon(c,rim,'aeebff',8)
    x,y=wall(-.67,1);halo(c,x,y,239,'76d1ff',.63);lamp(c,x,y,8,white)
def bend(y):
    return 823+241*sin((y-170)/210+1.42)-.058*(y-542)
def bank(y,d):
    return bend(y)+d*(45+.331*(y-182))
@lru_cache(1)
def airbase():
    surf=skia.Surface(4240,2460);c=surf.getCanvas();c.scale(2,2);c.translate(100,50)
    rect(c,-100,-50,2120,1230,grad(0,-40,0,277,'0e1935','374875','ae7685'))
    rect(c,-100,200,2120,980,'11243c')
    pts=[(bank(i,-1),i) for i in range(202,1181,4)]+[(bank(i,1),i) for i in range(1178,201,-4)]
    poly(c,pts,grad(0,235,0,1080,'bb8587','355582','163455','122440'))
    rng=random.Random(516)
    for i in range(4200):
        y=rng.uniform(222,1174);d=rng.choice([-1,1]);x=bank(y,d)
        q=abs(rng.gauss(0,(y-120)*.074))
        k=.13+((y-200)/864)**2
        line(c,x-d*q,y,x-d*(q+k*rng.uniform(1,44)),y+.6,rng.choice(['febd78','ffab61','fcefaa'] if d<0 else ['f5919b','62dffa','ffdf9d','81a1fd']),1.55*k,.55/(1+q*.035))
    # deep field of tower blocks and roads flanking the river
    for j in range(26):
        y=203+1.48*j*j
        for d in [-1,1]:
            x=bank(y,d)+d*(29+.12*(y-183))
            while -144<x<2077:
                b=rng.uniform(.59,1.92)*(7+j*1.88)
                h=b*rng.uniform(1.37,4.1)
                X=x-b if d==-1 else x
                fog=max(0,1-j/12)
                rect(c,X,y-h,b,h,'121f39')
                side=b*.32
                rect(c,X,y-h,side,h,rng.choice(['34435b','34314b','303951','3a4864']))
                poly(c,[(X,y-h),(X+side,y-h-b*.24),(X+b+side,y-h-b*.24),(X+b,y-h)],'4c5266')
                lamp(c,X,y-h,1.1,amber)
                for k in range(0,int(.84*h),int(3+b*.065)):
                    xx=X+rng.uniform(.08,.41)*b
                    line(c,xx,y-k-4,xx+rng.random()*.51*b,y-k-4,rng.choice(['fdd893','8ac0e9','e9b079']),rng.uniform(.6,1.9),rng.uniform(.2,.83))
                x+=(b+3+rng.uniform(0,7))*d
        if j<9:rect(c,-100,0,2120,y,grad(0,0,0,y,alpha('b77f87',0),alpha('b77f87',.127)))
    # repaint the river after distant architecture; shoreline clips buildings
    poly(c,pts,grad(0,205,0,1064,'ab7e8a','405e82','162d53','102440'))
    rng2=random.Random(490)
    for j in range(10700):
        y=rng2.uniform(219,1179)
        d=rng2.choice([-1,1])
        x=bank(y,d)
        q=abs(rng2.gauss(0,(y-143)*.075))
        a=.17+.82*(y-183)/1010
        line(c,x-d*q,y,x-d*(q+a*rng2.uniform(2,58)),y+.6,rng2.choice(['fdbf67','ff9444','ffd284'] if d<0 else ['ff4670','62dfff','ffcd8a','8791ff']),1.78*a,.64/(1+q*.032))
    for i in range(3350):
        y=rng2.uniform(193,1168);d=rng2.choice((-1,1))
        x=bank(y,d)+d*rng2.uniform(28,1055)
        if x<2085 and x>-120:
            col=rng2.choice(['fdb974','e59366','ffdda5','83cfff'])
            line(c,x,y,x+1+rng2.random()*7,y,col,1.65,rng2.random()*.9)
            if i%7==0:halo(c,x,y,15,col,.32)
    for d in [-1,1]:
        for offset,wi,col in [(24,29,navy),(13,4,'efa064'),(27,2.7,'fecd8f'),(0,3.2,'ffbd6a')]:
            ribbon(c,[(bank(y,d)+d*offset,y) for y in range(220,1171,4)],col,wi)
        for j in range(230,1171,11):lamp(c,bank(j,d),j,2.5 if j>506 else 1.3)
    # far bank bend, where water disappears behind the buildings
    for j in range(107):
        X=rng2.uniform(224,1730)
        y=rng2.uniform(207,223)
        b=rng2.uniform(13,49)
        mini(c,X,y,b,rng2.uniform(15,95),rng2)
    for XX in range(902,1188,18):mini(c,XX,220,22,rng2.uniform(20,56),rng2)
    rect(c,-100,-50,2120,370,grad(0,-50,0,320,alpha('131e3b',.78),alpha('b88c9b',.47),alpha('a5888a',0)))
    # left bank and promenade, each building has its own illuminated return
    for j in range(16):
        y=287+j*58
        X=bank(y,-1)-52
        b=35+j*5.6
        place(c,X-b*.66,y,b/115)
        rect(c,-54,-84,114,84,'9d5d44')
        poly(c,[(60,0),(60,-84),(81,-132),(81,-48)],'52374a')
        poly(c,[(-54,-84),(-31,-132),(81,-132),(60,-84)],'86574e')
        for k in range(-4,5):
            rect(c,k*12-3,-76,9,71,'513141')
            rect(c,k*12-5,-76,2.8,71,'ffe699')
            for a in range(3):rect(c,k*12-1,-71+a*23,4,12,'ffcd7d')
        rect(c,-54,-84,114,4,'ffdd99');rect(c,-54,-9,114,4,amber)
        if j==9:clock(c,0,-14,.91)
        if j in (3,11,14):
            dot(c,-8,-104,47,rad(-25,-126,73,'ffeba8','de8c53','63364a'))
        if j==6:poly(c,[(-48,-93),(-15,-195),(28,-195),(54,-94)],'428983')
        c.restore()
    place(c,975,229,1)
    for x in [-51,131]:
        line(c,x,-29,x,11,'14213a',5)
        for j in range(-3,4):line(c,x,-23,x+j*17,-2,'d8b39e',.87,.86)
    line(c,-126,-1,226,-1,'1b283a',6)
    line(c,-125,-4,224,-4,'f9bf7f',1.8)
    c.restore()
    for y in range(281,1150,7):
        for d in (-1,1):
            x=bank(y,d)+d*32
            dot(c,x,y,7,'0c1924')
            lamp(c,x-d*11,y,2.1,amber)
    return surf.makeImageSnapshot()
def aerial(c,t):
    f=.45*t+.55*ease(t)
    zoom(c,1.145-.152*f,953,549,22-64*f,34-36*f)
    c.drawImageRect(airbase(),R(-100,-50,2120,1230),sample)
    rng=random.Random(835)
    for i in range(440):
        y=234+rng.random()*841
        x=bank(y,rng.choice([-1,1]))
        d=sin(t*10+i)
        line(c,x+11*d,y,x+10*d+14,y,'ffce8d',1.4,.34+.3*d)
    for d in [-1,1]:
        for i in range(61):
            y=238+((i*14+75*d*t)%884)
            x=bank(y,d)+d*(18 if i%3 else 24)
            lamp(c,x,y,1.3 if y<466 else 2.1,white if i%3 else 'ff6849')
    ferry(c,488+242*t,732-17*t,.405,t)
    ferry(c,920+75*t,414-16*t,.14,t)
    # a slight change in viewing elevation across near, middle and far shore
    place(c,1190+46*f,618-15*f,.68-.026*f)
    pearl(c,0,0,674)
    c.restore()
    place(c,441+64*f,801-28*f,.88-.026*f)
    skyscrapers(c,0)
    c.restore()
    for k in range(7):
        mini(c,1075+k*32,732+12*sin(k),47,rng.uniform(136,166),rng)
    for k in range(10):
        mini(c,1041+k*28,805+14*cos(k),48,rng.uniform(95,146),rng)
    for k in range(34):
        x=1071+34*k+71*f
        mini(c,x,861+25*cos(k),rng.uniform(48,81),rng.uniform(70,143),rng)
    for i in range(18):
        x=1042+i*58+75*f
        if x>bank(989,1)+91:
            mini(c,x,982+64*sin(i),rng.uniform(54,147),rng.uniform(99,230),rng)
    for k in range(28):
        x=1030+39*k+73*f
        mini(c,x,1201,rng.uniform(65,109),rng.uniform(179,281),rng)
    halo(c,926,243,573,'cc717a',.27)
    c.restore()
def future(c,n,t):
    (spiral,orbit,rising,aerial)[n-25](c,t)

