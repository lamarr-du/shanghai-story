from ink import *
import time
lengths=[3,5,3,5,4,4,5,4,4,3,3,5,4,4,4,3,5,4,4,4,3,5,5,3,4,4,4,4,3,5]
@lru_cache(None)
def gpu():
    import glfw
    if not glfw.init():raise RuntimeError('GL init')
    glfw.window_hint(glfw.VISIBLE,glfw.FALSE)
    win=glfw.create_window(4,4,'Shanghai',None,None)
    glfw.make_context_current(win)
    ctx=skia.GrDirectContext.MakeGL()
    ctx.setResourceCacheLimit(402653184)
    return win,ctx
def shot(n,t,W=1920):
    if n in (3,5,13,14,15,16,17,18):from culture import draw
    elif 6<=n<=12:from landscape import draw
    else:from shanghai import draw
    usegl=os.getenv('SH_CPU')!='1'
    surface=(skia.Surface.MakeRenderTarget(gpu()[1],skia.Budgeted.kYes,skia.ImageInfo.MakeN32Premul(W,W*9//16),0) if usegl else skia.Surface(W,W*9//16))
    c=surface.getCanvas();c.clear(rgb('17283e'));c.scale(W/1920,W/1920)
    c.save();draw(c,n,t);c.restoreToCount(1)
    return surface.makeImageSnapshot().makeRasterImage()
if __name__=='__main__':
    n,t,file=sys.argv[1:4];W=int(sys.argv[4]) if len(sys.argv)>4 else 1920
    tic=time.time()
    pic=shot(int(n),float(t),W);pic.save(file,skia.kPNG)
    print(file,time.time()-tic)

