# v4 people layer for Alaska (t880u: circle medallions, each person on/next to their own country, >=120 px apart) (episode type=people). exec'd by scenes.py after the map choreography.
# Portraits: PD (pre-1929) — portraits/SOURCES.json; cut-outs made by portraits/cutout.py (greyscale, our own cut).
PO=HERE+'/portraits'; FL=HERE+'/props'
SEW,ALX,STK=PO+'/seward_cut.png',PO+'/alexander2_cut.png',PO+'/stoeckl_cut.png'
EL[:]=[e for e in EL if not (e.get('txt')=='WHY SELL?' or (e.get('txt')=='raw_scroll.jpg' and e['a']>20))]   # replaced by bubble / Seward himself (round 2: the L02 '1867' treaty stage stays)
for e in EL:
    if e.get('txt')=='raw_icebox.jpg': e['anchor']=('scr',288,1056)
# ---- hook: facing pair over the map (frame 0 / cover shows both faces)
HA=0.75; hb=end('L02')+0.1
Person(ALX,scr(204,600),HA,hb,230,flag=FL+'/russia_flag.png',name='ALEXANDER II',bubble=('Why sell?',wi('L02','why')-0.05,hb),txt='person:alexander')
Person(SEW,scr(864,1104),HA+0.1,hb,250,flag=FL+'/usa_flag.png',name='SEWARD',txt='person:seward')
# ---- L05 Crimean War: the Tsar again, deep in debt
e5=end('L05')+0.1
Person(ALX,scr(744,600),wi('L05','lost')-0.1,end('L05')+1.2,300,flag=FL+'/russia_flag.png',name='TSAR',txt='person:alexander5')
# ---- L06-L07 the envoy and the deal
e7=end('L07')+0.15; e8=end('L08')+0.1
Person(STK,scr(192,960),wi('L06','offered')-0.1,wi('L06','offered')+1.6,300,flag=FL+'/russia_flag.png',name='STOECKL',txt='person:stoeckl')   # t916u: exit before USA badge lands (SPACING)
Person(SEW,scr(816,1104),wi('L07','secretary')-0.1,e8,300,flag=FL+'/usa_flag.png',name='SEWARD',txt='person:seward7')   # the tag names him -> the W. SEWARD flip label is auto-skipped (NAMEDUP)
# t883: the separate 'W. SEWARD' flip label is gone; the medallion tag names him (NAMEDUP rule)
DoubleArrow(scr(336,960),scr(672,1056),wi('L07','signed')-0.1,e7,col=YEL)
# t893u: the $7.2M connector popped on the last word and vanished 0.04 s later; the double arrow carries the deal ($7.2M returns at the end)
# ---- L13 ending: the two signatories as insets (circle -> hexagon on 'smart deal')
# t916u: end before the Prudhoe/oil stage so Stage B stays at 1 big number and the insets don't fight the oil props
Z=wi('L13','prudhoe')-0.15
Inset(PO+'/alexander2_src.jpg',scr(396,456),wi('L13','russia')-0.1,Z,210,hex_at=wi('L13','seven'),txt='inset:alexander',crop=(255,90,855,690))
Inset(PO+'/seward_src.jpg',scr(780,456),wi('L13','russia'),Z,210,hex_at=wi('L13','million'),txt='inset:seward',crop=(445,330,1005,890))   # t916u: hex during Stage B so LIVING sees a morph
# ---- scene-change flashes
Flash(end('L04')+0.95); Flash(beg('L13')-0.05)
