"""功能展示短片：edge-tts 產生旁白 → Playwright 依旁白長度自動操作 index.html 並錄影 → ffmpeg 合成 MP4。

用法（系統 Python，需已安裝 playwright 與 chromium）：
    python video/make_demo.py [--ffmpeg <ffmpeg.exe>] [--tts-python <含 edge-tts 的 python.exe>] [--reuse-voice]
旁白文字在 video/narration.json；修改後重跑即可（旁白會送到微軟語音服務）。

輸出：video/output/ai_dashboard_demo.mp4
只開本機 index.html、只做點擊篩選 / 展開 / 捲動，不點任何外部連結。
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_DIR = HERE / "output"
W, H = 1920, 1080
MAIN_CX = 256 + (W - 256) // 2  # 主內容區中心（左側欄 256px）
SHOW_URL = False                 # 片尾是否顯示公開網址

DEFAULT_FFMPEG = Path(
    r"C:\Users\justin\Desktop\theme\.venv\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"
)
DEFAULT_TTS_PYTHON = Path(r"C:\Users\justin\Desktop\theme\.venv\Scripts\python.exe")  # 內含 edge-tts 7.3.1

OVERLAY_CSS = """
#demo-cursor{position:fixed;left:0;top:0;width:22px;height:22px;margin:-4px 0 0 -4px;z-index:99999;pointer-events:none;
  transition:transform .08s;filter:drop-shadow(0 2px 6px rgba(0,0,0,.6))}
#demo-cursor.down{transform:scale(.8)}
.demo-ripple{position:fixed;width:16px;height:16px;margin:-8px 0 0 -8px;border-radius:50%;border:2px solid #00f2ff;
  z-index:99998;pointer-events:none;animation:demoRip .6s ease-out forwards}
@keyframes demoRip{to{transform:scale(4);opacity:0}}
#demo-cap{position:fixed;left:__CX__px;bottom:56px;transform:translate(-50%,20px);opacity:0;z-index:99997;pointer-events:none;
  padding:16px 30px;border-radius:14px;background:rgba(5,20,36,.82);border:1px solid rgba(0,242,255,.35);
  box-shadow:0 10px 40px rgba(0,0,0,.5),0 0 24px rgba(0,242,255,.12);backdrop-filter:blur(10px);
  color:#e6f7ff;font:600 28px/1.45 'Noto Sans TC','Microsoft JhengHei',sans-serif;letter-spacing:.02em;
  white-space:nowrap;transition:opacity .45s,transform .45s}
#demo-cap.show{opacity:1;transform:translate(-50%,0)}
#demo-cap b{color:#00f2ff;font-weight:700}
#demo-card{position:fixed;inset:0;z-index:100000;display:flex;flex-direction:column;align-items:center;justify-content:center;
  background:radial-gradient(ellipse at center,rgba(5,30,50,.92),rgba(3,10,20,.98));color:#e6f7ff;
  font-family:'Noto Sans TC','Microsoft JhengHei',sans-serif;opacity:1;transition:opacity .8s}
#demo-card.hide{opacity:0;pointer-events:none}
#demo-card h1{font-size:88px;font-weight:800;margin:0;letter-spacing:.04em;
  background:linear-gradient(90deg,#00f2ff,#7ee8fa,#34d399);-webkit-background-clip:text;color:transparent}
#demo-card p{font-size:34px;margin:22px 0 0;color:#b9d6e3}
#demo-card .mono{font-family:'JetBrains Mono',Consolas,monospace;font-size:22px;color:#6fa9b8;margin-top:36px;letter-spacing:.12em}
#demo-card .flow{display:flex;gap:14px;align-items:center;margin-top:44px;flex-wrap:wrap;justify-content:center}
#demo-card .chip{padding:12px 22px;border-radius:999px;border:1px solid rgba(0,242,255,.4);background:rgba(0,242,255,.08);
  font-size:26px;color:#dff8ff;opacity:0;transform:translateY(12px);transition:opacity .4s,transform .4s}
#demo-card .chip.on{opacity:1;transform:none}
#demo-card .arrow{color:#00f2ff;font-size:26px;opacity:0;transition:opacity .4s}
#demo-card .arrow.on{opacity:1}
""".replace("__CX__", str(MAIN_CX))

CURSOR_SVG = (
    '<svg id="demo-cursor" viewBox="0 0 24 24"><path d="M3 2l7.5 19 2.6-7.9L21 10.5z" '
    'fill="#fff" stroke="#051424" stroke-width="1.4" stroke-linejoin="round"/></svg>'
)

SETUP_JS = """([css, cursor]) => {
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  document.body.insertAdjacentHTML('beforeend', cursor + '<div id="demo-cap"></div>');
  const c = document.getElementById('demo-cursor');
  document.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  document.addEventListener('mousedown', e => {
    c.classList.add('down');
    const r = document.createElement('div'); r.className = 'demo-ripple';
    r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px';
    document.body.appendChild(r); setTimeout(() => r.remove(), 700);
  }, true);
  document.addEventListener('mouseup', () => c.classList.remove('down'), true);
  // 攔截所有連結，避免錄影時意外跳離本機頁面
  document.addEventListener('click', e => { if (e.target.closest('a')) e.preventDefault(); }, true);
  window.__smoothScroll = (to, ms) => new Promise(res => {
    const from = scrollY, t0 = performance.now();
    const ease = t => t < .5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2;
    (function step(now) {
      const t = Math.min(1, (now - t0) / ms);
      scrollTo(0, from + (to - from) * ease(t));
      t < 1 ? requestAnimationFrame(step) : res();
    })(t0);
  });
}"""


class Demo:
    def __init__(self, page, durations: dict[str, float]):
        self.pg = page
        self.mx, self.my = W - 60, H - 60
        self.durations = durations
        self.marks: dict[str, float] = {}   # 每段旁白開始的時間點（monotonic）
        self._cur = None

    def begin(self, key, caption_html=None):
        """開始一段：記下旁白起點並換字幕。"""
        self.marks[key] = time.monotonic()
        self._cur = key
        if caption_html is not None:
            self.caption(caption_html)

    def end(self, pad=0.5):
        """等到這段旁白念完（再加一點留白）才進下一段。"""
        remain = self.marks[self._cur] + self.durations.get(self._cur, 0) + pad - time.monotonic()
        if remain > 0:
            self.wait(remain)

    def wait(self, sec):
        self.pg.wait_for_timeout(int(sec * 1000))

    def caption(self, html):
        self.pg.evaluate(
            """h => { const c = document.getElementById('demo-cap');
                 if (!h) { c.classList.remove('show'); return; }
                 c.classList.remove('show');
                 setTimeout(() => { c.innerHTML = h; c.classList.add('show'); }, c.innerHTML ? 350 : 0); }""",
            html,
        )

    def move(self, x, y, steps=35):
        self.pg.mouse.move(x, y, steps=steps)
        self.mx, self.my = x, y

    def move_to(self, locator, steps=35):
        box = locator.bounding_box()
        x = box["x"] + min(box["width"] / 2, 60)
        y = box["y"] + box["height"] / 2
        self.move(x, y, steps)
        return x, y

    def click(self, locator):
        self.move_to(locator)
        self.wait(0.25)
        self.pg.mouse.down()
        self.wait(0.12)
        self.pg.mouse.up()  # 真實滑鼠點擊即觸發 onclick（勿再呼叫 el.click()，否則展開會被抵銷）

    def scroll(self, to, ms):
        self.pg.evaluate("([to, ms]) => window.__smoothScroll(to, ms)", [to, ms])


def show_card(pg, html):
    pg.evaluate(
        """h => { let d = document.getElementById('demo-card');
             if (!d) { d = document.createElement('div'); d.id = 'demo-card'; document.body.appendChild(d); }
             d.innerHTML = h; d.classList.remove('hide'); }""",
        html,
    )


def hide_card(pg):
    pg.evaluate("() => document.getElementById('demo-card').classList.add('hide')")


def record(raw_dir: Path, durations: dict[str, float]) -> tuple[Path, float, dict[str, float]]:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            # 用實體 GPU 算 WebGL 背景（約 60fps）；SwiftShader 軟體算圖只有約 7fps，整片會拖慢一倍
            args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"],
        )
        ctx = browser.new_context(
            viewport={"width": W, "height": H},
            device_scale_factor=1,
            record_video_dir=str(raw_dir),
            record_video_size={"width": W, "height": H},
        )
        t_start = time.monotonic()
        pg = ctx.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto((ROOT / "index.html").as_uri())
        pg.wait_for_load_state("networkidle")
        pg.evaluate(SETUP_JS, [OVERLAY_CSS, CURSOR_SVG])

        d = Demo(pg, durations)
        d.move(d.mx, d.my, steps=1)

        # ── 0. 片頭 ──────────────────────────────────────────────
        show_card(pg, """<h1>AI 每日摘要儀表板</h1>
            <p>每天自動整理全球 AI 新聞，產生繁體中文摘要</p>
            <div class="mono">LOCAL AI · OLLAMA + QWEN3 · DAILY DIGEST</div>""")
        pg.wait_for_timeout(1200)  # 等字型與 shader 穩定
        t_trim = time.monotonic() - t_start
        d.wait(0.6)
        d.begin("intro")
        d.end(pad=0.3)
        hide_card(pg)
        d.wait(0.8)

        # ── 1. 總覽 ──────────────────────────────────────────────
        d.begin("overview", "每天 <b>09:00</b> 自動執行：收集 <b>29</b> 個來源 → 抓全文 → AI 評分 → 繁中摘要")
        d.move(150, 115)
        d.end()

        # ── 2. 卡片瀏覽 ──────────────────────────────────────────
        d.begin("cards", "每張卡片：<b>來源</b>、<b>主題分類</b>、<b>相關性分數</b>、AI 繁中摘要")
        d.move(MAIN_CX - 300, 480)
        d.wait(0.8)
        d.scroll(1400, 4200)
        d.end()

        d.begin("dates", "依日期分組，最新文章在最上方，只保留 <b>7 分以上</b>的高相關文章")
        d.scroll(2900, 3600)
        d.end()

        # ── 3. 展開摘要 ──────────────────────────────────────────
        toggles = pg.locator("[onclick^=toggleSummary]")
        target = None
        for i in range(toggles.count()):
            b = toggles.nth(i).bounding_box()
            if b and 250 < b["y"] < 650:
                target = toggles.nth(i)
                break
        d.begin("expand", "長摘要可一鍵 <b>展開 / 收合</b>")
        if target is not None:
            d.click(target)
            d.wait(2.0)
            d.click(target)
        d.end()

        # ── 4. 主題篩選 ──────────────────────────────────────────
        d.begin("filter", "左側依 <b>7 大主題</b> 一鍵篩選")
        d.scroll(0, 800)
        d.wait(0.9)
        d.click(pg.locator("[onclick*=\"'cat','模型與研究'\"]"))
        d.wait(1.4)
        d.click(pg.locator("[onclick*=\"'cat','資安與風險'\"]"))
        d.move(MAIN_CX - 200, 520)
        d.scroll(700, 1600)
        d.end()
        d.scroll(0, 700)
        d.wait(0.8)

        # ── 5. 專家精選 ──────────────────────────────────────────
        d.begin("expert", "<b>EXPERT PICKS</b>：Simon Willison、Karpathy 等專家部落格優先處理")
        d.click(pg.locator("[onclick*=\"'src','大神'\"]"))
        d.end()

        # ── 6. 回到全部、閱讀原文 ────────────────────────────────
        d.begin("link", "點 <b>閱讀原文</b> 直接前往原始來源")
        d.click(pg.locator("[onclick*=\"'all'\"]"))
        d.wait(0.8)
        d.move_to(pg.locator("a", has_text="閱讀原文").first)
        d.end()

        # ── 7. 片尾 ──────────────────────────────────────────────
        d.caption("")
        d.wait(0.4)
        url_line = '<div class="mono">deathmars-512.github.io/ai-dashboard</div>' if SHOW_URL else ""
        show_card(pg, f"""<h1 style="font-size:64px">完全本地、每日自動更新</h1>
            <div class="flow">
              <span class="chip">RSS 收集</span><span class="arrow">→</span>
              <span class="chip">抓取全文</span><span class="arrow">→</span>
              <span class="chip">AI 評分</span><span class="arrow">→</span>
              <span class="chip">繁中摘要</span><span class="arrow">→</span>
              <span class="chip">主題分類</span><span class="arrow">→</span>
              <span class="chip">GitHub Pages</span>
            </div>
            <p style="font-size:26px;margin-top:40px">Ollama · Qwen3:8b · SQLite · Windows 工作排程器</p>{url_line}""")
        pg.evaluate("""() => {
            const els = [...document.querySelectorAll('#demo-card .chip, #demo-card .arrow')];
            els.forEach((e, i) => setTimeout(() => e.classList.add('on'), 300 + i * 220));
        }""")
        d.wait(0.5)
        d.begin("outro")
        d.end(pad=1.5)

        # 旁白起點換算成「裁切後影片」的秒數
        marks = {k: v - t_start - t_trim for k, v in d.marks.items()}
        video_path = Path(pg.video.path())
        ctx.close()
        browser.close()
        if errors:
            print("頁面錯誤：", errors[:5])
        return video_path, t_trim, marks


def media_duration(ffmpeg: Path, path: Path) -> float:
    r = subprocess.run([str(ffmpeg), "-i", str(path)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", r.stderr)
    if not m:
        raise RuntimeError(f"讀不到長度：{path}")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ffmpeg", default=str(DEFAULT_FFMPEG))
    ap.add_argument("--tts-python", default=str(DEFAULT_TTS_PYTHON),
                    help="已安裝 edge-tts 的 Python（旁白文字會送到微軟語音服務）")
    ap.add_argument("--reuse-voice", action="store_true", help="沿用 output/voice 內已產生的旁白")
    args = ap.parse_args()
    ffmpeg = Path(args.ffmpeg)
    if not ffmpeg.exists():
        sys.exit(f"找不到 ffmpeg：{ffmpeg}")

    OUT_DIR.mkdir(exist_ok=True)
    voice_dir = OUT_DIR / "voice"
    keys = list(json.loads((HERE / "narration.json").read_text(encoding="utf-8"))["lines"])

    if not args.reuse_voice:
        subprocess.run([args.tts_python, str(HERE / "voice.py"), str(voice_dir)], check=True, timeout=600)
    durations = {k: media_duration(ffmpeg, voice_dir / f"{k}.mp3") for k in keys}

    raw_dir = OUT_DIR / "_raw"
    raw_dir.mkdir(exist_ok=True)
    webm, trim, marks = record(raw_dir, durations)

    # 合成：每段旁白依記錄的起點用 adelay 對齊，再 amix
    inputs, labels = ["-ss", f"{trim:.3f}", "-i", str(webm)], []
    filters = ["[0:v]fps=30,format=yuv420p[vout]"]
    for i, k in enumerate([k for k in keys if k in marks], start=1):
        inputs += ["-i", str(voice_dir / f"{k}.mp3")]
        ms = max(0, round(marks[k] * 1000))
        filters.append(f"[{i}:a]adelay={ms}|{ms}[a{i}]")
        labels.append(f"[a{i}]")
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,aresample=48000[aout]")

    out = OUT_DIR / "ai_dashboard_demo.mp4"
    cmd = [
        str(ffmpeg), "-y", "-loglevel", "error", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(out),
    ]
    subprocess.run(cmd, check=True, timeout=600)
    shutil.copy2(webm, OUT_DIR / "ai_dashboard_demo_raw.webm")
    print(f"完成：{out}（裁掉開頭 {trim:.2f} 秒）")
    for k, t in marks.items():
        print(f"  {k:<9} {t:6.2f}s  旁白 {durations[k]:.2f}s")


if __name__ == "__main__":
    main()
