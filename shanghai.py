from bike import *
def crossing(c,n,t):
    duration={21:3,24:3}
    if n in duration:
        out=n==24
        heavens(c,3 if out else 0,t)
        strip(c,'west' if out else 'east',470,.99,110-189*t,True,t)
        y=652
        rect(c,-10,y,1940,450,grad(0,y,0,1100,'283949','192437','475765'))
        for j in range(12):
            d=j**1.8
            line(c,0,645+d*6,1920,645+d*6,'d1a97c',1,.25)
        speed=392/.75;seam=44
        s=t*3
        dist=(s-1)*speed
        dx=seam-196+dist
        shift=(820-1.65*dx) if not out else 833-1.65*dx+140*sin(t*3)
        if out:zoom(c,1.35+ease((t-.48)/.52)*1.37,1152,629,-90*t,0)
        else:zoom(c,1.05+.18*ease(t),770,586,30*t,0)
        place(c,shift,648,1.65)
        # moving plates and stanchions
        for j in range(-5,6):
            x=333*j
            rect(c,x,-225,20,229,grad(x,0,x+20,0,'d1a65a','45576a',navy))
            for k in range(3):rect(c,x,-210+k*75,334,7,'32465a')
            line(c,x,-210,x+332,-210,'ffc270',2)
        rect(c,-1990,0,3980,300,grad(0,0,0,270,'28303c','55657a','14273e'))
        for i in range(-11,12):
            x=i*147
            line(c,x-170,300,x,0,'879299',1.4,.65)
            for j in range(4):
                yy=58+j*46
                line(c,x-120-yy*.56,yy,x-74-yy*.56,yy,'192538',2.5,.82)
        line(c,seam+45,-3,seam-118,294,'df993e',43)
        line(c,seam+45,-3,seam-118,294,'181e2d',13)
        for j in range(9):
            dot(c,seam+32-j*17,j*31,3,'52423c')
        place(c,dx,0)
        # rises when first and second tires take the beveled ridge
        a=exp(-((s-1)*14)**2);b=exp(-((s-1.75)*14)**2)
        c.rotate(-.76*(a-b));cycle(c,0,83-124-2.5*(a+b),1,dist,2.5,walk=True)
        # reanchor bicycle to near field of deck
        c.restore();c.restore();c.restore()
        rect(c,0,0,1920,1080,grad(0,0,0,1080,alpha(navy,.19),alpha(navy,0),alpha(navy,.32)))
        return
    wide=n==23
    heavens(c,0,t)
    if wide:
        z=.928+.032*t
        strip(c,'east',740+23*t,z,53-100*t,True,t)
        ferry(c,598+363*t,855,.86,t)
        dx=-290-282*ease(t)
        rect(c,0,1022,1920,70,grad(0,1020,0,1080,'ab8356','28354a',navy))
        rect(c,350+dx,-30,42,1074,grad(dx+350,0,dx+392,0,'222530','43505e','0a172e'))
    else:
        zoom(c,1.17,958,625,50-40*t,15*sin(t*5))
        strip(c,'east',729,1.02,42-75*t,True,t)
        c.restore()
        rect(c,0,0,1920,1080,'1b3456',.37*(1-t))
        rect(c,0,795,1920,285,grad(0,799,0,1080,'4e4b50','1b2f3b','0f2438'))
        rect(c,0,769,1920,28,grad(0,769,0,798,'ffe094','635553',navy))
        for i in [313,1471]:rect(c,i,0,42,781,grad(i,0,i+42,0,'142e43','6c6160','192436'))
        k=ease((t-.42)/.56)
        # person in a tan windbreaker, moving shoulder and tilted cap
        place(c,689-498*k,426+16*sin(t*7),1.31,-2*k)
        path(c,'M-116 -81 L-132 42 L-241 105 L-300 692 L251 692 L207 172 Q191 85 51 56 L50 -87Z',grad(-230,0,230,0,'1b252e','554143','935e41','ffba69'))
        path(c,'M-111 71 Q-48 222 43 655 L81 653 Q-16 178 -72 48Z','1a2536')
        path(c,'M-153 34 L-98 -11 L62 -14 L91 62 Q15 34 -153 76Z',grad(-85,-20,62,43,'2a272f','844d36'))
        place(c,-16,-97,1,6*t+7*k)
        path(c,'M-94 45 Q-166 -121 -78 -195 Q43 -257 94 -131 L101 -75 L119 -44 L100 -38 Q101 15 64 37 L50 72Z',grad(-75,-120,118,-87,'211f29','a06142','e29f61'))
        path(c,'M-122 24 Q-172 -107 -107 -190 Q19 -266 87 -148 Q35 -119 43 -71 Q-4 -118 -3 -52 L7 29 Q-43 7 -122 24Z','131d2a')
        path(c,'M-156 -107 Q-164 -233 -11 -236 Q65 -233 104 -159 L165 -135 Q193 -121 126 -121 Q-52 -159 -156 -107Z',grad(-119,-195,114,-165,'131921','2f3941','526064'))
        path(c,'M-146 -122 Q26 -171 170 -126','eeaf6b',.86,4)
        line(c,35,-87,98,-90,navy,5)
        oval(c,86,-82,15,13,'252033',.79)
        line(c,74,-84,86,-92,'ffd98f',1.6)
        line(c,93,-18,102,-19,'633932',2.5)
        c.restore();c.restore()
        place(c,1674+100*t,450,1.5)
        path(c,'M-163 1 Q-207 -287 0 -286 Q180 -311 202 -34 L296 789 L-322 635 Q-302 108 -163 1',grad(-191,81,56,82,'865342','3f3436','101d30'))
        path(c,'M-149 -2 Q-236 -277 -8 -291 Q153 -286 153 -26 Q90 -2 26 184 Q-56 27 -149 -2','141823')
        dot(c,94,-284,74,'111825');path(c,'M-167 -51 Q-193 -237 -55 -281','ffd492',.8,4)
        path(c,'M-283 287 Q-219 43 -54 36 L59 585 L-318 594 Z',grad(-275,124,17,180,'655a5a','233247','172134'))
        c.restore()
        # foreground handlebars
        shift=778-530*k
        # Sleeved forearm follows the same wrist point as the grip.
        wx=shift+239-12*k;wy=882-28*k
        ex=976-481*k;ey=756+16*sin(t*7)
        sx=888-493*k;sy=629+16*sin(t*7)
        path(c,f'M{sx-58} {sy+4} Q{sx-24} {sy-103} {sx+52} {sy-27} L{ex+45} {ey-10} Q{wx+46} {wy-31} {wx+46} {wy+6} L{wx-35} {wy+32} L{ex-64} {ey+31} Q{sx-47} {sy+73} {sx-58} {sy+4}Z',grad(sx,sy+55,ex+55,ey,'88482f','703b2d','a1643c','fdba68'))
        path(c,f'M{sx+40} {sy-38} Q{sx+61} {sy-37} {ex+43} {ey-10} L{wx+41} {wy-24}','ffd186',.85,4)
        line(c,ex-45,ey+17,ex+14,ey+5,'4f3129',4,.56)
        line(c,ex-42,ey+22,ex+20,ey+10,'c99154',3,.69)
        line(c,wx-35,wy+9,wx+37,wy-14,'503029',16)
        place(c,shift,970,1.18,-7*k)
        for v in [(-270,168,-184,-49),(-184,-49,2,16),(2,16,228,-81),(0,12,19,218)]:tube(c,*v,27,'46555a')
        line(c,108,-32,239,-88,'321e20',46);oval(c,61,-55,39,31,grad(16,-42,91,-76,'162938','bc9972','253451'))
        path(c,'M145 -41 L175 -90 Q184 -128 246 -104 L264 -69 Q211 -11 145 -41','9b6749')
        for j in range(3):line(c,177+j*14,-58-j*6,184+14*j,-46-j*6,'633a32',1.7)
        c.restore()
def finale(c,t):
    heavens(c,3,t)
    strip(c,'west',667,.96,12,True,t*.5)
    ferry(c,1410+135*t,753,.49,t)
    rect(c,0,787,1920,293,grad(0,790,0,1070,'ba8659','5a4650','142239'))
    for i in range(13):
        x=i*174
        line(c,x,816,x*1.72-880,1110,navy,2,.55)
        rect(c,x,689,9,130,navy)
        lamp(c,x+2,692,2.6)
    for yy in [691,738,768,802]:line(c,0,yy,1920,yy,'132236',7)
    line(c,0,688,1920,688,'ffd18c',1.65)
    line(c,0,973,1920,935,'e8b87a',3,.61)
    for x in (159,1650,1846):
        line(c,x,210,x,821,'0f1b2b',14)
        line(c,x-4,215,x-4,807,'ba845d',1.6)
        dot(c,x,205,24,'fff0b7');halo(c,x,205,157,'ffc473',.49)
        oval(c,x,185,26,9,'0b1829')
    d0=0 if t<.105 else (t-.105)*1440-188*(1-exp(-(t-.105)*7.66))
    for j,d in [(1,1325*t),(0,d0)]:
        x=(835 if j else 420)+d;y=(863 if j else 924)-d*.06
        sc=(.55 if j else .71)-d*.000118
        run=math.log((.55 if j else .71)/sc)/.000118
        cycle(c,x,y-124*sc,sc,run,run/257-1.01,True,j,(1-ease((t-.105)/.112)) if not j else 0)
    # backlit branches frame the river
    rng=random.Random(13)
    for i in range(285):
        x=rng.choice([98,1836])+rng.gauss(0,124);y=rng.gauss(26,85)
        oval(c,x+4*sin(i+6*t),y,rng.uniform(15,50),rng.uniform(10,36),rng.choice(['081326','142239','111e2c']),.94)
    rect(c,0,0,1920,610,grad(0,12,0,606,alpha('030f25',.57),alpha('101d3a',0)))
def draw(c,n,t):
    if n in (1,29):bell(c,t,n==1)
    elif n==30:finale(c,t)
    elif 21<=n<=24:crossing(c,n,t)
    elif n in (2,4,19,20):
        from street import street
        street(c,n,t)
    else:
        from future import future
        future(c,n,t)

