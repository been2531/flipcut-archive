import json
P='/workspace/wt-pair1/video/projects/'
C={
'app-112':('A',[["의심해서 건 전화도","label"],["112·1332","big"],["사기범에게 연결","sub"],["금융위원회·금감원","src"]],[["의심되면","label"],["전원 OFF","big"],["비행기모드 → 통신사 매장","sub"],["금융위원회·금감원","src"]]),
'refund-sms':('B',[["금융당국 소비자경보","label"],["주의","big"],["10/6부터 한 달 특별대응","sub"],["금융위원회","src"]],[["금융사는 문자로","label"],["링크 안 보내","big"],["선입금·앱 설치 요구 없음","sub"],["금융위원회","src"]]),
'parcel-sms':('C',[["주소 불일치·배송 불가 문자","label"],["링크 클릭","big"],["→ 악성앱 설치","sub"],["금융위원회·금감원","src"]],[["배송 조회는","label"],["공식 앱","big"],["운송장 번호로 직접","sub"],["금융위원회·정책브리핑","src"]]),
'mat-fold':('D',[["전기매트류 화재","label"],["242건","big"],["2020년·2022년 각각","sub"],["소방청 국가화재정보","src"]],[["보관은","label"],["말아서","big"],["라텍스 위 사용 금지","sub"],["국가기술표준원·한국소비자원","src"]]),
'egg-shell':('E',[["추석 뒤 한 주 만에","label"],["93.7% 증가","big"],["살모넬라 환자 275명","sub"],["질병관리청","src"]],[["달걀 만진 뒤","label"],["손 씻기","big"],["날재료 도마는 따로","sub"],["질병관리청·식약처","src"]]),
'flu-insure':('F',[["인플루엔자 유행주의보","label"],["9월 11일","big"],["예년보다 이른 발령","sub"],["질병관리청","src"]],[["고위험군은 의심 증상만으로","label"],["건강보험","big"],["항바이러스제 처방","sub"],["질병관리청","src"]]),
}
T=open('/workspace/next6/gen.tmpl').read()
for s,(L,c1,c2) in C.items():
  pl=[{"kind":"ai","n":1,"file":"01-ai"},{"kind":"ai","n":2,"file":"02-ai"},{"kind":"card","bg":2,"lines":c1,"file":"03-card"},{"kind":"ai","n":3,"file":"04-ai"},{"kind":"card","bg":3,"lines":c2,"file":"05-card"},{"kind":"ai","n":1,"file":"06-ai"}]
  vid = s=='app-112'
  t=T.replace('@SLUG@',s).replace('@L@',L).replace('@PL@',json.dumps(pl,ensure_ascii=False)).replace('@VID@','1' if vid else '0')
  open(P+s+'/generate-source.sh','w').write(t)
