# AI 每日摘要儀表板 — 完整執行計畫

一份個人用、每天自動把 AI 相關文章蒐集回來、用「本地 AI」整理成中文重點，並呈現在一個網頁儀表板上的專案計畫。
這份文件是「邊做邊對照」的路線圖：每個階段都標了「目標 / 要建什麼 / 怎麼驗收 / 丟給 Claude Code 的指令」。

---

## 1. 專案定位（先記住這些前提）

- **誰看**：只給你自己看的個人儀表板（不對外發佈）。
- **內容形式**：高品質的中文重點摘要（3～5 段），不是逐字翻譯、也不是完整改寫長文。
- **AI 路線**：本地 AI（Ollama + Qwen），免費、離線、隱私 100%。
- **不需要 Docker**：個人單機 + 本地 GPU，原生安裝最省事（Docker 反而會卡 GPU 與排程）。
- **來源策略**：以 RSS 為主線；IG / Facebook 放生（無公開搜尋 API、爬蟲違規又被擋）；Threads 列為之後可選的第二階段。

### 關鍵分工：這個專案有「兩個 AI」，角色完全不同

| | 角色 | 何時用 | 性質 |
|---|---|---|---|
| **Claude Code** | 蓋房子的工人 | 開發、寫程式、除錯階段 | 雲端、要額度、蓋完就不太用 |
| **Ollama + Qwen** | 每天住在裡面跑摘要的引擎 | 系統每天運轉時 | 本地、免費、離線 |

一句話：花一點 Claude 額度把系統蓋好，之後它靠本地免費 AI 天天自己運轉。

---

## 2. 你的環境

- CPU：i7-14700
- 記憶體：DDR4 16GB
- 顯卡：RTX 5060（約 8GB VRAM）
- 系統：Windows
- 開發工具：VSCode + Claude Code

對「摘要」這種任務，這台機器綽綽有餘。摘要是批次處理，不在乎即時速度，慢一點完全沒差。

---

## 3. 整體架構

### 每日自動流程（主 pipeline）

```
工作排程器（每天定時）
        │
        ▼
1. 收集 RSS（feedparser）──→ 2. 去重比對（SQLite：這篇看過了嗎？）
        │
        ▼
3. 抓取全文（trafilatura，去廣告／選單，只留內文）
        │
        ▼
4. 相關性評分（本地 Qwen 打分，低分丟掉）
        │
        ▼
5. 生成中文摘要（本地 Qwen）
        │
        ▼
6. 存進資料庫（SQLite）
        │
        ▼
7. 產生儀表板頁面（index.html）
        │
        ▼
   你早上打開瀏覽器閱讀
```

### 來源發現循環（讓來源清單自己長大）

這是「我不知道有什麼好網站」的解法——不要一次把來源訂死，而是讓系統自己挖：

```
廣撒網（HN / Reddit / Google News AI 主題 = 別人幫你篩好的文章流）
        │
        ▼
Qwen 評分相關性 ──→ 記錄「哪些網域一直冒出好文章」
        │                          │
        ▼                          ▼
   低分丟掉                出現越多次／你越常看 → 自動升級成正式追蹤來源
                                   │
                                   ▼
                          來源清單越用越準、會自己擴張
```

---

## 4. 技術選型

全後端用 Python，套件都很成熟：

- **收集**：`feedparser`（讀 RSS）
- **抓全文**：`trafilatura`（從網址抽乾淨內文）
- **去重 + 儲存**：`sqlite3`（Python 內建，不用裝資料庫伺服器）
- **本地 AI**：`ollama` 官方 Python 套件，呼叫 `localhost:11434` 上的 Qwen
- **前端**：Python 直接產出一個 `index.html`（雙擊就能開，不用架伺服器）
- **排程**：Windows 內建「工作排程器」，每天定時跑一次主腳本
- **隔離環境**：`venv`（或更快的 `uv`），不污染系統 Python

---

## 5. 資料庫設計（SQLite，兩張表就夠）

**`feeds`（來源清單）**

| 欄位 | 說明 |
|---|---|
| id | 主鍵 |
| name | 來源名稱 |
| feed_url | RSS 網址 |
| site_url | 網站首頁 |
| category | 分類（新聞／研究／電子報／社群…） |
| active | 是否啟用 |
| avg_score | 這個來源的平均相關性分數 |
| promoted | 是否由「發現循環」自動升級而來 |

**`articles`（文章）**

| 欄位 | 說明 |
|---|---|
| id | 主鍵 |
| url | 文章網址（設為 UNIQUE，用來去重） |
| source | 來自哪個 feed |
| domain | 網域（用來做頻率挖掘） |
| title | 標題 |
| published_at | 發佈時間 |
| full_text | trafilatura 抓的內文 |
| relevance_score | Qwen 打的相關性分數 |
| ai_summary | Qwen 生成的中文摘要 |
| collected_at | 蒐集時間 |
| status | 狀態（new / summarized / skipped） |

---

## 6. 分階段執行計畫

建議照順序做，每個階段都先「能跑、能驗收」再往下走。

### Phase 0 — 環境準備

**目標**：所有工具就位，能跑一句 Python 也能跟本地 Qwen 對話。

要建什麼：
1. 裝好 Python、VSCode、Claude Code。
2. 到 ollama.com 下載 Windows 版 Ollama 並安裝。
3. 拉一個 Qwen 模型（去 ollama.com/library 看當下最新的 Qwen tag，挑 7B～9B 尺寸）：
   ```
   ollama pull qwen3
   ```
4. 建專案資料夾與虛擬環境：
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install feedparser trafilatura ollama
   ```

怎麼驗收：
- 終端機跑 `ollama run qwen3` 能用中文對話。
- Python 裡 `import ollama` 不報錯。

### Phase 1 — 收集與儲存

**目標**：能從一份 RSS 清單抓回文章、存進 SQLite、且重複的不會重存。

要建什麼：
- 建立 `feeds` 與 `articles` 兩張表。
- 用 `feedparser` 逐一讀取 feeds，把新文章寫進 `articles`（用 url 去重）。

怎麼驗收：跑一次，資料庫裡出現一批文章；再跑一次，數量不會暴增（去重有效）。

丟給 Claude Code 的指令範例：
> 幫我建一個 Python 專案，用 feedparser 讀取一份 RSS 清單，把新文章存進 SQLite 的 articles 表，url 設 UNIQUE 來去重。先用我給的幾個 feed 測試。

### Phase 2 — 抓取全文

**目標**：對每篇新文章，抓回乾淨的內文（去掉廣告、選單、推薦區）。

要建什麼：用 `trafilatura` 對 `url` 取內文，寫回 `full_text`。

怎麼驗收：隨機看幾筆 `full_text`，是文章正文而不是一堆網站雜訊。

### Phase 3 — 本地 AI 摘要

**目標**：讓本地 Qwen 把每篇 `full_text` 變成中文重點摘要。

要建什麼：透過 `ollama` 套件呼叫 Qwen，套用下方的摘要 prompt，結果寫回 `ai_summary`。

怎麼驗收：摘要是通順的繁體中文、抓到重點、長度穩定。

### Phase 4 — 儀表板頁面

**目標**：產生一個你每天打開來掃的 `index.html`。

要建什麼：從 SQLite 讀出最近的文章，產生卡片式頁面——每張卡片有標題、來源、時間、中文摘要、原文連結。依日期分組、新的在上面。

設計重點（為了「掃得快」）：
- 一眼能看完標題 + 摘要。
- 想深入再點原文連結。
- 可加上來源或分類的篩選。

> 想要更進階的版面與互動，這一塊很適合交給 Claude Code 搭配前端設計來做。

### Phase 5 — 自動化

**目標**：每天早上不用手動，頁面已經更新好。

要建什麼：把「收集 → 抓全文 → 評分 → 摘要 → 生成頁面」串成一支主腳本，用 **Windows 工作排程器** 設定每天定時執行（記得在排程裡指定 venv 的 Python）。

怎麼驗收：隔天早上打開 `index.html`，看到昨天到今天的新摘要。

### Phase 6 — 來源發現機制（讓清單自己長大）

**目標**：系統能自己找到你還不知道的好來源。

要建什麼：
1. **自動找 feed**：給一個網站網址，程式從 HTML 的 `<head>` 抓出它宣告的 RSS 連結——你只要知道網站，不用知道 feed 網址。
2. **發現引擎當種子**：把 Hacker News、Reddit（r/MachineLearning、r/LocalLLaMA）、Google News 的 AI 主題當來源，引進大量你沒看過的網域。
3. **網域頻率挖掘**：統計哪些 `domain` 一直冒出高分文章，超過門檻就自動加進 `feeds` 並標記 `promoted`。
4. **相關性評分**：Phase 3 之前先讓 Qwen 對每篇打 `relevance_score`，低分直接 `skipped`，不浪費算力去摘要。

### Phase 7 —（可選）Threads / 公開化

- **Threads**：若有某幾個帳號是你只在脆上才追得到的，可用 Meta 官方 Threads API 的關鍵字搜尋；但要先到 Meta 開發者後台註冊 app 並通過 App Review 才能搜別人的公開貼文，且有查詢次數上限。值不值得看你有多需要。
- **公開化**：哪天想從「自己電腦」搬到「公開網站」，那時再考慮容器化部署、改用雲端 API、加上前端主題等。屆時 Docker 才開始有意義。

---

## 7. 摘要 Prompt 範例（給 Qwen 用）

可以這樣設計系統提示，確保輸出穩定的繁體中文重點：

```
你是一位 AI 領域的中文編輯。請閱讀以下文章，輸出繁體中文的重點摘要。

要求：
- 3～5 段，每段聚焦一個重點。
- 用台灣慣用的繁體中文與術語。
- 只根據文章內容，不要杜撰或補充外部資訊。
- 開頭一句點出這篇在講什麼，後面補關鍵細節與影響。
- 不要加開場白或結語，直接給摘要。

文章標題：{title}
文章內文：
{full_text}
```

相關性評分也可以用類似手法：請 Qwen 回一個 0～10 的分數，判斷文章和「AI 工具、技術趨勢、應用案例」的相關程度，只回數字。

---

## 8. 目前啟用的來源清單（2026-06-28 更新）

共 5 個分類、29 個來源：

- **新聞**：TechCrunch AI、The Verge、VentureBeat AI、Ars Technica、MIT Tech Review、The Decoder
- **研究**：Hugging Face Blog、Google DeepMind
- **社群**：Hacker News
- **中文**：iThome、AI郵報、TechNews 科技新報、AppWorks Blog、資訊人權貴、電腦玩物、Star Rocket Blog、KOC、TechOrange、閱讀前哨站、Huli's Blog
- **大神**：Simon Willison、Andrej Karpathy、One Useful Thing、Sebastian Raschka、Chip Huyen、Interconnects、Import AI、Eugene Yan

> 原「台灣大神」分類已於 2026-06-28 合併入「中文」。

---

## 9. 建議的開工順序（總結）

1. **Phase 0**：環境就位（最重要，別跳）。
2. **Phase 1 + 2**：先把「抓得到文章、存得進去、抓得到全文」跑通。
3. **Phase 3**：接上本地 Qwen 做摘要——這時就有產出了。
4. **Phase 4**：做出能看的頁面。
5. **Phase 5**：自動化，讓它每天自己跑。
6. **Phase 6**：再加上發現機制，讓來源自己長大。
7. **Phase 7**：之後想擴充再說。

做完 1～5 你就已經有一個每天自動更新的個人 AI 摘要儀表板了；6 是讓它越來越聰明；7 是未來性。

---

## 10. 給 Claude Code 的第一步指令（可直接貼）

> 我要做一個個人用的「每日 AI 文章摘要儀表板」，跑在我的 Windows 電腦上，用本地 Ollama + Qwen 做中文摘要。請先幫我：
> 1. 建立專案資料夾結構與 Python 虛擬環境。
> 2. 安裝 feedparser、trafilatura、ollama。
> 3. 建好 SQLite 的 feeds 與 articles 兩張表（schema 我會貼給你）。
> 4. 寫第一版 collect.py：讀取 feeds 表裡的 RSS，把新文章用 url 去重後存進 articles。
> 先做這些，跑通後我們再接全文抓取與摘要。
```
（把這份文件第 5 節的 schema 一起貼給它，它就能直接動工。）
```

---

## 11. 變更紀錄

| 日期 | 異動內容 |
|------|----------|
| 2026-06-17 | 儀表板 Header 免責聲明補上「非商業用途」（generate.py + index.html） |
| 2026-06-17 | 新增中文來源：AI郵報 (https://www.aiposthub.com/rss/)，繁體中文 AI 新聞站 |
| 2026-06-17 | 儀表板改為顯示近 60 天文章，取消 200 篇硬上限（各來源公平競爭版面） |
| 2026-06-17 | main.py PRIORITY_CATS 加入「中文」，確保 AI郵報 / iThome 每日優先處理 |
| 2026-06-17 | Bug#20 修復：AI 摘要含 `{` `}` 會導致 HTML.format() 崩潰，補 &#123;/&#125; 跳脫 |
| 2026-06-17 | Bug#21 修復：.clamp CSS 的 white-space:normal 蓋掉 pre-line，折疊摘要段落消失 |
| 2026-06-17 | 儀表板上限調整為「60 天內最多 300 篇」，新文章依時間取代最舊的 |
| 2026-06-17 | 確認 Windows 工作排程器已設定（任務名稱：AI每日摘要儀表板），每天 09:00 自動執行，需保持 Windows 登入狀態 |
| 2026-06-17 | 新增來源：TechNews 科技新報（中文）、Star Rocket Blog（台灣大神），兩者 RSS 均正常，各取得 15 / 10 篇 |
| 2026-06-17 | discover.py 自動發現 finance.technews.tw 並加入 feeds（科技新報財經子站） |
| 2026-06-17 | UI：移除篩選列的「台灣大神」標籤按鈕（generate.py + index.html） |
| 2026-06-17 | 新增 Stitch（Google）MCP 伺服器設定至 Claude Code local config（專案：AI查詢系統），transport: http，用於下次 session 讀取 Stitch UI 設計並套用至 generate.py |
| 2026-06-28 | 「台灣大神」分類合併入「中文」，main.py PRIORITY_CATS 更新為 `["大神", "中文"]` |
| 2026-06-28 | 新增 4 個中文來源：KOC、TechOrange、閱讀前哨站、Huli's Blog |
| 2026-06-28 | fetch.py 改用 `bare_extraction(as_dict=True, with_metadata=True)` 提取標題，加入 requests fallback 處理擋 trafilatura UA 的網站 |
| 2026-06-28 | collect.py 新增 sitemap 收集器（`collect_sitemap_feed()`），支援無 RSS 但有 sitemap 的來源，透過 `feeds.feed_type='sitemap'` 啟用 |
| 2026-06-28 | thisweb.dev 評估後放棄（Vercel Bot Protection 擋所有程式化請求），停用並清除暫存資料 |
| 2026-06-28 | 新增 `來源清單.md`：所有啟用來源的人工可讀清單，含名稱、網站、RSS URL，依分類整理 |
