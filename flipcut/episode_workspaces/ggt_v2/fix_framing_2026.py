"""REF 스틸과 우리 프레임의 영국 화면 높이를 눈으로 대조해 잡은 비트별 hd 보정.

REF는 같은 대상이 화면에서 우리보다 작게(중반은 절반 크기) 잡힌다. 카메라가
너무 붙어 찍힌 컷을 원본 배율로 되돌린다. b06은 원본 15.0s의 하드 줌인을
우리 15.79s+0.95s 에 넣는다.
"""
import json
from pathlib import Path

P = Path(__file__).resolve().parent / "story_v2.json"
d = json.loads(P.read_text())
B = {b["id"]: b for b in d["beats"]}

# (beat, factor) — 곱해서 hd 를 키운다(=더 멀리서 찍는다)
F = {
    "b02_four": 1.45,
    "b03_capitals": 2.10,
    "b04_onecountry": 1.90,
    "b05_or_four": 1.15,
    "b07_sortof": 1.35,
    "b08_conquered": 1.35,
    "b11_throne": 1.12,
    "b16_bought": 1.25,
    "b17_formed": 1.35,
    "b18_thrilled": 1.10,
    "b19_rising": 1.35,
    "b25_close": 1.15,
}

for bid, f in F.items():
    b = B[bid]
    b["cam"]["hd"] = round(float(b["cam"]["hd"]) * f, 2)
    for m in b["cam"].get("moves") or []:
        m[3] = round(float(m[3]) * f, 2)
    print(f"{bid:16s} x{f}  -> hd {[m[3] for m in b['cam']['moves']]}")

# b06: 원본 14.20s 는 광각(1~4 숫자), 15.0s 에 잉글랜드로 하드 줌인.
b = B["b06_england"]
b["cam"]["moves"] = [[0.0, -3.0, 53.9, 33.0],
                     [0.95, -2.35, 53.35, 8.6, "hard"],
                     [2.2, -2.45, 53.25, 8.9],
                     [3.8, -2.7, 53.15, 9.1, "hold"]]
print("b06_england      광각 33 → 0.95s 하드 줌인 8.6 (원본 15.00s)")

# b12: 비트 안에서 카메라가 뒤로 물러난다(원본 37s 좁게 → 40s 넓게)
b = B["b12_union_scot"]
b["cam"]["moves"] = [[0.0, -2.8, 52.6, 13.6], [1.6, -2.9, 52.5, 18.0],
                     [4.6, -2.95, 52.4, 30.0, "hold"], [5.84, -2.95, 52.4, 30.4, "hold"]]
print("b12_union_scot   줌아웃 13.6 → 30 (원본 40.00s)")

# b13: 원본 43s 넓게 → 46s 다시 가까이
b = B["b13_option"]
b["cam"]["moves"] = [[0.0, -2.9, 52.5, 26.0], [3.2, -3.1, 52.1, 31.0, "hold"],
                     [5.5, -3.15, 51.9, 22.0]]
print("b13_option       원본 43s 광각 31 → 46s 22")

# b14: 원본 49.00s 는 UK 0.35H
b = B["b14_greatbritain"]
b["cam"]["moves"] = [[0.0, -3.21, 51.5, 27.0], [4.0, -3.3, 51.7, 27.6, "hold"]]
print("b14_greatbritain hd 27 (원본 49.00s)")

# b21~b23: 풀네임 루프는 원본이 훨씬 멀리서 찍는다
B["b21_name1"]["cam"]["moves"] = [[0.0, -3.4, 52.8, 20.0], [1.28, -3.6, 53.0, 17.4]]
B["b22_name2"]["cam"]["moves"] = [[0.0, -3.6, 53.0, 24.0], [1.52, -3.4, 53.2, 28.0]]
B["b23_name3"]["cam"]["moves"] = [[0.0, -3.4, 53.3, 26.0], [2.86, -3.6, 54.0, 26.0]]
print("b21-23           hd 20 / 24 / 26")

P.write_text(json.dumps(d, ensure_ascii=False, indent=1))
print("wrote", P)
