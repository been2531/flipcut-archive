"""2026-11-16 원본 1:1 불일치 수정 — story_v2.json 패치.

사용자 지적 3건 + 추가 지적(헥사 크기/글로우, four 제거, 숫자, 후반 12쌍) +
전수 대조에서 찾은 임의 요소 제거·누락 보완을 한 번에 적용한다.
"""
import json
from pathlib import Path

P = Path(__file__).resolve().parent / "story_v2.json"
d = json.loads(P.read_text())
B = {b["id"]: b for b in d["beats"]}


def ovs(bid):
    return B[bid].setdefault("overlays", [])


def drop(bid, pred, why):
    keep = []
    for o in ovs(bid):
        if pred(o):
            print(f"  drop {bid:16s} {o['kind']:10s} {o.get('text', o.get('icon', o.get('flag','')))}  ({why})")
            continue
        keep.append(o)
    B[bid]["overlays"] = keep


def find(bid, **kw):
    for o in ovs(bid):
        if all(o.get(k) == v for k, v in kw.items()):
            return o
    raise KeyError((bid, kw))


print("== b01_hook: 워드마크 전체 노출 + 카메라 줌아웃 속도")
b = B["b01_hook"]
# REF: 0.15s 초대형 크롭 → 0.30s 영국 전체(약 0.69H) → 0.60s 광각(약 0.23H).
# 기존 곡선은 1.30s에야 46까지 벌어져 0.78s에 워드마크가 "d Kingdo"로 잘렸다.
b["cam"]["moves"] = [[0.0, -1.9, 52.4, 4.7],
                     [0.62, -1.95, 52.5, 36.0],
                     [1.30, -1.98, 52.63, 46.0],
                     [2.45, -1.95, 52.2, 30.0],
                     [3.45, -2.1, 52.4, 28.5, "hold"]]
wm = find("b01_hook", kind="wordmark")
wm.update(fs=560, a=0.0, b=1.25, pos=[0.46, 0.32])
print("  wordmark fs 820→560, 수명 0.62→1.25s, pos [0.46,0.32]")
drop("b01_hook", lambda o: o["kind"] == "label" and o.get("text") == "United Kingdom",
     "원본에 없는 소형 워드마크 라벨(원본은 대형 워드마크 하나뿐)")
for o, t in zip([o for o in ovs("b01_hook") if o["kind"] == "hex_badge"], (0.0,)):
    pass
badges = [o for o in ovs("b01_hook") if o["kind"] == "hex_badge"]
newsize = {"crown": 0.19, "passport": 0.174, "guard": 0.174}
newat = {"crown": (1.75, 6.1), "passport": (2.70, 6.1), "guard": (3.35, 6.1)}
for o in badges:
    o["size_w"] = newsize[o["icon"]]
    o["a"], o["b"] = newat[o["icon"]]
print("  hex 배지 크기 -27%(0.26/0.235→0.19/0.174), 등장 1.75/2.70/3.35")

print("== b02_four: 지역명 = 한 덩어리·점/화살표 없음, 등장 시각 1.4s 뒤로")
b = B["b02_four"]
for o in ovs("b02_four"):
    if o["kind"] != "label":
        continue
    if o["text"].startswith("Northern"):
        o.update(text="Northern\nIreland", fs=0.74, a=3.62, b=4.72)
    elif o["text"] == "Scotland":
        o.update(fs=0.92, a=3.55, b=4.72)
    elif o["text"] == "England":
        o.update(fs=0.92, a=3.60, b=4.72)
    elif o["text"] == "Wales":
        o.update(fs=0.86, a=3.66, b=4.72)
drop("b02_four", lambda o: o["kind"] == "display" and o.get("text") == "four",
     "원본 t=09.00s 에 없는 임의 디스플레이")

print("== b04_onecountry: 'One passport' 칩 제거")
drop("b04_onecountry", lambda o: o["kind"] == "chip",
     "원본 t=11.00~13.00s 에 없는 검은 알약 칩")

print("== b05_or_four: 역상 크림 영국 위 숫자 1 (가운데)")
b = B["b05_or_four"]
drop("b05_or_four", lambda o: o["kind"] == "number" and o.get("region") == "Northern Ireland",
     "원본 t=13.00s 는 크림 영국 위 숫자 1 하나")
n = find("b05_or_four", kind="number", region="England")
n.update(size_h=0.062, a=0.06, b=1.35)

print("== b06_england: 4개국 숫자 1~4 (원본 t=14.20s), XIII 크기/위치")
b = B["b06_england"]
nums = [("1", "Northern Ireland", 0.048), ("2", "Scotland", 0.048),
        ("3", "Wales", 0.044), ("4", "England", 0.048)]
for i, (txt, reg, sh) in enumerate(nums):
    ovs("b06_england").append({"kind": "number", "text": txt, "a": 0.02 + 0.04 * i,
                               "b": 1.05, "size_h": sh, "chip": None, "region": reg})
print("  숫자 4개 추가(원본 14.20s)")
for o in ovs("b06_england"):
    if o["kind"] == "display" and o.get("text") == "XIII":
        o.update(size_h=0.105, pos=[0.62, 0.16], a=1.75, b=3.85)
    if o["kind"] == "flag_card" and o.get("flag") == "wales":
        o.update(size_w=0.125, geo=[-3.75, 52.45])
    if o["kind"] == "flag_card" and o.get("flag") == "england":
        o.update(size_w=0.195, geo=[-1.55, 52.55])

print("== b07/b08: 원본에 없는 'sort of'·성 아이콘 → 잉글랜드 국기 카드 유지")
drop("b07_sortof", lambda o: o["kind"] == "label" and o.get("text") == "sort of",
     "원본 t=18.50~20.00s 에 없는 임의 라벨")
drop("b08_conquered", lambda o: o["kind"] == "prop",
     "원본 t=20.00s 는 잉글랜드 국기 카드만")
drop("b09_castles", lambda o: o["kind"] == "prop",
     "원본 t=22.00s·25.00s 에 성 아이콘 없음(국기 카드만)")
ovs("b09_castles").append({"kind": "flag_card", "flag": "england", "a": 0.0, "b": 3.0,
                           "geo": [-2.0, 52.62], "size_w": 0.185, "crown": True})
print("  b09 에 잉글랜드 국기 카드 추가(원본 22·25s)")

print("== b10_scotland: 원본 28.00s (솔타이어 + 잉글랜드 카드)")
drop("b10_scotland", lambda o: o["kind"] == "prop",
     "원본 28.00s 에 없는 임의 X 프롭")
ovs("b10_scotland").append({"kind": "flag_card", "flag": "england", "a": 0.45, "b": 3.2,
                            "geo": [-3.05, 54.05], "size_w": 0.13, "crown": True})

print("== b11_throne: 1603 디스플레이/칩 제거, 왕관은 솔타이어 위로")
drop("b11_throne", lambda o: o["kind"] == "display" and o.get("text") == "1603",
     "원본 31.00s·34.00s 에 1603 숫자 없음(자막이 말함)")
drop("b11_throne", lambda o: o["kind"] == "chip",
     "원본에 없는 검은 알약 칩")
crown = find("b11_throne", kind="prop", icon="crown")
crown.update(geo=[-4.15, 56.25], h=0.085, a=3.45, b=5.6)

print("== b12_union_scot: own laws / own courts (원본 37·40s 에 없음)")
drop("b12_union_scot", lambda o: o["kind"] == "label", "원본 37.00s·40.00s 에 라벨 없음")

print("== b13_option: 인용 카드는 원본처럼 판 없이 (검은 박스 금지)")
q = find("b13_option", kind="quote")
q.update(pos=[0.5, 0.36])
drop("b13_option", lambda o: o["kind"] == "label", "원본 43~46s 에 없는 임의 라벨")

print("== b14_greatbritain: 'Great Britain' 위치/크기")
gb = find("b14_greatbritain", kind="display")
gb.update(pos=[0.55, 0.145], size_h=0.052)

print("== b15_ireland: 더블린 라벨 + 커스텀하우스 프롭 (원본 52.00s)")
b = B["b15_ireland"]
for o in ovs("b15_ireland"):
    if o["kind"] == "prop":
        o.update(geo=[-6.26, 53.36], h=0.062, a=1.15, b=4.6)
    if o["kind"] == "label" and o.get("text") == "Ireland":
        o.update(a=1.55, b=4.6, fs=0.8)
ovs("b15_ireland").append({"kind": "capital", "text": "Dublin", "a": 1.15, "b": 4.6,
                           "geo": [-6.26, 53.35], "region": "Ireland"})
print("  Dublin 캐피탈 라벨 추가")

print("== b19_rising: 'Not so fast' 칩 제거, 독립전쟁·부활절 라벨 추가")
drop("b19_rising", lambda o: o["kind"] == "chip", "원본에 없는 검은 알약 칩")
ovs("b19_rising").append({"kind": "label", "text": "Easter Rising.\n1916", "a": 0.9,
                          "b": 2.3, "geo": [-8.35, 52.35], "face": "montserrat_black", "fs": 0.42})
ovs("b19_rising").append({"kind": "label", "text": "War of Independence\n1919-1921", "a": 1.5,
                          "b": 2.6, "geo": [-8.6, 53.6], "face": "montserrat_black", "fs": 0.38})
print("  원본 67.00s 두 라벨 추가")

print("== b20_partition: Northern Ireland 한 덩어리")
for o in ovs("b20_partition"):
    if o["kind"] == "label" and o["text"].startswith("Northern"):
        o.update(text="Northern\nIreland", fs=0.55)

print("== b21/b22/b23: 풀네임 타이포 (원본 73·76s)")
for bid in ("b21_name1",):
    for o in ovs(bid):
        if o["kind"] == "label":
            o.update(text="United Kingdom", face="playfair_bold", fs=0.62,
                     pos=[0.5, 0.30], leader=None, col=[246, 237, 218])
            o.pop("geo", None)
for o in ovs("b22_name2"):
    if o["kind"] == "label":
        o.update(text="United Kingdom", face="playfair_bold", fs=0.72,
                 pos=[0.5, 0.315], leader=None, col=[255, 201, 60])
        o.pop("geo", None)
B["b23_name3"]["overlays"] = [{
    "kind": "label", "text": "United Kingdom\nof Great Britain\nand Northern Ireland",
    "a": 0.35, "b": 2.9, "pos": [0.55, 0.20], "face": "playfair_bold", "fs": 0.72,
    "col": [246, 237, 218]}]
print("  원본 76.00s 다중행 풀네임으로 교체")

print("== b25_close: 숫자 판(칩) 제거, 크기 원본에 맞춤")
for o in ovs("b25_close"):
    if o["kind"] == "number":
        o.update(chip=None, size_h=0.058)
for o in ovs("b24_loop"):
    if o["kind"] == "number":
        o.update(chip=None, size_h=0.052)

P.write_text(json.dumps(d, ensure_ascii=False, indent=1))
print("\nwrote", P)
