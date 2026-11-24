import json
com=json.load(open('probe/comments.json'))
served={
 "CasuallyExplained":{"iX8MCEOJUgA":"oar2","LW04hYyLCuQ":"oar3","-jXUOsVlS0s":"oar3","K9pmErnC8-4":"oar3","Gb8UkejFaF8":"oar3"},
 "MinutePhysics":{"YBKuWCA5pug":"oar3","31kyER-8dak":"oar2","bU9xvXyWrdk":"oar2","XYfv0T2k4h8":"oar3"},
 "MinuteEarth":{"0S6dgC3J7Do":"oar1","PwZdtsIbXps":"oar2","EVGE1Mu9PTQ":"oar3","1bjkZYmQefA":"oar1"},
 "sprouts":{},
 "Tapakapa":{"blYZpFO53k8":"oar1","6ku3shA2CA0":"oardefault","oNzSROVYpXk":"oardefault","p8XZL3Bvc-c":"oardefault"},
 "Domics":{"CYzqXFtj5mU":"sardefault","OHxtY1mn1vI":"oar2","MuQ_bsHlPMc":"oar3","OXlnzhlOWpg":"oardefault"},
 "IceCreamSandwich":{"1JNJdwZMLJ0":"oardefault","AVOutzgkN3s":"oar1","ajlwbJHG3W4":"oardefault"},
 "PracticalEngineeringChannel":{"oEV3FYaRULQ":"oar1","3GUpquh6ctc":"oar3","CTX8BKeoey0":"oar1","MJt1fOLuaZc":"oar2"},
 "kurzgesagt":{"NKeZ_HRk_O8":"oar1","Y1vEGsnNYek":"oar3","KBfIo9sZbC4":"oar2","35No369rmq0":"oar3"},
 "ZackDFilms":{"vYaxCK7BJyY":"oar3","X4HlBBPM6l0":"oar3","Ov5Wsh_ZuoI":"oar1","ALeCVSLvwL8":"oar3"},
 "CleoAbram":{},
 "GeoGlobeTales":{},
 "PracticalEngineering":{},
}
for ch in ("sprouts","CleoAbram","GeoGlobeTales"):
    for r in com[ch]:
        served[ch][r['video_id']] = "oardefault" if ch!="CleoAbram" else "sardefault"
lines=[]
for r in com['PracticalEngineering']:
    served['PracticalEngineering'][r['video_id']]="(댓글 0)"
print(json.dumps({k:len(v) for k,v in served.items()}, ensure_ascii=False))
json.dump(served, open('probe/served_map.json','w'), ensure_ascii=False, indent=1)
