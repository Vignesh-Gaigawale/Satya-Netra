from datetime import datetime, timedelta, timezone

import requests


class TwitterIngestor:
    def __init__(self, bearer_token=""):
        self.bearer_token = bearer_token

    def fetch(self, query, limit=25):
        if not _configured_secret(self.bearer_token):
            return demo_posts("twitter", limit)
        url = "https://api.twitter.com/2/tweets/search/recent"
        params = {
            "query": query,
            "max_results": max(10, min(limit, 100)),
            "tweet.fields": "created_at,lang,author_id,public_metrics,conversation_id,referenced_tweets",
            "expansions": "author_id",
            "user.fields": "username,name,created_at,public_metrics,verified",
        }
        try:
            response = requests.get(url, headers={"Authorization": f"Bearer {self.bearer_token}"}, params=params, timeout=20)
            response.raise_for_status()
        except requests.RequestException:
            return demo_posts("twitter", limit)
        payload = response.json()
        users = {u["id"]: u for u in payload.get("includes", {}).get("users", [])}
        posts = []
        for item in payload.get("data", []):
            author = users.get(item.get("author_id"), {})
            posts.append(
                {
                    "platform": "twitter",
                    "external_id": item["id"],
                    "author_id": item.get("author_id", "unknown"),
                    "author_name": author.get("username", ""),
                    "text": item.get("text", ""),
                    "language": item.get("lang"),
                    "created_at": item.get("created_at"),
                    "raw": item,
                }
            )
        return posts


class InstagramIngestor:
    def __init__(self, access_token="", account_id=""):
        self.access_token = access_token
        self.account_id = account_id

    def fetch(self, hashtag, limit=25):
        if not _configured_secret(self.access_token) or not _configured_secret(self.account_id):
            return demo_posts("instagram", limit)
        search_url = "https://graph.facebook.com/v20.0/ig_hashtag_search"
        try:
            search = requests.get(
                search_url,
                params={"user_id": self.account_id, "q": hashtag, "access_token": self.access_token},
                timeout=20,
            )
            search.raise_for_status()
        except requests.RequestException:
            return demo_posts("instagram", limit)
        data = search.json().get("data", [])
        if not data:
            return []
        hashtag_id = data[0]["id"]
        media_url = f"https://graph.facebook.com/v20.0/{hashtag_id}/recent_media"
        try:
            media = requests.get(
                media_url,
                params={
                    "user_id": self.account_id,
                    "fields": "id,caption,media_url,permalink,timestamp,username,comments_count,like_count",
                    "limit": min(limit, 50),
                    "access_token": self.access_token,
                },
                timeout=20,
            )
            media.raise_for_status()
        except requests.RequestException:
            return demo_posts("instagram", limit)
        return [
            {
                "platform": "instagram",
                "external_id": item["id"],
                "author_id": item.get("username", "unknown"),
                "author_name": item.get("username", ""),
                "text": item.get("caption", ""),
                "media_url": item.get("media_url", ""),
                "created_at": item.get("timestamp"),
                "raw": item,
            }
            for item in media.json().get("data", [])
        ]


def demo_posts(platform, limit):
    seed = [
        "Breaking! यह खबर तुरंत शेयर करो #ElectionWatch #Viral",
        "Fake video spreading panic in Mumbai #FactCheck #Mumbai",
        "அவசரம் இந்த செய்தியை பகிரவும் #TamilNadu #Alert",
        "বাংলা সংবাদ নিয়ে গুজব ছড়াচ্ছে #Kolkata #FactCheck",
        "Boycott call amplified by newly created accounts #Boycott #Trend",
    ]
    now = datetime.now(timezone.utc)
    rows = []
    for idx in range(limit):
        text = seed[idx % len(seed)]
        rows.append(
            {
                "platform": platform,
                "external_id": f"demo-{platform}-{idx}",
                "author_id": f"user-{idx % 7}",
                "author_name": f"source_{idx % 7}",
                "text": text,
                "created_at": (now - timedelta(minutes=idx % 25)).isoformat(),
                "raw": {"demo": True},
            }
        )
    return rows


def _configured_secret(value):
    value = (value or "").strip()
    if not value:
        return False
    return not value.upper().startswith(("PASTE_", "CHANGE_ME", "YOUR_", "TODO"))
