import feedparser
from app import database
import socket
from urllib.error import URLError

feedparser.USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"

def fetch_rss_feed(feed_url, source_name):
    """
    Fetches and processes a single RSS feed with robust error handling.
    """
    print(f"Fetching RSS feed for {source_name}...")
    try:
        feed = feedparser.parse(feed_url)
        if feed.bozo:
            raise feed.bozo_exception

        for entry in reversed(feed.entries):
            article_url = entry.link
            if not database.article_exists(article_url):
                title = entry.title
                content = entry.get('summary', title)
                pub_date = entry.get('published', None)
                database.add_article(
                    source=source_name,
                    url=article_url,
                    title=title,
                    content=content,
                    published_date=pub_date
                )
    except (TimeoutError, socket.timeout, URLError, Exception) as e:
        print(f"  ❌ ERROR: Could not fetch {source_name}. Reason: {e}. Skipping.")
        return