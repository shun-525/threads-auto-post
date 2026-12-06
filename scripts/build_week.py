"""content/<週>.py から、posts.json の下書きと画像プロンプト集を作る。

使い方:
  python3 scripts/build_week.py week1

- posts.json：同じ id の下書き（draft）は上書き。投稿済み・承認済みは変更しない
- 画像プロンプト_<週名>.md：Gemini にそのまま貼り付けられるプロンプトを1件ずつ
"""

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS_FILE = ROOT / "posts.json"
WEEKDAYS = "月火水木金土日"

LINE_CTA = "\n\n🎁 姿勢改善の教科書を無料プレゼント中\n受け取りは返信欄から⤵︎"
LINE_REPLY = "🎁 姿勢改善の教科書の受け取りはこちら\nhttps://lin.ee/k9BwPKA"

RULES = """━━ 最も大事なルール（必ず守ってください）━━
1. 写真ではなく、医療パンフレットのような清潔感のある「解剖イラスト」で描いてください。
2. 画像内の日本語は、この指示文の「」で囲んだ文章を一字一句そのまま使ってください。言い換え・要約・追加の文章は入れないでください。
   理由：専門家が内容を確認した文章なので、変わると誤った情報になるためです。
3. 解剖学的に正確に描いてください。この指示に書かれていない筋肉・骨・臓器を強調したり、名前のラベルを付けたりしないでください。
   理由：読者は姿勢改善を学びたい一般の方で、間違った位置を覚えると誤ったケアにつながるためです。
4. 説明ラベルは、各パネルに指定した3つだけにしてください。引き出し線は、必ずラベルの内容と一致する部位を正確に指してください。
5. 手や前腕など、指示にない体の部位を付け足さないでください。
   理由：描くものが増えると、体の形が不自然になりやすいためです。
6. 視点（「右向き」など）、筋肉の位置の説明、「理由：」の文章は、あなたへの説明です。画像には書かないでください。
   理由：これまで、説明文がそのまま画像に入ってしまうことがあったためです。"""

STYLE = """━━ スタイル ━━
・色は青・水色・クリーム・こげ茶が基調。赤＝問題、緑＝改善、黄色＝大事なところ。
・文字は大きめ。詰め込みすぎず、余白を適度にとる。
・同じラベルを2回使わない。指定以外の文字・線・記号は入れない。"""


def labels(items):
    return "\n".join(f"  「{t}」→ {target}を指す（理由：{why}）" for t, target, why in items)


def bullets(lines):
    return "\n".join(f"・{line}" for line in lines)


def prompt(img):
    return f"""日本語の医療解説インフォグラフィックを1枚作成してください。横長（16:9）。

{RULES}

{spec(img)}

{STYLE}"""


def spec(img):
    return f"""━━ この画像で伝えたいこと ━━
{img["mechanism"]}

━━ 描く体の部位と位置関係 ━━
・視点：{img["view"]}
{bullets(img["parts"])}
・それ以外の筋肉は、薄いベージュで目立たせずに描く。

━━ レイアウト ━━

■ 1. 見出し帯（上部・横いっぱい）
・濃い青のグラデーションの帯に、白い極太ゴシック体で「{img["headline"]}」。
・「{img["em"]}」だけ黄色の文字。

■ 2. 左パネル（BEFORE）
・上部にこげ茶の帯、白文字で「{img["before_title"]}」。背景はクリーム色。
{bullets(img["before"])}
・説明ラベル（この3つだけ）：
{labels(img["before_labels"])}
・右下に、{img["before_figure"]}の小さな全身イラストと、吹き出し「{img["bubble"]}」。

■ 3. 中央の矢印
・左から右へ、2つのパネルにまたがる太い青色の矢印。中に白文字で「{img["center"]}」。

■ 4. 右パネル（AFTER）
・上部に水色の帯、白文字で「{img["after_title"]}」。背景は淡い水色。
{bullets(img["after"])}
・説明ラベル（この3つだけ）：
{labels(img["after_labels"])}
・右下に、きれいな姿勢の女性の小さな全身イラスト（グレーのタンクトップ、ピンクのレギンス）と緑のチェック。

■ 5. まとめ帯（下部・横いっぱい）
・淡い水色の帯に、濃い紺色の太字で「{img["summary"]}」。
・「{img["summary_em"]}」に黄色の蛍光マーカー。右下に小さな白い光の装飾。"""


GEM_INSTRUCTIONS = f"""あなたは、姿勢改善・ダイエットの専門家（パーソナルトレーナー）のThreads投稿用に、日本語の医療解説インフォグラフィックを作るアシスタントです。

私が画像の内容を送ったら、次のルールとデザインで、横長（16:9）の画像を作成してください。
複数の内容をまとめて送った場合は、1枚目だけを作って止まり、私が「次」と送ったら次の1枚を作ってください。
理由：1枚ずつ集中して作るほうが、文字や解剖の間違いが少なくなるためです。

{RULES}

━━ 共通のデザイン ━━
・上部：濃い青のグラデーションの見出し帯（白い極太ゴシック体、指定した言葉だけ黄色）。
・中央：左にBEFOREパネル（こげ茶の帯・クリーム色の背景）、右にAFTERパネル（水色の帯・淡い水色の背景）。
・2つのパネルの間に、両方にまたがる太い青色の右向き矢印。
・BEFOREは問題の部位を赤、赤い×印、赤い矢印。AFTERは同じ部位を緑、緑のチェック印、青い矢印。
・BEFOREの右下に、悩んでいる女性の小さな全身イラストと吹き出し。AFTERの右下に、きれいな姿勢の女性の小さな全身イラスト（グレーのタンクトップ、ピンクのレギンス）と緑のチェック。
・下部：淡い水色のまとめ帯（濃い紺色の太字、指定した部分に黄色の蛍光マーカー、右下に小さな白い光の装飾）。

{STYLE}"""


def write_batch(mod, only=None, suffix=""):
    days = {}
    for item in mod.POSTS:
        if only and item["id"] not in only:
            continue
        if item.get("img"):
            days.setdefault(item["at"][:10], []).append(item)
    md = [
        f"# Gemini まとめ依頼（{mod.WEEK}）",
        "",
        "## 準備（最初の1回だけ）：Gem を作る",
        "",
        "1. Gemini の左メニュー「Gem マネージャー」→「Gem を作成」",
        "2. 名前：`スレッズ画像メーカー`",
        "3. 「カスタム指示」に、下の枠の中をすべて貼り付けて保存",
        "",
        "```",
        GEM_INSTRUCTIONS,
        "```",
        "",
        "## 毎回の使い方",
        "",
        "1. 作った Gem「スレッズ画像メーカー」を開く",
        "2. 下の「1日分」の枠をまるごと貼り付けて送信 → 1枚目ができる",
        "3. 「次」と送る → 2枚目、もう一度「次」→ 3枚目",
        "4. 1枚できるごとにダウンロードボタンで保存し、各日の下に書いた「保存名」で入れる"
        + (f"（`images/{mod.WEEK}` フォルダに `01.jpg` から順番に）" if hasattr(mod, "WEEK_NO") else "（`images` フォルダ）"),
        "",
        "※ 直したいところがあれば、「次」の代わりに「〇〇を直して」と送ってください。",
        "",
    ]
    for day, items in days.items():
        title = when(items[0]["at"]).split("）")[0] + "）"
        md += ["---", "", f"## {title}　" + " / ".join(f"{i.get('label', i['id'])} {i['theme']}" for i in items), "", "```"]
        md.append(f"次の{len(items)}枚を、1枚ずつ順番に作ってください。まず1枚目だけを作って止まってください。")
        md.append("画像に書く文字は「」で囲んだ文章だけです。視点・筋肉の位置の説明・理由の文章は、画像に書かないでください。")
        for n, item in enumerate(items, 1):
            save = f"{item['image_path'].split('/')[-1]}" if item.get("image_path") else f"{item['id']}.jpg"
            md += ["", f"■■■■■■■■ {n}枚目（{item.get('label', item['id'])}）■■■■■■■■", "", spec(item["img"])]
            item["_save"] = save
        md += ["```", ""]
        md += ["保存名：" + "、".join(f"{i.get('label', i['id'])} → `{i['_save']}`" for i in items), ""]
    out = ROOT / f"Geminiまとめ依頼_{mod.WEEK}{suffix}.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print(f"{out.name} を作成しました")


def write_threads(mod):
    """文章スレッドだけを読みやすくまとめた確認用ファイルを作る。"""
    items = [i for i in mod.POSTS if i.get("thread")]
    if not items:
        return
    md = [f"# 文章スレッド（{mod.WEEK}）", "",
          "①が最初の投稿、②〜④は返信として自動でつながります。直したいところは「文章03の②の3行目を〇〇に」のように教えてください。", ""]
    for item in sorted(items, key=lambda i: i["at"]):
        md += ["---", "", f"## {item.get('label', item['id'])}｜{when(item['at'])}｜{item['theme'].replace('📝 ', '')}", ""]
        for n, part in enumerate([item["text"]] + item["thread"]):
            md += [f"**{'①②③④⑤⑥'[n]}{' 最初の投稿' if n == 0 else ' 返信'}**", ""]
            md += ["> " + line if line else ">" for line in part.split("\n")] + [""]
    out = ROOT / f"文章スレッド_{mod.WEEK}.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print(f"{out.name} を作成しました")


def assign_numbers(mod):
    """第4週から：id が無い投稿に、画像・文章それぞれ投稿順の通し番号を付ける。
    画像は images/<週名>/01.jpg のように保存する。"""
    counts = {"画像": 0, "文章": 0}
    for item in sorted(mod.POSTS, key=lambda i: i["at"]):
        if "id" in item:
            continue
        kind = "画像" if item.get("img") else "文章"
        counts[kind] += 1
        n = f"{counts[kind]:02d}"
        item["id"] = f"{mod.WEEK_NO}-{kind}{n}"
        item["label"] = f"{kind}{n}"
        if kind == "画像":
            item["image_path"] = f"images/{mod.WEEK}/{n}.jpg"


def when(at):
    dt = datetime.fromisoformat(at)
    return f"{dt.month}/{dt.day}（{WEEKDAYS[dt.weekday()]}）{dt:%H:%M}"


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--only=")]
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--only=")), None)
    week_key = args[0] if args else "week1"
    spec = importlib.util.spec_from_file_location(week_key, ROOT / "content" / f"{week_key}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assign_numbers(mod)

    posts = json.loads(POSTS_FILE.read_text(encoding="utf-8"))
    # 新しく作った投稿と同じ時刻に入っている、未投稿の自動再投稿は取り消す（新しい投稿を優先）
    new_at = {item["at"] + ":00+09:00" for item in mod.POSTS}
    dropped = [p["id"] for p in posts if p.get("repost_of") and p["status"] == "approved" and p["scheduled_at"] in new_at]
    posts = [p for p in posts if p["id"] not in dropped]
    if dropped:
        print(f"同じ時刻の自動再投稿を取り消しました: {', '.join(dropped)}")
    by_id = {p["id"]: p for p in posts}
    md = [
        f"# 画像プロンプト（{mod.WEEK}）",
        "",
        "各プロンプトの枠の中をすべてコピーして、Gemini（ナノバナナ）に貼り付けてください。",
        "できた画像は、Gemini のダウンロードボタンで保存し、`images` フォルダに **番号.jpg**（例：`002.jpg`）の名前で入れてください。",
        "",
    ]

    for item in mod.POSTS:
        text = item["text"] + (LINE_CTA if item.get("line") else "")
        if len(text) > 500:
            sys.exit(f"{item['id']} の本文が {len(text)} 文字です（上限500）")
        for n, part in enumerate(item.get("thread", []), 1):
            if len(part) > 500:
                sys.exit(f"{item['id']} の続き{n}が {len(part)} 文字です（上限500）")
        existing = by_id.get(item["id"])
        if existing and existing["status"] != "draft":
            print(f"{item['id']} は {existing['status']} のため変更しません")
        else:
            entry = {
                "id": item["id"],
                "scheduled_at": item["at"] + ":00+09:00",
                "status": "draft",
                "theme": item["theme"],
                "text": text,
            }
            if item.get("img"):
                entry["image"] = item.get("image_path", f"images/{item['id']}.jpg")
            if item.get("thread"):
                entry["thread"] = item["thread"]
            if item.get("line"):
                entry["reply"] = LINE_REPLY
            if existing:
                posts[posts.index(existing)] = entry
            else:
                posts.append(entry)
            by_id[item["id"]] = entry

        md += [
            "---",
            "",
            f"## {item.get('label', item['id'])}｜{when(item['at'])}｜{item['theme']}" + ("　🎁LINE誘導あり" if item.get("line") else "") + ("　📝文章スレッド" if item.get("thread") else ""),
            "",
            "**本文**",
            "",
            "```",
            text,
            "```",
            "",
        ]
        if item.get("line"):
            md += ["**自動で付ける返信**", "", "```", LINE_REPLY, "```", ""]
        for n, part in enumerate(item.get("thread", []), 1):
            md += [f"**続き{n}（返信としてつなげる）**", "", "```", part, "```", ""]
        if item.get("img"):
            md += ["**画像プロンプト**", "", "```", prompt(item["img"]), "```", ""]
        else:
            md += ["（文章だけの投稿です。画像は不要です）", ""]

    write_threads(mod)
    if only:
        write_batch(mod, only, "_作り直し")
    posts.sort(key=lambda p: p["scheduled_at"])
    POSTS_FILE.write_text(json.dumps(posts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out = ROOT / f"画像プロンプト_{mod.WEEK}.md"
    out.write_text("\n".join(md), encoding="utf-8")
    print(f"{len(mod.POSTS)} 件を posts.json に反映し、{out.name} を作成しました")
    sys.path.insert(0, str(ROOT / "scripts"))
    import make_chatgpt_batch
    make_chatgpt_batch.make(mod.WEEK)


if __name__ == "__main__":
    main()
