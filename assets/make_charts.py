"""README 결과 그래프 생성 스크립트.

모든 수치는 README 본문에 적힌 값을 그대로 옮긴 것입니다. (2026-11-26 재검증 결과로 갱신)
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


# 1. 밸브: 합성 센서 고장 탐지 --------------------------------------------
def chart_valve(mode):
    t = THEMES[mode]
    fig, ax = plt.subplots(figsize=(8.4, 2.9))
    ax._t = t
    fig.subplots_adjust(left=0.27, right=0.93, top=0.68, bottom=0.17)
    title(fig, t, "센서 드리프트를 몇 % 크기부터 잡는가 (낮을수록 좋음)",
          "거짓 알람 1%에서 90% 검출에 닿는 고장 크기 · 평균 유량 대비 · test 구간, 합성 고장")
    labels = ["LSTM 단일 모델 (seed 중앙값)", "밸브 물리식", "부스팅 (GBM)", "LSTM seed 8개 앙상블"]
    lo = [10.7, 9.8, 9.5, 5.9]
    hi = [10.8, 9.8, 9.8, 6.9]
    mid = [(a + b) / 2 for a, b in zip(lo, hi)]
    y = [3, 2, 1, 0]
    ax.barh(y, mid, color=[t["base"]] * 3 + [t["accent"]], height=0.55)
    for yi, m, a, b in zip(y, mid, lo, hi):
        if b > a:
            ax.errorbar(m, yi, xerr=[[m - a], [b - m]], fmt="none", ecolor=t["text"],
                        elinewidth=1.1, capsize=3)
        txt = f"약 {a:g}~{b:g}%" if b > a else f"{a:g}%"
        ax.text(b + 0.25, yi, txt, va="center", fontsize=10, color=t["text"],
                fontweight="bold" if yi == 0 else "normal")
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 13)
    ax.set_xlabel("검출 가능한 최소 고장 크기 (%)", color=t["muted"], fontsize=10)
    style_axes(ax, t)
    save(fig, "p1-valve", mode)


# 2. 초저SNR 복조: 비교 기준 바로잡기 --------------------------------------
def chart_lowsnr(mode):
    t = THEMES[mode]
    fig, ax = plt.subplots(figsize=(8.4, 2.9))
    ax._t = t
    fig.subplots_adjust(left=0.3, right=0.93, top=0.68, bottom=0.17)
    title(fig, t, "−25dB 복조 성공률: 기준 수신기를 바로잡자 이론값에 닿음",
          "SF9 · BW 250kHz · AWGN · 6000 trials · 오차 막대는 95% Wilson 신뢰구간 · 점선은 이론값 52.5%")
    labels = ["이어받은 기준 수신기", "대역 제한 복원한 표준 수신기", "순환상관 정합필터 (학습 없음)"]
    vals = [13.0, 51.6, 52.6]
    lo = [12.2, 50.4, 51.4]
    hi = [13.9, 52.9, 53.9]
    y = [2, 1, 0]
    ax.barh(y, vals, color=[t["base"], t["accent"], t["accent"]], height=0.55)
    for yi, v, l, h in zip(y, vals, lo, hi):
        ax.errorbar(v, yi, xerr=[[v - l], [h - v]], fmt="none", ecolor=t["text"],
                    elinewidth=1.1, capsize=3)
        ax.text(h + 1, yi, f"{v:.1f}%", va="center", fontsize=10, color=t["text"])
    ax.axvline(52.5, color=t["muted"], linestyle=":", linewidth=1)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 64)
    ax.set_xlabel("성공률 (%)", color=t["muted"], fontsize=10)
    style_axes(ax, t)
    save(fig, "p2-lowsnr", mode)


# 4. 캡스톤: 송신 프레임 압축 -----------------------------------------------
def chart_compression(mode):
    t = THEMES[mode]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.4, 2.9),
                                 gridspec_kw=dict(wspace=0.55))
    fig.subplots_adjust(left=0.15, right=0.95, top=0.66, bottom=0.15)
    title(fig, t, "송신 프레임 크기와 전송 시간",
          "무손실 압축(zlib)은 오히려 커졌고, 신경망 압축과 정수화로 줄임 · SF12, BW 125kHz, CR 4/5 · 전송 시간은 계산값")
    for ax in (a1, a2):
        ax._t = t
    hbar(a1, ["zlib", "원본", "신경망 압축"], [39, 34, 22],
         [t["base"], t["base"], t["accent"]], lambda v: f"{v}B")
    a1.set_xlim(0, 48)
    a1.set_title("송신 프레임 (B, 헤더 2B 포함)", loc="left", fontsize=10.5, color=t["text"])
    hbar(a2, ["원본 34B", "압축 22B"], [1.81, 1.48],
         [t["base"], t["accent"]], lambda v: f"{v:.2f}s")
    a2.set_xlim(0, 2.25)
    a2.set_title("프레임 1회 전송 시간 (초)", loc="left", fontsize=10.5, color=t["text"])
    for ax in (a1, a2):
        style_axes(ax, t)
    save(fig, "p4-compression", mode)


if __name__ == "__main__":
    for m in THEMES:
        chart_valve(m)
        chart_lowsnr(m)
        chart_compression(m)
    print("done")
