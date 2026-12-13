"""Small vector drawing toolkit; coordinates in a 1920 x 1080 film gate."""
import os,sys,random,math,re
from functools import lru_cache
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'lib'))
import skia,numpy as np
def mix(x,y,t):return x+(y-x)*t
def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)
@lru_cache(2048)
def rgb(col):
    if isinstance(col,str):return 0xff000000|int(col.strip('#'),16)
    return int(col)
def alpha(col,a):return (rgb(col)&0xffffff)|(round(max(0,min(1,a))*255)<<24)
def grad(x1,y1,x2,y2,*colors):
    return skia.GradientShader.MakeLinear([(x1,y1),(x2,y2)],[rgb(s) for s in colors])
def rad(x,y,r,*colors):
    return skia.GradientShader.MakeRadial((x,y),r,[rgb(s) for s in colors])
def paint(col,a=1,w=0,blur=0):
    p=skia.Paint(AntiAlias=True)
    if isinstance(col,skia.Shader):p.setShader(col)
    else:p.setColor(rgb(col))
    if a!=1:p.setAlphaf(max(0,min(1,p.getAlphaf()*a)))
    if w>0:p.setStyle(skia.Paint.kStroke_Style);p.setStrokeWidth(w);p.setStrokeJoin(skia.Paint.kRound_Join);p.setStrokeCap(skia.Paint.kRound_Cap)
    if blur>0:p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,blur))
    return p
def rect(c,x,y,width,height,col,a=1,w=0,blur=0):
    c.drawRect(skia.Rect.MakeXYWH(x,y,width,height),paint(col,a,w,blur))
def oval(c,x,y,rx,ry,col,a=1,w=0,blur=0):
    c.drawOval(skia.Rect.MakeLTRB(x-rx,y-ry,x+rx,y+ry),paint(col,a,w,blur))
def dot(c,x,y,r,col,a=1,w=0,blur=0):c.drawCircle(x,y,r,paint(col,a,w,blur))
def poly(c,pts,col,a=1,w=0,blur=0):
    c.drawPath(skia.Path().addPoly(pts,True),paint(col,a,w,blur))
def line(c,x1,y1,x2,y2,col,w=1,a=1,blur=0):c.drawLine(x1,y1,x2,y2,paint(col,a,w,blur))
@lru_cache(1800)
def svg(s):
    p=skia.Path();v=re.findall(r'[MLCQZmlcqz]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?',s);i=0
    while i<len(v):
        if v[i].isalpha(): cmd=v[i];i+=1
        k={'M':2,'L':2,'Q':4,'C':6,'Z':0}[cmd.upper()]
        getattr(p,{'M':'moveTo','L':'lineTo','Q':'quadTo','C':'cubicTo','m':'rMoveTo','l':'rLineTo','q':'rQuadTo','c':'rCubicTo','Z':'close','z':'close'}[cmd])(*map(float,v[i:i+k]))
        i+=k
        if cmd in ('m','M'):cmd='L' if cmd=='M' else 'l'
    return p
def path(c,s,col,a=1,w=0,blur=0):c.drawPath(svg(s) if isinstance(s,str) else s,paint(col,a,w,blur))
def halo(c,x,y,r,col,a=1):dot(c,x,y,r,rad(x,y,r,col,alpha(col,0.24),alpha(col,0)),a)
def place(c,x=0,y=0,s=1,angle=0):
    c.save();c.translate(x,y);c.scale(s,s)
    if angle:c.rotate(angle)
def zoom(c,s,x=960,y=540,dx=0,dy=0):
    place(c,x+dx,y+dy,s);c.translate(-x,-y)
def gate(c,p):c.save();c.clipPath(svg(p) if isinstance(p,str) else p,doAntiAlias=True)
def ribbon(c,ps,col,w=1,a=1):path(c,skia.Path().addPoly(ps,False),col,a,w)

