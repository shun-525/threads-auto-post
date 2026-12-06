"""画像プロンプト_第N週.md から、ChatGPT に1回貼るだけの「まとめ依頼文」を作る。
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
    rule = rules.pop().replace("━━ 最も大事なルール（必ず守ってください）━━", "━━ 全画像共通のルール（必ず守ってください）━━")
    nos = [no for no, _, _ in items]
    prompt = (
        f"これから、日本語の医療解説インフォグラフィックを{len(items)}枚、1枚ずつ作ってもらいます。すべて横長（16:9）です。\n\n"
        "━━ 進め方 ━━\n"
        f"・まず【画像{nos[0]}】だけを作ってください。\n"
        "・そのあと私が「【画像○○】を作って」と番号を送ったら、その番号の画像を1枚だけ作ってください。\n"
        "・各画像は、下の「全画像共通のルール」と、その番号の指示だけで作ってください。ほかの番号の内容や、指示にないテーマは絶対に混ぜないでください。\n"
        "・画像の前後に説明文は不要です。\n"
        "・「【画像○○】」などの番号や、「━━」で始まる見出しは、画像に書かないでください。\n\n"
        + rule + "\n"
        + "".join(f"\n==============================\n【画像{no}】{theme}\n==============================\n{body}\n" for no, theme, body in items)
        + f"\n以上です。では【画像{nos[0]}】を作ってください。\n"
    )
    md = [f"# ChatGPT まとめ依頼（{week}・画像{len(items)}枚）", "",
          "## 使い方",
          "1. ChatGPT で**新しいチャット**を開く",
          f"2. 下の「① 最初に貼る文」の枠を**全部コピーして送る** → 画像{nos[0]}ができる",
          "3. 続けて「② 2枚目から送る文」を**上から1行ずつ**送る（番号を指定するので、テーマがずれにくい）",
          "4. できた画像は、保存したままの名前で `ここに画像を入れる` フォルダへ（名前の変更はこちらでやります）",
          "5. 気に入らないときは「やり直し」と送る",
          ""]
    if done:
        md += [f"※ 作成済みのため不要な番号：{'、'.join(done)}", ""]
    md += ["※ 途中で別のテーマに逸れ始めたら、新しいチャットで①を貼り直し、続きの番号から送ってください。", "",
           "---", "", "## ① 最初に貼る文", "", "```", prompt + "```", "", "---", "", "## ② 2枚目から送る文（1行ずつ）", ""]
    for no, theme, _ in items[1:]:
        md += [f"{theme}", "```", f"最初の指示の【画像{no}】を作ってください。", "```", ""]
    out.write_text("\n".join(md), encoding="utf-8")
    print(f"{out.name} を作成しました（{len(items)}枚）")


if __name__ == "__main__":
    make(sys.argv[1])
