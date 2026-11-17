import json
SRC="KATS · NFRI · KCA"
L={
"ko":("한국에선 이걸 '문어발'이라고 불러요 🐙","멀티탭에 멀티탭을 꽂지 말고, 히터는 벽 콘센트에 단독으로 꽂으세요. 5년간 멀티탭·콘센트·플러그 사고 387건, 다친 사람 중 화상 48.3%. 출처: 국가기술표준원·국립소방연구원·한국소비자원"),
"ja":("韓国ではこれを「タコ足」と呼ぶ🐙","電源タップにタップをつながず、ヒーターは壁のコンセントに単独で。韓国では5年で387件の事故、けがの48.3%がやけど。出典：韓国国家技術標準院ほか"),
"es":("En Corea, esto se llama un pulpo 🐙","Nunca conectes una regleta a otra y enchufa la estufa directo a la pared. Corea registró 387 accidentes en cinco años; casi la mitad de las lesiones fueron quemaduras. Fuente: KATS, NFRI, KCA"),
"pt":("Na Coreia, isso se chama polvo 🐙","Nunca ligue uma régua em outra e ligue o aquecedor direto na tomada da parede. A Coreia contou 387 acidentes em cinco anos; quase metade das lesões foram queimaduras. Fonte: KATS, NFRI, KCA"),
"fr":("En Corée, on appelle ça une pieuvre 🐙","Ne branchez jamais une multiprise sur une autre et branchez le radiateur directement au mur. La Corée a compté 387 accidents en cinq ans ; près de la moitié des blessures étaient des brûlures. Source : KATS, NFRI, KCA"),
"de":("In Korea heißt das hier Oktopus 🐙","Nie eine Steckdosenleiste in eine andere stecken, Heizlüfter direkt in die Wandsteckdose. Korea zählte 387 Unfälle in fünf Jahren; fast die Hälfte der Verletzungen waren Verbrennungen. Quelle: KATS, NFRI, KCA"),
"it":("In Corea questo si chiama polpo 🐙","Mai collegare una ciabatta a un'altra; la stufetta va direttamente nella presa a muro. La Corea ha contato 387 incidenti in cinque anni; quasi metà delle lesioni erano ustioni. Fonte: KATS, NFRI, KCA"),
"nl":("In Korea heet dit een octopus 🐙","Steek nooit een stekkerdoos in een andere en sluit de kachel direct op het stopcontact aan. Korea telde 387 ongelukken in vijf jaar; bijna de helft van de verwondingen waren brandwonden. Bron: KATS, NFRI, KCA"),
"pl":("W Korei to się nazywa ośmiornica 🐙","Nie podłączaj listwy do listwy, a grzejnik podłączaj prosto do gniazdka w ścianie. Korea odnotowała 387 wypadków w pięć lat; prawie połowa obrażeń to oparzenia. Źródło: KATS, NFRI, KCA"),
"ru":("В Корее это называют осьминогом 🐙","Не включайте удлинитель в удлинитель, обогреватель — только прямо в розетку. В Корее за пять лет 387 происшествий, почти половина травм — ожоги. Источник: KATS, NFRI, KCA"),
"uk":("У Кореї це називають восьминогом 🐙","Не вмикайте подовжувач у подовжувач, обігрівач — лише напряму в розетку. У Кореї за п'ять років 387 випадків, майже половина травм — опіки. Джерело: KATS, NFRI, KCA"),
"id":("Di Korea, ini disebut gurita 🐙","Jangan colok stopkontak ke stopkontak lain; pemanas langsung ke stopkontak dinding. Korea mencatat 387 kecelakaan dalam lima tahun; hampir separuh cedera adalah luka bakar. Sumber: KATS, NFRI, KCA"),
"hi":("कोरिया में इसे ऑक्टोपस कहते हैं 🐙","एक पावर स्ट्रिप को दूसरी में न लगाएँ, हीटर सीधे दीवार के सॉकेट में लगाएँ। कोरिया में पाँच साल में 387 हादसे, लगभग आधी चोटें जलने की थीं। स्रोत: KATS, NFRI, KCA"),
"bn":("কোরিয়ায় একে অক্টোপাস বলে 🐙","এক পাওয়ার স্ট্রিপ আরেকটিতে লাগাবেন না, হিটার সরাসরি দেয়ালের সকেটে লাগান। কোরিয়ায় পাঁচ বছরে ৩৮৭টি দুর্ঘটনা, প্রায় অর্ধেক আঘাতই পোড়া। সূত্র: KATS, NFRI, KCA"),
"pa":("ਕੋਰੀਆ ਵਿੱਚ ਇਸਨੂੰ ਆਕਟੋਪਸ ਕਹਿੰਦੇ ਹਨ 🐙","ਇੱਕ ਪਾਵਰ ਸਟ੍ਰਿਪ ਨੂੰ ਦੂਜੀ ਵਿੱਚ ਨਾ ਲਗਾਓ, ਹੀਟਰ ਸਿੱਧਾ ਕੰਧ ਦੇ ਸਾਕਟ ਵਿੱਚ ਲਗਾਓ। ਕੋਰੀਆ ਵਿੱਚ ਪੰਜ ਸਾਲਾਂ ਵਿੱਚ 387 ਹਾਦਸੇ, ਲਗਭਗ ਅੱਧੀਆਂ ਸੱਟਾਂ ਸੜਨ ਦੀਆਂ। ਸਰੋਤ: KATS, NFRI, KCA"),
"ta":("கொரியாவில் இதை ஆக்டோபஸ் என்கிறார்கள் 🐙","ஒரு பவர் ஸ்ட்ரிப்பை இன்னொன்றில் செருகாதீர்கள்; ஹீட்டரை நேரடியாக சுவர் சாக்கெட்டில் செருகுங்கள். கொரியாவில் ஐந்து ஆண்டுகளில் 387 விபத்துகள்; காயங்களில் கிட்டத்தட்ட பாதி தீக்காயங்கள். ஆதாரம்: KATS, NFRI, KCA"),
"te":("కొరియాలో దీన్ని ఆక్టోపస్ అంటారు 🐙","ఒక పవర్ స్ట్రిప్‌ను మరొకదానిలో పెట్టకండి; హీటర్‌ను నేరుగా గోడ సాకెట్‌లో పెట్టండి. కొరియాలో ఐదేళ్లలో 387 ప్రమాదాలు, దాదాపు సగం గాయాలు కాలిన గాయాలు. మూలం: KATS, NFRI, KCA"),
"ml":("കൊറിയയിൽ ഇതിനെ നീരാളി എന്ന് വിളിക്കുന്നു 🐙","ഒരു പവർ സ്ട്രിപ്പ് മറ്റൊന്നിൽ കുത്തരുത്; ഹീറ്റർ നേരിട്ട് ചുമരിലെ സോക്കറ്റിൽ കുത്തുക. കൊറിയയിൽ അഞ്ച് വർഷത്തിൽ 387 അപകടങ്ങൾ; പരിക്കുകളിൽ പകുതിയോളം പൊള്ളൽ. ഉറവിടം: KATS, NFRI, KCA"),
"ar":("في كوريا يسمّون هذا أخطبوطًا 🐙","لا توصل مشترك كهرباء بآخر، ووصّل المدفأة مباشرة بمقبس الجدار. سجّلت كوريا 387 حادثًا في خمس سنوات، ونحو نصف الإصابات حروق. المصدر: KATS وNFRI وKCA"),
"he":("בקוריאה קוראים לזה תמנון 🐙","אל תחברו מפצל למפצל, וחברו תנור ישירות לשקע בקיר. בקוריאה נרשמו 387 תאונות בחמש שנים, וכמעט מחצית מהפציעות היו כוויות. מקור: KATS, NFRI, KCA"),
}
loc={k:{"title":t,"description":d+"\n\nNarration: AI voice"} for k,(t,d) in L.items()}
desc=("In Korea, an overloaded power strip is called an \"octopus\" (문어발). Korean safety agencies counted 387 power strip, outlet and plug accidents in five years (2020–2024), "
"and nearly half of the injuries (48.3%) were burns. Never plug a power strip into another one, plug heaters straight into a wall outlet, check the wattage, and switch off when you leave.\n\n"
"Sources: Korean Agency for Technology and Standards (KATS), National Fire Research Institute (NFRI), Korea Consumer Agency (KCA) — consumer safety advisory, 2025-09-04.\n"
"Narration: AI voice\n\n#Korea #FireSafety #Shorts")
m=dict(title="In Korea, This Is Called An Octopus 🐙",description=desc,tags=["Korea","power strip","heater","fire safety","octopus","life hack","did you know","shorts"],
  categoryId="27",defaultLanguage="en",defaultAudioLanguage="en",privacyStatus="private",madeForKids=False,containsSyntheticMedia=False,format="A cartoon narration",
  localizations=loc,firstComment="Be honest: is there an octopus plugged in at your place right now? 🐙👇",
  sources=["https://www.korea.kr/news/policyNewsView.do?newsId=148948664"])
assert len(loc)==20 and all(len(v["title"])<=100 for v in loc.values())
json.dump(m,open("meta.json","w"),ensure_ascii=False,indent=2); print("ok",len(desc))
