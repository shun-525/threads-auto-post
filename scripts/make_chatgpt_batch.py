"""画像プロンプト_第N週.md から、ChatGPT に1枚ずつ貼る依頼文をまとめたファイルを作る。

使い方: python3 scripts/make_chatgpt_batch.py 第10週 [作らない番号,...]
例:     python3 scripts/make_chatgpt_batch.py 第10週 06,10
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
week = sys.argv[1]
skip = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else set()
t = (ROOT / f"画像プロンプト_{week}.md").read_text(encoding="utf-8")

items, rules = [], set()
for s in re.split(r"\n## ", t):
    if not s.startswith("画像"):
        continue
    title = s.split("\n")[0]
    no = title[2:4]
    if no in skip:
        continue
    theme = title.split("｜")[2].replace("　🎁LINE誘導あり", "")
    p = re.findall(r"\*\*画像プロンプト\*\*\n\n```\n(.*?)```", s, re.S)[0]
    a, b = p.find("━━ 最も大事なルール"), p.find("━━ この画像で伝えたいこと")
    rules.add(p[a:b].strip())
    items.append((no, theme, p[b:].strip()))
assert len(rules) == 1
rule = rules.pop()

first_no = items[0][0]
md = [f"# ChatGPT 依頼文（{week}・画像{len(items)}枚）", "",
      "## 使い方",
      "1. ChatGPT で**新しいチャット**を開く",
      f"2. 下の枠を**上から1つずつ**コピーして送る（1回送るごとに画像が1枚できます）",
      "3. できた画像は、保存したままの名前で `ここに画像を入れる` フォルダへ（名前の変更はこちらでやります）",
      "4. 気に入らないときは「やり直し」と送る",
      "", "※ 1枚ずつ内容をすべて送るので、ChatGPT が別のテーマに逸れにくくなります。",
      "※ 作成済みのため不要な番号：" + ("、".join(sorted(skip)) if skip else "なし"), ""]
for i, (no, theme, body) in enumerate(items):
    head = ("これから、日本語の医療解説インフォグラフィックを1枚ずつ作ってもらいます。すべて横長（16:9）です。\n"
            "このあと送る画像も、下の「全画像共通のルール」を必ず守ってください。\n\n" + rule) if i == 0 else \
           "最初に送った「全画像共通のルール」を守って、次の1枚を作ってください。前の画像の内容は混ぜないでください。"
    msg = (f"{head}\n\n日本語の医療解説インフォグラフィックを1枚作成してください。横長（16:9）。\n"
           "画像の前後に説明文は不要です。「━━」で始まる見出しは画像に書かないでください。\n\n"
           f"{body}\n")
    md += ["---", "", f"## 【画像{no}】{theme}", "", "```", msg + "```", ""]
(ROOT / f"ChatGPT依頼_{week}.md").write_text("\n".join(md), encoding="utf-8")
print(f"ChatGPT依頼_{week}.md を作成しました（{len(items)}枚）")
