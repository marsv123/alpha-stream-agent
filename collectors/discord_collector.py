import discord
import os
import time
from app import telegram_bot
from app import database

# --- State Management ---
# File to store the ID of the last message we processed
LAST_MESSAGE_ID_FILE = os.path.join("data", "discord_last_message.txt")

def get_last_message_id():
    """Reads the last processed message ID from a file."""
    if not os.path.exists(LAST_MESSAGE_ID_FILE):
        return None
    try:
        with open(LAST_MESSAGE_ID_FILE, 'r') as f:
            return int(f.read().strip())
    except (ValueError, FileNotFoundError):
        return None

def update_last_message_id(message_id):
    """Writes the new latest message ID to the file."""
    with open(LAST_MESSAGE_ID_FILE, 'w') as f:
        f.write(str(message_id))

# --- Main Collector Logic ---
class DiscordClient(discord.Client):
    """A custom Discord client to fetch messages and forward them."""
    def __init__(self, channel_id, *args, **kwargs):
        # We need to specify the correct "intents" to read messages
        intents = discord.Intents.default()
        intents.messages = True
        intents.message_content = True
        super().__init__(intents=intents, *args, **kwargs)
        self.target_channel_id = int(channel_id)
        self.ready = False

    async def on_ready(self):
        """Called when the bot successfully connects to Discord."""
        print(f'✅ Discord bot has connected as {self.user}')
        self.ready = True

    async def fetch_and_forward_messages(self):
        """The main function to be called by our agent's loop."""
        if not self.ready:
            print("  -> Discord bot not ready yet. Skipping.")
            return

        channel = self.get_channel(self.target_channel_id)
        if not channel:
            print(f"  ❌ ERROR: Could not find Discord channel with ID {self.target_channel_id}")
            return

        print(f"\n🔄 Checking Discord channel: #{channel.name}")
        
        last_id = get_last_message_id()
        new_messages = []
        
        # Fetch recent messages, starting after the last one we saw
        async for message in channel.history(limit=50, after=discord.Object(id=last_id) if last_id else None):
            new_messages.append(message)
        
        if not new_messages:
            print("  -> No new Discord messages found.")
            return

        # The messages are fetched oldest-to-newest, so we process them in order
        for msg in new_messages:
            print(f"  -> Forwarding new message from @{msg.author.name}")
            
            # Format the message for Telegram
            header = f"💬 *New Message from Discord channel #{channel.name}*\n"
            author = f"*From:* @{msg.author.name}\n\n"
            content = msg.content
            
            # Add links for any attachments
            if msg.attachments:
                content += "\n\n*Attachments:*\n"
                for attachment in msg.attachments:
                    content += f"- {attachment.url}\n"

            # Send directly to Telegram, bypassing the AI
            await telegram_bot.send_message(header + author + content, bot_type='discord_forward')
        
        # After processing all new messages, save the ID of the very last one
        latest_message_id = new_messages[-1].id
        update_last_message_id(latest_message_id)
        print(f"✅ Forwarded {len(new_messages)} new message(s) from Discord.")

# We will create a single client instance to be used by the main agent
DISCORD_CLIENT = None

def get_discord_client():
    """Initializes and returns the Discord client singleton."""
    global DISCORD_CLIENT
    if DISCORD_CLIENT is None:
        channel_id = os.getenv("DISCORD_CHANNEL_ID")
        if not channel_id:
            print("WARNING: DISCORD_CHANNEL_ID not set in .env file. Discord collector is disabled.")
            return None
        DISCORD_CLIENT = DiscordClient(channel_id=channel_id)
    return DISCORD_CLIENT