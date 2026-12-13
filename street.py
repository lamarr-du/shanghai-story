from bike import *
def project(c,img,pts):
    w=img.width();h=img.height()
    m=skia.Matrix()
    m.setPolyToPoly([(0,0),(w,0),(w,h),(0,h)],pts)
    c.save();c.concat(m);c.drawImage(img,0,0,sample);c.restore()
@lru_cache(6)
def facade(mode):
    width,h=1660,900
    img=skia.Surface(width*2,h*2);c=img.getCanvas();c.scale(2,2)
    rng=random.Random(261)
    brick='a96345' if mode==0 else '73584a' if mode==1 else '526066'
    rect(c,0,0,width,h,brick)
    for j in range(113):
        y=j*8
        for i in range(87):
            x=i*20-(j%2)*10
            rect(c,x,y,19,7,rng.choice(['281e2c','ec9766','382639','ffcc81']),rng.uniform(.01,.27))
    if mode==0:
        rows=6;step=103;cols=16
    else:rows=2;step=300;cols=7
    for k in range(rows):
        y=33+k*step
        rect(c,0,y-4,1660,6,'442b33',.79)
        rect(c,0,y-9,1660,6,'f6d39c' if mode==0 else 'c1a988')
        for j in range(cols):
            x=(j+.5)*1660/cols
            w=49 if not mode else 106;hh=step*.64
            Y=y+step*.153
            rect(c,x-w*.5-5,Y-5,w+10,hh+10,'e0bea1' if mode==0 else 'bdac94')
            if mode:
                for q in [-1,1]:
                    rect(c,x+q*87-29,Y,58,hh,'233b40')
                    for kk in range(26):rect(c,x+q*87-25,Y+4+kk*7,50,2.8,'597065')
            rect(c,x-w*.5,Y,w,hh,grad(0,Y,0,Y+hh,'162c39',rng.choice(['334651','7c8b8a','c2ab83'])))
            rect(c,x-w*.5,Y,w*.16,hh,'142433')
            for k2 in [1,2,3]:rect(c,x-w*.5+k2*w/4,Y,2,hh,'d6bda0' if mode==0 else '282633')
            for k2 in [1,2,3]:rect(c,x-w*.5,Y+hh*k2/4,w,2,'cdb897' if mode==0 else '182836')
            if rng.random()<.45:
                poly(c,[(x-w*.4,Y+3),(x+w*.43,Y+3),(x+w*.43,Y+hh*.55),(x-w*.4,Y+hh*.31)],'fff5dc',.27)
            rect(c,x-w*.5-7,Y+hh,w+14,4,'ffe3b0')
            if mode==0 and k in (0,3,5):
                rect(c,x-44,Y+41,88,36,'452d32',.64)
                for a in range(-5,6):line(c,x+a*8,Y+39,x+a*8,Y+72,'edc896',1.7)
                for off in (40,70):rect(c,x-45,Y+off,90,5,'ffe6ae')
            if mode and j%2==0:
                rect(c,x-89,Y+hh+2,178,17,'423638')
                for _ in range(23):dot(c,x+rng.uniform(-60,67),Y+hh-rng.uniform(0,21),rng.uniform(3,11),rng.choice(['407064','90975a','afad57','dc8261']))
    if mode==0:
        for i in range(14):
            x=122*i+56;rect(c,x-61,658,122,242,'dba879')
            path(c,f'M{x-48} 902 L{x-48} 745 C{x-48} 667 {x+48} 667 {x+48} 745 L{x+48} 902 Z',grad(0,659,0,900,'211e2c','543637','af6243'))
            rect(c,x-40,746,80,154,'1c343b')
            for u in range(-3,4):line(c,x+u*12,749,x+u*12,899,'e4b465',2,.57)
            rect(c,x-42,768,84,5,'ffdaa1');rect(c,x-58,760,13,140,'ffda96')
        for y,col in [(0,'372934'),(5,'ffe1ad'),(11,'714839'),(639,'673b2d'),(652,'ffe0a8'),(661,'925637')]:
            rect(c,0,y,1660,8,col)
        for j in range(55):rect(c,j*31,11,8,14,'f0cc9b')
    else:
        for j in range(7):
            x=236*j+114
            rect(c,x-104,621,208,280,'ad9c85')
            rect(c,x-89,637,178,263,'14232e')
            for k in range(2):
                rect(c,x-80+81*k,700,78,208,'442c29')
                for yy in [710,787,842]:
                    rect(c,x-71+81*k,yy,61,45,'906750',.6,3)
                dot(c,x-14+k*27,803,7,'de9e54',1,3)
            for i in range(12):rect(c,x-79+i*14,651,3,41,'ae8d6c')
            rect(c,x-113,615,226,21,'cec1ac')
            poly(c,[(x-107,614),(x,553),(x+107,614)],'bcb39f')
            poly(c,[(x-76,608),(x,566),(x+76,608)],'8c7662')
    rect(c,0,0,1660,900,grad(0,30,0,902,alpha('ffda94',.23),alpha('552d32',.08),alpha('141d2d',.55 if mode else .13)))
    return img.makeImageSnapshot()
@lru_cache(5)
def branch(seed):
    rng=random.Random(seed)
    im=skia.Surface(1980,1460);c=im.getCanvas();c.scale(2,2)
    for i in range(32):
        x=rng.uniform(-30,782);y=rng.uniform(-15,496)-.39*x
        if i%4==0:line(c,0,285,x,y,'253338',rng.uniform(4,14))
        for j in range(135):
            xx=x+rng.gauss(0,84);yy=y+rng.gauss(0,54)
            a=rng.random()
            col=rng.choice(['9b9d49','d4b252','687c40','8b934d'] if a>.67 else ['243f3b','163538','38574a','405a40'])
            b=rng.uniform(4,24)
            place(c,xx,yy,b,rng.uniform(-85,85))
            path(c,'M-1 0 Q-.48 -.8 .39 -.53 L1.22 0 Q0 .73 -1 0Z',col,rng.uniform(.65,1))
            c.restore()
    return im.makeImageSnapshot()
def leaves(c,x,y,s,seed=1,flip=False,angle=0):
    place(c,x,y,s,angle)
    if flip:c.scale(-1,1)
    c.drawImageRect(branch(seed),R(0,0,990,730),sample)
    c.restore()
def pole(c,x,y,s):
    place(c,x,y,s)
    rect(c,-11,0,22,1100,grad(-11,0,11,0,'111f2a','424342','1c2228'))
    rect(c,-72,84,144,12,'1b2629')
    for xx in (-56,-25,25,54):
        rect(c,xx-4,61,9,28,'40505a');rect(c,xx-7,64,15,7,'171e2b')
        path(c,f'M{xx} 68 Q{500+xx} 214 1950 -29','253543',.96,2.2)
    c.restore()
def lane(c,t):
    k=ease((t-.20)/.79)
    heavens(c,2,t)
    zoom(c,1+k*.32,967,577,-29*sin(t*5),6*sin(21*t))
    rect(c,0,590,1920,555,grad(0,607,0,1072,'e9c899','ba9981','37434a'))
    for j in range(18):
        x=j*362-2120
        line(c,958,620,x,1150,'193338',1.6,.58)
    for i in range(16):
        y=620+471*(i/15)**2
        line(c,0,y,1920,y,'202e3b',2,.68)
        line(c,0,y+2,1920,y+2,'e7ce9a',1,.68)
    project(c,facade(1),[(712,401),(1210,401),(1210,662),(712,662)])
    for side in (-1,1):
        for j in [1,0]:
            x0=960+side*(138 if j else 1380);x1=960+side*(44 if j else 138)
            A=1 if not j else .10
            poly(c,[(x0,595-1194*A),(x1,595-1194*A*(.28 if j else .1)),(x1,620),(x0,621)],'403b39')
            project(c,facade(1 if side==1 else 2),[(x0,600-1140*A),(x1,600-1140*A*(.28 if j else .1)),(x1,620+520*A*(.28 if j else .1)),(x0,620+520*A)])
        for u in [.12,.21,.39,.68,1.08]:
            x=960+side*u*968;y=620+u*372
            line(c,x,610-u*819,x,y,'1f3338',max(3,16*u))
            line(c,x+3,610-u*819,x+3,y,'bb915a',3*u)
            oval(c,x,y,80*u,21*u,'192732',.5)
            rect(c,x-27*u,y-67*u,54*u,62*u,'804337')
            for i in range(26):
                oval(c,x+u*31*sin(i*27),y-u*(80+32*cos(i*7)),13*u,24*u,'698049' if i%2 else '264537')
            oval(c,x-side*54*u,y-395*u,48*u,57*u,grad(x-48*u,0,x+48*u,0,'bf3826','ff8351','ba4135'))
            line(c,x,y-468*u,x-side*56*u,y-454*u,'413238',7*u)
    for i in range(5):
        y=312+i*37
        path(c,f'M0 {y-147} Q991 {y+152} 1960 {y-116}','312f34',.88,2)
    halo(c,913,533,444,'ffdd97',.94)
    halo(c,902,537,215,'ffefbb',.74)
    cycle(c,619,759,.38,0,.75)
    # potted leaves and a vine break up the rows of brick
    leaves(c,1886,-57,.71,1,True,4*sin(5*t))
    leaves(c,12,-63,.74,3,False,2*sin(6*t))
    rng=random.Random(490)
    for j in range(132):
        xx=1467+rng.gauss(0,181);yy=864+rng.gauss(0,46)
        oval(c,xx+6*sin(j+t*7),yy,27,10,'202d37',.093)
    for x,y,r in [(390,921,1.3),(336,904,1.6),(1518,886,1.1),(1482,878,.76)]:
        place(c,x,y,r)
        poly(c,[(-41,-77),(40,-77),(29,0),(-29,0)],grad(-42,0,42,0,'673839','ae5840','613438'))
        rect(c,-45,-79,90,12,'cd7952')
        for j in range(25):
            a=rng.uniform(-63,63)+sin(t*6+j)*3
            place(c,0,-75,rng.uniform(.46,1.32),a)
            path(c,'M0 0 Q-4 -51 -17 -100 Q-7 -155 0 -172 Q41 -119 17 -82 Z',rng.choice(['637444','214338','396448','9b9c58']))
            line(c,0,0,1,-148,'e2d787',1.25,.5)
            c.restore()
        c.restore()
    c.restore()
    # rising bamboo rail and cotton shirt
    drop=1-ease((t-.087)/.40)
    place(c,940+46*sin(6*t),-1150+1145*drop-115*k,1.2+.29*k,3*sin(7*t))
    line(c,-1204,56,1133,56,'755035',28);line(c,-1204,49,1133,49,'d8ad66',8)
    for x,col in [(-836,'738993'),(662,'c69377')]:
        rect(c,x,66,263,590,grad(x,0,x+260,0,col,'e0be96',col))
    path(c,'M-102 111 L-323 186 L-519 412 L-355 548 L-263 434 L-294 852 Q-71 818 56 846 Q163 865 308 822 L265 419 L354 538 L525 398 L322 175 L105 105 Z',grad(-423,368,441,484,'d4c8b2','fff7dc','ede0c2','fff8e2','cbb597','fff2dd'))
    path(c,'M-259 215 L-251 454 L-301 588 L-232 549 L-198 290 Z','b8a688',.4)
    path(c,'M-105 103 Q0 69 108 105 L12 253Z','baa789')
    path(c,'M-105 91 L-144 184 L-26 254 L-7 215 L31 259 L157 191 L114 94 L0 194Z','fff6d8')
    line(c,0,211,8,834,'b4a794',2)
    for j in range(6):dot(c,15,j*104+286,7,'e3ccaa');dot(c,12,283+j*104,5,'fffbea')
    path(c,'M107 294 L219 289 L218 412 L163 433 L105 412 Z','c0b497',.87,2.5)
    for sx in [-174,174]:rect(c,sx-8,39,17,115,'a5733f');line(c,sx,55,sx,138,'efc385',6)
    c.restore()
    p=sin(t*11)*11
    path(c,f'M-57 1192 Q531 {931+p} 929 {1012+p} Q1332 {945+p} 2027 1112','101d26',1,116)
    path(c,f'M-57 1171 Q531 {910+p} 929 {991+p} Q1332 {924+p} 2027 1091','568079',.9,54)
    oval(c,1357,973+p,115,76,grad(1250,900,1441,1010,navy,'f4dfa4',navy))
    oval(c,1357,954+p,115,77,rad(1331,924+p,125,'fff9bf','c19762','30363a','1b4546'))
    lamp(c,1314,924+p,10)
    line(c,1418,1018+p,1512,1056+p,navy,18)
    # hand on grip
    j=max(exp(-((t-.018)*39)**2),exp(-((t-.11)*39)**2))
    line(c,1680,1104+p,1507-7*j,1021+26*j+p,'b8734a',65)
    path(c,'M1480 1120 Q1440 1021 1524 961 Q1581 896 1653 935 L1931 1020 L1962 1150Z',grad(1534,913,1542,1102,'ffc476','a55b41','643336'))
    poly(c,[(1772,925),(1950,965),(1955,1141),(1651,1142)],'969c95')
    rect(c,0,0,1920,1080,navy,1-ease(t/.16))
def wukang(c,t):
    heavens(c,2,t)
    f=ease(t*.94+.04)
    zoom(c,1.18-.17*f,960,632,77-154*f,-288+342*f)
    # street and opposite block
    rect(c,-150,844,2370,690,grad(0,862,44,1090,'f8d19f','ab9584','625557'))
    rect(c,-135,708,2337,181,'a69a82')
    pole(c,1932,355,1)
    x=980+155-186*f
    project(c,facade(0),[(x-81,98),(x+1414,565),(x+1414,876),(x-81,1000)])
    project(c,facade(0),[(x-1680,596),(x-76,98),(x-76,1000),(x-1680,885)])
    poly(c,[(x-1670,585),(x-63,81),(x-63,1002),(x-1670,887)],'301f35',.36)
    place(c,x-76,99)
    rect(c,-73,4,146,896,grad(-73,0,73,0,'784139','ac6045','e2925a'))
    for i in range(96):
        y=i*9
        path(c,f'M-73 {y} Q6 {y-17} 73 {y}','7d403f',.63,1.2)
    for j in range(6):
        y=55+j*103
        for dx in [-42,-8,24]:
            rect(c,dx,y-17,24,61,'d8ae83')
            rect(c,dx+2,y-14,20,56,'263744')
            for b in range(3):rect(c,dx+2,y+b*13+1,20,2,'ccac86')
            rect(c,dx+12,y-14,1.7,57,'ccac86')
        path(c,f'M-76 {y+29} Q6 {y+10} 75 {y+29} L75 {y+54} Q0 {y+37} -76 {y+54} Z','542f33')
        for k in range(17):
            a=-74+k*9;h=y+18+.002*a*a
            line(c,a,h,a,h+25,'e0ba88',3)
        for H in [y-43,y+27,y+53]:
            path(c,f'M-82 {H} Q0 {H-20} 83 {H}',grad(-74,0,70,0,'855647','d4996a','ffe3a2'),1,7)
    rect(c,-79,664,157,237,'bd8864')
    path(c,'M-56 896 L-56 749 C-56 649 56 649 56 749 L56 896 Z','382731')
    for i in range(-3,4):line(c,i*15,753,i*15,894,'916040',3)
    for y in (4,644,663):
        path(c,f'M-87 {y} Q0 {y-23} 88 {y}','eaca92',1,15)
        path(c,f'M-87 {y+9} Q0 {y-12} 88 {y+9}','503333',1,7)
    for h in [5,656]:
        path(c,f'M-290 {h+60} L-85 {h-2} Q0 {h-18} 88 {h-2} L290 {h+60}','694131',.68,3) if h==5 else None
    rect(c,-73,727,10,160,'ffd18a')
    c.restore()
    rng=random.Random(339)
    for i in range(25):
        X=rng.uniform(-150,2035);Y=1000-abs(X-x)*.068
        if abs(X-x)<140:continue
        line(c,X,Y,X-7,Y-rng.uniform(133,199),'43382e',7)
        for j in range(26):oval(c,X+rng.gauss(0,38),Y-193+rng.gauss(0,24),25,17,rng.choice(['617447','3d5641','a8994f','405544']))
    for j in range(4):path(c,f'M-180 {362+39*j} Q903 {788+21*j} 2178 {286+27*j}','203038',.84,1.8)
    for j in range(9):
        line(c,-480+j*409,1390,52+j*243,1038,'f9eabd',31,.56)
    cycle(c,188+1360*t,939,.73,1360*t/.73,7.2*t,True)
    cycle(c,73+459*t,1180,1.25,459*t/1.25,1.9*t,True,True)
    c.restore()
    # moving sycamores, bright rim then silhouette
    for x in [675-1146*f,1848-320*f]:
        place(c,x,0)
        path(c,'M-92 1310 Q-88 981 -32 565 L-157 298 L-509 111 L-518 82 L-96 226 L-55 -97 L19 -110 L-9 235 L234 45 L469 16 L245 81 L47 324 L91 1212Z',grad(-141,0,72,0,'122936','464036','634d3d','213337'))
        path(c,'M-69 1100 Q-23 761 -10 640 L-22 521 L8 606 L3 798Z','a9905e',.65)
        c.restore()
    leaves(c,164-533*f,-85,1.32,2,False,sin(t*4))
    leaves(c,2054-154*f,-107,1.12,3,True,-3*sin(t*3))
    halo(c,1375-363*f,379-190*f,545,'ffd989',.48)
    halo(c,1438-331*f,248-155*f,207,'ffe4b0',.41)
def bridge(c,t):
    heavens(c,1,t)
    strip(c,'west',622,.964,96-128*t,True,t)
    halo(c,481,526,955,'ffbb68',.67)
    # distant trusses
    line(c,0,743,1920,743,navy,25)
    for j in range(33):
        x=j*74-400*t;line(c,x,754,x+74,895,'1f313c',5)
        line(c,x,895,x+74,754,'1f313c',5)
        line(c,x,754,x,895,'1b3040',4)
    rect(c,0,892,1920,296,grad(0,888,0,1091,'7c5546','d58d58','292737'))
    for i in range(18):
        x=230*i-1245*t;line(c,x,889,x-254,1110,'4c3741',2,.8)
    for j in range(5):
        x=j*721-780*t
        line(c,x,908,x,0,'263440',42);line(c,x+16,900,x+16,0,'ffa05f',2)
        line(c,x,892,x+721,40,'253440',30)
        line(c,x-10,876,x+711,29,'ffde86',2)
    halo(c,529,438,397,'ffb34a',.49)
    for i in range(6):
        x=510+i*95+390*t;y=246+63*sin(i*16+t)
        r=10+11*cos(i+t*18)
        path(c,f'M{x-18} {y-r} Q{x-7} {y-r*.7} {x} {y} Q{x+5} {y-r*.5} {x+16} {y-r}','49363b',1,2)
    x=626+548*t
    cycle(c,x,825,1.09,(548+1245)*t/1.09,1.78,walk=True)
    place(c,x,825,1.09)
    c.translate(0,sin((548+1245)*t/1.09/466*4*pi)*5)
    line(c,-108,-436,-80,-487,'954f37',38)
    oval(c,-85,-501,46,61,'c17e55')
    path(c,'M-122 -446 Q-186 -551 -93 -562 Q-26 -572 -29 -492 L-55 -523 L-90 -504 L-95 -451Z','151e2c')
    path(c,'M-48 -508 L-32 -491 L-44 -486Z','ce8b53')
    line(c,-68,-504,-42,-505,'332338',3)
    line(c,-55,-474,-48,-474,'663931',2)
    dot(c,-146,-516,26,navy)
    path(c,'M-137 -454 Q-157 -436 -215 -458 L-229 -450 Q-189 -414 -80 -436 Z','a84332')
    c.restore()
    for j in range(4):
        x=-525+2070*j-2560*t
        for sign in [1,-1]:
            place(c,x,419,1,sign*33)
            rect(c,-57,-1040,114,1990,grad(-57,0,57,0,'132338','344757','162431'))
            rect(c,-53,-1040,4,1990,'ae805d')
            for k in range(-11,13):
                for b in [-34,33]:
                    dot(c,b,k*71,8,'081627');dot(c,b-2,k*71-2,5,'586067')
            c.restore()
    if t>.888:rect(c,1920-2250*ease((t-.888)/.11),0,2320,1080,grad(0,0,2340,0,'243140','101829'))
def customs(c,t):
    heavens(c,1,t)
    for i in (0,1):
        place(c,1189-316*t+i*810,974+t*214,2.89-i*.72)
        if i==0:
            rect(c,-239,-96,498,181,'df9d5d')
            for j in range(-8,9):
                rect(c,28*j,-82,20,117,grad(0,-85,0,0,'433842','1a263d'))
                rect(c,28*j-8,-90,9,140,'ffe3a4')
                for k in range(4):
                    rect(c,28*j+1,-75+k*29,18,2,'b88d5e')
                    rect(c,28*j+7,-72+k*29,2,22,'94644c')
                rect(c,28*j-10,-86,13,8,'ffe0a6');rect(c,28*j-7,-80,2,128,'af7543')
            rect(c,-245,-92,518,7,white);rect(c,-245,-103,518,10,'634037')
            for row in range(4):
                rect(c,-224,-107-row*4,435,2,'71413e')
            for q in range(-8,9):
                rect(c,q*26-11,-151,21,34,'876358')
                rect(c,q*26-9,-150,18,27,'452f3b')
                rect(c,q*26-8,-147,16,2,amber)
                rect(c,q*26,-147,1.5,26,'ebbd77')
            for i2 in range(4):rect(c,-233-i2*2,-150-i2*3,453+i2*4,2.7,'e8ad6a' if i2%2 else '6c4539')
            clock(c,0,0,1.02)
            for q in [-1,1]:
                for hhh in range(6):
                    rect(c,q*71-5,-136+hhh*20,10,18,'a96c46')
                for x1 in (24,46):
                    rect(c,q*x1-4,-172,8,58,'6b413a')
                    rect(c,q*x1-3,-170,6,56,'ffda91')
                for k in range(5):rect(c,q*40-2,-245+k*15,6,14,'efe5bc')
            for x0 in range(-6,7):rect(c,x0*10-2,-138,5,4,'fff5bc')
            for y0 in range(-4,5):rect(c,y0*9-1,-260,4,7,'714e44')
            halo(c,-15,-201,104,'ffd060',.43)
            lamp(c,-52,-52,7*ease(t*2),white,.98) if t>.01 else None
        else:
            rect(c,-160,-151,344,165,'8e5340')
            dot(c,0,-145,112,grad(-128,0,116,0,'fabc76','e6a864','5e4250'))
            for x in range(-159,168,33):rect(c,x,-137,11,158,'ffe08d')
        c.restore()
    # street lights and silhouetted edges
    rect(c,0,0,1920,1080,grad(0,0,0,1080,alpha('12233b',0),alpha('12223d',.07),alpha('101f35',.75)))
    for i in range(5):path(c,f'M-80 {i*12+245} Q690 {840+i*22} 2200 {881+24*i}','272331',.6,1.4)
    x=695-1890*ease(t)
    rect(c,x-854,0,909,1080,grad(x-300,0,x+63,0,'161b29','543b39','815345'))
    rect(c,x-22,0,20,1080,'3b3031')
    halo(c,491-288*t,634+205*t,697,'ffb550',.51)
    leaves(c,2123,-166,1.2,2,True,t*3)
def street(c,n,t):
    {2:lane,4:wukang,19:bridge,20:customs}[n](c,t)

