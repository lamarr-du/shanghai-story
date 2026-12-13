"""A 16:9 title still, drawn with the same geometry and lights as the film."""
from make import *
from city import *
def design():
    im=skia.Surface(3840,2160);c=im.getCanvas();c.scale(2,2)
    heavens(c,0,.36)
    rect(c,0,0,1920,680,grad(0,0,0,678,'06152f',alpha('142342',0)))
    for j in [-1,1]:
        place(c,960+j*810,909,.92)
        bund(c)
        c.restore()
    rect(c,0,510,1920,550,grad(0,510,0,995,alpha('984765',0),'d87967'),.7)
    for pos in (-1355,1355,0):strip(c,'east',824,.635,pos,False,.48)
    # mirror the entire waterline including the outer edges 
    c.save();c.clipRect(R(0,823,1920,260))
    for pos in (-1355,1355,0):
        c.save()
        if pos==0:c.clipRect(R(270,823,1380,260))
        elif pos<0:c.clipRect(R(0,823,271,260))
        else:c.clipRect(R(1649,823,271,260))
        strip(c,'east',824,.635,pos,True,.51)
        c.restore()
    c.restore()
    ferry(c,870,967,1.1,.32)
    c.drawImageRect(title('上海·万象流转','SHANGHAI · A WORLD IN MOTION',True),R(187,-3,1546,386),sample)
    out=cv2.cvtColor(np.asarray(im.makeImageSnapshot()),cv2.COLOR_BGRA2BGR)
    vign,noise=finish(3840)
    cv2.multiply(out,vign,dst=out,scale=1/255.)
    cv2.addWeighted(out,1.04,cv2.cvtColor(noise[:2160,:3840],cv2.COLOR_GRAY2BGR),1,-8,dst=out)
    cv2.imwrite('final/Cover.jpg',out,[1,96])
    cv2.imwrite('work/cover-small.jpg',cv2.resize(out,(1088,612),interpolation=3))
if __name__=='__main__':design()

