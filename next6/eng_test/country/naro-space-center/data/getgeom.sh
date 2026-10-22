for w in 30 60 120 240; do
  for u in https://overpass-api.de/api/interpreter https://overpass.private.coffee/api/interpreter; do
    curl -s --max-time 150 -A "FlipCut-map/1.0" $u --data-urlencode 'data=[out:json][timeout:120];(way(350089066);way(1003887485);relation(11590506););out geom;' -o osm_geom.json
    head -c 1 osm_geom.json | grep -q "{" && echo OK $u && exit 0
  done; sleep $w
done; echo FAIL
