"""osm_render — crisp 'map-app' style basemap (no labels) from an OpenStreetMap extract (© OpenStreetMap contributors, ODbL).
usage: python osm_render.py in.osm out_prefix lon0 lat0 lon1 lat1 px_per_m   -> out_prefix.png + .json (lon0,lat1,kx,ky,w,h)"""
import sys,math,json,xml.etree.ElementTree as ET,skia
def C(c,a=1.0): return skia.Color4f(c[0]/255,c[1]/255,c[2]/255,a).toColor()
def P(c,a=1,stroke=0,cap=True):
    p=skia.Paint(AntiAlias=True,Color=C(c,a))
    if stroke: p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke); p.setStrokeJoin(skia.Paint.kRound_Join); p.setStrokeCap(skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap)
    return p
ROAD={"motorway":(9,(255,214,120)),"trunk":(8,(255,224,140)),"primary":(7.5,(255,236,170)),"secondary":(6,(255,255,255)),"tertiary":(5,(255,255,255)),
      "residential":(3.6,(255,255,255)),"unclassified":(3.4,(255,255,255)),"living_street":(3,(255,255,255)),"service":(2.2,(255,255,255)),
      "motorway_link":(5,(255,214,120)),"trunk_link":(5,(255,224,140)),"primary_link":(5,(255,236,170)),"secondary_link":(4,(255,255,255)),"tertiary_link":(4,(255,255,255)),
      "pedestrian":(2.6,(250,248,244)),"footway":(1.2,(250,250,250)),"steps":(1.2,(250,250,250))}
def main(fi,out,lon0,lat0,lon1,lat1,ppm):
    root=ET.parse(fi).getroot(); N={n.get("id"):(float(n.get("lon")),float(n.get("lat"))) for n in root.iter("node")}
    lc=math.cos(math.radians((lat0+lat1)/2)); kx=111320*lc*ppm; ky=111320*ppm
    w=int((lon1-lon0)*kx); h=int((lat1-lat0)*ky); s=skia.Surface(w,h); c=s.getCanvas(); c.clear(C((241,239,234)))
    def path(nds,close):
        p=skia.Path(); first=True
        for r in nds:
            q=N.get(r)
            if q is None: continue
            x=(q[0]-lon0)*kx; y=(lat1-q[1])*ky
            if first: p.moveTo(x,y); first=False
            else: p.lineTo(x,y)
        if close: p.close()
        return p
    L={k:[] for k in("green","water","bld","road","rail")}
    for wy in root.iter("way"):
        t={g.get("k"):g.get("v") for g in wy.iter("tag")}; nds=[n.get("ref") for n in wy.iter("nd")]
        if len(nds)<2: continue
        closed=nds[0]==nds[-1]
        if "building" in t and closed: L["bld"].append(path(nds,True))
        elif (t.get("leisure") in("park","garden","pitch") or t.get("landuse") in("grass","forest","recreation_ground","cemetery") or t.get("natural") in("wood","scrub","grassland")) and closed: L["green"].append(path(nds,True))
        elif (t.get("natural")=="water" or t.get("waterway")=="riverbank" or t.get("landuse")=="reservoir") and closed: L["water"].append(path(nds,True))
        elif t.get("highway") in ROAD and t.get("tunnel")!="yes" and t.get("area")!="yes": L["road"].append((ROAD[t["highway"]],path(nds,False)))
        elif t.get("railway") in("rail","subway","light_rail") and t.get("tunnel")!="yes": L["rail"].append(path(nds,False))
    for p in L["green"]: c.drawPath(p,P((197,228,186)))
    for p in L["water"]: c.drawPath(p,P((166,206,240)))
    for p in L["bld"]: c.drawPath(p,P((226,222,214))); c.drawPath(p,P((205,200,190),1,stroke=0.8*ppm/1.0))
    sc=ppm/1.0*1.15
    for p in L["rail"]: c.drawPath(p,P((180,180,186),1,stroke=2.2*sc))
    for (wd,col),p in sorted(L["road"],key=lambda r:r[0][0]): c.drawPath(p,P((206,202,194),1,stroke=(wd+1.6)*sc))
    for (wd,col),p in sorted(L["road"],key=lambda r:r[0][0]): c.drawPath(p,P(col,1,stroke=wd*sc))
    s.makeImageSnapshot().save(out+".png",skia.kPNG)
    json.dump(dict(lon0=lon0,lat1=lat1,kx=kx,ky=ky,w=w,h=h,ppm=ppm),open(out+".json","w")); print(out,w,h,{k:len(v) for k,v in L.items()})
if __name__=="__main__": main(sys.argv[1],sys.argv[2],*map(float,sys.argv[3:8]))
