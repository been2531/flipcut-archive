import json,statistics as st
from datetime import datetime,timedelta,timezone
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/truetype/sand-box/google/Nanum Gothic/NanumGothic-Regular.ttf') if __import__('os').path.exists('/usr/share/fonts/truetype/sand-box/google/Nanum Gothic/NanumGothic-Regular.ttf') else None
fm.fontManager.addfont('/usr/share/fonts/truetype/sand-box/google/Nanum Gothic/NanumGothic-Bold.ttf')
plt.rcParams['font.family']='NanumGothic'
vd=json.load(open('diag/vd1020.json'));an=json.load(open('diag/an1020_vid.json'))
now=datetime(2026,10,20,20,10,tzinfo=timezone(timedelta(hours=9)))
short={'qjUkoVm2GXI':'깔리는 사람','1GAhSoLwS0U':'떨어지는','tR_QRTRf-SQ':'물','U02LZBZpDZc':'불','VrpZLRHpxHY':'다리','_ZdJGkU2iK4':'연기','y0MWq9OsqkI':'배','7aXhs8FmapY':'웃는','zYmB20ukV8A':'날기','HUY3943Idek':'가족','MkVSJPJlN3E':'달 해돋이','mDWHtTRZIXk':'도킹','28KLM9olU0o':'깃발','-7eKjUElbNc':'1위 곡','2skBD371Stg':'글자','VdDQj0m9XAw':'초승달','GCclhv5wO6E':'삼전닉스','GYlRO7V4B8M':'전소연','bqCYMVm_-QU':'축구','q6yCPT23Ydw':'군면제','9zwGPpF0jYQ':'허무','4qQFinM8L_o':'남은 밥','8oWhJl8s43g':'감기약','04srkh7fxog':'검찰청','xg_YSN0LNU0':'먼지(점)','UojrfBWbetY':'지구','30sjTruBtf0':'112','YETmwOjnIC0':'보상금','qlwL2aXkJQ4':'택배','iZ9PbeWLvkA':'전기장판','M6dDs6oUdXU':'엄마 폰','cw4DPtsiUB8':'마스크','nkhTc15oTm0':'텐트 난로','C0ewiTJpQRA':'핫팩','qZji43gpVvI':'달걀'}
fmt={}
for k in short: fmt[k]='visual'
for k in ['GCclhv5wO6E','4qQFinM8L_o','8oWhJl8s43g','04srkh7fxog','30sjTruBtf0']: fmt[k]='info'
for k in ['GYlRO7V4B8M','bqCYMVm_-QU','q6yCPT23Ydw','9zwGPpF0jYQ']: fmt[k]='news'
for k in ['YETmwOjnIC0','qlwL2aXkJQ4','iZ9PbeWLvkA','M6dDs6oUdXU','cw4DPtsiUB8','nkhTc15oTm0','C0ewiTJpQRA','qZji43gpVvI']: fmt[k]='char'
rows=[]
for v in vd:
    if v['privacy']!='public' or v['id'] not in short: continue
    t=datetime.fromisoformat(v['pub'].replace('Z','+00:00')).astimezone(now.tzinfo)
    age=(now-t).total_seconds()/3600
    a=an.get(v['id'],{}); tot=a.get('tot',[[0]*6])[0]
    eng=tot[1]/tot[0] if tot[0] else None
    rows.append(dict(id=v['id'],name=short[v['id']],t=t,age=age,views=v['views'],likes=v['likes'],dur=v['dur'],fmt=fmt[v['id']],eng=eng,avd=tot[2] if tot[0] else None,avp=tot[3] if tot[0] else None,subs=tot[5] if tot[0] else None,an_views=tot[0]))
rows.sort(key=lambda r:r['t'])
json.dump([{**r,'t':r['t'].isoformat()} for r in rows],open('diag/drop1020_rows.json','w'),ensure_ascii=False,indent=1)
old=[r for r in rows if datetime(2026,10,7,tzinfo=now.tzinfo)<=r['t']<datetime(2026,10,16,tzinfo=now.tzinfo)]
new=[r for r in rows if r['t']>=datetime(2026,10,16,tzinfo=now.tzinfo) and r['age']>=24]
for nm,c in [('old',old),('new',new)]:
    print(nm,len(c),'median',st.median([r['views'] for r in c]),'mean',round(st.mean([r['views'] for r in c])),'eng med',round(st.median([r['eng'] for r in c if r['eng']]),3))
for r in rows: print(r['t'].strftime('%m/%d %H:%M'),r['name'],r['fmt'],r['dur'],r['views'],round(r['age']),r['eng'] and round(r['eng'],2),r['avp'],r['likes'])
col={'visual':'#2b7bba','info':'#f0a030','news':'#888888','char':'#d03030'}
lab={'visual':'실사 시각반전','info':'실사+숫자 정보형','news':'뉴스/연예/심리','char':'3D 캐릭터'}
fig,ax=plt.subplots(figsize=(15,7),dpi=130)
xs=list(range(len(rows)))
for i,r in enumerate(rows):
    partial=r['age']<48
    ax.bar(i,r['views'],color=col[r['fmt']],alpha=0.45 if partial else 0.95,hatch='//' if partial else None,edgecolor='k',lw=0.4)
    ax.text(i,r['views']+25,str(r['views'])+('*' if partial else ''),ha='center',fontsize=7.5)
ax.set_xticks(xs); ax.set_xticklabels([f"{r['t'].strftime('%m/%d %H:%M')}\n{r['name']}" for r in rows],rotation=70,fontsize=7.5)
ax.axvline([i for i,r in enumerate(rows) if r['t']>=datetime(2026,10,16,tzinfo=now.tzinfo)][0]-0.5,color='k',ls='--',lw=1)
ax.axhline(st.median([r['views'] for r in old]),color='#2b7bba',ls=':',lw=1); ax.text(ha='right',bbox=dict(fc='white',ec='none',alpha=.9),s=f"10/7–10/15 중앙값 {st.median([r['views'] for r in old]):.0f}",fontsize=8,color='#2b7bba',x=len(rows)-0.5,y=st.median([r['views'] for r in old])+30)
ax.axhline(st.median([r['views'] for r in new]),color='#d03030',ls=':',lw=1); ax.text(ha='right',bbox=dict(fc='white',ec='none',alpha=.9),s=f"10/16–10/19 중앙값 {st.median([r['views'] for r in new]):.0f}",fontsize=8,color='#d03030',x=len(rows)-0.5,y=st.median([r['views'] for r in new])+30)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=col[k],label=lab[k]) for k in col]+[Patch(facecolor='white',hatch='//',edgecolor='k',label='* 공개 48시간 미만 (부분값)')],loc='upper center',fontsize=8)
ax.set_ylabel('조회수 (공개 후 48시간 ≈ 현재 누적, 꼬리 조회 거의 없음)')
ax.set_title('FlipCut 쇼츠 편당 조회수 (공개 시각 KST 순) — 10/20 20:10 KST 기준',fontsize=12)
plt.tight_layout(); plt.savefig('views_drop_1020.png')
