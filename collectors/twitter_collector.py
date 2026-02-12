import tweepy
import os
import time
from app import database

# Define a file path to store the timestamp of the last API call
TIMESTAMP_FILE = os.path.join("data", "twitter_last_run.txt")
# Cooldown period in seconds (30 minutes = 30 * 60 = 1800 seconds)
# This is a very safe interval to stay within the X API v2 Free Tier limits.
COOLDOWN_PERIOD = 1800 

def can_run():
    """Checks if enough time has passed since the last known API call."""
    if not os.path.exists(TIMESTAMP_FILE):
        return True  # If the file doesn't exist, it's the first run.
    
    try:
        with open(TIMESTAMP_FILE, 'r') as f:
            last_run_time = float(f.read().strip())
        
        elapsed_time = time.time() - last_run_time
        
        if elapsed_time > COOLDOWN_PERIOD:
            return True
        else:
            # It's not time to run yet.
            remaining_time = COOLDOWN_PERIOD - elapsed_time
            print(f"  -> Twitter check is on cooldown to respect rate limits. Will try again in {remaining_time / 60:.1f} minutes.")
            return False
            
    except (ValueError, FileNotFoundError):
        # If file is empty or malformed, it's okay to run.
        return True

def update_last_run_time():
    """Writes the current timestamp to the file to start or reset the cooldown."""
    with open(TIMESTAMP_FILE, 'w') as f:
        f.write(str(time.time()))

def fetch_tweets_by_search(search_query):
    """
    Searches for recent tweets, but only if the cooldown period has passed.
    Now intelligently starts its own cooldown when a rate limit error occurs.
    """
    # This is the proactive check.
    if not can_run():
        return # Exit the function immediately if we are on cooldown

    print(f"Fetching tweets for search query: '{search_query}'...")
    
    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
    if not bearer_token:
        print("  ❌ ERROR: TWITTER_BEARER_TOKEN not found in .env file. Skipping Twitter.")
        return

    try:
        client = tweepy.Client(bearer_token)
        response = client.search_recent_tweets(query=search_query, max_results=20)
        
        update_last_run_time() # Remember this successful request time
        print("  -> Successfully checked Twitter. Cooldown timer has been reset.")

        if not response.data:
            print("  -> No new tweets found for this search query.")
            return

        for tweet in response.data:
            tweet_url = f"https://twitter.com/anyuser/status/{tweet.id}"
            if not database.article_exists(tweet_url):
                title = f"Tweet: {tweet.text[:75]}..."
                content = tweet.text
                print(f"  -> New tweet found: {content[:50]}...")
                database.add_article(
                    source="twitter",
                    url=tweet_url,
                    title=title,
                    content=content,
                    published_date=None
                )
    
    except tweepy.errors.TooManyRequests:
        # THE KEY FIX: If we get rate-limited, update the timestamp to start the cooldown NOW.
        update_last_run_time()
        print("  ❌ ERROR: Twitter rate limit reached (429). Starting a new 30-minute cooldown.")
        return
        
    except Exception as e:
        print(f"  ❌ An unexpected error occurred while fetching tweets: {e}")