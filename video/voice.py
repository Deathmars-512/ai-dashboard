"""依 narration.json 用 edge-tts 產生每段旁白 mp3。

注意：旁白文字會送到微軟的語音服務（只含功能介紹，不含個資）。
用法（需在已安裝 edge-tts 的 Python 執行）：
    python video/voice.py <輸出資料夾>
"""

import asyncio
import json
import sys
from pathlib import Path

import edge_tts

HERE = Path(__file__).resolve().parent


async def main(out_dir: Path):
    cfg = json.loads((HERE / "narration.json").read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    for key, text in cfg["lines"].items():
        path = out_dir / f"{key}.mp3"
        tts = edge_tts.Communicate(text, cfg["voice"], rate=cfg["rate"])
        await asyncio.wait_for(tts.save(str(path)), timeout=60)
        print(f"{key}: {path.name}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("用法：python voice.py <輸出資料夾>")
    asyncio.run(main(Path(sys.argv[1])))
