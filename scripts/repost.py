"""予約がない投稿枠を、反応が良かった過去の投稿の「再投稿」で埋める。

threads_post.py から毎回呼ばれる。2日先までの枠（7:00 / 12:00 / 20:00）を見て、
何も入っていない枠があれば、過去の投稿から1件選んで承認済み（approved）として追加する。
一度承認して投稿した内容なので、あらためて承認は求めない（2026/12/6 ユーザー決定）。

枠ごとの選び方:
  7:00             … 画像の投稿（LINE誘導を付ける）
  20:00（火木土）   … 画像の投稿（腰の話を優先）
  それ以外の12:00/20:00 … 文章の投稿
候補: 投稿済みで、投稿から60日以上たったもの（足りなければ30日以上）。
      同じ投稿は90日以内に再投稿しない。
並び順: いいね + 返信×2 +（リポスト＋引用）×3 が大きい順（同点なら閲覧数）。
"""

from datetime import datetime, timedelta

SLOTS = [7, 12, 20]
LOOKAHEAD_DAYS = 2
MIN_AGE_DAYS = (60, 30)
REPOST_GAP = timedelta(days=90)
INSIGHTS_TTL = timedelta(days=7)
METRICS = ["views", "likes", "replies", "reposts", "quotes"]
LINE_CTA = "\n\n🎁 姿勢改善の教科書を無料プレゼント中\n受け取りは返信欄から⤵︎"
LINE_REPLY = "🎁 姿勢改善の教科書の受け取りはこちら\nhttps://lin.ee/k9BwPKA"
IMAGE_20_WEEKDAYS = {1, 3, 5}  # 火・木・土


def slot_kind(slot):
    if slot.hour == 7:
        return "line_image"
    if slot.hour == 20 and slot.weekday() in IMAGE_20_WEEKDAYS:
        return "image"
    return "text"


def score(p):
    m = p.get("insights") or {}
    return (m.get("likes", 0) + 2 * m.get("replies", 0) + 3 * (m.get("reposts", 0) + m.get("quotes", 0)),
            m.get("views", 0))


def refresh_insights(p, now, api, token):
    m = p.get("insights")
    if m and now - datetime.fromisoformat(m["fetched"]) < INSIGHTS_TTL:
        return
    try:
        res = api("GET", f"{p['threads_id']}/insights", {"metric": ",".join(METRICS), "access_token": token})
        values = {x["name"]: x["values"][0]["value"] for x in res.get("data", [])}
        p["insights"] = {**{k: values.get(k, 0) for k in METRICS}, "fetched": now.isoformat(timespec="seconds")}
    except Exception as e:  # 反応が取れなくても再投稿自体は止めない
        print(f"[{p['id']}] 反応の取得に失敗: {e}")


def make_entry(orig, slot, kind):
    text = orig["text"]
    if text.endswith(LINE_CTA):
        text = text[: -len(LINE_CTA)]
    entry = {
        "id": f"再{slot:%m%d-%H}-{orig['id']}",
        "scheduled_at": slot.isoformat(timespec="seconds"),
        "status": "approved",
        "theme": f"🔁 再投稿：{orig.get('theme', '')}",
        "repost_of": orig["id"],
    }
    if kind == "line_image":
        text += LINE_CTA
        entry["reply"] = LINE_REPLY
    if len(text) > 500:
        return None
    entry["text"] = text
    if orig.get("image"):
        entry["image"] = orig["image"]
    if orig.get("thread"):
        entry["thread"] = orig["thread"]
    return entry


def fill(posts, now, api=None, token=None, root=None):
    """空いている枠に再投稿を追加する。追加した件数を返す。"""
    taken = {p["scheduled_at"][:16] for p in posts}
    slots = []
    for d in range(LOOKAHEAD_DAYS + 1):
        day = (now + timedelta(days=d)).date()
        for h in SLOTS:
            slot = datetime(day.year, day.month, day.day, h, tzinfo=now.tzinfo)
            if slot > now and slot.isoformat()[:16] not in taken:
                slots.append(slot)
    if not slots:
        return 0

    recent = {p["repost_of"] for p in posts if p.get("repost_of")
              and now - datetime.fromisoformat(p["scheduled_at"]) < REPOST_GAP}
    originals = [p for p in posts if p["status"] == "posted" and p.get("threads_id") and not p.get("repost_of")
                 and p["id"] not in recent]
    if root is not None:
        originals = [p for p in originals if not p.get("image") or (root / p["image"]).exists()]

    added = 0
    for slot in slots:
        kind = slot_kind(slot)
        for min_age in MIN_AGE_DAYS:
            pool = [p for p in originals
                    if slot - datetime.fromisoformat(p["posted_at"]) >= timedelta(days=min_age)
                    and bool(p.get("image")) == (kind != "text")]
            if pool:
                break
        if not pool:
            print(f"{slot:%m/%d %H:%M} の枠：再投稿できる過去の投稿がありません")
            continue
        if api and token:
            for p in pool:
                refresh_insights(p, now, api, token)
        if kind == "image":  # 20時の画像は腰の話を優先
            pool.sort(key=lambda p: ("#腰痛" in p["text"] or "腰" in p.get("theme", ""), score(p)), reverse=True)
        elif kind == "text":  # 文章はスレッド形式を優先
            pool.sort(key=lambda p: (bool(p.get("thread")), score(p)), reverse=True)
        else:
            pool.sort(key=score, reverse=True)
        for orig in pool:
            entry = make_entry(orig, slot, kind)
            if entry:
                posts.append(entry)
                originals.remove(orig)
                added += 1
                print(f"{slot:%m/%d %H:%M} の枠に再投稿を追加：{orig['id']} {orig.get('theme', '')}")
                break
    posts.sort(key=lambda p: p["scheduled_at"])
    return added
