"""
Telegram Bot interface for Windows AI Agent.
Routes Telegram messages through the same ask_agent() ReAct loop.
Security: only responds to TELEGRAM_ALLOWED_CHAT_ID.
"""
import asyncio
import logging

from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes

from config import print_info, print_error, print_success


def run_telegram_bot(token: str, allowed_chat_id: str):
    """Start the Telegram bot (blocking call)."""
    from agent.core import ask_agent, memory
    from agent.security import set_role, set_telegram_mode

    # Telegram channel itself is the authentication layer
    set_role('admin')
    set_telegram_mode(True)

    async def guard(update: Update) -> bool:
        """Return True if sender is authorized."""
        chat_id = str(update.effective_chat.id)
        if chat_id != allowed_chat_id:
            await update.message.reply_text("Yetkisiz erisim.")
            logging.warning(f"Unauthorized Telegram access from chat_id={chat_id}")
            return False
        return True

    async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await guard(update):
            return
        await update.message.reply_text(
            "Windows AI Agent aktif!\n\n"
            "Komut ornekleri:\n"
            "  eurusd al\n"
            "  btc fiyati ne\n"
            "  acik pozisyonlar\n"
            "  /clear — hafizayi temizle\n"
            "  /help  — bu mesaj"
        )

    async def cmd_clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await guard(update):
            return
        memory.clear()
        await update.message.reply_text("Sohbet hafizasi temizlendi.")

    async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await guard(update):
            return

        text = update.message.text
        if not text:
            return

        await update.message.reply_text("Mülahaza Ediyorum...")

        # ask_agent is synchronous — run in thread pool so bot stays responsive
        loop = asyncio.get_event_loop()
        try:
            response = await loop.run_in_executor(None, ask_agent, text)
        except Exception as e:
            response = f"Hata: {e}"

        # Telegram max message = 4096 chars
        if len(response) > 4000:
            for chunk in [response[i:i+4000] for i in range(0, len(response), 4000)]:
                await update.message.reply_text(chunk)
        else:
            await update.message.reply_text(response)

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help",  cmd_start))
    app.add_handler(CommandHandler("clear", cmd_clear))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print_success(f"Telegram botu baslatildi. Chat ID: {allowed_chat_id}")
    print_info("Durdurmak icin Ctrl+C")
    app.run_polling(drop_pending_updates=True)
