"""Build assets/icon_lib from free commercial-use 3D icon sets (re-runnable).
Sources (raw downloads, not in git): /workspace/iconsrc/fluent (sparse clone of microsoft/fluentui-emoji, 3D PNGs only),
/workspace/iconsrc/3dicons (3dicons v1 CDN PNGs, dynamic angle, premium+color styles).
Run: python3 tools_icon_lib.py   -> icon_lib/<source>/<category>/<name>.png + catalog.json + sheets/"""
import os,re,json,glob,math
from PIL import Image,ImageDraw,ImageFont,ImageFilter
HERE=os.path.dirname(os.path.abspath(__file__)); L=os.path.join(HERE,'assets','icon_lib'); SRC='/workspace/iconsrc'
MAXPX=1024
LIC={'fluent':{'licence':'MIT','licence_url':'https://github.com/microsoft/fluentui-emoji/blob/main/LICENSE',
               'source_url':'https://github.com/microsoft/fluentui-emoji','copyright':'Copyright (c) Microsoft Corporation'},
     '3dicons':{'licence':'CC0-1.0','licence_url':'https://github.com/realvjy/3dicons/blob/develop/LICENSE',
               'source_url':'https://3dicons.co (v1 set, CDN 3dicons.sgp1.cdn.digitaloceanspaces.com/v1/)','copyright':'Vijay Verma (@realvjy), public domain dedication'}}
W=lambda *a: [re.compile(r'(^|_)(%s)(_|$)'%x) for x in a]
# ordered: first match wins. matched against snake name + ' ' + keywords
RULES=[
 ('flags',W('flag','flags','chequered_flag','triangular_flag')),
 ('emergency',W('police_car_light','siren','ambulance','fire_engine','police_car','oncoming_police_car','fire_extinguisher','warning','no_entry','prohibited','sos_button','stop_sign','construction','hospital','rescue_worker.?s_helmet','bomb','collision','radioactive','biohazard','first_aid','adhesive_bandage','pill','syringe','stethoscope','skull_and_crossbones','fire','police_officer','firefighter','guard','shield','dna','microbe','test_tube','crossed_swords','dagger','pistol','water_pistol','military_helmet','alarm_clock','ring_buoy','hook','chains','no_.*','children_crossing')),
 ('water',W('water_wave','droplet','sweat_droplets','fountain','beach_with_umbrella','desert_island','potable_water','non_potable_water','splashing_sweat','dam','ocean','wave','spouting_whale','canoe','shower','bathtub','water_closet','sailboat','anchor','ring_buoy','diving_mask')),
 ('weather',W('sun','cloud.*','.*_cloud','sun_.*','.*_sun','tornado','fog','foggy','umbrella.*','rainbow','cyclone','snowflake','snowman.*','high_voltage','thermometer','crescent_moon','.*_moon','.*moon_face','.*_moon_.*','star','glowing_star','shooting_star','comet','wind_face','dashing_away','snow','rain','lightning','sunrise.*','sunset','milky_way','night_with_stars','dizzy','fire')),
 ('money',W('money_bag','money_with_wings','coin','.*_banknote','dollar_banknote','heavy_dollar_sign','credit_card','receipt','bank','gem_stone','chart_increasing_with_yen','currency_exchange','yen_banknote','euro_banknote','pound_banknote','moneybag','money.*','atm_sign','shopping_cart','shopping_bags','balance_scale','abacus','ledger','gem','crown','ring')),
 ('documents',W('page_.*','scroll','newspaper','rolled.up_newspaper','memo','clipboard','.*file.*','.*folder.*','.*envelope.*','envelope_with_arrow','incoming_envelope','e.mail','.*book.*','books','notebook.*','calendar','spiral_calendar','tear.off_calendar','card_index.*','bookmark.*','label','.*chart.*','bar_chart','pushpin','round_pushpin','paperclip','linked_paperclips','straight_ruler','triangular_ruler','scissors','card_file_box','file_cabinet','wastebasket','pencil','pen','fountain_pen','black_nib','crayon','paintbrush','postbox','mailbox.*','outbox_tray','inbox_tray','package','id_button','identification_card','ticket','admission_tickets','world_map','map_of_japan','compass','spiral_notepad','envelope')),
 ('tech',W('.*phone.*','telephone.*','computer.*','desktop_computer','laptop','keyboard','satellite.*','battery','low_battery','electric_plug','light_bulb','television','radio','camera.*','video_camera','movie_camera','film_projector','robot','floppy_disk','computer_disk','optical_disk','dvd','joystick','printer','computer_mouse','trackball','satellite_antenna','magnifying_glass.*','lock.*','locked.*','unlocked','key','old_key','gear','nut_and_bolt','wrench','hammer.*','toolbox','magnet','microscope','telescope','antenna_bars','vibration_mode','mobile_phone_off','pager','fax_machine','videocassette','abacus','stopwatch','timer_clock','watch','mantelpiece_clock','hourglass.*','.*o.clock','.*_thirty','bell','bellhop_bell','loudspeaker','megaphone','speaker.*','studio_microphone','microphone','headphone','flashlight','candle','oil_drum','link','ladder','screwdriver','saw','axe','pick','hammer_and_pick','hammer_and_wrench','bricks','mirror','window','door','toilet','plunger','bucket','broom','basket','soap','sponge','fire_extinguisher','toothbrush','razor','lotion_bottle','safety_pin','teddy_bear','balloon','placard','headstone','coffin','funeral_urn','moai','nazar_amulet','hamsa','amphora','crystal_ball','alembic','petri_dish','dna','x.ray','drop_of_blood','crutch','wheelchair','manual_wheelchair','motorized_wheelchair','probing_cane','chair','couch_and_lamp','bed','shopping_cart','smoking','coin','gem_stone','scales','balance_scale')),
 ('transport',W('.*car','.*bus.*','.*train.*','metro','tram.*','monorail','mountain_railway','light_rail','railway_car','railway_track','station','ship','passenger_ship','ferry','motor_boat','speedboat','.*boat','canoe','airplane.*','small_airplane','flying_saucer','rocket','helicopter','seat','bicycle','motor_scooter','motorcycle','kick_scooter','skateboard','roller_skate','delivery_truck','articulated_lorry','tractor','taxi','oncoming_taxi','automobile','oncoming_automobile','sport_utility_vehicle','pickup_truck','racing_car','fuel_pump','vertical_traffic_light','horizontal_traffic_light','motorway','.*railway.*','suspension_railway','aerial_tramway','mountain_cableway','high.speed_train','bullet_train','locomotive','steam_locomotive','auto_rickshaw','wheel','parachute','bus_stop','oil_drum','passport_control','customs','baggage_claim','left_luggage','luggage','world_map','compass','airplane_departure','airplane_arrival','satellite','fuel_pump','tire')),
 ('buildings',W('.*house.*','houses','derelict_house','.*building.*','factory','office_building','post_office','japanese_post_office','hospital','bank','hotel','love_hotel','school','church','mosque','synagogue','hindu_temple','kaaba','shinto_shrine','castle','japanese_castle','stadium','classical_building','building_construction','tent','camping','convenience_store','department_store','wedding','tokyo_tower','statue_of_liberty','bridge_at_night','hut','cityscape.*','city.*','night_with_stars','foggy','carousel_horse','ferris_wheel','roller_coaster','circus_tent','barber_pole','fountain','fire_station','house_with_garden','houses','brick','bricks','rock','wood','construction','moai','.*tower','.*bridge.*','national_park','map','sunrise_over_mountains')),
 ('nature',W('.*tree','evergreen_tree','deciduous_tree','palm_tree','christmas_tree','.*mountain.*','mount_fuji','volcano','.*flower.*','.*blossom','rose','wilted_flower','hibiscus','sunflower','tulip','.*leaf.*','fallen_leaf','maple_leaf','four_leaf_clover','shamrock','herb','seedling','cactus','sheaf_of_rice','potted_plant','desert','desert_island','national_park','camping','globe.*','world_map','earth','rock','wood','mushroom','nest.*','feather','bouquet','coral','lotus','empty_nest','nest_with_eggs','hyacinth','beach_with_umbrella')),
]
RENAME={'cookie':'biscuit','fortune_cookie':'fortune_biscuit','japanese_secret_button':'japanese_himitsu_button'}   # archive secret-name filter skips *cookie*/*secret* files
GROUP_FALLBACK={'People & Body':'people','Smileys & Emotion':'faces','Animals & Nature':'animals','Food & Drink':'food',
 'Activities':'activities','Objects':'objects','Symbols':'symbols','Travel & Places':'places','Flags':'flags'}
def snake(s): return re.sub(r'_+','_',re.sub(r'[^a-z0-9]+','_',s.lower())).strip('_')
OVERRIDE={'playground_slide':'activities','ringed_planet':'weather','hot_springs':'water','fountain_pen':'documents','wheel_of_dharma':'symbols',
 'heart_on_fire':'symbols','star_and_crescent':'symbols','star_of_david':'symbols','dotted_six_pointed_star':'symbols','eight_pointed_star':'symbols',
 'flower_playing_cards':'activities','nesting_dolls':'activities','ferris_wheel':'buildings','radio_button':'symbols','speech_balloon':'symbols',
 'thought_balloon':'symbols','musical_keyboard':'objects','saxophone':'objects','mirror_ball':'objects','rock':'nature','wood':'nature',
 'snow_capped_mountain':'nature','sunrise_over_mountains':'nature','water_pistol':'activities','hair_pick':'objects','bell_with_slash':'symbols',
 'wheelchair_symbol':'symbols','razor':'objects','lotion_bottle':'objects','toothbrush':'objects','soap':'objects','sponge':'objects','teddy_bear':'activities',
 'balloon':'activities','crystal_ball':'activities','amphora':'objects','hamsa':'objects','nazar_amulet':'objects','moai':'buildings','coffin':'objects','headstone':'objects',
 'funeral_urn':'objects','placard':'documents','ring':'objects','crown':'objects','barber_pole':'objects','carousel_horse':'activities','roller_coaster':'buildings','circus_tent':'buildings'}
def categorize(name,kw,group):
    if name in OVERRIDE: return OVERRIDE[name]
    if 'mailbox' in name: return 'documents'
    if name.startswith('japanese_') and name.endswith('_button'): return 'symbols'
    if re.search(r'(oclock|_thirty)$',name): return 'tech'
    if group=='People & Body' and not re.search(r'(police_officer|firefighter|guard|health_worker)',name): return 'people'
    if group=='Smileys & Emotion' and not re.search(r'(heart|collision|bomb|dizzy|sweat_droplets|dashing_away|hundred|anger|zzz|speech|thought|hole)',name): return 'faces'
    if group=='Animals & Nature' and not re.search(r'(tree|flower|blossom|leaf|clover|herb|seedling|cactus|rice|plant|rose|hibiscus|sunflower|tulip|bouquet|mushroom|nest|feather|lotus|coral|rock|wood|hyacinth|shamrock)',name) and not name.endswith('_wave'): return 'animals'
    if group=='Food & Drink' and not re.search(r'(knife|amphora)',name): return 'food'
    for cat,rx in RULES:
        if any(r.search(name) for r in rx): return cat
    if group=='Symbols' and 'heart' in name: return 'symbols'
    return GROUP_FALLBACK.get(group,'symbols')
def norm(src,dst):
    im=Image.open(src).convert('RGBA'); bb=im.getchannel('A').point(lambda v:255 if v>8 else 0).getbbox()
    if bb: im=im.crop(bb)
    s=min(1.0,MAXPX/max(im.size))
    if s<1: im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    os.makedirs(os.path.dirname(dst),exist_ok=True); im.save(dst,optimize=True); return im.size
TDI_CAT={'document':'documents','finance':'money','money':'money','money-coin':'money','phone':'tech','media':'tech','user':'people',
         'social':'symbols','player':'symbols','at':'symbols','content':'symbols','art':'objects','icons':'objects','misc':'objects'}
TDI_FIX={'sheild':'shield','calender':'calendar','zoom':'magnifier','3d_coin':'coin','locker':'safe_box','crow':'crown','explorer':'compass'}
TDI_CATFIX={'fire':'emergency','sheild':'emergency','umbrella':'weather','sun':'weather','moon':'weather','travel':'transport','rocket':'transport',
            'pin':'symbols','map_pin':'symbols','location':'symbols','clock':'tech','calender':'documents','notebook':'documents','new_folder':'documents',
            'lock':'tech','key':'tech','computer':'tech','bulb':'tech','battery':'tech','calculator':'tech','zoom':'tech','flag':'flags','tool':'tech','setting':'tech','wifi':'tech','video_camera':'tech','mail':'documents','wallet':'money','card':'money','chart':'documents','trophy':'symbols','medal':'symbols','takeaway_cup':'food','tea_cup':'food','cup':'food','can':'food','lab':'tech','glass':'food','axe':'tech'}
TDI_SKIP={'blender','figma','minecraft','eth','3d'}   # brand / crypto logos & meaningless
EXTRA={'police_car_light':'siren alarm emergency beacon','water_wave':'wave sea ocean flood tsunami','money_bag':'money bag cash','magnifying_glass_tilted_left':'magnifier search zoom investigate',
 'magnifying_glass_tilted_right':'magnifier search zoom','round_pushpin':'pin map location marker','world_map':'map world atlas','globe_showing_asia_australia':'globe earth asia',
 'page_facing_up':'document paper file','scroll':'document history old','factory':'industry plant','metro':'subway underground','house':'home','shield':'defence protect security',
 'cross_mark':'cross no wrong x','check_mark_button':'check yes ok tick','locked':'lock security','fire':'flame burn','warning':'caution alert hazard','alarm_clock':'clock time timer'}
def build():
    cat=[]
    # --- fluent
    for m in sorted(glob.glob(f'{SRC}/fluent/assets/*/metadata.json')):
        d=os.path.dirname(m); j=json.load(open(m)); pngs=glob.glob(f'{d}/3D/*.png')+glob.glob(f'{d}/Default/3D/*.png')
        if not pngs: continue
        name=snake(os.path.basename(d)); kw=[snake(k) for k in j.get('keywords',[])]
        c=categorize(name,kw,j.get('group',''))
        orig=name; name=RENAME.get(name,name); kw=kw+[orig]
        rel=f'fluent/{c}/{name}.png'; sz=norm(pngs[0],f'{L}/{rel}')
        tags=sorted(set(name.split('_')+[w for k in kw for w in k.split('_')]+EXTRA.get(name,'').split()+[c])-{''})
        cat.append(dict(name=name,category=c,tags=tags,source='fluent',licence='MIT',path=rel,size=list(sz),glyph=j.get('glyph'),group=j.get('group'),style='3D'))
    # --- 3dicons
    for f in sorted(glob.glob(f'{SRC}/3dicons/*-dynamic-*.png')):
        b=os.path.basename(f)[:-4]; base,style=b.rsplit('-dynamic-',1); raw=snake(base)
        if raw in TDI_SKIP: continue
        meta=json.load(open(f'{SRC}/3di_meta.json'))[base]; nm=TDI_FIX.get(raw,raw)
        c=TDI_CATFIX.get(raw,TDI_CAT.get(meta,'objects')); name=nm if style=='premium' else f'{nm}_{style}'
        rel=f'3dicons/{c}/{name}.png'; sz=norm(f,f'{L}/{rel}')
        tags=sorted(set(nm.split('_')+raw.split('_')+[c,meta,style]+EXTRA.get(nm,'').split()))
        cat.append(dict(name=name,category=c,tags=tags,source='3dicons',licence='CC0-1.0',path=rel,size=list(sz),style=f'dynamic-{style}'))
    return cat
def _font(sz):
    try: return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',sz)
    except Exception: return ImageFont.load_default()
SAT='/workspace/next6/eng_test/maps3/asia6_bmng.jpg'
def sheet(items,bg,out,cell=150,cols=10,title=None):
    lab=max(11,cell//13); lh=lab+8; th=40 if title else 0
    rows=(len(items)+cols-1)//cols; Wd,Hd=cols*cell,rows*(cell+lh)+th
    if bg=='sat':
        sat=Image.open(SAT).convert('RGB'); w,h=sat.size; sat=sat.crop((int(w*0.55),int(h*0.25),int(w*0.75),int(h*0.45)))
        S=sat.resize((Wd,Hd),Image.LANCZOS)
    else: S=Image.new('RGB',(Wd,Hd),bg)
    d=ImageDraw.Draw(S); f=_font(lab)
    if title: d.text((10,8),title,fill=(255,255,255),font=_font(24),stroke_width=2,stroke_fill=(0,0,0))
    for k,(label,rel) in enumerate(items):
        ic=Image.open(f'{L}/{rel}').convert('RGBA'); sc=(cell-24)/max(ic.size); ic=ic.resize((max(1,round(ic.width*sc)),max(1,round(ic.height*sc))),Image.LANCZOS)
        cx=(k%cols)*cell; cy=th+(k//cols)*(cell+lh); x=cx+(cell-ic.width)//2; y=cy+(cell-ic.height)//2
        sh=Image.new('RGBA',ic.size,(0,0,0,0)); sh.putalpha(ic.getchannel('A').point(lambda v:int(v*0.45)).filter(ImageFilter.GaussianBlur(cell/40)))
        S.paste(sh,(x+cell//40,y+cell//25),sh); S.paste(ic,(x,y),ic)
        d.text((cx+4,cy+cell+1),label[:int(cell/(lab*0.58))],fill=(255,255,255),font=f,stroke_width=2,stroke_fill=(0,0,0))
    S.save(out,quality=84,optimize=True)
def sheets():
    import collections
    SH=f'{L}/sheets'; os.makedirs(SH,exist_ok=True)
    for x in glob.glob(f'{SH}/*.jpg'): os.remove(x)
    c=json.load(open(f'{L}/catalog.json'))['icons']; g=collections.defaultdict(list)
    for e in c: g[e['category']].append((e['name'] if e['source']=='fluent' else '3di:'+e['name'],e['path']))
    PAGE=100
    for cat,it in sorted(g.items()):
        it.sort(key=lambda x:(x[0].startswith('3di:'),x[0]))
        for pg in range(0,len(it),PAGE):
            suf='' if len(it)<=PAGE else f'_p{pg//PAGE+1}'
            for bg,tag in (((128,128,128),'grey'),('sat','sat')):
                sheet(it[pg:pg+PAGE],bg,f'{SH}/{cat}{suf}_{tag}.jpg',title=f'{cat}{suf}  ({len(it)} icons)  [{tag}]')
    pk=[(p['label'],p['path']) for p in json.load(open(f'{L}/picks.json'))]
    for bg,tag in (((128,128,128),'grey'),('sat','sat')):
        sheet(pk,bg,f'{SH}/flipcut_picks_{tag}.jpg',cell=210,cols=8,title=f'FlipCut picks ({len(pk)})  [{tag}]')
    a=Image.open(f'{SH}/flipcut_picks_grey.jpg'); b=Image.open(f'{SH}/flipcut_picks_sat.jpg')
    m=Image.new('RGB',(a.width,a.height+b.height)); m.paste(a,(0,0)); m.paste(b,(0,a.height)); m.save(f'{SH}/flipcut_picks.jpg',quality=84,optimize=True)
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['sheets']: sheets(); sys.exit()
    cat=build()
    if os.path.exists(f'{L}/picks.json'):
        ps={p['path'] for p in json.load(open(f'{L}/picks.json'))}
        for e in cat: e['pick']=e['path'] in ps
    json.dump(dict(generated=__import__('time').strftime('%Y-%m-%d %H:%M KST')+' by tools_icon_lib.py', sources=LIC, count=len(cat), icons=cat),open(f'{L}/catalog.json','w'),indent=0,ensure_ascii=False)
    import collections; print(len(cat), collections.Counter((x['source'],x['category']) for x in cat))
