import os
import telegram

def escape_markdown(text):
    """Escapes special characters for Telegram's MarkdownV2 parser."""
    if not isinstance(text, str):
        return ''
    # This is a specific list of characters that need to be escaped in MarkdownV2
    escape_chars = r'_*[]()~`>#+=-|{}.!'
    return ''.join(f'\\{char}' if char in escape_chars else char for char in text)

# This is now an ASYNC function, which matches run_agent.py
async def send_message(text):
    """Sends a message asynchronously to the primary Telegram bot."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        print(f"ERROR: Telegram credentials not found in .env file.")
        return # This return is what caused the TypeError

    try:
        bot = telegram.Bot(token=bot_token)
        # The 'await' keyword is now correctly used here
        await bot.send_message(
            chat_id=chat_id,
            text=text,
            parse_mode='MarkdownV2',
            disable_web_page_preview=True
        )
        print(f"✅ Alert sent to Telegram!")
    except Exception as e:
        print(f"❌ Failed to send Telegram message: {e}")

# This is the simplified alert formatter
def format_alert(article, analysis):
    """Formats a new, simplified alert with just the summary."""
    summary = analysis.get('summary', 'Could not generate summary.')
    source_emoji = "🔹" # A neutral emoji

    if "Telegram" in article['source']:
        source_text = article['source']
    else:
        source_text = article['source'].title()

    message = (
        f"{source_emoji} *{escape_markdown(source_text)}*\n\n"
        f"*{escape_markdown(summary)}*\n\n"
        f"[Read Original Article]({article['url']})"
    )
    return message