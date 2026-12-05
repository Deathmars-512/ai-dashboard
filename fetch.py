"""Phase 2：對 status='new' 的文章抓取全文，寫回 full_text。"""

import time
import logging
import requests
import trafilatura
from pathlib import Path

from db import get_conn, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(Path(__file__).parent / "logs" / "fetch.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

BATCH_SIZE = 50   # 每次最多處理幾篇（避免單次跑太久）
DELAY = 0.5       # 每篇之間等待秒數（避免對來源造成壓力）


_HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

CONNECT_TIMEOUT = 10        # 連線逾時（秒）
READ_TIMEOUT = 15           # 兩次收到資料之間的逾時（秒）
TOTAL_DEADLINE = 30         # 單篇下載總時限（秒），防止串流 / 慢速持續傳輸卡死
MAX_BYTES = 5 * 1024 * 1024 # 單篇最多下載 5MB
_ALLOWED_TYPES = ("text/html", "application/xhtml+xml", "text/plain", "application/xml", "text/xml")


def _download(url: str) -> bytes | None:
    """有逾時、總時限與大小上限的下載；非 HTML（音訊串流、PDF、影片等）直接放棄。"""
    with requests.get(
        url, headers=_HEADERS, timeout=(CONNECT_TIMEOUT, READ_TIMEOUT), stream=True
    ) as resp:
        if resp.status_code != 200:
            log.info(f"  HTTP {resp.status_code}")
            return None
        ctype = resp.headers.get("Content-Type", "").split(";")[0].strip().lower()
        if ctype and not ctype.startswith(_ALLOWED_TYPES):
            log.info(f"  非網頁內容（{ctype}），跳過")
            return None

        deadline = time.monotonic() + TOTAL_DEADLINE
        chunks, size = [], 0
        for chunk in resp.iter_content(chunk_size=64 * 1024):
            chunks.append(chunk)
            size += len(chunk)
            if size > MAX_BYTES:
                log.info(f"  內容超過 {MAX_BYTES // 1024 // 1024}MB，跳過")
                return None
            if time.monotonic() > deadline:
                log.info(f"  下載超過 {TOTAL_DEADLINE} 秒，跳過")
                return None
        return b"".join(chunks)


def fetch_full_text(url: str) -> tuple[str | None, str | None]:
    """回傳 (full_text, title)，title 在無 RSS 標題時才有值。"""
    try:
        # 不用 trafilatura.fetch_url()：遇到無限串流（如即時廣播）會永久卡住
        downloaded = _download(url)
        if not downloaded:
            return None, None

        result = trafilatura.bare_extraction(
            downloaded,
            url=url,
            include_comments=False,
            include_tables=False,
            with_metadata=True,
            as_dict=True,
        )
        if not result:
            return None, None
        text = result.get("text") or ""
        title = result.get("title") or ""
        return (text if text else None), (title if title else None)
    except Exception as e:
        log.warning(f"  抓取失敗 {url}：{e}")
        return None, None


def run(batch_size: int = BATCH_SIZE, priority_categories: list | None = None):
    init_db()
    conn = get_conn()

    if priority_categories:
        placeholders = ",".join("?" * len(priority_categories))
        rows = conn.execute(f"""
            SELECT a.id, a.url, a.title, a.source FROM articles a
            JOIN feeds f ON a.source = f.name AND f.active = 1
            WHERE a.status = 'new' AND f.category IN ({placeholders})
            ORDER BY COALESCE(a.published_at, a.collected_at) DESC
            LIMIT ?
        """, (*priority_categories, batch_size)).fetchall()
    else:
        # 新文章優先：積壓時才不會一直卡在處理舊文章
        rows = conn.execute(
            """SELECT id, url, title, source FROM articles WHERE status = 'new'
               ORDER BY COALESCE(published_at, collected_at) DESC LIMIT ?""",
            (batch_size,),
        ).fetchall()

    log.info(f"待抓取文章：{len(rows)} 篇")

    success, skipped = 0, 0
    for row in rows:
        display_title = (row["title"] or "（無標題）")[:60]
        log.info(f"[{row['source']}] {display_title}")
        text, extracted_title = fetch_full_text(row["url"])

        if text and len(text) > 100:
            if not row["title"] and extracted_title:
                conn.execute(
                    "UPDATE articles SET full_text = ?, title = ?, status = 'fetched' WHERE id = ?",
                    (text, extracted_title, row["id"]),
                )
            else:
                conn.execute(
                    "UPDATE articles SET full_text = ?, status = 'fetched' WHERE id = ?",
                    (text, row["id"]),
                )
            log.info(f"  OK，{len(text)} 字")
            success += 1
        else:
            conn.execute(
                "UPDATE articles SET status = 'fetch_failed' WHERE id = ?",
                (row["id"],),
            )
            log.info("  跳過（無法取得有效內文）")
            skipped += 1

        conn.commit()
        time.sleep(DELAY)

    conn.close()
    log.info(f"完成！成功 {success} 篇，跳過 {skipped} 篇")


if __name__ == "__main__":
    run()
