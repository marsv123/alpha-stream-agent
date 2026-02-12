import os
import json
from telethon import TelegramClient
from telethon.tl.types import Message
from app import database

# --- Configuration Paths ---
SESSION_FILE = os.path.join("data", "telegram_session.session")
STATE_FILE = os.path.join("data", "telegram_state.json")

# --- State Management ---
def get_last_message_ids():
    if not os.path.exists(STATE_FILE):
        return {}
    try:
        with open(STATE_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}

def update_last_message_id(channel, message_id):
    state = get_last_message_ids()
    state[channel] = message_id
    with open(STATE_FILE, 'w') as f:
        json.dump(state, f)

# --- Main Collector Logic ---
async def fetch_telegram_messages():
    """Connects to Telegram and fetches new messages from specified channels."""
    # --- THIS IS THE CORRECTED CODE ---
    # It now reads the credentials and channel list from your .env file.
    api_id = os.getenv("TELEGRAM_API_ID")
    api_hash = os.getenv("TELEGRAM_API_HASH")
    phone_number = os.getenv("TELEGRAM_PHONE_NUMBER")
    channels_to_scan_str = os.getenv("TELEGRAM_CHANNELS_TO_SCAN", "")
    # --- END OF CORRECTION ---

    if not all([api_id, api_hash, phone_number]):
        print("❌ ERROR: Telegram Client API credentials not found in .env file. Skipping Telegram scan.")
        return

    if not channels_to_scan_str:
        print("-> No Telegram channels specified in .env file. Skipping.")
        return
        
    target_channels = [channel.strip() for channel in channels_to_scan_str.split(',')]
    last_ids = get_last_message_ids()

    print("\n🔄 Running Telegram Channel Scan...")
    
    async with TelegramClient(SESSION_FILE, api_id, api_hash) as client:
        for channel_username in target_channels:
            try:
                print(f"  -> Checking channel: {channel_username}")
                last_id = last_ids.get(channel_username, 0)
                
                messages = await client.get_messages(channel_username, limit=50, min_id=last_id)
                
                if not messages:
                    continue

                for message in messages:
                    if not isinstance(message, Message) or not message.text:
                        continue
                    
                    message_url = f"https://t.me/{channel_username}/{message.id}"
                    
                    if not database.article_exists(message_url):
                        print(f"    -> New message found in {channel_username}")
                        database.add_article(
                            source=f"Telegram ({channel_username})",
                            url=message_url,
                            title=f"Message from {channel_username}",
                            content=message.text,
                            published_date=message.date.isoformat()
                        )
                
                if messages:
                    update_last_message_id(channel_username, messages[0].id)

            except Exception as e:
                print(f"  ❌ ERROR: Could not fetch messages from {channel_username}. Reason: {e}")
    
    print("✅ Telegram Channel Scan complete.")