import os
import anthropic
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes

# Read credentials from environment variables (set these in Railway)
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")

# Set up the Claude client
claude = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    if message is None:
        return

    text = message.text or message.caption or ""
    bot_username = context.bot.username
    is_private_chat = message.chat.type == "private"
    is_mentioned = f"@{bot_username}".lower() in text.lower()

    # In a group, only respond when tagged. In private chat, always respond.
    if not is_private_chat and not is_mentioned:
        return

    # Remove the @mention from the question
    query = text.replace(f"@{bot_username}", "").strip()

    if not query:
        await message.reply_text(
            "Hi! Tag me with a question and I'll answer using Claude AI.\n"
            "Example: @YourBotName what is the capital of France?"
        )
        return

    # Show a "typing..." indicator while we wait for Claude
    await context.bot.send_chat_action(chat_id=message.chat_id, action="typing")

    try:
        response = claude.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1500,
            messages=[{"role": "user", "content": query}],
        )
        reply = response.content[0].text

        # Telegram has a 4096 character limit per message
        if len(reply) > 4096:
            reply = reply[:4090] + "\n..."

        await message.reply_text(reply)

    except Exception as e:
        print(f"Error calling Claude API: {e}")
        await message.reply_text(
            "Sorry, something went wrong. Please try again in a moment."
        )


def main():
    if not TELEGRAM_TOKEN:
        raise ValueError("TELEGRAM_TOKEN is not set. Add it in Railway environment variables.")
    if not ANTHROPIC_API_KEY:
        raise ValueError("ANTHROPIC_API_KEY is not set. Add it in Railway environment variables.")

    print("Starting Claude Telegram Bot...")
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    # Listen for all text messages
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Bot is running! Press Ctrl+C to stop.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
