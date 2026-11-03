import math,os,sys,subprocess,concurrent.futures as cf
def tx(lon,z): return int((lon+180)/360*2**z)
def ty(lat,z): r=math.radians(lat); return int((1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*2**z)
URL={"s2":("https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg","jpg"),
     "s2y16":("https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2016_3857/default/g/{z}/{y}/{x}.jpg","jpg"),
     "s2y17":("https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2017_3857/default/g/{z}/{y}/{x}.jpg","jpg"),
     "s2y20":("https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless-2020_3857/default/g/{z}/{y}/{x}.jpg","jpg"),
     "esri":("https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}","jpg"),
     "usgs":("https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}","jpg"),
     "dem":("https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png","png"),
     "gsi":("https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/{z}/{x}/{y}.jpg","jpg"),
     "ort":("https://cyberjapandata.gsi.go.jp/xyz/ort/{z}/{x}/{y}.jpg","jpg"),
     "pdok":("https://service.pdok.nl/hwh/luchtfotorgb/wmts/v1_0/Actueel_ortho25/EPSG:3857/{z}/{x}/{y}.jpeg","jpg")}
def job(a):
    src,z,x,y=a; u,ext=URL[src]; u=u.format(z=z,x=x,y=y)
    p=f"tiles/{src}/{z}/{x}_{y}.{ext}"; os.makedirs(os.path.dirname(p),exist_ok=True)
    if os.path.exists(p) and os.path.getsize(p)>300: return 0
    r=subprocess.run(["curl","-s","-f","--retry","2","--max-time","30","-A","FlipCut-map-render/1.0","-o",p,u]); return r.returncode
if __name__=="__main__":
    lon0,lat0,lon1,lat1,z=map(float,sys.argv[1:6]); z=int(z); srcs=sys.argv[6].split(",")
    J=[(s,z,x,y) for s in srcs for x in range(tx(lon0,z),tx(lon1,z)+1) for y in range(ty(lat1,z),ty(lat0,z)+1)]
    print(len(J),"tiles",flush=True)
    with cf.ThreadPoolExecutor(8) as ex: rc=list(ex.map(job,J))
    print("fail",sum(1 for r in rc if r))
