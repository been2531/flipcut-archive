import json
confirmed={
 "CasuallyExplained":{"iX8MCEOJUgA":"oar2","LW04hYyLCuQ":"oar3","-jXUOsVlS0s":"oar3","K9pmErnC8-4":"oar3","Gb8UkejFaF8":"oar3"},
 "MinutePhysics":{"YBKuWCA5pug":"oar3","31kyER-8dak":"oar2","bU9xvXyWrdk":"oar2","XYfv0T2k4h8":"oar3"},
 "MinuteEarth":{"0S6dgC3J7Do":"oar1","PwZdtsIbXps":"oar2","EVGE1Mu9PTQ":"oar3","1bjkZYmQefA":"oar1"},
 "sprouts":{"34fg8wBFsHI":"oardefault","7nPvR8BnwXY":"oardefault","-yYKSiNuG5A":"oardefault","6LgGqNuzvAs":"oardefault"},
 "Tapakapa":{"blYZpFO53k8":"oar1","6ku3shA2CA0":"oardefault","oNzSROVYpXk":"oardefault","p8XZL3Bvc-c":"oardefault"},
 "Domics":{"CYzqXFtj5mU":"sardefault","OHxtY1mn1vI":"oar2","MuQ_bsHlPMc":"oar3","OXlnzhlOWpg":"oardefault"},
 "IceCreamSandwich":{"1JNJdwZMLJ0":"oardefault","AVOutzgkN3s":"oar1"},
 "PracticalEngineeringChannel":{"oEV3FYaRULQ":"oar1","3GUpquh6ctc":"oar3","CTX8BKeoey0":"oar1","MJt1fOLuaZc":"oar2"},
 "kurzgesagt":{"NKeZ_HRk_O8":"oar1","Y1vEGsnNYek":"oar3","KBfIo9sZbC4":"oar2","35No369rmq0":"oar3"},
 "ZackDFilms":{"vYaxCK7BJyY":"oar3","X4HlBBPM6l0":"oar3","Ov5Wsh_ZuoI":"oar1","ALeCVSLvwL8":"oar3"},
 "CleoAbram":{"Jt7gjSnGWvM":"sardefault","rkPSB5WjL5o":"sardefault","lG4atCDzv0E":"sardefault","yXJFIm-VBVU":"sardefault","kCD532ylVGc":"sardefault"},
 "GeoGlobeTales":{"X4xOSvcREyI":"oardefault","ZwZo-3ZLbA4":"oardefault","v2SCcxmWckI":"oardefault","fkAESEp1ZiA":"oardefault"},
}
json.dump(confirmed, open('probe/confirmed_served.json','w'), ensure_ascii=False, indent=1)
print(sum(len(v) for v in confirmed.values()), "confirmed tab thumbnails")
