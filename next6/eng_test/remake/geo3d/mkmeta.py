# -*- coding: utf-8 -*-
"""write meta.json / result.json / DESCRIPTION.md for the three country episodes (upload_remake.py format). Does NOT upload."""
import json,re,subprocess,os
C="/workspace/lean_main/next6/eng_test/country"
S2="Satellite imagery: Sentinel-2 cloudless (https://s2maps.eu) by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017), CC BY 4.0."
TER="Terrain: Terrain Tiles on AWS (Mapzen): SRTM, GMTED2010, ETOPO1."
NE="Borders and territory cut-outs: Natural Earth admin-0 / admin-1 (public domain). Ocean/globe: NASA Blue Marble."
AI="Illustrations: AI-generated (Grok Imagine), stylized cutaways shown as brief framed insets."
LANGS=["ko","ja","es","pt","fr","de","it","nl","pl","ru","uk","id","hi","bn","pa","ta","te","ml","ar","he"]
EP={}
EP["netherlands-maeslant"]=dict(
 title="The Dutch Keep Two Giant Doors Next to the Sea 🌊",
 body="On the night of 31 January to 1 February 1953, a north-westerly storm and a spring tide broke Dutch dikes in more than 150 places; 1,836 people died. The answer was the Delta Works: dams, locks and storm surge barriers that cut a ragged 700 km coastline down to roughly 80 km. The last big pieces, finished in 1997, were the Maeslant and Hartel barriers. The Maeslant Barrier near Hoek van Holland has the largest moving parts of any flood barrier in the world: two gates, each 210 m wide and 22 m high, that normally rest in docks on the banks of the Nieuwe Waterweg so ships can pass. When water near Rotterdam is forecast above 3 m NAP, it closes fully automatically: the gates swing out on 10 m ball joints, fill with water and sink to the bottom within two hours. It is test-closed every September, and it first closed at its full 3 m storm level on 21 December 2023, at the same time as all the other Dutch storm surge barriers, protecting the two million residents of South Holland.",
 src="Sources: Rijkswaterstaat, \"Maeslant Barrier\" (https://www.rijkswaterstaat.nl/en/projects/iconic-structures/maeslant-barrier); Rijkswaterstaat, \"Maeslantkering\" (https://www.rijkswaterstaat.nl/water/waterbeheer/bescherming-tegen-het-water/waterkeringen/deltawerken/maeslantkering); Rijkswaterstaat, \"Watersnoodramp 1953\" (https://www.rijkswaterstaat.nl/water/waterbeheer/bescherming-tegen-het-water/watersnoodramp-1953); Rijkswaterstaat, \"De Deltawerken\" (https://www.rijkswaterstaat.nl/water/waterbeheer/bescherming-tegen-het-water/waterkeringen/deltawerken); Rijkswaterstaat, \"Nieuwe beschermlaag voor de Maeslantkering\" (2024, docks) (https://www.rijkswaterstaat.nl/nieuws/archief/2024/07/nieuwe-beschermlaag-voor-de-maeslantkering).",
 credits=["Aerial imagery: Beeldmateriaal Nederland / PDOK Luchtfoto Actueel Ortho25, CC BY 4.0 (processed: real gates digitally removed and replaced by animated illustrations drawn from gate geometry measured on this aerial).",S2,NE,"Barrier pins: positions from Wikipedia/Wikidata coordinates. Old coastline shown as the Zeeland province outline; the new 80 km coastline line and the dike-breach X marks are schematic (breach positions are illustrative, not the real 150+ locations). Ball joint, ships, gauge and icons: generic illustrations (joint enlarged, not to scale).","Music: \"Sneaky Business\" by Biz Baz Studio (YouTube Audio Library)."],
 tags=["Netherlands","Maeslant Barrier","Maeslantkering","Rotterdam","flood barrier","storm surge","engineering","Delta Works","map","shorts"],
 hashtags="#Netherlands #Engineering #Shorts",
 first="Would you trust two floating doors to hold back the North Sea? 👇",
 loc={"ko":("네덜란드가 바다 옆에 거대한 문 두 개를 두는 이유 🌊","로테르담 근처 마에슬란트 방벽: 폭 210m 문 두 개가 수위 3m 예보 시 자동으로 닫히고 물을 채워 2시간 안에 가라앉아요. 2023년 12월 처음으로 3m 폭풍 수위에서 닫혔어요. 출처: Rijkswaterstaat"),
 "ja":("オランダが海のそばに巨大な扉を2枚置く理由 🌊","ロッテルダム近くのマエスラント堰。幅210mの扉2枚が水位3m予報で自動で閉じ、水を入れて2時間以内に沈みます。出典: Rijkswaterstaat"),
 "es":("Por qué Países Bajos tiene dos puertas gigantes junto al mar 🌊","La barrera Maeslant, cerca de Róterdam: dos compuertas de 210 m que se cierran solas si se prevén más de 3 m de agua y se hunden en menos de 2 horas. Fuente: Rijkswaterstaat"),
 "pt":("Por que a Holanda tem duas portas gigantes ao lado do mar 🌊","A barreira Maeslant, perto de Roterdã: duas comportas de 210 m que fecham sozinhas quando a água prevista passa de 3 m e afundam em até 2 horas. Fonte: Rijkswaterstaat"),
 "fr":("Pourquoi les Pays-Bas gardent deux portes géantes près de la mer 🌊","Le barrage Maeslant, près de Rotterdam : deux portes de 210 m qui se ferment seules au-delà de 3 m prévus et coulent en moins de 2 heures. Source : Rijkswaterstaat"),
 "de":("Warum die Niederlande zwei Riesentore am Meer haben 🌊","Das Maeslant-Sperrwerk bei Rotterdam: zwei 210 m breite Tore schließen automatisch bei über 3 m Wasserstand-Prognose und sinken in unter 2 Stunden ab. Quelle: Rijkswaterstaat"),
 "it":("Perché l'Olanda tiene due porte giganti vicino al mare 🌊","La barriera Maeslant, vicino a Rotterdam: due porte da 210 m che si chiudono da sole oltre 3 m previsti e affondano in meno di 2 ore. Fonte: Rijkswaterstaat"),
 "nl":("Waarom Nederland twee reuzendeuren naast de zee heeft 🌊","De Maeslantkering bij Rotterdam: twee deuren van 210 m die automatisch sluiten bij een verwachte waterstand boven 3 m NAP en binnen 2 uur afzinken. Bron: Rijkswaterstaat"),
 "pl":("Dlaczego Holandia trzyma dwie gigantyczne bramy przy morzu 🌊","Zapora Maeslant koło Rotterdamu: dwie bramy po 210 m zamykają się same przy prognozie ponad 3 m i toną w mniej niż 2 godziny. Źródło: Rijkswaterstaat"),
 "ru":("Зачем Нидерландам две гигантские двери у моря 🌊","Барьер Масланткеринг у Роттердама: две створки по 210 м закрываются автоматически при прогнозе выше 3 м и опускаются на дно менее чем за 2 часа. Источник: Rijkswaterstaat"),
 "uk":("Навіщо Нідерландам дві гігантські двері біля моря 🌊","Бар'єр Масланткерінг біля Роттердама: дві стулки по 210 м закриваються автоматично при прогнозі понад 3 м і опускаються на дно менш ніж за 2 години. Джерело: Rijkswaterstaat"),
 "id":("Kenapa Belanda punya dua pintu raksasa di tepi laut 🌊","Bendungan Maeslant dekat Rotterdam: dua gerbang 210 m menutup otomatis jika air diprediksi di atas 3 m dan tenggelam dalam 2 jam. Sumber: Rijkswaterstaat"),
 "hi":("नीदरलैंड्स समुद्र के पास दो विशाल दरवाज़े क्यों रखता है 🌊","रॉटरडैम के पास मेस्लांट बैरियर: 210 मीटर चौड़े दो गेट 3 मीटर से ऊँचे पानी के अनुमान पर अपने-आप बंद होकर 2 घंटे में डूब जाते हैं। स्रोत: Rijkswaterstaat"),
 "bn":("নেদারল্যান্ডস কেন সমুদ্রের পাশে দুটি বিশাল দরজা রাখে 🌊","রটারড্যামের কাছে মেসলান্ট ব্যারিয়ার: ২১০ মিটার চওড়া দুটি গেট ৩ মিটারের বেশি পানির পূর্বাভাসে নিজে থেকে বন্ধ হয়ে ২ ঘণ্টায় ডুবে যায়। সূত্র: Rijkswaterstaat"),
 "pa":("ਨੀਦਰਲੈਂਡ ਸਮੁੰਦਰ ਕੋਲ ਦੋ ਵੱਡੇ ਦਰਵਾਜ਼ੇ ਕਿਉਂ ਰੱਖਦਾ ਹੈ 🌊","ਰੋਟਰਡੈਮ ਨੇੜੇ ਮੇਸਲਾਂਟ ਬੈਰੀਅਰ: 210 ਮੀਟਰ ਚੌੜੇ ਦੋ ਗੇਟ 3 ਮੀਟਰ ਤੋਂ ਵੱਧ ਪਾਣੀ ਦੀ ਭਵਿੱਖਬਾਣੀ ਤੇ ਆਪੇ ਬੰਦ ਹੋ ਕੇ 2 ਘੰਟਿਆਂ ਵਿੱਚ ਡੁੱਬ ਜਾਂਦੇ ਹਨ। ਸਰੋਤ: Rijkswaterstaat"),
 "ta":("நெதர்லாந்து கடலருகே இரண்டு பெரிய கதவுகளை ஏன் வைத்துள்ளது 🌊","ராட்டர்டாம் அருகே மேஸ்லான்ட் தடுப்பு: 210 மீ அகல இரு கதவுகள் 3 மீ மேல் நீர் கணிப்பில் தானாக மூடி 2 மணி நேரத்தில் மூழ்கும். ஆதாரம்: Rijkswaterstaat"),
 "te":("నెదర్లాండ్స్ సముద్రం పక్కన రెండు భారీ తలుపులు ఎందుకు ఉంచుతుంది 🌊","రాటర్‌డామ్ దగ్గర మేస్లాంట్ బ్యారియర్: 210 మీ వెడల్పు రెండు గేట్లు 3 మీ పైగా నీటి అంచనాతో స్వయంగా మూసుకుని 2 గంటల్లో మునుగుతాయి. మూలం: Rijkswaterstaat"),
 "ml":("നെതർലൻഡ്‌സ് കടലിനരികിൽ രണ്ട് ഭീമൻ വാതിലുകൾ വയ്ക്കുന്നത് എന്തിന് 🌊","റോട്ടർഡാമിനടുത്തുള്ള മേസ്‌ലാന്റ് ബാരിയർ: 210 മീ വീതിയുള്ള രണ്ട് ഗേറ്റുകൾ 3 മീറ്ററിലധികം ജലനിരപ്പ് പ്രവചിച്ചാൽ സ്വയം അടഞ്ഞ് 2 മണിക്കൂറിനുള്ളിൽ മുങ്ങും. ഉറവിടം: Rijkswaterstaat"),
 "ar":("لماذا تحتفظ هولندا ببابين عملاقين بجانب البحر 🌊","حاجز ماسلانت قرب روتردام: بوابتان بعرض 210 م تُغلقان تلقائيًا عند توقع منسوب يتجاوز 3 م وتغوصان خلال ساعتين. المصدر: Rijkswaterstaat"),
 "he":("למה הולנד מחזיקה שתי דלתות ענק ליד הים 🌊","מחסום מסלאנט ליד רוטרדם: שני שערים ברוחב 210 מ' נסגרים אוטומטית כשצפוי מפלס מעל 3 מ' ושוקעים תוך שעתיים. מקור: Rijkswaterstaat")})
EP["tokyo-gcans"]=dict(
 title="What's Hiding Under This Football Field in Japan? ⚽",
 body="Just north of Tokyo, in Kasukabe (Saitama), a football ground sits on the roof of a concrete surge tank 22 m underground: 177 m long, 78 m wide and 18 m tall, held down against groundwater by 59 pillars of about 500 t each. It is the end of the Metropolitan Area Outer Underground Discharge Channel, a flood tunnel 50 m below the ground. When rivers overflow, water drops down giant shafts, races through the tunnel and lands here; four pumps then push 200 m³ per second into the Edogawa River, about one 25 m school pool every second.",
 src="Sources: MLIT Kanto Regional Development Bureau, Edogawa River Office: surge tank (https://www.ktr.mlit.go.jp/edogawa/edogawa00611.html), pumping station (https://www.ktr.mlit.go.jp/edogawa/edogawa00612.html), facility overview (https://www.ktr.mlit.go.jp/edogawa/edogawa_index048.html).",
 credits=["Aerial imagery: 出典：国土地理院 / Geospatial Information Authority of Japan (GSI) seamless aerial photo, processed (map-sheet seams tone-matched).",S2,NE,AI,"Tunnel line drawn through the five shaft positions (coordinates: ja.wikipedia, citing MLIT); tank footprint and the 59-pillar grid are schematic, not surveyed positions.","Music: \"Sneaky Spelunking\" by Joel Cummins (YouTube Audio Library)."],
 tags=["Japan","Tokyo","G-Cans","Kasukabe","flood tunnel","underground","engineering","MLIT","map","shorts"],
 hashtags="#Japan #Engineering #Shorts",
 first="Would you play football on top of a flood tank? 👇",
 loc={"ko":("일본의 이 축구장 아래에는 무엇이 숨어 있을까? ⚽","도쿄 북쪽 가스카베: 지하 22m에 길이 177m 콘크리트 조압수조가 있고, 59개 기둥(각 약 500t)이 떠오르지 않게 눌러요. 4대 펌프가 초당 200㎥를 에도가와로 내보내요. 출처: 일본 국토교통성"),
 "ja":("このサッカー場の下に隠れているものは？ ⚽","春日部の首都圏外郭放水路。地下22m、長さ177mの調圧水槽を59本の柱（各約500t）が押さえ、4台のポンプが毎秒200㎥を江戸川へ。出典：国土交通省 関東地方整備局"),
 "es":("¿Qué se esconde bajo este campo de fútbol en Japón? ⚽","En Kasukabe, al norte de Tokio: un tanque de 177 m a 22 m bajo tierra, 59 pilares de ~500 t y bombas de 200 m³/s hacia el río Edogawa. Fuente: MLIT (Japón)"),
 "pt":("O que se esconde sob este campo de futebol no Japão? ⚽","Em Kasukabe, ao norte de Tóquio: um tanque de 177 m a 22 m de profundidade, 59 pilares de ~500 t e bombas de 200 m³/s para o rio Edogawa. Fonte: MLIT (Japão)"),
 "fr":("Que cache ce terrain de foot au Japon ? ⚽","À Kasukabe, au nord de Tokyo : un réservoir de 177 m à 22 m sous terre, 59 piliers d'environ 500 t et des pompes de 200 m³/s vers l'Edogawa. Source : MLIT (Japon)"),
 "de":("Was verbirgt sich unter diesem Fußballplatz in Japan? ⚽","In Kasukabe nördlich von Tokio: ein 177 m langer Tank 22 m unter der Erde, 59 Pfeiler à ca. 500 t und Pumpen mit 200 m³/s in den Edogawa. Quelle: MLIT (Japan)"),
 "it":("Cosa si nasconde sotto questo campo da calcio in Giappone? ⚽","A Kasukabe, a nord di Tokyo: una vasca di 177 m a 22 m sottoterra, 59 pilastri da circa 500 t e pompe da 200 m³/s verso il fiume Edogawa. Fonte: MLIT (Giappone)"),
 "nl":("Wat zit er onder dit voetbalveld in Japan? ⚽","In Kasukabe, ten noorden van Tokio: een tank van 177 m op 22 m diepte, 59 pilaren van ca. 500 t en pompen van 200 m³/s naar de Edogawa. Bron: MLIT (Japan)"),
 "pl":("Co kryje się pod tym boiskiem w Japonii? ⚽","W Kasukabe na północ od Tokio: zbiornik o długości 177 m na głębokości 22 m, 59 filarów po ok. 500 t i pompy 200 m³/s do rzeki Edogawa. Źródło: MLIT (Japonia)"),
 "ru":("Что скрыто под этим футбольным полем в Японии? ⚽","Касукабе, к северу от Токио: резервуар длиной 177 м на глубине 22 м, 59 колонн по ~500 т и насосы 200 м³/с в реку Эдогава. Источник: MLIT (Япония)"),
 "uk":("Що ховається під цим футбольним полем у Японії? ⚽","Касукабе, на північ від Токіо: резервуар завдовжки 177 м на глибині 22 м, 59 колон по ~500 т і насоси 200 м³/с у річку Едоґава. Джерело: MLIT (Японія)"),
 "id":("Apa yang tersembunyi di bawah lapangan sepak bola ini di Jepang? ⚽","Di Kasukabe, utara Tokyo: tangki 177 m di kedalaman 22 m, 59 pilar ~500 ton, dan pompa 200 m³/detik ke Sungai Edogawa. Sumber: MLIT (Jepang)"),
 "hi":("जापान के इस फ़ुटबॉल मैदान के नीचे क्या छिपा है? ⚽","टोक्यो के उत्तर में कासुकाबे: 22 मीटर नीचे 177 मीटर लंबा टैंक, लगभग 500 टन के 59 खंभे और एदोगावा नदी में 200 घन मीटर/सेकंड पंप। स्रोत: MLIT (जापान)"),
 "bn":("জাপানের এই ফুটবল মাঠের নিচে কী লুকানো? ⚽","টোকিওর উত্তরে কাসুকাবে: মাটির ২২ মিটার নিচে ১৭৭ মিটার লম্বা ট্যাংক, প্রায় ৫০০ টনের ৫৯টি স্তম্ভ, আর এদোগাওয়া নদীতে সেকেন্ডে ২০০ ঘনমিটার পাম্প। সূত্র: MLIT (জাপান)"),
 "pa":("ਜਪਾਨ ਦੇ ਇਸ ਫੁੱਟਬਾਲ ਮੈਦਾਨ ਹੇਠਾਂ ਕੀ ਲੁਕਿਆ ਹੈ? ⚽","ਟੋਕੀਓ ਦੇ ਉੱਤਰ ਵਿੱਚ ਕਾਸੁਕਾਬੇ: 22 ਮੀਟਰ ਹੇਠਾਂ 177 ਮੀਟਰ ਲੰਬਾ ਟੈਂਕ, ਲਗਭਗ 500 ਟਨ ਦੇ 59 ਥੰਮ੍ਹ ਅਤੇ ਏਦੋਗਾਵਾ ਨਦੀ ਵਿੱਚ 200 ਘਣ ਮੀਟਰ/ਸਕਿੰਟ ਪੰਪ। ਸਰੋਤ: MLIT (ਜਪਾਨ)"),
 "ta":("ஜப்பானின் இந்த கால்பந்து மைதானத்தின் கீழ் என்ன மறைந்திருக்கிறது? ⚽","டோக்கியோவின் வடக்கே கசுகாபே: 22 மீ ஆழத்தில் 177 மீ நீள தொட்டி, சுமார் 500 டன் எடையுள்ள 59 தூண்கள், எடோகாவா நதிக்கு வினாடிக்கு 200 கன மீ பம்புகள். ஆதாரம்: MLIT (ஜப்பான்)"),
 "te":("జపాన్‌లోని ఈ ఫుట్‌బాల్ మైదానం కింద ఏం దాగి ఉంది? ⚽","టోక్యోకు ఉత్తరాన కసుకాబే: 22 మీ లోతులో 177 మీ పొడవైన ట్యాంక్, సుమారు 500 టన్నుల 59 స్తంభాలు, ఎదోగావా నదికి సెకనుకు 200 ఘన మీ పంపులు. మూలం: MLIT (జపాన్)"),
 "ml":("ജപ്പാനിലെ ഈ ഫുട്ബോൾ മൈതാനത്തിനടിയിൽ എന്താണ് ഒളിഞ്ഞിരിക്കുന്നത്? ⚽","ടോക്യോയുടെ വടക്ക് കസുകാബെ: 22 മീ ആഴത്തിൽ 177 മീ നീളമുള്ള ടാങ്ക്, ഏകദേശം 500 ടണ്ണിന്റെ 59 തൂണുകൾ, എദോഗാവ നദിയിലേക്ക് സെക്കൻഡിൽ 200 ഘന മീ പമ്പുകൾ. ഉറവിടം: MLIT (ജപ്പാൻ)"),
 "ar":("ما الذي يختبئ تحت ملعب كرة القدم هذا في اليابان؟ ⚽","في كاسوكابي شمال طوكيو: خزان بطول 177 م على عمق 22 م، و59 عمودًا بنحو 500 طن لكل منها، ومضخات بـ200 م³/ث إلى نهر إيدوغاوا. المصدر: وزارة MLIT اليابانية"),
 "he":("מה מסתתר מתחת למגרש הכדורגל הזה ביפן? ⚽","בקסוקבה שמצפון לטוקיו: מכל באורך 177 מ' בעומק 22 מ', 59 עמודים של כ-500 טון ומשאבות של 200 מ\"ק בשנייה לנהר אדוגאווה. מקור: MLIT (יפן)")})
EP["korea-shelters"]=dict(
 title="Where Would You Run If a Siren Went Off Right Now? 🚨",
 body="South Korea has about 17,000 civil-defense shelters, and most are not bunkers in the woods: they are apartment basements, subway stations and underground shopping malls. For years you could only look them up on government sites and apps. From 30 June 2023 they became searchable in Naver, Kakao Map and T map, showing the nearest shelter's name and address.",
 src="Source: Ministry of the Interior and Safety via Korea.kr policy briefing, 29 June 2023 (https://www.korea.kr/news/policyNewsView.do?newsId=148917037). Shelter registry: Ministry of the Interior and Safety, civil-defense shelter dataset on the Public Data Portal (https://www.data.go.kr/data/15044951/fileData.do).",
 credits=[S2,NE,AI,"Shelter dots and pins: real positions of all 17,103 civil-defense shelters in the official National Disaster and Safety Portal (safekorea) dataset, October 2017 snapshot, as mirrored at https://github.com/vuski/civilDefenseShelter. The current Ministry dataset on data.go.kr could not be downloaded for this build, so individual sites may have opened or closed since 2017; the 'about 17,000' total follows the Ministry briefing above.","Phone map screens: map data (c) OpenStreetMap contributors, ODbL (https://www.openstreetmap.org/copyright), restyled without labels; the shelter dots on them come from the same 2017 dataset, and the nearest-shelter distance (about 200 m) is the straight-line distance in that dataset. Phone frames, map UI, bunker, trees and icons are generic illustrations (no app logos).","Music: \"Wonder\" by VYEN (YouTube Audio Library)."],
 tags=["Korea","South Korea","Seoul","civil defense","shelter","emergency","safety","did you know","map","shorts"],
 hashtags="#Korea #Seoul #Shorts",
 first="Do you know where your nearest shelter is? 👇",
 loc={"ko":("지금 당장 사이렌이 울리면 어디로 갈 건가요? 🚨","전국 약 1만 7천 곳의 민방위 대피소는 숲속 벙커가 아니라 아파트 지하, 지하철역, 지하상가예요. 2023년 6월 30일부터 네이버·카카오맵·티맵에서 검색돼요. 출처: 행정안전부(정책브리핑 2023.6.29)"),
 "ja":("今サイレンが鳴ったら、どこへ逃げますか？ 🚨","韓国には約1万7千か所の民防衛避難所があり、多くはマンション地下・地下鉄駅・地下街。2023年6月30日から地図アプリで検索可能に。出典：韓国行政安全部"),
 "es":("¿A dónde correrías si sonara una sirena ahora mismo? 🚨","Corea del Sur tiene unos 17.000 refugios de defensa civil: sótanos, estaciones de metro y centros comerciales subterráneos. Desde el 30/6/2023 aparecen en apps de mapas. Fuente: Ministerio del Interior y Seguridad"),
 "pt":("Para onde você correria se uma sirene tocasse agora? 🚨","A Coreia do Sul tem cerca de 17.000 abrigos de defesa civil: porões, estações de metrô e shoppings subterrâneos. Desde 30/6/2023 aparecem em apps de mapas. Fonte: Ministério do Interior e Segurança"),
 "fr":("Où courriez-vous si une sirène retentissait maintenant ? 🚨","La Corée du Sud compte environ 17 000 abris de défense civile : sous-sols, stations de métro, galeries souterraines. Depuis le 30/06/2023, ils sont dans les applis de cartes. Source : ministère de l'Intérieur et de la Sécurité"),
 "de":("Wohin würdest du laufen, wenn jetzt eine Sirene heult? 🚨","Südkorea hat rund 17.000 Zivilschutzräume: Kellergeschosse, U-Bahn-Stationen, unterirdische Einkaufspassagen. Seit 30.6.2023 in Karten-Apps suchbar. Quelle: Ministerium für Inneres und Sicherheit"),
 "it":("Dove correresti se suonasse una sirena adesso? 🚨","La Corea del Sud ha circa 17.000 rifugi di protezione civile: seminterrati, stazioni della metro, centri commerciali sotterranei. Dal 30/6/2023 sono nelle app di mappe. Fonte: Ministero dell'Interno e della Sicurezza"),
 "nl":("Waar zou je heen rennen als er nu een sirene klonk? 🚨","Zuid-Korea heeft zo'n 17.000 schuilplaatsen: kelders van flats, metrostations en ondergrondse winkelcentra. Sinds 30-6-2023 vindbaar in kaartapps. Bron: Ministerie van Binnenlandse Zaken en Veiligheid"),
 "pl":("Dokąd pobiegłbyś, gdyby teraz zawyła syrena? 🚨","Korea Płd. ma ok. 17 000 schronów obrony cywilnej: piwnice bloków, stacje metra, podziemne galerie. Od 30.06.2023 są w aplikacjach mapowych. Źródło: Ministerstwo Spraw Wewnętrznych i Bezpieczeństwa"),
 "ru":("Куда бы вы побежали, если бы прямо сейчас завыла сирена? 🚨","В Южной Корее около 17 000 убежищ гражданской обороны: подвалы домов, станции метро, подземные торговые центры. С 30.06.2023 их можно найти в картах. Источник: Министерство внутренних дел и безопасности"),
 "uk":("Куди б ви побігли, якби зараз завила сирена? 🚨","У Південній Кореї близько 17 000 укриттів цивільної оборони: підвали будинків, станції метро, підземні торгові центри. З 30.06.2023 їх видно в картах. Джерело: Міністерство внутрішніх справ і безпеки"),
 "id":("Ke mana kamu lari kalau sirene berbunyi sekarang? 🚨","Korea Selatan punya sekitar 17.000 tempat perlindungan: basement apartemen, stasiun subway, mal bawah tanah. Sejak 30/6/2023 bisa dicari di aplikasi peta. Sumber: Kementerian Dalam Negeri dan Keselamatan"),
 "hi":("अगर अभी सायरन बजे तो आप कहाँ भागेंगे? 🚨","दक्षिण कोरिया में लगभग 17,000 नागरिक-सुरक्षा शेल्टर हैं: अपार्टमेंट बेसमेंट, सबवे स्टेशन, भूमिगत मॉल। 30 जून 2023 से मैप ऐप में खोज सकते हैं। स्रोत: गृह और सुरक्षा मंत्रालय"),
 "bn":("এখনই সাইরেন বাজলে আপনি কোথায় দৌড়াবেন? 🚨","দক্ষিণ কোরিয়ায় প্রায় ১৭,০০০ সিভিল-ডিফেন্স আশ্রয়: অ্যাপার্টমেন্টের বেসমেন্ট, সাবওয়ে স্টেশন, ভূগর্ভস্থ মল। ৩০ জুন ২০২৩ থেকে ম্যাপ অ্যাপে খোঁজা যায়। সূত্র: স্বরাষ্ট্র ও নিরাপত্তা মন্ত্রণালয়"),
 "pa":("ਜੇ ਹੁਣੇ ਸਾਇਰਨ ਵੱਜੇ ਤਾਂ ਤੁਸੀਂ ਕਿੱਥੇ ਭੱਜੋਗੇ? 🚨","ਦੱਖਣੀ ਕੋਰੀਆ ਵਿੱਚ ਲਗਭਗ 17,000 ਸਿਵਲ-ਡਿਫੈਂਸ ਸ਼ੈਲਟਰ ਹਨ: ਅਪਾਰਟਮੈਂਟ ਬੇਸਮੈਂਟ, ਸਬਵੇ ਸਟੇਸ਼ਨ, ਜ਼ਮੀਨਦੋਜ਼ ਮਾਲ। 30 ਜੂਨ 2023 ਤੋਂ ਮੈਪ ਐਪਾਂ ਵਿੱਚ ਲੱਭੇ ਜਾ ਸਕਦੇ ਹਨ। ਸਰੋਤ: ਗ੍ਰਹਿ ਅਤੇ ਸੁਰੱਖਿਆ ਮੰਤਰਾਲਾ"),
 "ta":("இப்போதே சைரன் ஒலித்தால் நீங்கள் எங்கே ஓடுவீர்கள்? 🚨","தென் கொரியாவில் சுமார் 17,000 குடிமைப் பாதுகாப்பு தங்குமிடங்கள்: அடுக்குமாடி அடித்தளங்கள், மெட்ரோ நிலையங்கள், நிலத்தடி வணிக வளாகங்கள். 30 ஜூன் 2023 முதல் மேப் ஆப்களில் தேடலாம். ஆதாரம்: உள்துறை மற்றும் பாதுகாப்பு அமைச்சகம்"),
 "te":("ఇప్పుడే సైరన్ మోగితే మీరు ఎక్కడికి పరుగెత్తుతారు? 🚨","దక్షిణ కొరియాలో సుమారు 17,000 పౌర రక్షణ ఆశ్రయాలు: అపార్ట్‌మెంట్ బేస్‌మెంట్లు, సబ్‌వే స్టేషన్లు, భూగర్భ మాల్స్. 30 జూన్ 2023 నుంచి మ్యాప్ యాప్‌లలో వెతకవచ్చు. మూలం: అంతర్గత వ్యవహారాలు & భద్రతా మంత్రిత్వ శాఖ"),
 "ml":("ഇപ്പോൾ സൈറൺ മുഴങ്ങിയാൽ നിങ്ങൾ എവിടേക്ക് ഓടും? 🚨","ദക്ഷിണ കൊറിയയിൽ ഏകദേശം 17,000 സിവിൽ ഡിഫൻസ് ഷെൽട്ടറുകൾ: അപ്പാർട്ട്മെന്റ് ബേസ്‌മെന്റുകൾ, സബ്‌വേ സ്റ്റേഷനുകൾ, ഭൂഗർഭ മാളുകൾ. 2023 ജൂൺ 30 മുതൽ മാപ്പ് ആപ്പുകളിൽ തിരയാം. ഉറവിടം: ആഭ്യന്തര-സുരക്ഷാ മന്ത്രാലയം"),
 "ar":("إلى أين ستركض لو دوّت صفارة إنذار الآن؟ 🚨","في كوريا الجنوبية نحو 17,000 ملجأ للدفاع المدني: أقبية الشقق ومحطات المترو والمراكز التجارية تحت الأرض. منذ 30 يونيو 2023 يمكن البحث عنها في تطبيقات الخرائط. المصدر: وزارة الداخلية والسلامة"),
 "he":("לאן הייתם רצים אם הייתה נשמעת אזעקה עכשיו? 🚨","בדרום קוריאה כ-17,000 מקלטים: מרתפי בניינים, תחנות רכבת תחתית וקניונים תת-קרקעיים. מאז 30.6.2023 אפשר לחפש אותם באפליקציות מפות. מקור: משרד הפנים והבטיחות")})
def loud(f):
    r=subprocess.run(["ffmpeg","-nostats","-i",f,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS",r)[-1]),float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS",r)[-1])
for slug,e in EP.items():
    D=f"{C}/{slug}"; f=f"{D}/{slug}.mp4"
    if not os.path.exists(f): print("skip",slug); continue
    desc="\n\n".join([e["body"],e["src"],"\n".join(e["credits"]),"Narration: AI voice",e["hashtags"]])
    assert len(e["loc"])==20 and set(e["loc"])==set(LANGS)
    loc={k:{"title":v[0],"description":v[1]+"\n\nNarration: AI voice"} for k,v in e["loc"].items()}
    m=dict(title=e["title"],description=desc,tags=e["tags"],categoryId="27",defaultLanguage="en",defaultAudioLanguage="en",privacyStatus="private",
           madeForKids=False,containsSyntheticMedia=False,localizations=loc,file=f,firstComment=e["first"],doNotUpload=True,doNotUploadReason="awaiting user review (built 2026-10-21, no upload requested)")
    assert len(m["title"])<=100 and len(desc)<=5000
    json.dump(m,open(f"{D}/meta.json","w"),ensure_ascii=False,indent=1)
    dur=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],capture_output=True,text=True).stdout)
    I,TP=loud(f); json.dump(dict(file=f,dur=round(dur,3),I=I,TP=TP,version="country-v2-geo_template"),open(f"{D}/result.json","w"),indent=1)
    open(f"{D}/DESCRIPTION.md","w").write(f"# {e['title']}\n\n{desc}\n\nFirst comment: {e['firstComment'] if 'firstComment' in e else e['first']}\n")
    print(slug,round(dur,2),I,TP,len(desc))
