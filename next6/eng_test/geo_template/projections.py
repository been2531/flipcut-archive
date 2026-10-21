"""projections.py (opt-in): forward map projections in radians -> unitless (x,y), y up.  Used by the 'stylised world map'
camera (ggt_kit.ProjEpisode) and research1021/replica/projfit.py.  All are vectorised numpy."""
import numpy as np, math
def mercator(l,p): return l, np.log(np.tan(np.pi/4+np.clip(p,-1.5,1.5)/2))
def equirect(l,p): return l, p
def miller(l,p): return l, 1.25*np.log(np.tan(np.pi/4+0.4*p))
def natural_earth(l,p):
    p2=p*p; p4=p2*p2
    return l*(0.870700-0.131979*p2-0.013791*p4+0.003971*p4*p4*p2-0.001529*p4*p4*p4), p*(1.007226+0.015085*p2-0.044475*p4*p2+0.028874*p4*p4-0.005916*p4*p4*p2)
def equal_earth(l,p):
    A1,A2,A3,A4=1.340264,-0.081106,0.000893,0.003796; th=np.arcsin(np.sqrt(3)/2*np.sin(p)); t2=th*th; t6=t2*t2*t2
    x=2*np.sqrt(3)*l*np.cos(th)/(3*(9*A4*t6*t2+7*A3*t6+3*A2*t2+A1)); y=th*(A4*t6*t2*0+A1+A2*t2+A3*t6+A4*t6*t2)
    return x,y
_RB=np.array([[1.0000,0.0000],[0.9986,0.0620],[0.9954,0.1240],[0.9900,0.1860],[0.9822,0.2480],[0.9730,0.3100],[0.9600,0.3720],[0.9427,0.4340],[0.9216,0.4958],[0.8962,0.5571],[0.8679,0.6176],[0.8350,0.6769],[0.7986,0.7346],[0.7597,0.7903],[0.7186,0.8435],[0.6732,0.8936],[0.6213,0.9394],[0.5722,0.9761],[0.5322,1.0000]])
def robinson(l,p):
    a=np.abs(np.degrees(p))/5; i=np.clip(a.astype(int),0,17); f=a-i
    X=_RB[i,0]*(1-f)+_RB[i+1,0]*f; Y=_RB[i,1]*(1-f)+_RB[i+1,1]*f
    return 0.8487*X*l, 1.3523*Y*np.sign(p)
def winkel(l,p):
    c1=2/np.pi; a=np.arccos(np.clip(np.cos(p)*np.cos(l/2),-1,1)); sa=np.where(a<1e-9,1.0,np.sin(a)/np.maximum(a,1e-9))
    return 0.5*(l*c1+2*np.cos(p)*np.sin(l/2)/sa), 0.5*(p+np.sin(p)/sa)
def ortho(l,p): return np.cos(p)*np.sin(l), np.sin(p)
PROJ=dict(mercator=mercator,equirect=equirect,miller=miller,natural_earth=natural_earth,equal_earth=equal_earth,robinson=robinson,winkel=winkel)
def rotate(lon,lat,lon0,lat0=0.0):
    """oblique aspect: rotate the sphere so (lon0,lat0) becomes (0,0) (radians in/out)"""
    l=lon-lon0; x=np.cos(lat)*np.cos(l); y=np.cos(lat)*np.sin(l); z=np.sin(lat)
    c,s=math.cos(lat0),math.sin(lat0); x2=x*c+z*s; z2=-x*s+z*c
    return np.arctan2(y,x2), np.arcsin(np.clip(z2,-1,1))
