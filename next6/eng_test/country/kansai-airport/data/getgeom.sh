Q='[out:json][timeout:120];(way["aeroway"="aerodrome"](34.38,135.17,34.50,135.30);relation["aeroway"="aerodrome"](34.38,135.17,34.50,135.30);way["aeroway"="aerodrome"](34.76,135.41,34.80,135.46);relation["aeroway"="aerodrome"](34.76,135.41,34.80,135.46);way["aeroway"="runway"](34.38,135.17,34.50,135.30);way["man_made"="bridge"](34.40,135.25,34.45,135.32);way["name:en"~"Sky Gate"](34.38,135.2,34.46,135.32);way["bridge"="yes"]["highway"="motorway"](34.40,135.26,34.44,135.31);way["natural"="coastline"](34.36,135.15,34.52,135.38););out geom;'
for w in 20 60 120; do
  for u in https://overpass.private.coffee/api/interpreter https://overpass-api.de/api/interpreter; do
    curl -s --max-time 150 -A "FlipCut-map/1.0" $u --data-urlencode "data=$Q" -o osm_kix.json
    head -c 1 osm_kix.json | grep -q "{" && echo OK $u && exit 0
  done; sleep $w
done; echo FAIL
