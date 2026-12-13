"""Shanghai | Light on cloth, tea and brass. Scene numbers 03,05,13-18.
Local coordinates in a virtual 1920 x 1080 gate. No imported artwork."""
import skia as sk, random
from math import *
from functools import lru_cache

def S(x,a=0,b=1):
    x=min(1,max(0,(x-a)/(b-a)))
    return x*x*(3-2*x)
def col(v):
    if isinstance(v,str):
        return int(v,16)+(0xff000000 if len(v)==6 else 0)
    return v
def grad(x,y,x1,y1,v):
    return sk.GradientShader.MakeLinear([(x,y),(x1,y1)],[col(z) for z in v.split()])
def rad(x,y,r,v):
    return sk.GradientShader.MakeRadial((x,y),r,[col(z) for z in v.split()])
def g(y,y1,v):return grad(0,y,0,y1,v)
def h(x,x1,v):return grad(x,0,x1,0,v)
def brush(v,w=0,a=1):
    p=sk.Paint(AntiAlias=True)
    if isinstance(v,sk.Shader): p.setShader(v)
    else:p.setColor(col(v))
    if w:
        p.setStyle(sk.Paint.kStroke_Style);p.setStrokeWidth(w);p.setStrokeCap(sk.Paint.kRound_Cap);p.setStrokeJoin(sk.Paint.kRound_Join)
    if a!=1:p.setAlphaf(a*p.getAlphaf())
    return p
def shape(ps):
    p=sk.Path();p.moveTo(*ps[0])
    for q in ps[1:]:
        if len(q)==2:p.lineTo(*q)
        elif len(q)==4:p.quadTo(*q)
        else:p.cubicTo(*q)
    return p
def start(x=0,y=0,s=1,r=0,sy=None):
    c.save();c.translate(x,y);c.rotate(r);c.scale(s,sy if sy!=None else s)
def end():c.restore()
def clip(*ps):
    p=shape(ps);p.close();c.clipPath(p,doAntiAlias=True)
def Q(v,*ps,a=1):c.drawPath(shape(ps),brush(v,0,a))
def L(v,w,*ps,a=1):c.drawPath(shape(ps),brush(v,w,a))
def R(x,y,w,hh,v,a=1,r=0):
    b=sk.Rect.MakeXYWH(x,y,w,hh)
    if r:c.drawRoundRect(b,r,r,brush(v,0,a))
    else:c.drawRect(b,brush(v,0,a))
def E(x,y,rx,ry,v,w=0,a=1):
    c.drawOval(sk.Rect.MakeXYWH(x-rx,y-ry,2*rx,2*ry),brush(v,w,a))
def halo(x,y,r,v='ffde8a',a=1,k=1):
    start(x,y,1,0,k);E(0,0,r,r,rad(0,0,r,'ff'+v+' 4a'+v+' 00'+v),a=a);end()
def motes(t,count=90):
    q=random.Random(891)
    for i in range(count):
        x=q.uniform(-100,2000)+t*100
        y=q.uniform(-100,1250)-q.uniform(30,170)*t
        r=q.uniform(.4,3)
        E(x,y,r,r,'fff4b7',a=.12+.5*sin(i+t*4)**2)
def bokeh(seed,n=100,dx=0,dy=0,size=30):
    q=random.Random(seed)
    for i in range(n):
        x=q.uniform(-100,2100)+dx
        y=q.uniform(-100,880)+dy
        r=q.uniform(.1,1)*size
        E(x,y,r,r,q.choice(['ffeeab','fff8e8','ed833d']),a=q.uniform(.04,.37))
        E(x,y,r,r,'fff7bc',1,.15)
        if i%7==0:halo(x,y,r*2.5,a=.44)
def leaf(x,y,size,theta,v,a=1):
    start(x,y,size,theta)
    Q(v,(0,0),(.1,-.25,.7,-.34,1,0),(.55,.36,.14,.22,0,0),a=a)
    end()

# Steam dissipates into the sky. Mesh folds track the motion of each bun.
def steam(x,y,t,s):
    start(x,y,s)
    for i in range(24):
        z=(i/24+t*.8)%1
        u=30*sin(i*12+z*3)+z*60*sin(z*9+t*2)
        halo(u,-490*z,58+112*z,'fff5da',.115*sin(pi*z),1.85)
    end()
def bun(x,y,s,r,seed,tilt=0):
    start(x,y,s,r)
    q=random.Random(seed)
    E(0,80,215,73,rad(0,64,230,'df0b1019 78120e17 00151013'),a=(1-tilt))
    yb=90-75*tilt
    dough=((-175,5),(-197,-104,-70,-137,16,-137),(130,-137,184,-91,174,10),(167,88-tilt*50,132,yb+12,0,yb+12),(-125,yb+12,-162,70-tilt*50,-175,5))
    Q(rad(-35,-126,235,'fffde0 ffe4b0 f0bb79 b86736 663b27'),*dough)
    L('ffefb6',5,*dough[:3])
    for k in range(12):
        d=.253*k-1.38
        a=sin(d);b=cos(d)
        xx=168*a;yy=40*b-48*tilt
        L(g(-130,50,'00c18656 70b87a41 00c18656'),8,(xx,yy),(xx-25*b,yy-75,xx*.55,-85,xx*.38,-126))
        L(g(-130,40,'00fff2cf a0ffedb7 00fff5c7'),7,(xx+7,yy-5),(xx-18*b,yy-83,xx*.55+10,-89,xx*.38,-126))
    start(0,(yb-11)*(1-(.24+.76*tilt)),1,0,.24+.76*tilt)
    E(0,yb-16,146,39+56*tilt,g(yb-105,yb+65,'bf6d23 fff096 ed941e ad4416 612419'))
    E(0,yb-11,142,32+57*tilt,rad(-52,yb-28,194,'fecb49 f18820 c25015 843019'))
    for i in range(195):
        a=q.random()*tau;b=q.random()**.5*.95
        xx=138*b*cos(a);yy=yb-11+(31+54*tilt)*b*sin(a);k=q.uniform(1.5,10)
        E(xx,yy,k,k*(.5+.36*tilt),q.choice(['ffda47','932c0d','601b0b','ffe67d','fffcb1']),a=q.uniform(.2,.47))
        if i%3==0:E(xx,yy+k*.4,k*.9,k*.33,'ffe997',1,.65)
    end()
    for i in range(52):
        xx=q.uniform(-132,132);yy=q.uniform(-124,-60)-tilt*13+xx*xx*.0019
        if i%5:
            E(xx,yy+3,6,4,'9f562b',a=.6)
            leaf(xx-6,yy,12,q.uniform(-85,85),q.choice(['fff3c8','5d2c1c','322320']))
        else:
            start(xx,yy,q.uniform(.63,1.1),q.uniform(-80,80))
            R(-17,-9,34,19,g(-9,10,'a9d847 538c28 23583a 143532'),r=6)
            E(-14,0,6,9,'afe35b');E(-14,0,4,6,'2d5820');end()
    halo(-84,-120,87,'fffbd2',.54)
    end()
def breakfast(t):
    R(0,0,1920,1080,grad(0,0,1720,1080,'261c25 69442e 503326 14202a'))
    start(-80*t,0);bokeh(201,78,size=65);end()
    halo(1480,80,940,'ffce67',.59)
    start(960-290*(t-.5),621,1.05+.12*t,-4)
    E(0,0,1360,480,g(-480,418,'fff3be 664336 191c22 242332 937454 292432'))
    E(0,0,1350,455,g(-460,330,'36212a 8d5631 30212a 112232'))
    E(0,35,1338,388,g(-350,430,'df994f 6d3720 412720 282027'))
    q=random.Random(334)
    for i in range(510):
        x=q.uniform(-1020,1080);y=q.uniform(-340,363);r=q.uniform(1,9)
        E(x,y,r*1.4,r*.52,'ffe683',1,q.uniform(.05,.8))
    for j in range(2):
        for i in range(-3,4):
            bun(i*323+156*j,-292+148*j,.93,0,11*i+j)
    for i in range(6):steam(-822+320*i,-212,t+i,.95)
    for j in [-3,-2,-1,0,1,2,3]:bun(j*360,50,.99,0,36-j)
    # Spatula slides under the front row and inclines around its centre of mass
    u=S(t,.32,.69);v=S(t,.7,.98)
    d=1040*(1-u);lift=-298*v
    bun(-2*366,249,1,0,-18)
    start(0,lift,1,-7*v)
    start(d,104*(1-u)-40*(exp(-((t-.19)/.04)**2)+exp(-((t-.36)/.04)**2)))
    Q(grad(-535,180,572,252,'32282b c9aaa2 fff2be 846352 453f46 ffae59'),(-569,206),(306,162),(745,198),(586,370),(-415,372),(-550,336,-569,206))
    L('ffe390',7,(-416,371),(580,370),(776,271))
    L('352735',61,(485,276),(747,175),(1654,-117))
    L('ffe3a6',14,(480,251),(745,150),(1654,-144))
    end()
    for i in (-1,1):bun(i*366,249,1,0,9*i,.16*v)
    bun(0,250,1.06,-12*v,129,v)
    end()
    bun(2*366,249,1,0,18)
    for i in range(2):
        u1=S(t,.77+i*.05,1.03+i*.04)
        leaf(-36+i*154-66*u1,64+244*u1*u1,19,740*u1,'fff6bc')
    Q(g(370,583,'ffcf79 825835 473241 160f19 161e28'),(-1480,32),(-1090,554,870,598,1450,120),(1450,980),(-1450,980))
    L('ffe098',8,(-1480,32),(-1090,554,870,598,1450,120));end()
    halo(1710,34,1064,'ffd07e',.25)

def branch(x,y,l,ang,colr,seed=1,t=0):
    start(x,y,l,ang)
    q=random.Random(seed)
    L(colr,.036,(0,0),(.43,.08,.72,-.1,1,-.05))
    for k in range(9):
        xx=.1+k*.098;side=(k%2)*2-1
        yy=q.uniform(.14,.34)*side
        L(colr,.011,(xx,0),(xx+.08,yy*.85))
        for j in range(4):
            leaf(xx+.06,yy*.77,q.uniform(.1,.28),q.uniform(20,145)*side*.9+cos(t*3+j*2+k)*9,colr,q.uniform(.48,1))
    end()

def cup(x,y,s,t,far=False):
    start(x,y,s)
    halo(-84,220,593,'260d13',.92,.28)
    E(0,214,440,185,g(44,383,'ba9875 927763 694234 c79163'))
    E(0,202,438,179,grad(-348,190,230,298,'fff4cb cca477 9e7652 f4dbab fffdcc'))
    E(0,196,414,163,'ac8455',4);E(0,196,403,158,'faeab9',2)
    E(0,207,214,87,'805637',6,.48)
    E(0,212,205,77,'895737',a=.24)
    L('76502c',13,(-404,276),(-160,268))
    L('eee6c3',13,(-394,269),(-165,268));E(-97,267,103,32,g(230,299,'f3dda1 674b41 ffd288 fffac6'))
    lift=S(t,.31,.71) if far else 0
    d=1-S(t,0,.25) if not far else 0
    start(433*lift,-750*lift-80*d)
    if far or lift<.1:
        L('985d37',50,(230,126),(489,101,397,-112,265,-39))
        L('fff4ca',33,(235,112),(492,95,385,-108,265,-42))
    E(0,201,172,70,g(130,280,'98634a 74412c e4b077 7b502f'))
    Q(h(-324,336,'efd6a2 ba8464 7b4b3e b28a68 e2b687 fff7c3 fde7a8 ba7c4e'),(-295,-55),(-288,122,-149,237,-8,237),(138,238,288,151,295,-55))
    L('ffe5a9',2,(-272,58),(-206,230,136,303,269,60))
    E(0,-55,295,131,g(-177,78,'f1b67d fffbd4 fffff5 fdd58c'))
    E(0,-55,279,121,h(-279,284,'ffecae e5b784 824831 a66b44 865643 f2dba7'))
    E(0,-48,269,107,grad(-199,-119,139,15,'8c4d2a 20181b 462820 d07932 513022'))
    E(0,-48,257,101,g(-141,48,'122430 243a43 593523 281b1b'))
    c.save();p=sk.Path();p.addOval(sk.Rect.MakeXYWH(-254,-150,508,203));c.clipPath(p,doAntiAlias=True)
    Q(grad(-95,-155,96,61,'91b2ae fff5c6 ee9445'),(-143,-160),(260,-162),(202,78),(-219,74),a=.32+.36*S(t,.55,.91))
    L('372521',7,(-12,-166),(-53,81));L('372521',8,(-207,-89),(226,-76))
    branch(262,-84,274,175,'261e1b',87,t)
    branch(101,-156,144,91,'3c3926',23,t);end()
    q=random.Random(56)
    for i in range(204):
        z=q.random()*tau
        xx=cos(z)*q.uniform(248,265);yy=-48+sin(z)*q.uniform(97,104);r=q.uniform(1,4)
        E(xx,yy,r,r*.65,'ffe194',.86,.77)
    for i in range(5):
        f=(.72*i+t*4.1+.3)%1
        E(-74,-33,38+122*f,11+43*f,'ffe6ad',2,.54*sin(f*pi)*S(t,.2,.31))
    halo(133,-167,154,'fffec3',.68)
    if far and t<.72:
        u=S(t,.05,.27)
        start(370+503*(1-u),-82)
        Q(g(-132,145,'ffe8b8 e59568 91482f'),(0,-11),(18,-65,143,-118,211,-115),(607,-231),(620,-16),(257,48),(117,166,34,164),(5,164,-27,142,-20,121),(-38,121,-26,68),(3,0))
        for i in range(3):
            L('794027',45,(25+i*7,28+i*38),(15,75+i*32,77,65+i*23,153,4+i*43))
            L('e39973',42,(25+i*7,24+i*38),(15,69+i*32,77,61+i*23,153,i*43))
        Q(g(-23,44,'f9c091 d16b4e'),(137,-69),(97,-83,-74,-28,-73,-1),(-67,51,12,31,80,10),(117,12,186,17,137,-69))
        E(-35,4,27,13,'f9bf9e')
        end()
    if not far:
        steam(-121,-139,t,.73)
    end();end()
def coffee(t):
    R(0,0,1920,1080,g(0,900,'28454c 14343d 5f4735 201720'))
    bokeh(138,80,-38*t,size=48)
    for x in (320,1390):
        Q(g(250,480,'643125 351c1c'),(x-430,592),(x-427,164,x+430,137,x+421,583))
        L('f0a960',13,(x-430,592),(x-427,164,x+430,137,x+421,583))
    z=.86+.45*t+1.75*S(t,.53,1)
    start(960-236*(1-t),526+96*(1-t),z)
    E(360,370,1510,670,grad(-387,-144,661,704,'523422 bf7f4b d99b64 793c26 421d18'))
    q=random.Random(612)
    for i in range(190):
        x=q.uniform(-1200,1450);y=q.uniform(-70,839)
        L('f6c88e',q.uniform(.4,2),(x,y),(x+650,y+94),a=q.uniform(.06,.23))
    Q('fff6b0',(-88,-241),(286,-241),(1463,878),(832,1019),a=.38)
    Q('fff3b7',(379,-241),(481,-241),(1833,823),(1645,908),a=.23)
    cup(792,-40,.75,t,True);cup(0,50,1,t)
    end()
    # Window reflection, stone arches, passing bicycle
    a=1-S(t,.07,.62)
    start(-298*t,0)
    for x in range(0,2410,320):
        R(x,-50,277,890,'467885',.29*a)
        L('f5d6a5',42,(x,827),(x,217),(x,41,x+260,33,x+269,217),(x+269,781),a=.39*a)
        for i in range(6):L('ffe7ba',3,(x,231+118*i),(x+262,231+i*118),a=.3*a)
    for i in range(5):branch(i*487-118,-90,581,47,'7021423b',65+i,t)
    end()
    if t<.68:
        start(-2100+7750*t,502,.94)
        for i in range(2):
            E(i*676,81,305,305,'102b2d',21,.16)
            for j in range(23):
                f=t*24+j*tau/23;L('182d30',3,(i*676,81),(i*676+303*cos(f),81+303*sin(f)),a=.12)
        L('061523',30,(0,81),(244,-300),(388,86),(0,81),a=.16)
        L('061523',31,(388,86),(600,-347),(676,81),a=.16)
        end()
    halo(1780-140*t,143,980,'ffe28b',.44)
    R(351-1370*t,0,134,1080,h(349-1370*t,485-1370*t,'493630 10272a 263739 917a61'))
    motes(t)

def harbor(t):
    R(0,0,1920,1080,g(0,858,'578da3 9ab9bc f4d3a1 ffecbd'))
    halo(305,315,892,'fff3cc',.92)
    E(305,315,64,64,'fffad9')
    q=random.Random(513)
    for i in range(38):
        x=q.uniform(-80,2100)-32*t;y=q.uniform(20,575)
        halo(x,y,q.uniform(160,637),'fff2cd',q.uniform(.05,.45),.038)
    for i in range(180):
        x=q.uniform(-84,2090)+42*t
        R(x,824-q.uniform(18,140),q.uniform(17,73),152,'427083',q.uniform(.06,.32))
    for i in range(7):
        x=110+i*315+36*t
        L('65818a',8,(x-18,824),(x,702),(x+23,823))
        L('65818a',5,(x-72,701),(x+166,669))
        L('65818a',2,(x-66,701),(x,631),(x+103,677))
    R(0,820,1920,320,g(820,1080,'dec591 7ea3a4 356575 1c485d'))
    for i in range(640):
        x=q.uniform(-89,2004)+sin(i+t*6)*26;y=q.uniform(820,1080)
        E(x,y,q.uniform(4,84),q.uniform(.5,3),'fff5bb' if x<500 else 'ffe6af',a=.09+.48*cos(i+t*7)**2)
    for i in range(6):
        x=85+i*79+143*t;y=222+104*cos(i*2.6+t*.96)
        v=cos(i+t*16)
        L('37494b',3,(x-18,y+v*18),(x-10,y-5,x,y+5),(x+8,y-7,x+23,y+v*18))
def boat(t):
    harbor(t)
    z=1.04+1.01*(1-S(t,-.35,.88))
    start(145+363*t,897,z)
    q=random.Random(521)
    for k in range(2):
        x=943+k*641
        Q(g(-803,-622,'24303a 172b3d b64226 cf7143'),(x,-562),(x-24,-802),(x+200,-792),(x+254,-541))
        for j in range(9):R(x-12+22*j,-779,9,69,'14262a')
        E(x+109,-795,130,12,'152634')
        for j in range(11):halo(x+134+56*j+65*t,-823-j*19,91+j*19,'fff2e7',.12)
    for x in [554,741,1364]:
        R(x-13,-709,28,181,'9fa9a7')
        E(x,-722,43,43,rad(x-23,-740,69,'fffdf0 f9f0d1 92a8ac 667882'))
    for x in (316,1184):
        L('273944',6,(x,-562),(x+8,-767))
        for w in (51,34,19):L('273947',6,(x-w,-716-w*.5),(x+w,-716-w*.5))
        L('494a47',1,(x+8,-758),(x+297,-590))
    # Stepped promenade, glazed balcony rows
    for j in reversed(range(9)):
        x0=149+j*18+max(0,j-6)*71
        y=-365-j*39
        R(x0,y,2532,51,g(y,y+48,'fff4db f4e7ca d5d4c3 607889'),r=13)
        R(x0+7,y+8,2440,25,h(x0,1240,'4b6674 1a4056 112b44 355061'),r=6)
        for x in range(x0+23,2483,31):
            R(x,y+9,3,24,'bdc5bc')
            R(x+4,y+10,21,19,q.choice(['ffe4a1','7796a2','2a596e','cfe2cf']),.35)
            L('d2e0cd',1,(x,y+25),(x+30,y+25))
            if q.random()<.07:E(x+6,y+20,1.9,4,'fbe6ba')
    Q(g(-662,-583,'fffbc9 94b3b3 fef5de'),(261,-646),(993,-671),(1021,-609),(292,-570))
    Q(grad(283,-654,743,-546,'37616b 0f2538 447585'),(271,-639),(998,-662),(1015,-637),(294,-600))
    for i in range(23):
        xx=291+i*31;L('d5e6cc',4,(xx,-642-i),(xx+10,-602-i*1.5))
    # Bulb, red load line, ivory topsides and lifeboats
    for j in range(4):E(1092,-5+j*9,1000,29,'152937',a=.35-.069*j)
    hull=((0,-283),(492,-300,841,-358,2341,-365),(2360,-27),(214,-13),(120,-20,128,-124,0,-283))
    Q(h(10,1964,'fff5cb e6d2ad c4c6bb 738e9b c2cbc0 60798b'),*hull)
    c.save();clip(*hull)
    Q(g(-302,-20,'00273c51 28627085 35344f68 92354963'),(-20,-351),(2401,-368),(2433,-14),(-20,-3))
    Q(g(-84,-23,'13233a 1b3242 a3422a ba5526'),(-70,-144),(277,-43,593,-93,2251,-129),(2293,81),(-76,75))
    for j in range(4):
        for k in range(91):
            x=134+k*31;y=-203+28*j-34*sin(x*.00095)
            E(x,y,5.3,5,'24384d')
            L('f0e0c3',1.7,(x-4,y+4),(x+4,y+4))
    for k in range(13):
        x=348+k*170;y=-293-33*sin(x*.001)
        R(x,y,153,52,'243747',r=22)
        Q(g(y,y+55,'fff0cd fd9021 d04d17 76392a'),(x+3,y+16),(x+141,y+6),(x+134,y+52),(x+32,y+49))
        R(x+18,y+12,104,15,'fff0db',r=6)
        R(x+25,y+12,85,8,'263441',r=4)
        for b in (27,113):R(x+b,y,4,52,'724730')
    end()
    for j in range(5):L('f8f0ce',1.9,(0,-283-5*j),(492,-300-5*j,841,-358-5*j,2341,-365-5*j))
    for x in range(0,335,17):L('8f8464',1.7,(x,-283-x*.06),(x,-303-x*.06))
    for i in range(3):
        x=83+25*i;y=-249+i*5
        E(x,y,12,6,'2b3b46')
        L('2d333c',1.7,(x,y),(x+193,-48,946+i*107,-80))

    # Jetty
    R(860,-74,1820,61,g(-73,-13,'efd8a8 715a55 233847 2f3d40'))
    for x in range(875,2410,81):R(x,-60,24,83,'182a32')
    for i in range(31):
        x=q.uniform(890,2104)+42*t
        E(x,-103,3.4,3.5,'573e2f')
        R(x-4,-99,8,14,q.choice(['d35329','172c37','c4c4bf']))
        L('11293c',3,(x-4,-73),(x,-87),(x+4,-73))
    end()
    for i in range(4):
        x=i*1097-1800+2105*t
        R(x,820,46,401,h(x,x+46,'132733 31505c 785d4c'))
        R(x-7,803,61,27,'172730',r=4)
    L('1d3340',33,(-15,911),(2023,812));L('ffe4a3',4,(-15,894),(2023,795))
    halo(221,247,830,'ffe0a7',.23)

def tree(x,y,s,seed,t,back=False):
    q=random.Random(seed)
    start(x,y,s)
    trunk='494d45' if not back else '556965'
    for i in range(9):
        a=q.uniform(-92,92);b=q.uniform(-224,-106)
        L(trunk,q.uniform(2,7),(0,0),(3,-87,a,b))
    for i in range(46):
        a=q.uniform(-109,109);b=q.uniform(-249,-129)+a*a*.003
        k=q.uniform(21,43)
        v=q.choice(['203f39','2a5246','45724d','688351'] if b>-169 else ['618549','7a9647','879b46','b0b65a'])
        if back:v=q.choice(['546f56','668852','7e974f','acb553'])
        a+=sin(t*7+i*4)*1.7
        E(a,b,k,k*.7,v)
        for j in range(6):
            xx=a+q.uniform(-k,k);yy=b+q.uniform(-k*.69,k*.57)
            E(xx,yy,k*.38,k*.21,v)
            leaf(xx-6,yy-2,k*.58,q.uniform(-180,8),'eddb85',q.uniform(.08,.57))
    end()
def runner(x,y,t):
    f=t*tau*4
    start(x,y-58-4*abs(cos(f)),.63,8)
    for side in [0,1]:
        d=f+side*pi
        k=sin(d)
        xk=24*k+14
        yk=sqrt(53**2-xk*xk)
        xa=xk-26+21*cos(d)
        ya=yk+sqrt(51**2-(xa-xk)**2)
        L('162d36' if side==0 else '273b45',18,(0,-9),(xk,yk),(xa,ya))
        L('a55034',13,(xa,ya),(xa+24,ya+5))
        L('fff5c4',4,(xa-4,ya+8),(xa+30,ya+10))
        L('89443a' if side==0 else 'e8a576',14,(0,-67),(-32*k,-36),(20-32*k,-67+11*k))
        if side==0:
            Q('cc5735',(-19,-75),(9,-96,25,-70),(13,-5),(-22,-8))
            E(9,-95,15,20,'aa5e42');E(7,-107,18,11,'133540')
            L('112f39',5,(14,-103),(38,-104))
    end()

def terrace(t):
    harbor(t)
    # Through the riverside terraces, a stepped industrial-shell bridge
    start(1140-308*S(t,0,.75),785+213*t,.96+.12*t,-2)
    q=random.Random(49)
    for j in range(4):
        x=-990+180*j;y=51-194*j
        R(x,y-165,2031,192,h(x,1281,'234546 47706b 203f44 243c46 162d38'))
        for i in range(39):
            X=x+54*i
            R(X,y-161,49,134,q.choice(['b9d6c7','517571','dbe9cd','0a2b3c','5a9093']),.17)
            R(X,y-165,3,201,'9bac91',.56)
        for i in range(8):
            xx=x+265*i
            R(xx,y-189,47,199,'bbae8e')
            R(xx+37,y-189,10,199,'6f665d')
        Q('172f36',(x,y-167),(851,y-167),(613,y-115),(x,y-121),a=.6)
    
    for j in range(5):
        # Layered overhanging concrete strata
        x=-996+187*j; y=74-195*j
        xr=1234-105*j
        Q('1a2e32',(x,y),(xr,y-12),(xr+204,y+40),(x+198,y+46))
        if j<4:Q('435656',(x-146,y-80),(x-22,y-13),(x+210,y-154),(x+40,y-214))
        for i in range(5):
            if j==1 and i==2:continue
            xx=x+23+i*(xr-x)/4
            tree(xx,y-14,.38+q.random()*.22,i*137+j,t,j>2)
        for i in range(16):
            xx=x+(i+.5)*(xr-x)/16
            a=q.uniform(26,58)
            E(xx,y-11,a*1.7,a*.54,q.choice(['36533e','5b7948','869343']))
        if j==1:
            # Book held above the balustrade
            E(145,y-115,14,17,'bb7947')
            R(125,y-102,38,76,'edb450')
            E(140,y-129,16,13,'1c3737')
            L('935546',10,(147,y-118),(165,y-87),(183,y-105))
            Q('fff0d1',(162,y-121),(182,y-116),(200,y-127),(194,y-104),(178,y-100),(159,y-111))
            Q('fff9da',(176,y-103),(184+13*sin(7*t),y-134),(191,y-123))
        if j==0:
            R(-1800,y+47,3400,885,g(y+60,y+400,'c7b181 dcc28e 556a64'))
            for n in range(22):L('775445',1,(x+150*n,y+50),(x+228*n-777,y+551),a=.6)
            runner(-859+1858*t,y-13,t)
        for i in range(5):L('bdb698',1.6,(x,y-28-9*i),(xr,y-28-9*i))
        for i in range(18):
            xx=x+(xr-x)*i/17
            R(xx,y-77,5,78,'77786b')
        L('534e49',5,(x,y-81),(xr,y-81))
        R(x-22,y-13,xr-x+54,43,h(x,xr,'fff0c8 e1d4b1 c9beaa f9e1b6'),r=4)
        for i in range(25):
            xx=x+(xr-x)*i/25
            R(xx,y-12,1.5,41,'6c685f',.36);E(xx+10,y,1.9,1.9,'696256',a=.53)
        Q(grad(x-22,y-7,x+160,y-120,'cbb588 917856 84725d'),(x-22,y-13),(x-146,y-80),(x-146,y-41),(x-22,y+30))
    for side in (-1,1):
        # broad diagonal stair ribbons with glass parapets
        for i in range(3):
            k=1 if i%2==0 else -1
            xa=side*(469+206*(k+1)); xb=side*(469+206*(-k+1))
            ya=75-i*195
            for j in range(25):
                u=j/25;xj=xa*(1-u)+xb*u
                R(xj-12,ya-u*195-20,26,26,'b8ab93')
            L('f3dbb4',34,(xa,ya),(xb,ya-195))
            L('a9987d',6,(xa,ya+15),(xb,ya-180))
            L('fff4d5',4,(xa,ya-71),(xb,ya-266))
            Q('b2d7c9',(xa,ya),(xb,ya-195),(xb,ya-261),(xa,ya-66),a=.44)
            for k in range(8):
                u=k/7;xx=xa*(1-u)+xb*u
                L('5a645b',2,(xx,ya-u*195),(xx,ya-u*195-70))
    end()
    # near park trees and sun through the leaves
    start(-690*t,290*t)
    for x in (-134,2270):
        L('223d34',83,(x+92,1236),(x+202,494,x+25,91),(x-124,-359))
        for i in range(4):branch(x+54,75+i*80,398,-34+i*14,'e31b4034',i+17,t)
    end()
    for i in range(3):branch(2030-328*t,1117,390,201+i*14,'ed102d33',i+787,t)
    halo(158,175,883,'ffce7e',.43)
    motes(t)
def window(x,y,w,hh,t):
    R(x-32,y-24,w+64,hh+71,'3b3131')
    R(x-17,y-9,w+34,hh+41,'98755c')
    R(x,y,w,hh,g(y,y+hh,'92c6c7 fff3c2 ffd783 c07943'))
    for i in range(3):
        branch(x+w*.49,y+hh,hh*.59,-90+38*i-31,'8b776716',i,t)
    for i in range(5):R(x+(w-7)*i/4,y,7,hh,'553e34')
    for i in range(6):R(x,y+(hh-7)*i/5,w,7,'5d4637')
    R(x-35,y+hh+17,w+68,14,'b78352')
def fibres(t):
    z=.88+.38*S(t,.25,.96)
    e=1-S(t,-.08,.83)
    R(0,0,1920,1080,g(0,1049,'1d2231 64322f 312126 2d1824'))
    start(-345*e,-133)
    q=random.Random(777)
    for j in range(35):
        for k in range(21):
            R(-110+122*k+61*(j%2),38*j,118,35,q.choice(['aa694c','6b463b','764139','55312d']),.5)
    for i in range(6):
        x=-336+i*524
        R(x-34,60,76,1100,h(x-26,x+42,'835646 432c34 382331'))
        window(x+90,215,343,611,t)
    for x in range(-90,2451,780):
        L('27303c',19,(x,260),(x+190,123),(x+483,271),(x+530,112),(x+725,221))
    R(-20,241,2585,31,'291f2a')
    end()
    R(0,887,1920,194,g(890,1070,'45242b 885744 423638'))
    for i in range(14):L('39282e',2,(202*i-339*e,897),(315*i-1110-537*e,1091))
    for i in range(4):
        x=162+i*524-345*e
        Q(g(96,1067,'24ffe589 55ffc465 65ffc266'),(x,86),(x+251,86),(x-211,1096),(x-543,1096))
        Q('fff0ab',(x,849),(x+301,849),(x+188,1134),(x-415,1134),a=.39)
        halo(x+163,341,425,'ffad52',.39)
    start(942,542,z)
    # Cotton threads are suspended on staggered longitudinal rails.
    # Red knots and sloping yarn chords trace a continuous collar at one viewpoint.
    for i in range(242):
        u=i/241
        x=-748+1496*u
        d=.38+1.09*(.5+.5*cos(10.67*u))
        X=x-(d-.8)*e*1433-302*e
        y=-164+342*sin(4.38*u-.61)
        Y=338-466*u+133*sin(u*5-1)
        l=370+81*d
        vx=(.5-u)*191+e*(d-.5)*395
        v=2*sin(i+t*5)
        L('fff4c4',1.8*d,(X+vx,-745),(X,y),(X-vx+v,l),a=.52+.28*d)
        L('812d22',2*d,(X-vx+v,l),(X-vx+v,l+16),a=.73)
        E(X-vx+v,l+17,4*d,2,'1e1c27')
        L('a81820',5.7*d,(X,y-34*d),(X,y+26*d))
        E(X-2,y-23,3*d,7*d,'ff5137')
        if i%3==0:
            L('ba2918',2*d,(X,y),(X-100*sin(u*6),Y),a=.92)
        if i%7==0:
            L('d5522a',1.4,(X,y-222),(X+198,y-153))
        if i%5==0: L('eee3b2',1,(X+2,y-42),(X+12,y+173),a=.54)
    end()
    # A visitor stops on the central axis
    start(1822-1120*e,1107,1.16+.45*e,-4+3*t)
    Q(g(-476,97,'112535 0d202e 131c29'),(-391,94),(-350,-208,-295,-227,-93,-300),(-86,-438),(93,-437),(95,-301),(321,-229,394,-158,432,51))
    Q(h(-213,123,'f1ae5b 211e25 323037 101823'),(-153,-208),(-199,-366,-242,-628,-94,-747),(-32,-813,116,-754,143,-667),(229,-534,153,-332,184,-143),(92,-116,-35,-131,-153,-208))
    L('ffc683',5,(-197,-431),(-237,-685,-98,-807,-5,-768),a=.75)
    end()
    halo(303,168,623,'ffd98a',.24);motes(t,202)

def tailor(t):
    # Mechanical constraints. Fabric advances while the needle clears the surface.
    # The three bursts end with the needle locked down for the corner.
    sec=t*3
    palette='292932 65544e e7c481 fff6c8 796962 2e3040 615352 fdd788 433934'
    coldb='32232a 77625b fff6bb c59264 211a26'
    z=1.04+.135*t
    start(976+62*t,668-39*t,z,-5)
    q=random.Random(1371)
    shift=0;n=0
    for a,b,k in [(.10,.74,4),(.94,1.6,5),(1.94,2.64,6)]:
        u=min(1,max(0,(sec-a)/(b-a)))
        f=k*u
        n+=sin(pi*f)**2;shift+=floor(f)+S(f%1,.34,.66)
    m=S(sec,1.62,1.71)-S(sec,1.85,1.93)
    rot=7-27*S(sec,1.69,1.86)
    R(-1305,-1108,2692,1957,grad(-480,-614,555,120,'102739 1e4e65 1f4259 14354b 0e2033'))
    start(0,0,1,rot)
    R(-1500,-1110,3120,1968,grad(-530,-589,820,568,'15354d 091931 285065 183349 071528'))
    # Shantung weave
    for j in range(554):
        x=-1281+j*4.4+(shift*30)%4.4
        y=-1057+j*3.7
        L('79c5c5',q.uniform(.32,1.5),(x,-1114),(x+102,986),a=q.uniform(.04,.19))
        L('f0e3b8',q.uniform(.32,1.38),(-1572,y),(1579,y-178),a=q.uniform(.03,.12))
    for j in range(-8,8):
        for k in range(-14,9):
            x=k*142+j%2*71+shift*30;y=j*119
            if abs(y)<105:continue
            L('6bafaa',1.6,(x-27,y),(x,y-57),(x+27,y),(x,y+52),(x-27,y),a=.28)
            for u in (0,90,180,270):
                leaf(x,y,26,u,'9fcabc',.22)
    R(-1390,-211,2950,462,g(-212,248,'00031022 01000000 8b000014 9d03112d 00021031'))
    # The unwound welt and an arc about the pin for the change of direction
    angle=27-27*S(sec,1.69,1.86)
    xcorner=(shift-9)*30
    start(xcorner,-max(0,-xcorner)*tan(radians(angle)))
    def strand(yy,k,v):
        L(v,k,(-2051,yy),(0,yy),(1609,yy+1609*tan(radians(angle))))
    strand(11,114,'0b111f')
    strand(-4,115,'84262a')
    strand(-9,93,'c63629')
    strand(-27,48,'f54d28')
    strand(-43,16,'ffa05f')
    strand(-57,5,'ffdf81')
    strand(28,4,'ff7833')
    for j in range(-105,80):
        x=18*j
        y=max(0,x)*tan(radians(angle))
        L('ffb368',2,(x-8,y-46),(x+12,y+27),a=.4)
        L('72303b',1,(x-2,y-46),(x+16,y+29),a=.72)
    for j in range(35):
        x=30*(j-10);y=max(0,x)*tan(radians(angle))
        if x > -xcorner-3:
            E(x,y,5,3,'63151e')
            L('ffd589',3.1,(x+2,y),(x+26,y+(tan(radians(angle))*24 if x>=0 else 0)))
    end();end()
    # Foot shadow & bevel
    halo(73,42,503,'070714',.82,.44)
    halo(87,-83,251,'14152b',.8,1.17)
    start(0,-49*m)
    R(-157,-1068,258,861,h(-157,101,palette),r=29)
    R(-219,-493,372,289,h(-219,162,palette),r=58)
    R(-208,-321,373,18,g(-321,-299,'302330 fff1b5 695249'))
    R(-156,-292,257,178,h(-156,101,palette),r=25)
    R(-108,-242,184,131,g(-249,-115,'342e2d 8e704b f9d490 513c33'),r=19)
    # Broad pressure shoe with central slot
    bot=((-329,-71),(-324,-173,-230,-187,-154,-190),(123,-203),(277,-183,282,-73,306,-32),(324,12,220,25),(68,25),(37,16,50,-23),(61,-68,18,-66),(-41,-67),(-70,-60,-57,-6),(-68,14,-307,24),(-347,15,-329,-71))
    start(0,29)
    Q(h(-343,317,coldb),*bot)
    end()
    Q(grad(-260,-214,14,64,'fff1bb 473932 b48e62 5a463b d7a76c fff0be c6925e 604834'),*bot)
    L('fff6b7',5,*bot,bot[0],a=.76)
    # Needle channel
    E(183,-111,37,25,'41362b')
    E(182,-109,31,21,g(-132,-88,'8e663f ffffa5 6c493e'))
    L('473933',6,(163,-99),(205,-122))
    for i in range(37):
        x=q.uniform(-273,-109);y=q.uniform(-112,-16)
        L('fff7d2',.8,(x,y),(x+q.uniform(5,66),y-14),a=.45)
    end()
    # Needle, clamp and silk thread
    up=218*n+175*S(sec,2.64,2.73)
    start(0,-up)
    Q(h(-14,12,'502e25 ffebb2 feffdd 776140 191728'),(-15,-282),(12,-282),(10,-16),(0,5),(-11,-26))
    L('301924',5,(0,-48),(0,-31))
    R(-56,-1086,107,825,h(-56,53,palette))
    R(-96,-413,195,157,h(-100,98,coldb),r=18)
    R(-117,-378,212,84,h(-125,104,palette),r=14)
    E(-66,-337,35,34,g(-371,-302,'8c633c fff4be 745641'))
    L('281a1c',7,(-84,-320),(-44,-350))
    L('ffdfa2',3,(223,-1067),(50,-605),(0,-37))
    end()
    tail=S(sec,2.78,2.95)
    L('ffcf71',3,(0,-40-up),(8+39*n,-23-177*tail,n*28+28*tail,-125*tail),(37*tail,-113*tail))
    halo(-231,-62-51*m,120,'fff2a4',.56,.18)
    halo(-231,-63-51*m,37,'fff7bb',.92)
    # snip
    if sec>2.65:
        start(330+1194*(1-S(sec,2.65,2.78))+715*S(sec,2.82,3),-75,1,-9)
        for a in [1,-1]:
            start(0,0,1,a*15*(1-S(sec,2.69,2.78)))
            Q(g(-19,67,'fff0c8 bfa281 3c3336 ffea9a'),(-377,-3),(-42,-45),(387,-30),(371,12),(11,8))
            L('ffefbc',4,(-377,-3),(321,8))
            end()
        E(0,-17,26,26,g(-46,7,'c2833a fff3b8 543d34'))
        end()
    end()
    halo(1677,138,955,'ffcb78',.23)
    motes(t,51)

def gatehouse(x,y,s):
    start(x,y,s)
    q=random.Random(49)
    R(-434,-1211,866,1242,g(-1112,0,'c17250 8f5239 7f392f'))
    for i in range(37):
        for j in range(10):
            R(-471+j*93+i%2*41,-1207+34*i,90,30,q.choice(['421f24','fab768','d06c48','84322d']),.31)
    for i in (-1,1):
        x0=i*387
        R(x0-47,-1220,107,1234,h(x0-54,x0+56,'855f4a d59160 bf875e 774139'))
        R(x0-53,-615,119,131,g(-615,-478,'6e4032 e7ab76 cb7145'))
        R(x0-59,-867,138,76,'ae6c48')
    R(-293,-690,591,704,'6a392e')
    R(-274,-670,540,683,'261923')
    for side in [-1,1]:
        R(side*127-115,-488,228,478,h(side*127-115,side*127+120,'4e2826 311c22 473028'))
        for j in range(2):
            x0=side*127-86
            y0=-468+j*231
            R(x0,y0,173,197,'674339')
            R(x0+5,y0+8,165,188,'24191c')
            R(x0+12,y0+18,148,167,'492929')
        E(side*45,-242,16,16,'b0793e')
        E(side*45,-222,18,24,'f9bc67',4)
        R(side*304-37,-694,81,696,h(side*304-37,side*304+48,'734c43 fbd291 bc8765 a36044'))
        for j in range(8):
            R(side*304-41,-698+j*99,86,3,'7b4d38')
    R(-249,-655,490,125,g(-655,-529,'283f44 19202a'))
    for j in range(9):
        L('ac7451',3,(-239+54*j,-655),(-179+54*j,-532))
        L('a26d47',3,(-239+54*j,-532),(-179+54*j,-655))
    Q(g(-998,-750,'fdc780 af7558 754032'),(-364,-696),(-322,-771,-200,-759,-146,-822),(-67,-943,74,-938,148,-823),(219,-758,316,-772,364,-696))
    for j in range(3):
        L(['623224','ffd9a1','cd9564'][j],[64,44,18][j],(-384,-746),(-226,-722,-173,-973,0,-964),(198,-956,190,-735,384,-746))
    E(0,-805,90,67,'784630')
    E(0,-806,78,54,'f1ae63',9)
    for i in range(8):leaf(0,-806,49,45*i,'da8c50')
    for yy,w in [(-698,734),(-724,792),(-672,701)]:
        R(-w/2,yy,w,22,g(yy,yy+22,'f9c78e c2845f 563231'))
    end()
def woman(x,y,z,t,face=False,other=False):
    f=t*30
    q=random.Random(409)
    turn=0 if other else S(t,.26,.5)-S(t,.62,.82)
    start(x,y-8*abs(sin(f))*z,z,-2+2*sin(f*.5))
    # tailoring
    cloth='efb650 8b3f27 ed9d55 ffc37d 984934' if other else '103143 1d475d 0a2238 224963 0b2036'
    edge='855540' if other else 'd23e29'
    Q(g(327,824,'111c33 132537 0c1325'),(-113,258),(-151,519,-238,616,-251,1365),(258,1365),(222,585,131,442,113,288))
    for side in (-1,1):
        start(side*178,104,1,side*6+8*sin(f)*side)
        R(-32,277,60,111,g(301,411,'a75842 f2ac71 98452b'),r=29)
        if side==1 and not other:
            L('342228',13,(-55,459),(-38,277,44,329,53,444))
            R(-113,427,264,163,g(417,596,'b2301b 771d1d 3b1b22'),r=19)
            R(-23,463,59,19,'f3b15c')
        R(-54,-23,102,349,h(-54,54,cloth),r=43)
        R(-54,285,103,9,edge)
        end()
    Q(h(-212,224,cloth),(-195,85),(-181,49,-67,45,-59,6),(59,6),(87,48,161,37,204,82),(117,267),(172,412),(-173,396),(-114,263))
    L('eff0bc',1.8,(7,35),(13,259),(0,401),a=.35)
    L('fcdbac',5,(-195,86),(-153,35,-68,62,-48,15),a=.65)
    Q('162530',(-176,74),(-34,117,27,129,152,61),(44,133,-129,180,-176,74),a=.23)
    for j in range(130):
        xx=q.uniform(-149,149);yy=q.uniform(85,331)
        L('e8ceac',.8,(xx,yy),(xx+24,yy-20),a=.15)
    # neck and high collar
    Q(h(-48,62,'f7b878 e08d5b 713635'),(-48,-116),(-40,32),(42,25),(50,-126))
    Q(h(-65,68,cloth),(-66,-26),(0,3,66,-31),(75,40),(0,85,-76,46))
    L(edge,10,(-66,-26),(0,3,66,-31))
    L('f39c70',2.5,(-66,-29),(0,0,66,-34))
    L(edge,8,(-76,46),(0,85,75,40))
    L('f79e60',2,(-76,43),(0,82,75,37))
    # Nape, hair and turning profile. A pearl catches the street light.
    start(-18*turn,-106,1,-7*turn)
    start(-43*turn,3,.45+.55*turn,0,1)
    start(0,0)
    Q(h(-132,58,'ffe9af f2b471 c67a57 7e3d38'),(-74,-74),(-109,-53,-82,-20,-102,1),(-122,17,-114,18,-95,25),(-97,36,-88,38,-90,45),(-91,54,-81,58,-80,69),(-76,91,-48,84,-8,72),(35,48,50,-18,50,-74))
    Q('4c2925',(-94,-19),(-84,-32,-64,-31,-58,-24),(-76,-27,-94,-19))
    L('542e27',3,(-99,-10),(-83,-3,-74,-13))
    Q('9c372d',(-95,36),(-82,37),(-93,42))
    end()
    end()
    xh=-109+54*turn
    Q(h(xh,131,'ac6745 442530 241a25 211b21 101826'),(xh,5),(xh-25,-117,-71,-168,17,-152),(118,-141,143,-18,78,61),(35,119,-77,88,xh,5))
    if turn>0:
        Q('261c28',(xh-42,-51),(xh-34,-110,xh+30,-135,xh+75,-125),(xh+68,4),(xh+28,-60,xh-42,-51),a=turn)
    for i in range(43):
        xh0=xh+q.random()*96;y0=q.uniform(-132,-56)
        L(q.choice(['e1a266','a0826d','090d22']),q.uniform(.5,1.7),(xh0,y0*.55),(xh0,-21,0,61,75,8),a=.29)
    L('fcd990',3,(xh,-67),(xh+17,-115,-52,-150,-6,-150))
    if turn>.08:
        E(xh+6,15,13,23,'c27252',a=turn)
        E(xh+8,36,8,8,'fff2b7',a=turn)
        L('ffcb77',3,(xh+8,39),(xh+10,65),a=turn)
        E(xh+10,68,7,11,'fff4cf',a=turn)
    if other:
        Q(g(-58,228,'271a1a 251a23 361c22'),(-112,-17),(-172,142,-124,200,-136,273),(25,293,162,237,114,108),(101,-52))
        E(0,-120,161,24,'e1a85c')
        R(-105,-191,226,75,g(-191,-124,'ffbf64 b07a41'),r=26)
        R(-111,-149,234,28,'5c3826')
    else:
        start(6+83*turn,16)
        E(6,16,75,68,rad(-25,-9,106,'704236 30202b 101622'))
        for i in range(12):E(i-3,19,73-i*3,65-i*3,'c89966',1,.18)
        L('f4bb68',5,(-99,33),(89,-32))
        for i in range(3):E(80+i*9,-33+i*3,7,7,'fff4cb')
        end()
    end()
    if not other:halo(-43,-13,134,'ffbe62',.97*exp(-((t-.28)/.07)**2),.25)
    end()
def fashion(t):
    R(0,0,1920,1080,g(0,994,'ffcc7f e4a866 542b32'))
    for i in range(6):gatehouse(-623+771*i-1021*t,924,.92)
    R(0,925,1920,315,g(925,1090,'874d42 e39c5b 50322e'))
    # Storefront, brass mullions slide by faster than masonry
    c.save();xx=836-815*t
    c.clipRect(sk.Rect.MakeXYWH(xx,0,1612,1080))
    for j in range(3):gatehouse(1100+j*619-842*t,923,.81)
    R(xx,0,1705,1080,grad(193,800,1920,340,'152330 364e5c b88c65'),.58)
    woman(1180-681*t,410,.68,t,True,True)
    woman(1362+434*t,385,.73,t,False)
    for j in range(3):
        x=1012+j*413-973*t
        Q('ffeea6',(x,0),(x+94,0),(x-343,1107),(x-447,1110),a=.15)
    R(xx,0,1802,1080,'203948',.32)
    end()
    for k in range(5):
        x=xx+k*572
        R(x-63,0,98,1100,h(x-63,x+31,'42252b 2d201f c78740 7c4732 251921'))
        R(x-57,0,6,1080,'ffce72')
    halo(344,37,911,'ffcb60',.53)
    z=1.03+3.9*(1-S(t,-.09,.54))-.27*S(t,.66,1)
    tx=929+147*S(t,.05,.39)+224*S(t,.61,1)
    ty=493-159*S(t,.08,.5)-41*S(t,.69,1)
    woman(tx,ty,z,t)
    woman(-1426+1000*S(t,.08,.33)+1236*S(t,.35,.75)+40*S(t,.8,1),ty+74,z*.94,t,False,True)
    bokeh(224,32,-211*t,size=15);motes(t,67)
    halo(88+114*t,663,523,'f89f59',.27)

def bass(x,y,t):
    start(x,y,1,-10+2*sin(t*tau*2))
    L('9a6a4b',10,(0,-20),(0,-176))
    outline=((0,-95),(-263,-95,-298,-301,-172,-439),(-128,-487,-129,-543,-169,-577),(-198,-608,-180,-793,0,-822),(180,-793,198,-608,169,-577),(129,-543,128,-487,172,-439),(298,-301,263,-95,0,-95))
    Q(rad(96,-497,394,'d78a40 b9692f 8a3523 421e20 1f1823'),*outline)
    L('f8a950',6,*outline)
    Q(h(-56,54,'161425 36272e 211a24'),(-24,-1286),(-60,-531),(54,-531),(27,-1284))
    Q('201a23',(-64,-363),(68,-363),(15,-106),(-18,-106))
    for i in (-1,1):
        u=i*128
        L('341927',9,(u-26,-512),(u+13,-551,u+23,-375,u+68,-423))
    R(-91,-420,173,21,'f2ad63')
    for i in range(4):
        L('fff5ba',2,(i*9-17,-1326),(i*29-45,-402),(i*19-29,-297))
    end()
def shoes(x,y,t,side):
    halo(x+65,y+8,231,'0a0710',.91,.135)
    start(x,y,1,-5+5*sin(t*8*pi+side*.85))
    if side:
        R(-29,-277,92,249,h(-24,46,'672c23 c27751 f4aa6f'))
        Q(g(-529,-150,'411b29 7c1726 461d2b'),(-113,-558),(52,-666),(158,-204),(60,-168,-88,-143,-119,-164))
        Q(g(-134,-6,'e2602c 882038 3c1931'),(-51,0),(-49,-141),(1,-94,16,-52,99,-60),(148,-92,247,-36,221,-10),(105,0),(8,-52,-36,-46,-27,0))
        L('ffc164',4,(100,-60),(157,-83,226,-37,221,-14))
    else:
        Q(h(-95,76,'081024 242339 110e1f'),(-89,-624),(94,-575),(58,-72),(-67,-69))
        Q(g(-135,-23,'35242b 63443d 201421'),(-58,-13),(-66,-116),(33,-164,61,-84),(111,-35,213,-73,208,-3))
        L('f4a248',5,(64,-84),(111,-35,213,-73,208,-3))
        R(-63,-27,271,23,'0c0e1a',r=9)
        for j in range(5):L('a68a7a',4,(18+j*16,-88+j*9),(48+j*16,-109+j*9))
    end()
def brass(t):
    R(0,0,1920,1080,g(0,1080,'0b1124 412133 130f20 0d1421'))
    for j in range(24):
        x=j*112-217*t
        R(x,-12,112,862,h(x,x+112,'271824 50212b 5d2630 34192a 1d1326'))
    Q(g(0,853,'9bffbc67 0cff8945'),(1248,0),(1334,0),(817,852),(-105,852))
    R(0,807,1920,291,g(807,1104,'8a4030 3f2725 140f20'))
    for i in range(21):L('eb7c44',2,(-238+i*124,811),(-79+i*127,1150),a=.32)
    for x in [300,1140,1680]:
        start(x-296*t,-86)
        L('31222a',12,(0,0),(0,262))
        Q(g(162,418,'af5027 eea149 ffd37b'),(-73,203),(67,203),(141,382),(-136,382))
        E(0,382,138,31,'fff2b3')
        halo(0,381,467,'ffaa46',.7)
        end()
    bokeh(901,59,-141*t,size=48)
    bass(821-179*t,1037+26*t,t)
    shoes(1369-293*t,947,t,0)
    shoes(1720-276*t,923,t,1)
    for x in [1179,2057]:
        L('231523',24,(x-307*t,568),(x-339*t,932))
    R(1149-297*t,462,1310,124,g(463,578,'b65d39 603237 151629'),r=24)
    R(1136-297*t,-12,1410,532,h(1136-297*t,1940,'4d1a2b 7b2636 4e1529 291623 652031 451622'),r=26)
    R(1142-297*t,494,1325,10,'e89b47')
    R(1142-297*t,474,1334,3,'da934e')
    for j in range(10):
        x=1164-297*t+97*j
        Q('1e1020',(x,459),(x+46,48),(x+63,469),a=.39)
    halo(1533-242*t,522,680,'ffa53d',.22)
    # Trumpet in B flat, written E4,E4,G#4,B4
    u=S(t,.32,.99)
    start(728-322*t-939*u,592-94*t-218*u,1.12+.14*t,-7+1.2*sin(t*4))
    brass1='653924 fba849 fffcc7 c46d31 612018 a74b24 ffc157 772a1a'
    brass2='402331 935329 fdeb8f fffad4 8e401f 311921 a24a1b f8a341'
    # bell pipe and secondary tuning loop
    R(-1531,-151,1971,102,g(-151,-49,brass1),r=42)
    L('f4b45e',48,(-260,-29),(-640,-29),(-821,-29,-833,152,-635,152),(462,152))
    L('79321d',18,(-260,-15),(-635,-15),(-808,-15,-807,166,-637,166),(350,166))
    L('fff9b1',9,(-260,-44),(-640,-44),(-821,-44,-833,138,-635,138),(462,138))
    R(-358,-19,898,82,g(-19,63,brass2),r=31)
    L('dd8d33',67,(413,151),(602,139,607,20,431,23))
    L('fff8b6',9,(403,132),(567,114,557,46,431,42))
    # hand at the rear of the valve cluster
    Q(g(-672,-160,'7a3d2e d6854e 6e2f29 2e1828'),(-817,-838),(-687,-308),(-338,-176,-78,-117,18,-156),(156,-173,221,-421,-127,-508),(-361,-564,-700,-845))
    s=t*4
    a=S(s,.665,.73);b=S(s,1.4,1.48)
    for j in range(3):
        key=[1-a,1,a-b][j]
        x=-321+167*j
        y=-315+53*key-3*cos(s*11+j)
        R(x-58,-211,114,482,h(x-58,x+56,brass2),r=29)
        for yy in [-229,212]:
            R(x-67,yy,135,59,h(x-67,x+68,brass1),r=12)
            for i in range(19):R(x-55+i*6,yy+14,2,31,'4b2821',.44)
        R(x-24,y,49,-197-y,h(x-24,x+24,brass2))
        R(x-61,y-4,122,32,h(x-61,x+61,brass1),r=12)
        E(x,y,61,18,'ffdf94')
        E(x,y-1,50,13,'fff5c4')
        start(x,y-8,1,-9)
        Q(grad(-141,-106,52,-185,'622326 b76849 faba74 ffe7aa'),(-267,-431),(-79,-301,35,-199,39,-117),(57,-21,32,5,-15,1),(-91,1,-89,-88,-111,-121),(-131,-139,-221,-157,-205,-273))
        E(20,-61,18,40,g(-98,-19,'ffe7ae e09e70'))
        L('a75b3c',4,(-72,-121),(-54,-136,-19,-147),a=.65)
        end()
    for x in [-437,-204,-32,287]:
        R(x,-155,37,112,h(x,x+36,brass1),r=7)
    # Bell flare, engraved edge and reflection
    Q(g(-438,245,'582627 d78630 efb33a ffec9d 9e531c 592020 2d1524 c57524 ffa139'),(303,-151),(725,-143,736,-299,885,-476),(888,304),(747,147,712,-48,303,-49))
    L('fff0a1',9,(337,-149),(684,-142,742,-277,886,-468))
    L('fcd586',6,(431,-110),(645,-111,736,-183,788,-213),a=.78)
    E(897,-88,206,407,h(695,1100,'b55822 fee789 db8634 ffea87'))
    E(901,-86,192,389,rad(826,-91,403,'190f1b 41151a 80421b cb7324 ffc863'))
    E(901,-86,193,391,'fff0a1',5)
    E(901,-86,198,397,'803516',3)
    Q('f7a134',(842,-358),(1056,-71,1019,152,922,238),(1133,172,1101,-297,842,-358),a=.24)
    halo(825,-422,193,'ffcc5f',.79)
    halo(793,-393,322,'ffe688',.83,.05)
    end()
    motes(t,107)

def draw(canvas,n,t):
    global c
    c=canvas
    start()
    {3:breakfast,5:coffee,13:boat,14:terrace,15:fibres,16:tailor,17:fashion,18:brass}[n](t)
    end()

if __name__=='__main__':
    import sys, time
    for n in map(int,sys.argv[1:]):
        st=time.perf_counter()
        for j,t in enumerate((.05,.55,.95)):
            s=sk.Surface(960,540)
            cc=s.getCanvas();cc.scale(.5,.5)
            draw(cc,n,t)
            s.makeImageSnapshot().save(f'work/cult{n}_{j}.png',sk.kPNG)
        elapsed=(time.perf_counter()-st)*1000/3
        print(n,round(elapsed,1))
