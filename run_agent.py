import time
import asyncio
import os
import sys
from dotenv import load_dotenv
from app import database, main_processor, telegram_bot
from collectors import rss_collector, telegram_collector

load_dotenv(override=True)

FEEDS_TO_MONITOR = {
    "coindesk": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "theblock": "https://www.theblock.co/rss.xml",
    "reuters_business": "https://feeds.feedburner.com/reuters/businessNews",
    "bloomberg_markets": "https://feeds.bloomberg.com/markets/news.rss",
    "prnewswire_financial": "https://www.prnewswire.com/rss/financial-services-latest-news/financial-services-latest-news-list.rss",
    "cnbc_top_news": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
}
MAIN_CHECK_INTERVAL = 180

async def run_collection_cycle():
    print("\n🔄 Running collection cycle...")
    for name, url in FEEDS_TO_MONITOR.items():
        rss_collector.fetch_rss_feed(url, name)
    await telegram_collector.fetch_telegram_messages()
    print("✅ Collection complete.")

def run_ai_processing_and_alerting():
    relevant_articles = main_processor.find_relevant_articles()
    if not relevant_articles:
        print("No new relevant articles found to analyze.")
        return
    print(f"\n🔬 Found {len(relevant_articles)} relevant articles. Now generating summaries...")
    for article in relevant_articles:
        analysis_result = main_processor.analyze_and_summarize_article(article)
        simple_message = telegram_bot.format_alert(article, analysis_result)
        telegram_bot.send_message(simple_message)
        database.mark_article_as_sent(article['id'])
        time.sleep(2)
    print("✅ Alerting cycle complete.")

async def main():
    print("--- Alpha Stream Agent Final ---")
    database.initialize_database()
    print("Loading AI models...")
    main_processor.load_model()
    print("✅ All AI models loaded.")
    try:
        while True:
            await run_collection_cycle()
            run_ai_processing_and_alerting()
            print(f"\n⏱️ Cycle complete. Waiting for {MAIN_CHECK_INTERVAL} seconds...")
            await asyncio.sleep(MAIN_CHECK_INTERVAL)
    except KeyboardInterrupt:
        print("\n🛑 Agent stopped by user. Goodbye!")

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())