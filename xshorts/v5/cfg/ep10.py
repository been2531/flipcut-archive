E="/workspace/xshorts/v5/ev/"
B="/workspace/xshorts/v5_bg/"
HEAD=("CUDA 개발자 750만 명","이 플랫폼, 바꾸기 어려울까?")
GAP=0.3; HOLD=1.0
LINES=["CUDA를 쓰는 개발자, [[750만 명]]이에요","NVIDIA 연간 보고서에 적힌 숫자예요","2년 전엔 [[470만 명]]이었어요",
 "『제로 투 원』은 이걸 [[네트워크 효과]]라 불러요","NVIDIA도 개발자가 많을수록 [[가치]]가 커진대요","CUDA는 [[2006년]]에 나왔어요",
 "그 위에 [[수백 개]] 라이브러리가 쌓였어요","옮기려면 코드를 다시 짜야 할 수도 있어요","더 싼 칩이 나오면, 개발자도 [[떠날까요?]]"]
K="출처: NVIDIA 10-K (2026.1.25 회계연도) Business"
BEATS=[
 dict(lines=(0,0),kind="stat",top="CUDA·NVIDIA 소프트웨어 개발자",main="750만 명",rows=["NVIDIA 10-K 원문: over 7.5 million","2026.1.25 회계연도"],src=K),
 dict(lines=(1,1),kind="evid",img=E+"ep10_dev.png",title="NVIDIA 10-K · Business",msg="개발자 750만 명 이상",src=K),
 dict(lines=(2,2),kind="bars",title="10-K에 적힌 CUDA 개발자 수",items=[("FY2024","470만",4.7),("FY2025","590만",5.9),("FY2026","750만",7.5)],src="출처: NVIDIA 10-K FY2024 · FY2025 · FY2026 Business"),
 dict(lines=(3,3),kind="card",top="『제로 투 원』 5장",main="네트워크 효과",slot=3,dark=0.6),
 dict(lines=(4,4),kind="evid",img=E+"ep10_net.png",title="NVIDIA 10-K · Business",msg="개발자가 많을수록 플랫폼 가치 ↑",src=K),
 dict(lines=(5,5),frac=(0,0.5),kind="stat",top="CUDA 출시",main="2006년",count=False,rows=["올해로 20년째"],src=K),
 dict(lines=(5,5),frac=(0.5,1),kind="evid",img=E+"ep10_2006_q.png",title="NVIDIA 10-K · Business",msg="introduction of CUDA in 2006",src=K),
 dict(lines=(6,6),kind="evid",img=E+"ep10_lib_q.png",title="NVIDIA 10-K · Business",msg="수백 개 소프트웨어 라이브러리",src=K),
 dict(lines=(7,7),kind="card",top="옮기려면",main="코드를 다시 짜야",slot=B+"ep03/scene6.png",dark=0.6),
 dict(lines=(8,8),kind="card",top="더 싼 칩이 나오면",main="개발자도 떠날까요?",slot=8,dark=0.6),
]
