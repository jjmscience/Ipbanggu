import json
import os
import time
from datetime import datetime, timezone, timedelta
import requests

MEMBERS = {
    "정지민": "yKZx383DyGq4d",
    "최영서": "36lvX8DaWgvXd",
    "주원우": "a9L5PZYkyNawg",
    "서우석": "4WLxZaREk75ro",
}

# 멤버당 최근 몇 페이지까지 가져올지 (1페이지당 20편, 5페이지 = 최근 100편)
MAX_PAGES = 5
PAGE_SIZE = 20

DATA_FILE = "data/watcha_feed.json"
COOKIE = os.environ.get("WATCHA_COOKIE", "").strip()
if COOKIE.lower().startswith("cookie:"):
    COOKIE = COOKIE[7:].strip()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "application/vnd.frograms+json;version=21.0.0",
    "Referer": "https://pedia.watcha.com/",
    "Origin": "https://pedia.watcha.com",
    "x-watcha-client": "watcha-WebApp",
    "x-watcha-client-version": "2.1.0",
    "x-watcha-client-language": "ko",
    "x-watcha-client-region": "KR",
    "Cookie": COOKIE,
}


def fetch_member_ratings(user_id, max_pages=MAX_PAGES, size=PAGE_SIZE):
    results = []
    for page in range(1, max_pages + 1):
        url = (
            f"https://pedia.watcha.com/api/users/{user_id}/contents/movies/ratings"
            f"?page={page}&size={size}"
        )
        try:
            res = requests.get(url, headers=HEADERS, timeout=15)
        except Exception as e:
            print(f"[Error] {user_id} page {page}: {e}")
            break

        if res.status_code != 200:
            print(f"[Error] {user_id} page {page}: HTTP {res.status_code}")
            break

        data = res.json().get("result", {})
        items = data.get("result", [])
        if not items:
            break

        for item in items:
            content = item.get("content", {})
            user_action = item.get("user_content_action", {})
            rating = user_action.get("rating")
            if rating is None:
                continue

            poster_obj = content.get("poster") or {}
            poster_url = (
                poster_obj.get("hd")
                or poster_obj.get("large")
                or poster_obj.get("medium")
                or ""
            )

            comment_text = ""
            if isinstance(user_action.get("comment"), dict):
                comment_text = user_action["comment"].get("text", "") or ""
            elif isinstance(user_action.get("comment"), str):
                comment_text = user_action.get("comment", "")

            results.append({
                "title": content.get("title", ""),
                "year": str(content.get("year", "") or ""),
                "poster": poster_url,
                "rating": rating / 2.0,
                "comment": comment_text.strip(),
                "watchaCode": content.get("code", ""),
            })

        if len(items) < size:
            break
        time.sleep(0.5)

    return results


def main():
    kst = timezone(timedelta(hours=9))
    synced_at = datetime.now(kst).isoformat()

    all_items = []
    for name, uid in MEMBERS.items():
        if not uid or uid.startswith("여기에_"):
            print(f"[Skip] {name}: 왓챠 ID가 아직 입력되지 않았습니다.")
            continue

        member_ratings = fetch_member_ratings(uid)
        print(f"[OK] {name}: {len(member_ratings)}편 수집 완료")
        for r in member_ratings:
            r["member"] = name
            all_items.append(r)

    payload = {
        "syncedAt": synced_at,
        "totalCount": len(all_items),
        "items": all_items,
    }

    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"총 {len(all_items)}개의 왓챠피디아 별점을 {DATA_FILE}에 저장했습니다.")


if __name__ == "__main__":
    main()
