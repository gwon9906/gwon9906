"""README 결과 그래프 생성 스크립트.

모든 수치는 README 본문에 적힌 값을 그대로 옮긴 것입니다.
실행: python3 assets/make_charts.py  →  assets/*-light.svg, assets/*-dark.svg
"""
from pathlib import Path
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).parent

THEMES = {
    "light": dict(text="#1f2328", muted="#59636e", grid="#d1d9e0",
                  accent="#2a78d6", base="#b4b2a9", second="#eb6834"),
    "dark":  dict(text="#e6edf3", muted="#9198a1", grid="#3d444d",
                  accent="#3987e5", base="#6b6a65", second="#d95926"),
}

FONT_STACK = ("-apple-system, 'Apple SD Gothic Neo', 'Noto Sans KR', "
              "'Malgun Gothic', 'Segoe UI', sans-serif")

plt.rcParams.update({
    "font.family": "Apple SD Gothic Neo",
    "font.size": 11,
    "svg.fonttype": "none",       # 글자를 path가 아닌 텍스트로 → 브라우저 폰트로 렌더
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "figure.facecolor": "none",
    "axes.facecolor": "none",
})


def style_axes(ax, t, grid_axis="x"):
    ax.tick_params(colors=t["muted"], length=0, labelsize=10)
    ax.spines["bottom"].set_color(t["grid"])
    ax.grid(axis=grid_axis, color=t["grid"], linewidth=0.6)
    ax.set_axisbelow(True)
    for lbl in ax.get_yticklabels():
        lbl.set_color(t["text"])


def title(fig, t, main, sub):
    fig.text(0.015, 0.97, main, ha="left", va="top", fontsize=13,
             fontweight="bold", color=t["text"])
    fig.text(0.015, 0.885, sub, ha="left", va="top", fontsize=10, color=t["muted"])


def save(fig, name, mode):
    path = OUT / f"{name}-{mode}.svg"
    fig.savefig(path, format="svg", transparent=True)
    plt.close(fig)
    svg = path.read_text()
    svg = re.sub(r"font-family:[^;\"]*", f"font-family:{FONT_STACK}", svg)
    svg = re.sub(r"<metadata>.*?</metadata>", "", svg, flags=re.S)
    path.write_text(svg)


def hbar(ax, labels, values, colors, fmt):
    y = range(len(labels))[::-1]
    ax.barh(list(y), values, color=colors, height=0.55)
    ax.set_yticks(list(y), labels)
    for yi, v in zip(y, values):
        ax.annotate(fmt(v), (v, yi), xytext=(5, 0), textcoords="offset points",
                    va="center", ha="left", fontsize=10, color=ax._t["text"])


# 1. LoRa 전송량 압축 -------------------------------------------------------
def chart_compression(mode):
    t = THEMES[mode]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.4, 2.9),
                                 gridspec_kw=dict(wspace=0.55))
    fig.subplots_adjust(left=0.15, right=0.95, top=0.66, bottom=0.15)
    title(fig, t, "센서 페이로드 압축과 전송 시간",
          "zlib은 오히려 늘었고, BAM 잠재 벡터 정수화로 37.5% 감소 · SF12, BW 125kHz, CR 4/5")
    for ax in (a1, a2):
        ax._t = t
    hbar(a1, ["zlib", "원본", "BAM 압축"], [42, 32, 20],
         [t["base"], t["base"], t["accent"]], lambda v: f"{v}B")
    a1.set_xlim(0, 52)
    a1.set_title("페이로드 크기 (B)", loc="left", fontsize=10.5, color=t["text"])
    hbar(a2, ["원본 34B", "압축 22B"], [1.81, 1.48],
         [t["base"], t["accent"]], lambda v: f"{v:.2f}s")
    a2.set_xlim(0, 2.25)
    a2.set_title("프레임 1회 ToA (초, 헤더 2B 포함)", loc="left", fontsize=10.5, color=t["text"])
    for ax in (a1, a2):
        style_axes(ax, t)
    save(fig, "p1-compression", mode)


# 2. 초저SNR 복조 ------------------------------------------------------------
def chart_lowsnr(mode):
    t = THEMES[mode]
    fig, ax = plt.subplots(figsize=(8.4, 2.9))
    ax._t = t
    fig.subplots_adjust(left=0.24, right=0.93, top=0.7, bottom=0.17)
    title(fig, t, "−25dB 복조 성공률",
          "SF9 · BW 250kHz · AWGN · 6000 trials · 오차 막대는 95% Wilson 신뢰구간")
    labels = ["기존 검출기", "기존 검출기 + BAM", "최적 검출기 (학습 없음)"]
    vals = [13.0, 27.8, 52.6]
    lo = [12.2, None, 51.4]
    hi = [13.9, None, 53.9]
    y = [2, 1, 0]
    ax.barh(y, vals, color=[t["base"], t["base"], t["accent"]], height=0.55)
    for yi, v, l, h in zip(y, vals, lo, hi):
        if l is not None:
            ax.errorbar(v, yi, xerr=[[v - l], [h - v]], fmt="none",
                        ecolor=t["text"], elinewidth=1.2, capsize=3)
        ax.text((h or v) + 1, yi, f"{v:.1f}%", va="center", fontsize=10,
                color=t["text"], fontweight="bold" if v == 52.6 else "normal")
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 62)
    ax.set_xlabel("성공률 (%)", color=t["muted"], fontsize=10)
    style_axes(ax, t)
    save(fig, "p2-lowsnr", mode)


# 4. 밸브 유량 예측 ---------------------------------------------------------
def chart_valve(mode):
    t = THEMES[mode]
    fig, ax = plt.subplots(figsize=(8.4, 3.2))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.62, bottom=0.12)
    title(fig, t, "MAE 비교 — 가장 단순한 기준선이 두 모델을 모두 이김",
          "모델은 시드 3회 평균 ± 표준편차 · 낮을수록 좋음")
    series = [
        ("Encoder-LSTM", [0.540, 0.955], [0.147, 0.164], t["base"]),
        ("단일 LSTM", [0.548, 1.156], [0.186, 0.224], t["second"]),
        ("직전 값 유지", [0.136, 0.612], [0, 0], t["accent"]),
    ]
    groups = ["Test", "Holdout"]
    w = 0.24
    for i, (name, vals, err, c) in enumerate(series):
        xs = [g + (i - 1) * (w + 0.03) for g in range(len(groups))]
        ax.bar(xs, vals, width=w, color=c, label=name)
        if any(err):
            ax.errorbar(xs, vals, yerr=err, fmt="none", ecolor=t["text"],
                        elinewidth=1.1, capsize=3)
        for x, v, e in zip(xs, vals, err):
            ax.text(x, v + e + 0.03, f"{v:.3f}", ha="center", va="bottom",
                    fontsize=9, color=t["text"])
    ax.set_xticks(range(len(groups)), groups)
    for lbl in ax.get_xticklabels():
        lbl.set_color(t["text"])
    ax.set_ylim(0, 1.5)
    ax.set_yticks([0, 0.5, 1.0, 1.5])
    ax.spines["bottom"].set_visible(True)
    style_axes(ax, t, grid_axis="y")
    leg = ax.legend(loc="upper left", frameon=False, ncol=3, fontsize=10,
                    handlelength=1, bbox_to_anchor=(0, 1.22))
    for txt in leg.get_texts():
        txt.set_color(t["text"])
    save(fig, "p4-valve", mode)


if __name__ == "__main__":
    for m in THEMES:
        chart_compression(m)
        chart_lowsnr(m)
        chart_valve(m)
    print("done")
