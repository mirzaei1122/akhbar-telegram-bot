import os
import re
import json
import html
import time
import requests
import feedparser
from datetime import datetime, timezone

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHANNEL_ID = "@AkharinKhabarIran1"

FEEDS = {
    "ایسنا": "https://www.isna.ir/rss",
    "مهر": "https://www.mehrnews.com/rss",
    "تسنیم": "https://www.tasnimnews.ir/fa/rss/feed/0/0/8/1/TopStories",
    "بی‌بی‌سی فارسی": "https://feeds.bbci.co.uk/persian/rss.xml",
    "ایرنا": "https://news.google.com/rss/search?q=site%3Airna.ir&hl=fa&gl=IR&ceid=IR%3Afa",
    "ایران اینترنشنال": "https://news.google.com/rss/search?q=site%3Airanintl.com&hl=fa&gl=IR&ceid=IR%3Afa",
    "CNN": "https://news.google.com/rss/search?q=site%3Acnn.com+Iran&hl=fa&gl=IR&ceid=IR%3Afa"
}

SEEN_FILE = "seen.json"
MAX_SEEN = 3000


def load_state():
    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"initialized": False, "seen": []}


def save_state(state):
    state["seen"] = state["seen"][-MAX_SEEN:]
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


def clean_text(value):
    value = re.sub(r"<[^>]+>", " ", value or "")
    value = html.unescape(value)
    return " ".join(value.split())[:500]


def send_news(source, entry):
    title = html.escape(entry.get("title", "خبر جدید"))
    link = entry.get("link", "")
    summary = html.escape(clean_text(entry.get("summary", "")))

    message = (
        f"📰 <b>{title}</b>\n\n"
        f"{summary}\n\n"
        f"📌 منبع: {source}\n"
        f"🔗 <a href=\"{html.escape(link, quote=True)}\">ادامه خبر</a>\n\n"
        f"📡 @AkharinKhabarIran1"
    )

    response = requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        data={
            "chat_id": CHANNEL_ID,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        },
        timeout=30
    )

    response.raise_for_status()

    result = response.json()
    if not result.get("ok"):
        raise RuntimeError("Telegram rejected the message")


def main():
    if not BOT_TOKEN:
        raise RuntimeError("Telegram token is missing")

    state = load_state()
    seen = set(state["seen"])
    articles = []
    successful_feeds = 0

    for source, url in FEEDS.items():
        try:
            feed = feedparser.parse(url)

            if getattr(feed, "bozo", False) and not feed.entries:
                continue

            successful_feeds += 1

            for entry in feed.entries[:30]:
                link = entry.get("link", "").strip()

                if not link:
                    continue

                if not state["initialized"]:
                    seen.add(link)
                    continue

                if link in seen:
                    continue

                published = entry.get("published_parsed")
                timestamp = time.mktime(published) if published else 0

                articles.append((timestamp, source, entry, link))

        except Exception as error:
            print("Feed error:", source, error)

    if not state["initialized"]:
        if successful_feeds:
            state["initialized"] = True
            state["seen"] = list(seen)[-MAX_SEEN:]
            save_state(state)
            print("Initial setup completed. Old news skipped.")
        else:
            raise RuntimeError("All news feeds failed")

        return

    articles.sort(key=lambda item: item[0])

    for timestamp, source, entry, link in articles:
        try:
            send_news(source, entry)
            seen.add(link)
            print("Published:", source, entry.get("title"))

            time.sleep(2)

        except Exception as error:
            print("Publish error:", error)
            break

    state["seen"] = list(seen)[-MAX_SEEN:]
    save_state(state)


if __name__ == "__main__":
    main()
