"""画像プロンプト_第N週.md から、ChatGPT に1枚ずつ送る依頼文をまとめたファイルを作る。
images/第N週/ にすでにある番号の画像は、作成済みとして除く。

使い方: python3 scripts/make_chatgpt_batch.py 第10週
（build_week.py を実行すると自動で作られます）
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def make(week):
    t = (ROOT / f"画像プロンプト_{week}.md").read_text(encoding="utf-8")
    items, rules, done = [], set(), []
    for s in re.split(r"\n## ", t):
        if not s.startswith("画像"):
            continue
        title = s.split("\n")[0]
        no = title[2:4]
        if (ROOT / "images" / week / f"{no}.jpg").exists():
            done.append(no)
            continue
        theme = title.split("｜")[2].replace("　🎁LINE誘導あり", "")
        p = re.findall(r"\*\*画像プロンプト\*\*\n\n```\n(.*?)```", s, re.S)[0]
        a, b = p.find("━━ 最も大事なルール"), p.find("━━ この画像で伝えたいこと")
        rules.add(p[a:b].strip())
        items.append((no, theme, p[b:].strip()))
    out = ROOT / f"ChatGPT依頼_{week}.md"
    if not items:
        out.unlink(missing_ok=True)
        return
    rule = rules.pop()
    md = [f"# ChatGPT 依頼文（{week}・あと{len(items)}枚）", "",
          "## 使い方",
          "1. ChatGPT で**新しいチャット**を開く",
          "2. 下の枠を1つコピーして送る → 画像が1枚できる",
          "3. **1枚できたら、毎回「新しいチャット」を開いてから**次の枠を送る（前の画像に引っぱられて、同じテーマや別テーマになるのを防ぐため）",
          "4. できた画像は、保存したままの名前で `ここに画像を入れる` フォルダへ（名前の変更はこちらでやります）",
          ""]
    if done:
        md += [f"※ 作成済みのため不要な番号：{'、'.join(done)}", ""]
    for no, theme, body in items:
        msg = ("日本語の医療解説インフォグラフィックを1枚作成してください。横長（16:9）。\n"
               "画像の前後に説明文は不要です。「━━」で始まる見出しは画像に書かないでください。\n\n"
               f"{rule}\n\n{body}\n")
        md += ["---", "", f"## 【画像{no}】{theme}", "", "```", msg + "```", ""]
    out.write_text("\n".join(md), encoding="utf-8")
    print(f"{out.name} を作成しました（{len(items)}枚）")


if __name__ == "__main__":
    make(sys.argv[1])
