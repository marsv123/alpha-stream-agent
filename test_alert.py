import time
import os
import asyncio
from dotenv import load_dotenv

# Import the necessary components from your application
from app import database, main_processor, telegram_bot

async def run_alert_test():
    """
    An async test function to ensure the full AI analysis and alerting pipeline works.
    """
    print("--- 🔬 Starting Full Alerting Pipeline Test ---")

    # Step 1: Load environment variables and AI models
    load_dotenv()
    print("[.] Loading AI models (this may take a moment)...")
    main_processor.load_model()
    print("[✓] AI models loaded.")

    # Step 2: Create a fake news article to test with
    test_article_url = f"https://www.test.com/article_{int(time.time())}"
    test_article_data = {
        'source': "Test Source",
        'url': test_article_url,
        'title': "BREAKING: A Test Company Announces Major Bitcoin Treasury Purchase!",
        'content': "This is the full text of the test article. It confirms that a fictional company, TestCorp, has decided to adopt Bitcoin as its primary reserve asset."
    }
    print(f"[.] Created fake article: '{test_article_data['title']}'")

    # Step 3: Add it to the database
    database.add_article(
        source=test_article_data['source'],
        url=test_article_data['url'],
        title=test_article_data['title'],
        content=test_article_data['content'],
        published_date=time.time()
    )
    print("[.] Injected test article into database.")

    # Step 4: Manually mark this article as relevant for alerting
    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE articles SET is_relevant = 1, is_processed = 1 WHERE url = ?", (test_article_url,))
    conn.commit()
    article_id = cursor.lastrowid
    conn.close()
    print("[.] Manually marked article as relevant for alerting.")

    # Step 5: Run the core alerting logic
    print("[.] Fetching relevant articles for alerting...")
    articles_to_send = database.get_relevant_articles_for_sending()

    if not articles_to_send:
        print("❌ ERROR: Alerting function did not find the test article.")
        return

    print(f"[✓] Found {len(articles_to_send)} article(s) to alert. Processing...")
    for article in articles_to_send:
        # We only care about our test article for this run
        if article['url'] == test_article_url:
            analysis_result = main_processor.analyze_and_summarize_article(article)
            smart_message = telegram_bot.format_alert(article, analysis_result)
            
            print("[.] Sending final 'smart alert' to Telegram...")
            await telegram_bot.send_message(smart_message)
            database.mark_article_as_sent(article['id'])
            break
    
    print("\n--- ✅ Test Complete. Please check your Telegram. ---")


if __name__ == "__main__":
    # Use asyncio.run() to execute the async function
    asyncio.run(run_alert_test())