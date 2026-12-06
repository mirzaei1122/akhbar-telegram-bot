
import os
import time
import json
import html
import requests
import feedparser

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

def load_seen():
    try:
        with open(SEEN_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f))
    except:
        return set()

def save_seen(seen):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(list(seen)[-3000:], f, ensure_ascii=False)

def send_news(source, entry):
    title = html.escape(entry.get("title", "خبر جدید"))
    link = entry.get("link", "")
    summary = entry.get("summary", "")
    summary = html.escape(
        " ".join(summary.split())[:350]
    )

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

def main():
    if not BOT_TOKEN:
        raise RuntimeError("Bot token is missing")

    seen = load_seen()

    while True:
        for source, url in FEEDS.items():
            try:
                feed = feedparser.parse(url)

                for entry in reversed(feed.entries[:30]):
                    link = entry.get("link", "")
                    if not link or link in seen:
                        continue

                    send_news(source, entry)
                    seen.add(link)
                    save_seen(seen)
                    print("Published:", source, entry.get("title"))

                    time.sleep(3)

            except Exception as error:
                print("Error:", source, error)

        time.sleep(300)

if __name__ == "__main__":
    main()
  
