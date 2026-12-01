"""
졸라맨 댄스 애니메이션 (stick figure dance) — 120 BPM, 31초, 1920x1080

- 관절 각도(forward kinematics) + 다리 역기구학(2-link IK)으로 포즈 계산
- 동작 7가지를 박자(beat)에 맞춰 이어 붙이고, 경계에서 부드럽게 블렌딩
- 배경 음악(킥·클랩·하이햇·베이스·패드)을 numpy로 직접 합성해 영상과 합침

실행: python make_dance.py  →  stickman_dance.mp4
"""
import os, subprocess, wave
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import animation, font_manager
from matplotlib.patches import Circle, Ellipse, Rectangle

for f in font_manager.findSystemFonts():
    if "NotoSansCJK" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = ["Noto Sans CJK KR", "Noto Sans CJK JP", "DejaVu Sans"]

BPM, FPS, TOTAL = 120, 30, 31.0
BEAT = 60 / BPM
ACCENTS = ["#9887ef", "#338ced", "#e76624", "#00a888", "#e24d8b", "#d28e05", "#0aac23", "#eb6263", "#ffffff"]

# ---------------- 포즈 정의 ----------------
KEYS = ["hx", "hy", "lean", "tilt", "nod", "fLx", "fLy", "fRx", "fRy", "aL", "eL", "aR", "eR", "sx"]
def base(**kw):
    d = dict(hx=0, hy=0.86, lean=0, tilt=0, nod=0, fLx=-0.2, fLy=0, fRx=0.2, fRy=0,
             aL=12, eL=-8, aR=12, eR=-8, sx=1)
    d.update(kw); return d

ss = lambda x: (lambda c: c * c * (3 - 2 * c))(np.clip(x, 0, 1))
lerp = lambda a, b, w: a + (b - a) * w

def idle(t):
    b = t / BEAT
    return base(hy=0.86 - 0.02 * (0.5 - 0.5 * np.cos(2 * np.pi * b)), hx=0.03 * np.sin(np.pi * b),
                lean=2 * np.sin(np.pi * b), tilt=-3 * np.sin(np.pi * b))

def bounce(t):
    b = t / BEAT; p = b % 1
    dip = 0.5 + 0.5 * np.cos(2 * np.pi * p)
    return base(hy=0.85 - 0.08 * dip, nod=0.035 * dip, hx=0.04 * np.sin(np.pi * b),
                fLx=-0.25, fRx=0.25,
                aL=30 + 40 * (0.5 + 0.5 * np.sin(np.pi * b)), eL=-100,
                aR=30 + 40 * (0.5 - 0.5 * np.sin(np.pi * b)), eR=-100)

def step_clap(t):
    b = t / BEAT; p = b % 1
    hx = 0.22 * np.sin(np.pi * b / 2)
    vel = np.cos(np.pi * b / 2)
    clap = (0.5 + 0.5 * np.cos(np.pi * (b - 1))) ** 6       # 2·4박에 박수
    a = lerp(50, 22, clap); e = lerp(-25, -112, clap)
    dip = 0.5 + 0.5 * np.cos(2 * np.pi * p)
    return base(hx=hx, hy=0.85 - 0.04 * dip, lean=-6 * vel, tilt=4 * vel,
                fLy=0.09 * max(0, vel) ** 2, fRy=0.09 * max(0, -vel) ** 2,
                fLx=-0.2 - 0.05 * max(0, -vel), fRx=0.2 + 0.05 * max(0, vel),
                aL=a, eL=e, aR=a, eR=e)

def disco(t):
    b = t / BEAT; p = b % 1; k = int(np.floor(b))
    up_now, up_prev = (k % 2 == 0), (k % 2 == 1)
    tgt = lambda up: 152 if up else -28
    w = ss(p / 0.3)
    aR = lerp(tgt(up_prev), tgt(up_now), w)
    upness = (aR + 28) / 180
    return base(hx=0.07 * np.sin(np.pi * b), hy=0.85 - 0.03 * (0.5 + 0.5 * np.cos(2 * np.pi * p)),
                lean=-5 * np.sin(np.pi * b), tilt=10 * upness - 4,
                aR=aR, eR=0, aL=35, eL=-122,
                fRx=0.2 + 0.14 * upness, fRy=0.02 * upness, fLx=-0.18)

def arm_wave(t):
    b = t / BEAT; ph = 2 * np.pi * b / 2
    aL = 90 + 25 * np.sin(ph); eL = 45 * np.sin(ph - 1.0)
    aR = 90 + 25 * np.sin(ph - 2.5); eR = 45 * np.sin(ph - 3.5)
    return base(hy=0.85 - 0.02 * np.cos(2 * ph), lean=6 * np.sin(ph - 1.25), tilt=-8 * np.sin(ph - 1.25),
                hx=0.05 * np.sin(ph - 1.25), aL=aL, eL=eL, aR=aR, eR=eR, fLx=-0.24, fRx=0.24)

def knee_up(t):
    b = t / BEAT; p = b % 1; k = int(np.floor(b))
    h = np.sin(np.pi * p) ** 1.5
    right = (k % 2 == 0)
    d = base(hy=0.85 + 0.04 * h, lean=(-1 if right else 1) * 5 * h, tilt=(1 if right else -1) * 4 * h)
    if right:
        d.update(fRy=0.34 * h, fRx=0.2 - 0.1 * h, aL=25 + 65 * h, eL=80 * h, aR=25, eR=-40)
    else:
        d.update(fLy=0.34 * h, fLx=-0.2 + 0.1 * h, aR=25 + 65 * h, eR=80 * h, aL=25, eL=-40)
    return d

def jacks(t):
    b = t / BEAT; p = b % 1; k = int(np.floor(b))
    o = ss(p) if k % 2 == 0 else 1 - ss(p)
    j = np.sin(np.pi * p)
    return base(hy=0.86 + 0.18 * j, fLy=0.18 * j, fRy=0.18 * j,
                fLx=-(0.1 + 0.32 * o), fRx=0.1 + 0.32 * o,
                aL=10 + 152 * o, eL=-5 * (1 - o), aR=10 + 152 * o, eR=-5 * (1 - o))

SPIN0, SPIN1 = 26.0, 28.0
def spin(t):
    u = ss((t - SPIN0) / (SPIN1 - SPIN0))
    ang = 2 * np.pi * 2 * u
    return base(sx=np.cos(ang), hy=0.9, fLx=-0.08, fRx=0.08, aL=25, eL=-125, aR=25, eR=-125,
                tilt=0)

def finish(t):
    u = ss((t - 28.0) / 0.4)
    bob = 0.015 * np.sin(2 * np.pi * (t - 28) / BEAT) * np.exp(-(t - 28))
    return base(aL=lerp(25, 148, u), eL=0, aR=lerp(25, 148, u), eR=0, fRx=lerp(0.08, 0.42, u),
                fLx=lerp(-0.08, -0.2, u), lean=-7 * u, tilt=8 * u, hy=0.83 + bob)

TIMELINE = [  # (시작, 끝, 함수, 이름)
    (0, 2, idle, "Ready…  준비"),
    (2, 6, bounce, "① 바운스 그루브 · Bounce Groove"),
    (6, 10, step_clap, "② 스텝 & 클랩 · Step Touch + Clap"),
    (10, 14, disco, "③ 디스코 포인트 · Disco Point"),
    (14, 18, arm_wave, "④ 암 웨이브 · Arm Wave"),
    (18, 22, knee_up, "⑤ 니 업 · Knee Up"),
    (22, 26, jacks, "⑥ 점핑 잭 · Jumping Jacks"),
    (26, 28, spin, "⑦ 스핀 · Spin"),
    (28, 31, finish, "피니시! · Finish"),
]
BLEND = 0.18

def seg_index(t):
    for i, (a, b, _, _) in enumerate(TIMELINE):
        if a <= t < b:
            return i
    return len(TIMELINE) - 1

def pose(t):
    i = seg_index(t)
    d = TIMELINE[i][2](t)
    a = TIMELINE[i][0]
    if i > 0 and t < a + BLEND:          # 경계 블렌딩
        prev = TIMELINE[i - 1][2](t)
        w = ss((t - (a - BLEND)) / (2 * BLEND))
        d = {k: lerp(prev[k], d[k], w) for k in KEYS}
    if i < len(TIMELINE) - 1 and t > TIMELINE[i][1] - BLEND:
        nxt = TIMELINE[i + 1][2](t)
        w = ss((t - (TIMELINE[i][1] - BLEND)) / (2 * BLEND))
        d = {k: lerp(d[k], nxt[k], w) for k in KEYS}
    return d

# ---------------- 골격 계산 ----------------
TORSO, NECK, HEAD_R = 0.55, 0.13, 0.13
UARM, FARM, THIGH, SHIN = 0.31, 0.29, 0.45, 0.45

def skeleton(d):
    hx, hy, sx = d["hx"], d["hy"], d["sx"]
    lean = np.radians(d["lean"])
    up = np.array([np.sin(lean), np.cos(lean)])
    right = np.array([np.cos(lean), -np.sin(lean)])
    P = np.array([hx, hy])
    N = P + TORSO * up
    tilt = lean + np.radians(d["tilt"])
    H = N + (NECK + HEAD_R - d["nod"]) * np.array([np.sin(tilt), np.cos(tilt)])
    J = {}
    for s, side in ((-1, "L"), (1, "R")):
        S = N - 0.04 * up + s * 0.2 * right
        a, e = np.radians(d["a" + side]), np.radians(d["e" + side])
        E = S + UARM * (s * np.sin(a) * right - np.cos(a) * up)
        Hd = E + FARM * (s * np.sin(a + e) * right - np.cos(a + e) * up)
        Hip = P + s * 0.1 * right
        F = np.array([hx + d["f" + side + "x"], d["f" + side + "y"]])
        v = F - Hip; dist = np.clip(np.linalg.norm(v), 1e-4, THIGH + SHIN - 1e-3)
        v = v / np.linalg.norm(v) * dist; F = Hip + v
        n = np.array([-v[1], v[0]]) / dist
        h = np.sqrt(max(THIGH ** 2 - (dist / 2) ** 2, 0))
        K = Hip + v / 2 + s * h * n
        J[side] = dict(S=S, E=E, H=Hd, Hip=Hip, K=K, F=F)
    pts = dict(P=P, N=N, Head=H, **{f"{k}{sd}": v for sd in J for k, v in J[sd].items()})
    for k in pts:  # 회전(spin): 몸 중심 기준으로 x를 cos(θ)배
        pts[k] = np.array([hx + (pts[k][0] - hx) * sx, pts[k][1]])
    return pts

# ---------------- 장면 ----------------
W, H, DPI = 1920, 1080, 100
fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
XL, YL = (-2.4, 2.4), (-0.45, 2.25)
ax.set_xlim(*XL); ax.set_ylim(*YL)

yy, xx = np.mgrid[YL[1]:YL[0]:540j, XL[0]:XL[1]:960j]
bg = np.zeros((540, 960, 3)); base_col = np.array([18, 15, 30]) / 255
glow = np.exp(-((xx / 1.5) ** 2 + ((yy - 1.0) / 1.3) ** 2))
cone = np.clip(1 - np.abs(xx) / (0.25 + 0.42 * (2.25 - yy)), 0, 1) * (yy > -0.05)
bg[:] = base_col
bg += glow[..., None] * np.array([60, 40, 110]) / 255 + cone[..., None] * np.array([45, 42, 70]) / 255
bg[yy < 0] *= 0.55
ax.imshow(np.clip(bg, 0, 1), extent=[*XL, *YL], zorder=0, aspect="auto")
pulse = Rectangle((XL[0], YL[0]), 4.8, 2.7, facecolor="white", alpha=0, zorder=1)
ax.add_patch(pulse)

tiles = []
NT = 12; tw = 4.8 / NT
for i in range(NT):
    r = Rectangle((XL[0] + i * tw + 0.02, -0.42), tw - 0.04, 0.38, facecolor="#2a2540", zorder=1)
    ax.add_patch(r); tiles.append(r)
ax.plot(XL, [0, 0], color="#4a4466", lw=2, zorder=2)
shadow = Ellipse((0, 0), 0.8, 0.09, facecolor="black", alpha=0.45, zorder=3); ax.add_patch(shadow)

LW = 16
segs = ["torso", "shoulders", "hips", "armL", "armR", "legL", "legR"]
glow_lines = {s: ax.plot([], [], lw=LW + 18, color="#9887ef", alpha=0.18, solid_capstyle="round",
                         solid_joinstyle="round", zorder=4)[0] for s in segs}
body_lines = {s: ax.plot([], [], lw=LW, color="white", solid_capstyle="round",
                         solid_joinstyle="round", zorder=6)[0] for s in segs}
head_glow = Circle((0, 0), HEAD_R + 0.06, facecolor="#9887ef", alpha=0.18, zorder=4); ax.add_patch(head_glow)
head = Circle((0, 0), HEAD_R, facecolor="white", zorder=7); ax.add_patch(head)
trails = [ax.plot([], [], lw=6, color="#9887ef", alpha=0.0, solid_capstyle="round", zorder=5)[0] for _ in range(2)]

title = fig.text(0.04, 0.9, "", fontsize=34, weight="bold", color="white")
fig.text(0.04, 0.855, f"Stick Figure Dance · {BPM} BPM", fontsize=16, color="#9c9c9c")
dots = [Circle((1.75 + i * 0.13, 2.05), 0.04, facecolor="#3a3550", zorder=8) for i in range(4)]
for c in dots: ax.add_patch(c)

rng = np.random.default_rng(7)
NC = 160
conf_x0 = rng.uniform(-2.4, 2.4, NC); conf_v = rng.uniform(0.5, 1.1, NC)
conf_ph = rng.uniform(0, 2 * np.pi, NC); conf_c = rng.choice(ACCENTS[:8], NC)
confetti = ax.scatter([], [], s=60, marker="s", zorder=9)
fade = Rectangle((XL[0], YL[0]), 4.8, 2.7, facecolor="black", alpha=0, zorder=20); ax.add_patch(fade)

history = []
def update(fi):
    t = fi / FPS
    d = pose(t); J = skeleton(d)
    i = seg_index(t); col = ACCENTS[i]
    xy = lambda *ks: (np.array([J[k][0] for k in ks]), np.array([J[k][1] for k in ks]))
    geo = dict(torso=xy("P", "N"), shoulders=xy("SL", "N", "SR"), hips=xy("HipL", "P", "HipR"),
               armL=xy("SL", "EL", "HL"), armR=xy("SR", "ER", "HR"),
               legL=xy("HipL", "KL", "FL"), legR=xy("HipR", "KR", "FR"))
    for s in segs:
        body_lines[s].set_data(*geo[s]); glow_lines[s].set_data(*geo[s]); glow_lines[s].set_color(col)
    head.center = tuple(J["Head"]); head_glow.center = tuple(J["Head"]); head_glow.set_facecolor(col)
    head.set_width = None
    # 손 궤적
    history.append((J["HL"].copy(), J["HR"].copy())); del history[:-7]
    for k, tr in enumerate(trails):
        pts = np.array([h[k] for h in history])
        tr.set_data(pts[:, 0], pts[:, 1]); tr.set_color(col); tr.set_alpha(0.35)
    # 그림자
    air = max(0, d["hy"] - 0.86)
    shadow.center = (d["hx"], 0.0); shadow.width = (0.85 - 0.9 * air) * max(abs(d["sx"]), 0.45)
    # 박자 연출
    b = t / BEAT; p = b % 1; k = int(np.floor(b))
    flash = np.exp(-p * 6)
    pulse.set_facecolor(col); pulse.set_alpha(0.05 * flash if 2 <= t < 28 else 0)
    for j, r in enumerate(tiles):
        on = 2 <= t < 28 and (j + k) % 3 == 0
        r.set_facecolor(ACCENTS[(j + k) % 8] if on else "#2a2540"); r.set_alpha(0.35 + 0.5 * flash if on else 1)
    for j, c in enumerate(dots):
        c.set_facecolor(col if j == k % 4 and t < 28 else "#3a3550")
    title.set_text(TIMELINE[i][3]); title.set_color("white")
    # 피날레 꽃가루
    if t >= 28:
        tt = t - 28
        y = 2.3 - conf_v * tt * 0.9
        x = conf_x0 + 0.08 * np.sin(conf_ph + 3 * tt)
        confetti.set_offsets(np.c_[x, y]); confetti.set_color(conf_c)
    fade.set_alpha(ss((t - 30.0) / 1.0))
    return []

# ---------------- 음악 합성 ----------------
SR = 44100
def synth_music(path):
    n = int(TOTAL * SR); out = np.zeros(n)
    def add(sig, t0, gain=1.0):
        i0 = int(t0 * SR); i1 = min(n, i0 + len(sig))
        if i0 < n: out[i0:i1] += gain * sig[: i1 - i0]
    tk = np.arange(int(0.35 * SR)) / SR
    kick = np.sin(2 * np.pi * np.cumsum(45 + 90 * np.exp(-tk * 30)) / SR) * np.exp(-tk * 9)
    noise = rng.normal(0, 1, int(0.25 * SR)); tn = np.arange(len(noise)) / SR
    clap = np.diff(noise, prepend=0) * np.exp(-tn * 22) * 0.35
    hat = np.diff(np.diff(noise, prepend=0), prepend=0)[: int(0.05 * SR)] * np.exp(-tn[: int(0.05 * SR)] * 90) * 0.08
    crash = np.diff(rng.normal(0, 1, int(2.5 * SR)), prepend=0) * np.exp(-np.arange(int(2.5 * SR)) / SR * 2) * 0.12
    roots = [55.0, 43.65, 65.41, 49.0]          # Am - F - C - G
    chords = [[220, 261.6, 329.6], [174.6, 220, 261.6], [196, 261.6, 329.6], [196, 246.9, 293.7]]
    nb = int(28 / BEAT)
    for k in range(nb):
        t0 = k * BEAT
        add(hat, t0 + BEAT / 2)
        if k >= 4:
            add(kick, t0, 0.9); add(hat, t0, 0.6)
            if k % 2 == 1: add(clap, t0)
            bar = (k // 4) % 4
            tb = np.arange(int(BEAT / 2 * SR)) / SR
            f = roots[bar]
            saw = 2 * ((f * tb) % 1) - 1
            saw = np.convolve(saw, np.ones(12) / 12, mode="same") * np.exp(-tb * 5) * 0.22
            add(saw, t0 + BEAT / 2)
            if k % 4 == 0:
                tp = np.arange(int(4 * BEAT * SR)) / SR
                pad = sum(np.sin(2 * np.pi * fq * tp) for fq in chords[bar]) / 3
                env = np.minimum(tp / 0.08, 1) * np.exp(-tp * 0.6)
                add(pad * env * 0.07, t0)
        else:
            add(kick, t0, 0.35)
    add(kick, 28.0, 1.0); add(crash, 28.0)
    tp = np.arange(int(3 * SR)) / SR
    add(sum(np.sin(2 * np.pi * fq * tp) for fq in [220, 261.6, 329.6, 440]) / 4 * np.exp(-tp * 1.2) * 0.12, 28.0)
    out *= np.clip((TOTAL - np.arange(n) / SR) / 1.0, 0, 1)
    out = out / np.max(np.abs(out)) * 0.85
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    import sys
    if "--preview" in sys.argv:
        for ts in [3.0, 7.0, 10.1, 15.3, 18.25, 22.5, 27.2, 29.5]:
            history.clear(); update(int(ts * FPS))
            fig.savefig(f"preview_{ts:05.2f}.png", dpi=50)
        sys.exit()
    synth_music("music.wav")
    anim = animation.FuncAnimation(fig, update, frames=int(TOTAL * FPS))
    anim.save("_silent.mp4", writer=animation.FFMpegWriter(fps=FPS, codec="libx264", bitrate=6000,
              extra_args=["-pix_fmt", "yuv420p"]), dpi=DPI)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", "_silent.mp4", "-i", "music.wav",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "stickman_dance.mp4"], check=True)
    os.remove("_silent.mp4"); os.remove("music.wav")
    print("done")
