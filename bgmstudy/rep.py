import json,numpy as np
R={r['id']:r for r in json.load(open('res.json'))}
cat={}
for i in 'iuppqUr0TlU 8_N7ZGaq5rs EgcgB6ETJWA Jizrre7IZts yWACDYjG-xE ysnE6YSH9dU zioZJBi6HeA'.split():cat[i]='사기'
for i in '7u6qdMQYyKQ UrZUzmdMcpo RhsOA4RWosQ nBt00V9MJBk q4BBVxjtSkM'.split():cat[i]='잡학'
musiconly={'5Pc00uuC_r4','JXoTFBObhcs','inmgJRbompc','qIb2mdOPAEE'}
rows=[];
for i,r in R.items():
  c=cat.get(i,'생활·건강')
  if i in musiconly: b='음악만(내레이션 없음)'
  elif r['rel_sp']>-30 and r['cont']>0.8: b='있음'
  elif r['rel_sp']>-38: b='거의 없음(아주 희미)'
  else: b='없음'
  r.update(cat=c,bgm=b,sfxy='예' if r['sfx']>=3 else '아니오')
  rows.append(r)
rows.sort(key=lambda r:(r['cat'],-r['views']))
nar=[r for r in rows if r['id'] not in musiconly]
yes=[r for r in nar if r['bgm']=='있음']
L=[r['rel_sp'] for r in yes]
out=['# 인기 한국 정보 쇼츠 BGM 사용 조사 (2026-10-15 KST)','',
'**방법:** YouTube Data API 검색(KR/ko, 4분 이하, 최근 12개월, 조회수순, 검색어 8개) → 조회수 10만 이상 정보형 쇼츠 28개(채널 모두 다름). 오디오 다운로드 → demucs(htdemucs)로 목소리/배경 분리 → 50ms 단위 RMS. "말하는 중 음악 dB" = 말하는 구간의 배경음 중앙값 − 목소리 중앙값, "공백 dB" = 말 없는 구간의 배경음 − 말할 때 목소리 크기. 효과음은 배경음이 순간적으로 +12dB 이상 튀는 지점 수로 추정(3회 이상=예). 곡명 식별(유행곡인지)은 오디오 지문 도구가 없어 하지 않음.','',
f'## 요약','',
f'- 내레이션이 있는 쇼츠 {len(nar)}개 중 **{len(yes)}개({len(yes)*100//len(nar)}%)가 BGM 있음**, {len(nar)-len(yes)}개는 BGM 없음/거의 없음(뉴스·건강 채널·경찰청 등).',
f'- 나머지 4개는 내레이션 없이 음악+자막만 있는 영상(6초 슬라이드 3개 포함). 28개 전체로 보면 음악이 들리는 영상은 {len(yes)+4}/28.',
f'- BGM 크기: 말하는 동안 목소리보다 **중앙값 {np.median(L):.0f}dB 낮게**(범위 {min(L):.0f}~{max(L):+.0f}dB). 대부분 −15~−23dB 범위. 목소리보다 크거나 비슷한 영상(+8, +1, −5)은 극적인 연출형 소수.',
'- 공백 구간에서도 BGM 크기가 비슷하게 유지됨(덕킹을 크게 하지 않음; 말 사이에 2~5dB 정도만 올라오는 경우가 흔함).',
f'- 효과음: BGM 있는 영상 중 {sum(r["sfxy"]=="예" for r in yes)}/{len(yes)}개에서 효과음 추정됨.',
]
for k in ['사기','생활·건강','잡학']:
  g=[r for r in nar if r['cat']==k];y=[r['rel_sp'] for r in g if r['bgm']=='있음']
  out.append(f'- {k}: 내레이션 {len(g)}개 중 BGM {len(y)}개' + (f', 중앙값 {np.median(y):.0f}dB' if y else ''))
out+=['','## 표','','| 분류 | 제목 | 채널 | 조회수 | BGM | 말할 때 음악 vs 목소리(dB) | 공백 시 음악(dB) | 효과음 |','|---|---|---|---|---|---|---|---|']
for r in rows:
  t=r['title'].replace('|','/')[:40]
  out.append(f"| {r['cat']} | [{t}](https://youtube.com/shorts/{r['id']}) | {r['ch']} | {r['views']:,} | {r['bgm']} | {'' if r['rel_sp']!=r['rel_sp'] else r['rel_sp']} | {r['rel_gap'] if r['rel_gap'] is not None else '-'} | {r['sfxy']} |")
out+=['','*수치는 자동 분리 기반 추정치이며, 효과음 판단은 휴리스틱입니다. 오디오 파일은 분석 후 삭제함.*']
open('/workspace/next6/bgm_usage_study.md','w').write('\n'.join(out))
print('\n'.join(out))
