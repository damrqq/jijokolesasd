import asyncio
import logging
from telegram import Bot
from telegram.constants import ParseMode
from telegram.error import TelegramError

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str):
        self.bot = Bot(token=token)
        self.chat_id = chat_id

    async def send_listing(self, listing, filter_name: str):
        text = f"🔔 <b>{filter_name}</b>\n\n{listing.format_message()}"
        try:
            if listing.image_url and listing.image_url.startswith("http"):
                await self.bot.send_photo(
                    chat_id=self.chat_id,
                    photo=listing.image_url,
                    caption=text,
                    parse_mode=ParseMode.HTML,
                )
            else:
                await self.bot.send_message(
                    chat_id=self.chat_id,
                    text=text,
                    parse_mode=ParseMode.HTML,
                    disable_web_page_preview=False,
                )
        except TelegramError as e:
            logger.error(f"Telegram error sending listing {listing.id}: {e}")
            try:
                await self.bot.send_message(
                    chat_id=self.chat_id,
                    text=text,
                    parse_mode=ParseMode.HTML,
                )
            except TelegramError as e2:
                logger.error(f"Fallback send failed: {e2}")

    async def send_status(self, message: str):
        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode=ParseMode.HTML,
            )
        except TelegramError as e:
            logger.error(f"Failed to send status: {e}")

    def send_listing_sync(self, listing, filter_name: str):
        asyncio.run(self.send_listing(listing, filter_name))

    def send_status_sync(self, message: str):
        asyncio.run(self.send_status(message))
