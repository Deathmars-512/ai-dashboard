"""產生 AI 每日摘要儀表板專案簡報 (PPT)。"""

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt
import os

# ── 色票 ──────────────────────────────────────────────
BG       = RGBColor(0x05, 0x14, 0x24)   # 深藍底
CYAN     = RGBColor(0x74, 0xf5, 0xff)   # 主色青
CYAN_DIM = RGBColor(0x00, 0xdb, 0xe7)   # 暗青
WHITE    = RGBColor(0xd4, 0xe4, 0xfa)   # 主文字
GREY     = RGBColor(0x84, 0x94, 0x95)   # 次要文字
VIOLET   = RGBColor(0xdc, 0xb8, 0xff)   # 紫
GREEN    = RGBColor(0x34, 0xd3, 0x99)   # 綠
AMBER    = RGBColor(0xfb, 0xbf, 0x24)   # 琥珀
SURFACE  = RGBColor(0x12, 0x21, 0x31)   # 卡片背景

W, H = Inches(13.33), Inches(7.5)       # 16:9 寬螢幕

OUT = os.path.join(os.path.dirname(__file__), "AI每日摘要_專案簡報.pptx")

prs = Presentation()
prs.slide_width  = W
prs.slide_height = H

BLANK = prs.slide_layouts[6]   # 完全空白版型


# ── 工具函式 ──────────────────────────────────────────

def new_slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = BG
    return s


def add_rect(slide, x, y, w, h, fill=None, line=None, line_w=Pt(1)):
    from pptx.util import Pt
    shape = slide.shapes.add_shape(1, x, y, w, h)  # 1 = RECTANGLE
    shape.line.fill.background()
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    else:
        shape.fill.background()
    if line:
        shape.line.color.rgb = line
        shape.line.width = line_w
    else:
        shape.line.fill.background()
    return shape


def add_text(slide, text, x, y, w, h,
             size=24, bold=False, color=WHITE,
             align=PP_ALIGN.LEFT, font="Geist"):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    p  = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.color.rgb = color
    run.font.name  = font
    return tb


def add_chip(slide, text, x, y, color=CYAN, bg=None):
    """小標籤 chip"""
    cw = Inches(len(text) * 0.11 + 0.35)
    ch = Inches(0.3)
    r = add_rect(slide, x, y, cw, ch,
                 fill=bg or RGBColor(0x0d, 0x1c, 0x2d),
                 line=color, line_w=Pt(0.75))
    add_text(slide, text, x + Inches(0.05), y + Inches(0.02),
             cw - Inches(0.1), ch,
             size=9, bold=True, color=color,
             align=PP_ALIGN.CENTER, font="JetBrains Mono")
    return cw


def slide_header(slide, label):
    """每頁左上角章節標示"""
    add_rect(slide, Inches(0), Inches(0), Inches(13.33), Inches(0.06),
             fill=CYAN_DIM)
    add_text(slide, label,
             Inches(0.55), Inches(0.12), Inches(6), Inches(0.4),
             size=10, color=GREY, font="JetBrains Mono")


def divider(slide, y):
    add_rect(slide, Inches(0.55), y, Inches(12.23), Inches(0.015),
             fill=RGBColor(0x1c, 0x2b, 0x3c))


# ══════════════════════════════════════════════════════
# Slide 1 ── 封面
# ══════════════════════════════════════════════════════
s1 = new_slide()

# 左側色塊
add_rect(s1, Inches(0), Inches(0), Inches(0.07), H, fill=CYAN)

# 背景裝飾矩形
add_rect(s1, Inches(7.5), Inches(4.5), Inches(6), Inches(4),
         fill=RGBColor(0x0d, 0x1c, 0x2d))

# 副標籤
add_text(s1, "PERSONAL PROJECT  ·  2026",
         Inches(0.9), Inches(1.8), Inches(8), Inches(0.4),
         size=11, color=CYAN, font="JetBrains Mono")

# 主標題
add_text(s1, "AI 每日摘要\n儀表板",
         Inches(0.9), Inches(2.15), Inches(9), Inches(2.2),
         size=60, bold=True, color=WHITE, font="Geist")

# 副標題
add_text(s1, "本地 AI 驅動的個人 AI 新聞自動摘要系統",
         Inches(0.9), Inches(4.55), Inches(9), Inches(0.55),
         size=20, color=CYAN_DIM, font="Geist")

# 右側技術標籤
tags = [("PYTHON", Inches(8.8), Inches(1.8)),
        ("OLLAMA · QWEN3", Inches(8.8), Inches(2.25)),
        ("SQLITE", Inches(8.8), Inches(2.7)),
        ("GITHUB PAGES", Inches(8.8), Inches(3.15)),
        ("CLAUDE CODE", Inches(8.8), Inches(3.6))]
for label, tx, ty in tags:
    add_chip(s1, label, tx, ty, color=CYAN_DIM)

# 底部說明
add_text(s1, "完全免費 · 本地運行 · 每日自動更新",
         Inches(0.9), Inches(6.8), Inches(8), Inches(0.4),
         size=12, color=GREY, font="JetBrains Mono")


# ══════════════════════════════════════════════════════
# Slide 2 ── 專案動機
# ══════════════════════════════════════════════════════
s2 = new_slide()
slide_header(s2, "01  /  MOTIVATION")

add_text(s2, "為什麼做這個？",
         Inches(0.55), Inches(0.5), Inches(10), Inches(0.9),
         size=36, bold=True, color=WHITE, font="Geist")
divider(s2, Inches(1.45))

problems = [
    ("📰", "資訊爆炸",
     "每天有數十篇 AI 相關新聞、論文、部落格更新，\n人工逐一閱讀效率極低。"),
    ("💸", "雲端費用",
     "使用 ChatGPT / GPT-4 API 做摘要，\n每月費用難以預測且持續累積。"),
    ("🔍", "品質篩選",
     "許多文章與 AI 主題關聯度低，\n需要自動評分過濾無關內容。"),
]

for i, (icon, title, desc) in enumerate(problems):
    bx = Inches(0.55 + i * 4.15)
    by = Inches(1.65)
    bw = Inches(3.85)
    bh = Inches(4.2)

    # 卡片背景
    add_rect(s2, bx, by, bw, bh, fill=SURFACE,
             line=CYAN_DIM, line_w=Pt(0.5))
    add_rect(s2, bx, by, bw, Inches(0.055), fill=CYAN_DIM)

    add_text(s2, icon, bx + Inches(0.25), by + Inches(0.2),
             Inches(0.8), Inches(0.7), size=32, font="Segoe UI Emoji")
    add_text(s2, title,
             bx + Inches(0.25), by + Inches(0.9), bw - Inches(0.35), Inches(0.6),
             size=20, bold=True, color=CYAN, font="Geist")
    add_text(s2, desc,
             bx + Inches(0.25), by + Inches(1.55), bw - Inches(0.35), Inches(2.2),
             size=14, color=WHITE, font="Geist")

# 解法
add_rect(s2, Inches(0.55), Inches(6.05), Inches(12.23), Inches(0.95),
         fill=RGBColor(0x0a, 0x1e, 0x30), line=CYAN, line_w=Pt(1))
add_text(s2, "✅  解法：本地 Qwen3 模型 + 全自動 Pipeline，每日 09:00 自動執行，日常成本 $0",
         Inches(0.85), Inches(6.1), Inches(11.5), Inches(0.85),
         size=16, bold=True, color=CYAN, font="Geist")


# ══════════════════════════════════════════════════════
# Slide 3 ── 系統架構
# ══════════════════════════════════════════════════════
s3 = new_slide()
slide_header(s3, "02  /  ARCHITECTURE")

add_text(s3, "系統架構 Pipeline",
         Inches(0.55), Inches(0.5), Inches(10), Inches(0.9),
         size=36, bold=True, color=WHITE, font="Geist")
divider(s3, Inches(1.45))

phases = [
    ("Phase 1", "RSS 收集", "feedparser\n20+ Feeds", CYAN),
    ("Phase 2", "全文抓取", "trafilatura\nlxml_html_clean", GREEN),
    ("Phase 3", "AI 處理", "Qwen3 評分\n摘要 · 分類", VIOLET),
    ("Phase 4", "儀表板", "靜態 HTML\n產生", AMBER),
    ("Phase 5", "部署", "GitHub Pages\nauto push", CYAN_DIM),
]

arrow_y = Inches(3.6)
for i, (ph, title, desc, color) in enumerate(phases):
    bx = Inches(0.45 + i * 2.52)
    by = Inches(1.75)

    # 卡片
    add_rect(s3, bx, by, Inches(2.25), Inches(3.5),
             fill=SURFACE, line=color, line_w=Pt(1))
    add_rect(s3, bx, by, Inches(2.25), Inches(0.06), fill=color)

    add_text(s3, ph,
             bx + Inches(0.12), by + Inches(0.12), Inches(2), Inches(0.35),
             size=10, color=color, font="JetBrains Mono")
    add_text(s3, title,
             bx + Inches(0.12), by + Inches(0.5), Inches(2), Inches(0.55),
             size=18, bold=True, color=WHITE, font="Geist")
    add_text(s3, desc,
             bx + Inches(0.12), by + Inches(1.1), Inches(2), Inches(1.8),
             size=13, color=GREY, font="JetBrains Mono")

    # 箭頭
    if i < 4:
        ax = bx + Inches(2.25)
        add_text(s3, "→", ax + Inches(0.02), arrow_y,
                 Inches(0.4), Inches(0.4),
                 size=20, color=CYAN_DIM, align=PP_ALIGN.CENTER, font="Geist")

# SQLite 說明
add_rect(s3, Inches(0.55), Inches(5.55), Inches(12.23), Inches(0.75),
         fill=RGBColor(0x0d, 0x1c, 0x2d), line=RGBColor(0x27, 0x36, 0x47), line_w=Pt(0.75))
add_text(s3, "💾  SQLite  ──  每篇文章去重儲存（feeds + articles 兩表），所有 Phase 共用同一個 DB",
         Inches(0.85), Inches(5.6), Inches(11.5), Inches(0.65),
         size=13, color=GREY, font="JetBrains Mono")

add_text(s3, "Windows 工作排程器  ·  每日 09:00 自動觸發",
         Inches(0.55), Inches(6.55), Inches(12), Inches(0.55),
         size=13, color=GREY, align=PP_ALIGN.CENTER, font="JetBrains Mono")


# ══════════════════════════════════════════════════════
# Slide 4 ── AI 處理細節
# ══════════════════════════════════════════════════════
s4 = new_slide()
slide_header(s4, "03  /  AI PROCESSING")

add_text(s4, "AI 處理流程（Phase 3）",
         Inches(0.55), Inches(0.5), Inches(10), Inches(0.9),
         size=36, bold=True, color=WHITE, font="Geist")
divider(s4, Inches(1.45))

# 左欄 - Qwen3 說明
add_text(s4, "模型",
         Inches(0.55), Inches(1.6), Inches(5.5), Inches(0.45),
         size=13, color=GREY, font="JetBrains Mono")
add_text(s4, "Qwen3:8b  ·  本地 Ollama",
         Inches(0.55), Inches(2.0), Inches(5.8), Inches(0.55),
         size=24, bold=True, color=CYAN, font="Geist")
add_text(s4, "RTX 5060 GPU 加速  ·  think=False（關閉思考模式加速輸出）",
         Inches(0.55), Inches(2.6), Inches(5.8), Inches(0.55),
         size=13, color=GREY, font="JetBrains Mono")

divider(s4, Inches(3.25))

steps = [
    ("01", "相關性評分", "0–10 分，閾值 7 分以上才進入摘要\n醫療/非 AI 文章自動過濾", AMBER),
    ("02", "繁體中文摘要", "完整保留原文重點，以繁體中文\n段落式輸出，適合快速閱讀", GREEN),
    ("03", "內容分類", "7 大類別自動分類：\n模型/工具/產業/資安/政策/硬體/其他", VIOLET),
]

for i, (num, title, desc, color) in enumerate(steps):
    by = Inches(3.5 + i * 1.15)
    add_rect(s4, Inches(0.55), by, Inches(0.06), Inches(0.9), fill=color)
    add_text(s4, num,
             Inches(0.75), by, Inches(0.55), Inches(0.45),
             size=11, color=color, bold=True, font="JetBrains Mono")
    add_text(s4, title,
             Inches(1.3), by, Inches(4.5), Inches(0.45),
             size=16, bold=True, color=WHITE, font="Geist")
    add_text(s4, desc,
             Inches(1.3), by + Inches(0.42), Inches(4.5), Inches(0.65),
             size=12, color=GREY, font="Geist")

# 右欄 - 大神優先機制
add_rect(s4, Inches(7.0), Inches(1.6), Inches(5.8), Inches(5.2),
         fill=SURFACE, line=VIOLET, line_w=Pt(0.75))
add_rect(s4, Inches(7.0), Inches(1.6), Inches(5.8), Inches(0.06), fill=VIOLET)

add_text(s4, "大神優先機制",
         Inches(7.2), Inches(1.75), Inches(5.4), Inches(0.5),
         size=18, bold=True, color=VIOLET, font="Geist")
add_text(s4, (
    "main.py 採兩段式執行策略：\n\n"
    "第一段  ·  優先處理\n"
    "大神 / 台灣大神 / 中文 分類\n"
    "（Simon Willison、Karpathy 等）\n\n"
    "第二段  ·  一般文章\n"
    "避免 HuggingFace Blog 大量\n"
    "文章擠出中文優質內容\n\n"
    "所有 JOIN 必須加\nAND f.active = 1\n防止停用 feed 重複處理"
),
         Inches(7.2), Inches(2.35), Inches(5.3), Inches(4.1),
         size=13, color=WHITE, font="Geist")


# ══════════════════════════════════════════════════════
# Slide 5 ── 技術選型
# ══════════════════════════════════════════════════════
s5 = new_slide()
slide_header(s5, "04  /  TECH STACK")

add_text(s5, "使用工具與技術選型",
         Inches(0.55), Inches(0.5), Inches(10), Inches(0.9),
         size=36, bold=True, color=WHITE, font="Geist")
divider(s5, Inches(1.45))

categories = [
    ("AI 引擎", [
        ("Ollama", "本地 LLM 執行環境"),
        ("Qwen3:8b", "阿里巴巴開源模型，8B 參數"),
    ], VIOLET),
    ("資料收集", [
        ("feedparser", "RSS Feed 解析"),
        ("trafilatura", "網頁全文提取"),
        ("lxml_html_clean", "HTML 清理"),
    ], CYAN),
    ("後端 / 儲存", [
        ("Python 3.x", "主要開發語言"),
        ("sqlite3", "輕量單檔資料庫"),
        ("venv", "環境隔離"),
    ], GREEN),
    ("前端 / 部署", [
        ("靜態 HTML/CSS/JS", "Python 直接產生，無框架"),
        ("GitHub Pages", "免費靜態托管"),
        ("Google Fonts", "Geist · Inter · JetBrains Mono"),
    ], AMBER),
    ("開發工具", [
        ("Claude Code", "AI 輔助開發 CLI"),
        ("Stitch MCP", "UI 設計系統生成"),
        ("Windows 工作排程器", "每日 09:00 自動觸發"),
    ], CYAN_DIM),
]

col_x = [Inches(0.4), Inches(2.95), Inches(5.5), Inches(8.05), Inches(10.6)]
for i, (cat, items, color) in enumerate(categories):
    bx = col_x[i]
    by = Inches(1.65)
    bw = Inches(2.4)
    bh = Inches(5.4)

    add_rect(s5, bx, by, bw, bh, fill=SURFACE,
             line=color, line_w=Pt(0.75))
    add_rect(s5, bx, by, bw, Inches(0.055), fill=color)

    add_text(s5, cat,
             bx + Inches(0.15), by + Inches(0.1), bw - Inches(0.2), Inches(0.45),
             size=12, bold=True, color=color, font="JetBrains Mono")

    for j, (tool, desc) in enumerate(items):
        ty = by + Inches(0.65 + j * 1.5)
        add_text(s5, tool,
                 bx + Inches(0.15), ty, bw - Inches(0.2), Inches(0.45),
                 size=14, bold=True, color=WHITE, font="Geist")
        add_text(s5, desc,
                 bx + Inches(0.15), ty + Inches(0.42), bw - Inches(0.2), Inches(0.75),
                 size=11, color=GREY, font="Geist")


# ══════════════════════════════════════════════════════
# Slide 6 ── 費用分析
# ══════════════════════════════════════════════════════
s6 = new_slide()
slide_header(s6, "05  /  COST ANALYSIS")

add_text(s6, "費用分析",
         Inches(0.55), Inches(0.5), Inches(10), Inches(0.9),
         size=36, bold=True, color=WHITE, font="Geist")
divider(s6, Inches(1.45))

# 表格標頭
headers = ["工具 / 服務", "類別", "費用", "備註"]
col_w   = [Inches(3.8), Inches(2.0), Inches(1.8), Inches(4.4)]
col_x2  = [Inches(0.55), Inches(4.4), Inches(6.45), Inches(8.3)]
row_h   = Inches(0.52)

# 標頭列
for j, (hd, cw, cx) in enumerate(zip(headers, col_w, col_x2)):
    add_rect(s6, cx, Inches(1.6), cw, Inches(0.45),
             fill=RGBColor(0x1c, 0x2b, 0x3c))
    add_text(s6, hd, cx + Inches(0.1), Inches(1.62), cw - Inches(0.1), Inches(0.42),
             size=12, bold=True, color=CYAN, font="JetBrains Mono")

rows = [
    ("Ollama",              "AI 引擎",   "免費",        "開源，本地運行"),
    ("Qwen3:8b 模型",       "AI 模型",   "免費",        "阿里巴巴開源，一次下載"),
    ("Python + 套件",       "後端",      "免費",        "feedparser, trafilatura 等"),
    ("SQLite",              "資料庫",    "免費",        "內建於 Python"),
    ("GitHub Pages",        "部署",      "免費",        "靜態網站托管，100GB 流量"),
    ("Windows 工作排程器",  "排程",      "免費",        "OS 內建"),
    ("Google Fonts",        "字型 CDN",  "免費",        "Geist / Inter / JetBrains Mono"),
    ("Claude Code",         "開發工具",  "一次性",      "僅開發期間使用，日常無費用"),
    ("Stitch MCP",          "UI 設計",   "免費",        "Google 提供，API Key 申請"),
]

free_color    = GREEN
onetime_color = AMBER

for i, (tool, cat, cost, note) in enumerate(rows):
    ry = Inches(2.1 + i * 0.52)
    bg = RGBColor(0x0d, 0x1c, 0x2d) if i % 2 == 0 else SURFACE
    cost_color = free_color if cost == "免費" else onetime_color

    for j, (val, cw, cx) in enumerate(zip([tool, cat, cost, note], col_w, col_x2)):
        add_rect(s6, cx, ry, cw, row_h, fill=bg)
        c = cost_color if j == 2 else WHITE
        add_text(s6, val, cx + Inches(0.1), ry + Inches(0.07),
                 cw - Inches(0.1), row_h - Inches(0.08),
                 size=13, color=c, bold=(j == 2), font="Geist")

# 結論框
add_rect(s6, Inches(0.55), Inches(6.85), Inches(12.23), Inches(0.5),
         fill=RGBColor(0x00, 0x2a, 0x1a), line=GREEN, line_w=Pt(1.5))
add_text(s6, "🎯  日常營運成本：$0  ／月　　開發一次，永久自動運行",
         Inches(0.85), Inches(6.9), Inches(11.5), Inches(0.42),
         size=17, bold=True, color=GREEN, font="Geist", align=PP_ALIGN.CENTER)


# ══════════════════════════════════════════════════════
# Slide 7 ── 儀表板 UI
# ══════════════════════════════════════════════════════
s7 = new_slide()
slide_header(s7, "06  /  DASHBOARD UI")

add_text(s7, "儀表板介面設計",
         Inches(0.55), Inches(0.5), Inches(10), Inches(0.9),
         size=36, bold=True, color=WHITE, font="Geist")
divider(s7, Inches(1.45))

# 左欄 - 功能列表
features = [
    (CYAN,   "Glassmorphism 設計",
             "Stitch AI 工具生成設計系統\n毛玻璃效果 + 掃光動畫"),
    (GREEN,  "智能篩選側邊欄",
             "7 大內容分類 + 大神精選\n即時計數，單鍵過濾"),
    (VIOLET, "分類色彩系統",
             "每個分類對應不同 accent 色\n卡片頂邊 + badge 標示"),
    (AMBER,  "摘要展開/收折",
             "超過 300 字才顯示展開鈕\n段落換行完整保留"),
    (CYAN_DIM, "自動部署",
              "每日 Pipeline 結束後\n自動 git push → GitHub Pages"),
]

for i, (color, title, desc) in enumerate(features):
    fy = Inches(1.7 + i * 1.06)
    add_rect(s7, Inches(0.55), fy + Inches(0.05),
             Inches(0.06), Inches(0.75), fill=color)
    add_text(s7, title,
             Inches(0.78), fy, Inches(5.2), Inches(0.45),
             size=15, bold=True, color=WHITE, font="Geist")
    add_text(s7, desc,
             Inches(0.78), fy + Inches(0.42), Inches(5.2), Inches(0.6),
             size=12, color=GREY, font="Geist")

# 右欄 - UI 結構示意
add_rect(s7, Inches(6.6), Inches(1.6), Inches(6.3), Inches(5.55),
         fill=RGBColor(0x03, 0x0c, 0x18), line=CYAN_DIM, line_w=Pt(0.75))

# 模擬 sidebar
add_rect(s7, Inches(6.6), Inches(1.6), Inches(1.55), Inches(5.55),
         fill=RGBColor(0x08, 0x18, 0x28))
add_text(s7, "AI 每日摘要",
         Inches(6.7), Inches(1.75), Inches(1.4), Inches(0.4),
         size=11, bold=True, color=CYAN, font="Geist")
add_text(s7, "LOCAL AI · DAILY DIGEST",
         Inches(6.7), Inches(2.1), Inches(1.4), Inches(0.3),
         size=7, color=GREY, font="JetBrains Mono")

sidebar_items = ["ALL  211", "⭐ EXPERT", "───────",
                 "模型與研究", "AI工具與產品", "產業動態", "資安與風險"]
for k, item in enumerate(sidebar_items):
    c = CYAN if k == 0 else GREY
    add_text(s7, item,
             Inches(6.72), Inches(2.5 + k * 0.35), Inches(1.4), Inches(0.32),
             size=8, color=c, font="JetBrains Mono")

# 模擬 header
add_rect(s7, Inches(8.2), Inches(1.6), Inches(4.7), Inches(0.38),
         fill=RGBColor(0x05, 0x14, 0x24))
add_text(s7, "● LIVE FEED",
         Inches(8.35), Inches(1.65), Inches(2), Inches(0.3),
         size=9, color=CYAN, font="JetBrains Mono")

# 模擬卡片 x 2
card_colors = [CYAN, GREEN]
card_cats   = ["模型與研究", "AI工具與產品"]
for ci in range(2):
    cy = Inches(2.1 + ci * 2.45)
    cx = Inches(8.25)
    cw = Inches(4.55)
    ch = Inches(2.2)
    add_rect(s7, cx, cy, cw, ch,
             fill=RGBColor(0x12, 0x21, 0x31),
             line=RGBColor(0x1c, 0x2b, 0x3c))
    add_rect(s7, cx, cy, cw, Inches(0.045),
             fill=card_colors[ci])
    add_text(s7, card_cats[ci],
             cx + Inches(0.12), cy + Inches(0.1), cw, Inches(0.3),
             size=8, color=card_colors[ci], font="JetBrains Mono")
    add_text(s7, "文章標題示意文字...",
             cx + Inches(0.12), cy + Inches(0.45), cw - Inches(0.2), Inches(0.4),
             size=11, bold=True, color=WHITE, font="Geist")
    add_text(s7, "AI 自動生成的繁體中文摘要，整理重點概念...",
             cx + Inches(0.12), cy + Inches(0.9), cw - Inches(0.2), Inches(0.9),
             size=9, color=GREY, font="Geist")
    add_text(s7, "閱讀原文 →",
             cx + Inches(0.12), cy + Inches(1.85), cw, Inches(0.28),
             size=8, color=CYAN, font="JetBrains Mono")


# ══════════════════════════════════════════════════════
# Slide 8 ── 開發歷程
# ══════════════════════════════════════════════════════
s8 = new_slide()
slide_header(s8, "07  /  DEVELOPMENT TIMELINE")

add_text(s8, "開發歷程",
         Inches(0.55), Inches(0.5), Inches(10), Inches(0.9),
         size=36, bold=True, color=WHITE, font="Geist")
divider(s8, Inches(1.45))

phases_tl = [
    ("Phase 0", "環境建置",
     "Python venv · Ollama\nQwen3:8b · 套件安裝", GREY),
    ("Phase 1", "RSS 收集",
     "feedparser · SQLite\n去重機制 · 20+ Feeds", CYAN),
    ("Phase 2", "全文抓取",
     "trafilatura · lxml\n清理 HTML 正文", GREEN),
    ("Phase 3", "AI 摘要",
     "評分 · 繁中摘要\n7 類分類 · 大神優先", VIOLET),
    ("Phase 4", "儀表板",
     "靜態 HTML 產生\n篩選 · 展開功能", AMBER),
    ("Phase 5", "自動排程",
     "Windows 工作排程器\n每日 09:00 執行", CYAN_DIM),
    ("Phase 6", "自動探索",
     "discover.py\n高頻 domain RSS 發現", GREEN),
    ("Phase 7", "公開部署",
     "GitHub Pages\nrobots.txt 保護", CYAN),
]

# 時間線主軸
add_rect(s8, Inches(0.55), Inches(3.85), Inches(12.23), Inches(0.04),
         fill=RGBColor(0x1c, 0x2b, 0x3c))

step_w = Inches(12.23 / 8)
for i, (ph, title, desc, color) in enumerate(phases_tl):
    cx = Inches(0.55) + i * step_w + step_w / 2 - Inches(0.12)
    # 點
    add_rect(s8, cx, Inches(3.73), Inches(0.24), Inches(0.24),
             fill=color)
    # 上方（奇數）或下方（偶數）
    if i % 2 == 0:
        # 上方
        add_text(s8, ph,
                 cx - Inches(0.6), Inches(1.85), Inches(1.55), Inches(0.35),
                 size=10, color=color, bold=True, font="JetBrains Mono",
                 align=PP_ALIGN.CENTER)
        add_text(s8, title,
                 cx - Inches(0.6), Inches(2.2), Inches(1.55), Inches(0.42),
                 size=14, bold=True, color=WHITE, font="Geist",
                 align=PP_ALIGN.CENTER)
        add_text(s8, desc,
                 cx - Inches(0.6), Inches(2.65), Inches(1.55), Inches(0.85),
                 size=10, color=GREY, font="Geist", align=PP_ALIGN.CENTER)
        # 連線
        add_rect(s8, cx + Inches(0.1), Inches(3.53), Inches(0.03), Inches(0.2),
                 fill=color)
    else:
        # 下方
        add_text(s8, ph,
                 cx - Inches(0.6), Inches(4.15), Inches(1.55), Inches(0.35),
                 size=10, color=color, bold=True, font="JetBrains Mono",
                 align=PP_ALIGN.CENTER)
        add_text(s8, title,
                 cx - Inches(0.6), Inches(4.5), Inches(1.55), Inches(0.42),
                 size=14, bold=True, color=WHITE, font="Geist",
                 align=PP_ALIGN.CENTER)
        add_text(s8, desc,
                 cx - Inches(0.6), Inches(4.95), Inches(1.55), Inches(0.85),
                 size=10, color=GREY, font="Geist", align=PP_ALIGN.CENTER)
        # 連線
        add_rect(s8, cx + Inches(0.1), Inches(3.97), Inches(0.03), Inches(0.18),
                 fill=color)

add_text(s8, "共修復 26 個 Bug  ·  開發工具：Claude Code + Stitch MCP",
         Inches(0.55), Inches(6.75), Inches(12.23), Inches(0.45),
         size=13, color=GREY, align=PP_ALIGN.CENTER, font="JetBrains Mono")


# ══════════════════════════════════════════════════════
# Slide 9 ── 成果總結
# ══════════════════════════════════════════════════════
s9 = new_slide()
slide_header(s9, "08  /  SUMMARY")

add_text(s9, "成果總結",
         Inches(0.55), Inches(0.5), Inches(10), Inches(0.9),
         size=36, bold=True, color=WHITE, font="Geist")
divider(s9, Inches(1.45))

stats = [
    ("20+",  "RSS 訂閱來源",  CYAN),
    ("300",  "儀表板最大篇數",  GREEN),
    ("7",    "AI 自動分類",  VIOLET),
    ("$0",   "月營運費用",  AMBER),
]

for i, (num, label, color) in enumerate(stats):
    bx = Inches(0.55 + i * 3.15)
    by = Inches(1.75)
    bw = Inches(2.85)
    bh = Inches(2.2)
    add_rect(s9, bx, by, bw, bh, fill=SURFACE,
             line=color, line_w=Pt(1))
    add_rect(s9, bx, by, bw, Inches(0.06), fill=color)
    add_text(s9, num,
             bx, by + Inches(0.25), bw, Inches(1.0),
             size=52, bold=True, color=color, font="Geist",
             align=PP_ALIGN.CENTER)
    add_text(s9, label,
             bx, by + Inches(1.3), bw, Inches(0.6),
             size=14, color=WHITE, font="Geist",
             align=PP_ALIGN.CENTER)

divider(s9, Inches(4.1))

key_points = [
    "✅  完全本地運行，不依賴雲端 API，保護個人隱私",
    "✅  每日自動執行，免人工介入，持續累積知識",
    "✅  Glassmorphism UI，公開於 GitHub Pages 可分享給朋友",
    "✅  AI 輔助開發（Claude Code + Stitch），加速實作週期",
]

for i, pt in enumerate(key_points):
    add_text(s9, pt,
             Inches(0.75), Inches(4.35 + i * 0.6), Inches(11.8), Inches(0.52),
             size=15, color=WHITE, font="Geist")

# 網址
add_rect(s9, Inches(0.55), Inches(6.75), Inches(12.23), Inches(0.5),
         fill=RGBColor(0x0a, 0x1e, 0x30), line=CYAN_DIM, line_w=Pt(0.75))
add_text(s9, "🌐  https://Deathmars-512.github.io/ai-dashboard",
         Inches(0.85), Inches(6.8), Inches(11.5), Inches(0.42),
         size=14, color=CYAN, font="JetBrains Mono",
         align=PP_ALIGN.CENTER)


# ── 儲存 ─────────────────────────────────────────────
prs.save(OUT)
print(f"簡報已儲存：{OUT}")
