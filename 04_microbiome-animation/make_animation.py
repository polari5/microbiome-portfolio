"""
영아 장내 미생물 군집 조성 변화 애니메이션 (0–36개월)

※ 실제 측정 데이터가 아닌 '예시(synthetic) 데이터'입니다.
   Bäckhed et al. 2015 (Cell Host Microbe), Stewart et al. 2018 (Nature, TEDDY)
   등에 보고된 일반적인 발달 경향을 로지스틱 곡선으로 근사해 생성했습니다.

실행:  python make_animation.py   →  infant_gut_microbiome.mp4
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import animation, font_manager
from matplotlib.patches import Rectangle

# ---------- 폰트 (한글) ----------
for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f or "NanumGothic" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = ["Noto Sans CJK KR", "Noto Sans CJK JP", "NanumGothic", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# ---------- 색상 토큰 (검증된 categorical 팔레트, 고정 순서) ----------
SURFACE, TEXT1, TEXT2, GRID = "#ffffff", "#191919", "#666666", "#e6e6e6"
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac",
           "#008a17", "#6a4ce2", "#ec4647", "#b5b5b5"]

# ---------- 예시 데이터 생성 ----------
rng = np.random.default_rng(42)
t = np.linspace(0, 36, 721)                     # 0.05개월 간격
sig = lambda x, mid, k: 1 / (1 + np.exp(-(x - mid) / k))

def smooth_noise(scale):
    n = rng.normal(0, 1, t.size)
    n = np.convolve(n, np.ones(90) / 90, mode="same")
    return 1 + scale * n / n.std()

taxa = [  # (이름, 한글 설명, 가중치 곡선)
    ("Bifidobacterium",    "모유 올리고당(HMO) 분해",
     0.03 + 0.62 * sig(t, 1.0, 0.4) * (1 - 0.85 * sig(t, 13, 2.0))),
    ("Enterobacteriaceae", "출생 직후 산소 소비 선구균",
     0.02 + 0.40 * np.exp(-t / 2.2)),
    ("Bacteroides",        "식물성 다당류 분해",
     0.03 + 0.24 * sig(t, 10, 3.0)),
    ("Streptococcus",      "초기 정착균",
     0.01 + 0.22 * np.exp(-t / 1.5)),
    ("Staphylococcus",     "피부·산도 유래 초기균",
     0.003 + 0.16 * np.exp(-t / 0.7)),
    ("Faecalibacterium",   "부티르산 생성",
     0.005 + 0.13 * sig(t, 14, 2.5)),
    ("Lachnospiraceae",    "부티르산 생성 (Blautia 등)",
     0.01 + 0.20 * sig(t, 9, 2.0)),
    ("Ruminococcaceae",    "섬유질 발효",
     0.005 + 0.11 * sig(t, 16, 3.0)),
    ("Others",             "기타 분류군",
     0.04 + 0.12 * sig(t, 14, 4.0)),
]
names = [x[0] for x in taxa]
desc = [x[1] for x in taxa]
raw = np.array([w * smooth_noise(0.06) for _, _, w in taxa])
rel = raw / raw.sum(axis=0) * 100               # 상대 풍부도(%)

p = rel / 100
shannon = -(p * np.log(p)).sum(axis=0)          # 9개 분류군 기준 Shannon index

# ---------- 레이아웃 ----------
W, H, DPI = 1920, 1080, 100
fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI, facecolor=SURFACE)
ax = fig.add_axes([0.055, 0.36, 0.56, 0.45])    # 누적 영역 차트
axs = fig.add_axes([0.055, 0.11, 0.56, 0.17], sharex=ax)  # Shannon
axb = fig.add_axes([0.765, 0.09, 0.20, 0.75])   # 현재 조성 막대

fig.text(0.055, 0.945, "영아 장내 미생물 군집의 발달 (0–36개월)",
         fontsize=30, weight="bold", color=TEXT1)
fig.text(0.055, 0.905, "Taxonomic composition · 상대 풍부도(relative abundance, %) · 예시 데이터 (문헌 경향 기반)",
         fontsize=15, color=TEXT2)

def style(a):
    a.set_facecolor(SURFACE)
    for s in ["top", "right"]:
        a.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        a.spines[s].set_color("#bbbbbb")
    a.tick_params(colors=TEXT2, labelsize=13, length=0, pad=6)

# 누적 영역
style(ax)
ax.stackplot(t, rel, colors=PALETTE, edgecolor=SURFACE, linewidth=1.5)
ax.set_xlim(0, 36); ax.set_ylim(0, 100)
ax.set_yticks([0, 25, 50, 75, 100]); ax.set_yticklabels([f"{v}%" for v in [0, 25, 50, 75, 100]])
ax.set_ylabel("상대 풍부도", fontsize=14, color=TEXT2)
plt.setp(ax.get_xticklabels(), visible=False)

# 시기 구분 표시
phases = [(0, 6, "모유수유기\nBifidobacterium 우점"), (6, 14, "이유기 (전환기)\n고형식 도입"),
          (14, 36, "성숙기\n성인형 군집으로 수렴")]
for a, b, label in phases:
    ax.text((a + b) / 2, 103, label, ha="center", va="bottom", fontsize=13, color=TEXT2, linespacing=1.3)
for x in (6, 14):
    ax.axvline(x, color=TEXT2, lw=1, ls=(0, (3, 3)), ymin=0, ymax=1.0, zorder=3)

# 아직 지나지 않은 시간 가리기
mask = Rectangle((0, 0), 36, 100, facecolor=SURFACE, edgecolor="none", zorder=2)
ax.add_patch(mask)
cursor = ax.axvline(0, color=TEXT1, lw=2, zorder=4)

# Shannon 다양성
style(axs)
axs.set_xlim(0, 36); axs.set_ylim(0.8, 2.3)
axs.set_xticks(range(0, 37, 6)); axs.set_xticklabels([f"{m}" for m in range(0, 37, 6)])
axs.set_xlabel("월령 (개월, months of age)", fontsize=14, color=TEXT2)
axs.set_ylabel("Shannon 다양성", fontsize=13, color=TEXT2)
axs.grid(axis="y", color=GRID, lw=1); axs.set_axisbelow(True)
for x in (6, 14):
    axs.axvline(x, color=TEXT2, lw=1, ls=(0, (3, 3)))
(sh_line,) = axs.plot([], [], color=TEXT1, lw=2.2)
(sh_dot,) = axs.plot([], [], "o", color=TEXT1, ms=8, mec=SURFACE, mew=2)

# 현재 조성 막대 (분류군 순서 고정 = 범례 역할)
style(axb)
axb.spines["bottom"].set_visible(False); axb.spines["left"].set_visible(False)
ypos = np.arange(len(names))[::-1]
bars = axb.barh(ypos, rel[:, 0], color=PALETTE, height=0.62)
axb.set_xlim(0, 80); axb.set_ylim(-0.6, len(names) - 0.4)
axb.set_xticks([]); axb.set_yticks([])
name_txt, pct_txt = [], []
for i, y in enumerate(ypos):
    style_kw = dict(fontsize=15, color=TEXT1, va="bottom", ha="left")
    name_txt.append(axb.text(0, y + 0.34, names[i], style="italic" if i < 8 else "normal", **style_kw))
    axb.text(80, y + 0.34, desc[i], fontsize=11, color=TEXT2, va="bottom", ha="right")
    pct_txt.append(axb.text(0, y, "", fontsize=14, color=TEXT1, va="center", ha="left", weight="bold"))
fig.text(0.765, 0.88, "현재 조성", fontsize=18, weight="bold", color=TEXT1)
age_txt = fig.text(0.965, 0.88, "", fontsize=26, weight="bold", color=TEXT1, ha="right")
fig.text(0.055, 0.02, "Bifidobacterium 우점 → 이유 후 Bacteroides·Lachnospiraceae·Faecalibacterium 증가, "
         "다양성 상승. 참고: Bäckhed 2015, Stewart 2018 (TEDDY)", fontsize=12, color=TEXT2)

# ---------- 애니메이션 ----------
FPS, SECONDS, HOLD = 30, 20, 3
n_move = FPS * SECONDS
frames = list(np.linspace(0, len(t) - 1, n_move).astype(int)) + [len(t) - 1] * (FPS * HOLD)

def update(k):
    i = frames[k]
    ti = t[i]
    mask.set_x(ti); mask.set_width(36 - ti)
    cursor.set_xdata([ti, ti])
    sh_line.set_data(t[: i + 1], shannon[: i + 1])
    sh_dot.set_data([ti], [shannon[i]])
    for b, v, pt in zip(bars, rel[:, i], pct_txt):
        b.set_width(v)
        pt.set_x(v + 1.0); pt.set_text(f"{v:.1f}%")
    age_txt.set_text(f"{ti:4.1f}개월")
    return []

anim = animation.FuncAnimation(fig, update, frames=len(frames), interval=1000 / FPS)
writer = animation.FFMpegWriter(fps=FPS, codec="libx264", bitrate=6000,
                                extra_args=["-pix_fmt", "yuv420p", "-preset", "medium"])
anim.save("infant_gut_microbiome.mp4", writer=writer, dpi=DPI, savefig_kwargs={"facecolor": SURFACE})

# 썸네일 (최종 프레임)
update(len(frames) - 1)
fig.savefig("preview_final.png", dpi=DPI, facecolor=SURFACE)
update(int(n_move * 7 / 36))
fig.savefig("preview_7months.png", dpi=DPI, facecolor=SURFACE)
print("done")
