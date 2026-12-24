"""C1 scalar profiles and structured quad patches. No Blender dependency."""
from bisect import bisect_right
from math import isfinite

def profile(knots, slopes=None):
    """Shape preserving cubic on uneven stations. Optional {index: tangent}."""
    xs, ys = zip(*knots)
    h = [b-a for a,b in zip(xs,xs[1:])]
    if not h or min(h)<=0 or not all(map(isfinite, xs+ys)):
        raise ValueError("Need two or more finite stations in increasing order")
    d = [(b-a)/s for a,b,s in zip(ys,ys[1:],h)]
    m = [d[0]]
    for i in range(1,len(d)):
        a,b = d[i-1:i+1]
        w1,w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]
        m.append(0 if a*b<=0 else (w1+w2)/(w1/a+w2/b))
    m.append(d[-1])
    for i,t in (slopes or {}).items():
        m[i] = t
    def at(x):
        if x<=xs[0]: return ys[0]
        if x>=xs[-1]: return ys[-1]
        i=bisect_right(xs,x)-1
        v=(x-xs[i])/h[i]
        u=1-v
        return u*u*((1+2*v)*ys[i]+v*h[i]*m[i])+v*v*((1+2*u)*ys[i+1]-u*h[i]*m[i+1])
    return at

def grid(fn, us, vs, *, flip=False, loop_v=False):
    """Return points and faces wound along du cross dv. No duplicate periodic endpoint."""
    us,vs=list(us),list(vs)
    n=len(vs)
    if len(us)<2 or n<(3 if loop_v else 2):
        raise ValueError("Grid too small")
    pts=[tuple(fn(u,v)) for u in us for v in vs]
    if any(len(p)!=3 or not all(map(isfinite,p)) for p in pts):
        raise ValueError("Invalid position")
    faces=[]
    for i in range(len(us)-1):
        for j in range(n if loop_v else n-1):
            a=i*n+j
            b=i*n+(j+1)%n
            f=(a,a+n,b+n,b)
            faces.append(f[::-1] if flip else f)
    return pts,faces
