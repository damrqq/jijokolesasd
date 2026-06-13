#!/usr/bin/env python3
import json
import logging
import os
import time
from pathlib import Path

import schedule
from dotenv import load_dotenv

from scraper import fetch_listings, build_search_url
from storage import load_seen, save_seen, get_new_listings
from notifier import TelegramNotifier

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("kolesa_monitor.log"),
    ],
)
logger = logging.getLogger(__name__)


def load_config() -> dict:
    config_path = Path("config.json")
    if not config_path.exists():
        logger.error("config.json not found")
        raise FileNotFoundError("config.json not found")
    with open(config_path) as f:
        return json.load(f)


def check_filters(notifier: TelegramNotifier, config: dict, seen: dict):
    filters = [f for f in config.get("filters", []) if f.get("enabled", True)]
    logger.info(f"Checking {len(filters)} active filter(s)...")

    for filter_cfg in filters:
        name = filter_cfg.get("name", "Без названия")
        try:
            listings = fetch_listings(filter_cfg)
            new_listings = get_new_listings(name, listings, seen)

            if new_listings:
                logger.info(f"Filter '{name}': {len(new_listings)} new listing(s)")
                for listing in new_listings:
                    notifier.send_listing_sync(listing, name)
                    time.sleep(1)
            else:
                logger.info(f"Filter '{name}': no new listings")

        except Exception as e:
            logger.error(f"Error processing filter '{name}': {e}")

    save_seen(seen)


def main():
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    interval = int(os.getenv("CHECK_INTERVAL_MINUTES", "5"))

    if not token or not chat_id:
        logger.error(
            "TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in .env file"
        )
        raise SystemExit(1)

    config = load_config()
    seen = load_seen()
    notifier = TelegramNotifier(token=token, chat_id=chat_id)

    active_filters = [f for f in config.get("filters", []) if f.get("enabled", True)]
    filter_list = "\n".join(
        f"  • {f['name']} → {build_search_url(f)}"
        for f in active_filters
    )

    startup_msg = (
        f"🚀 <b>Kolesa.kz Monitor запущен</b>\n\n"
        f"Активных фильтров: {len(active_filters)}\n"
        f"Интервал проверки: {interval} мин.\n\n"
        f"Фильтры:\n{filter_list}"
    )
    notifier.send_status_sync(startup_msg)
    logger.info("Bot started, sending initial check...")

    check_filters(notifier, config, seen)

    schedule.every(interval).minutes.do(
        check_filters, notifier=notifier, config=config, seen=seen
    )

    logger.info(f"Scheduled checks every {interval} minutes. Running...")
    while True:
        schedule.run_pending()
        time.sleep(30)


if __name__ == "__main__":
    main()
