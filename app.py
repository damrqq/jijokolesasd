#!/usr/bin/env python3
import json
import logging
import os
import threading
import time
from datetime import datetime
from pathlib import Path

import schedule
from dotenv import load_dotenv, set_key
from flask import Flask, jsonify, render_template, request

from scraper import fetch_listings, build_search_url
from storage import load_seen, save_seen, get_new_listings
from notifier import TelegramNotifier

load_dotenv()

app = Flask(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

CONFIG_FILE = Path("config.json")
ENV_FILE = Path(".env")
LISTINGS_FILE = Path("recent_listings.json")

monitor_thread = None
monitor_running = False
monitor_lock = threading.Lock()
activity_log = []
MAX_LOG = 200


def log_activity(msg: str, level: str = "info"):
    entry = {"time": datetime.now().strftime("%H:%M:%S"), "msg": msg, "level": level}
    activity_log.append(entry)
    if len(activity_log) > MAX_LOG:
        activity_log.pop(0)


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        return {"filters": []}
    with open(CONFIG_FILE) as f:
        return json.load(f)


def save_config(cfg: dict):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def load_recent_listings() -> list:
    if not LISTINGS_FILE.exists():
        return []
    with open(LISTINGS_FILE) as f:
        return json.load(f)


def save_recent_listing(listing, filter_name: str):
    recent = load_recent_listings()
    entry = {
        "id": listing.id,
        "title": listing.title,
        "price": listing.price,
        "year": listing.year,
        "city": listing.city,
        "url": listing.url,
        "image_url": listing.image_url,
        "mileage": listing.mileage,
        "filter_name": filter_name,
        "found_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    recent.insert(0, entry)
    recent = recent[:500]
    with open(LISTINGS_FILE, "w") as f:
        json.dump(recent, f, ensure_ascii=False, indent=2)


def run_check():
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
    if not token or not chat_id:
        log_activity("Telegram не настроен (нет токена или chat_id)", "warning")
        return

    config = load_config()
    seen = load_seen()
    notifier = TelegramNotifier(token=token, chat_id=chat_id)
    filters = [f for f in config.get("filters", []) if f.get("enabled", True)]

    log_activity(f"Проверка {len(filters)} фильтров...")

    for filter_cfg in filters:
        name = filter_cfg.get("name", "Без названия")
        try:
            listings = fetch_listings(filter_cfg)
            new = get_new_listings(name, listings, seen)
            if new:
                log_activity(f"«{name}»: найдено {len(new)} новых", "success")
                for listing in new:
                    notifier.send_listing_sync(listing, name)
                    save_recent_listing(listing, name)
                    time.sleep(1)
            else:
                log_activity(f"«{name}»: новых нет ({len(listings)} объявлений)")
        except Exception as e:
            log_activity(f"«{name}»: ошибка — {e}", "error")

    save_seen(seen)


def monitor_loop(interval_minutes: int):
    global monitor_running
    log_activity("Мониторинг запущен", "success")
    run_check()

    schedule.clear()
    schedule.every(interval_minutes).minutes.do(run_check)

    while monitor_running:
        schedule.run_pending()
        time.sleep(10)

    schedule.clear()
    log_activity("Мониторинг остановлен", "warning")


# ── API ────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/config", methods=["GET"])
def get_config():
    return jsonify(load_config())


@app.route("/api/config", methods=["POST"])
def update_config():
    data = request.get_json()
    save_config(data)
    return jsonify({"ok": True})


@app.route("/api/settings", methods=["GET"])
def get_settings():
    return jsonify({
        "token": os.getenv("TELEGRAM_BOT_TOKEN", ""),
        "chat_id": os.getenv("TELEGRAM_CHAT_ID", ""),
        "interval": int(os.getenv("CHECK_INTERVAL_MINUTES", "5")),
    })


@app.route("/api/settings", methods=["POST"])
def update_settings():
    data = request.get_json()
    env_path = str(ENV_FILE)
    if not ENV_FILE.exists():
        ENV_FILE.write_text("")
    if "token" in data:
        os.environ["TELEGRAM_BOT_TOKEN"] = data["token"]
        set_key(env_path, "TELEGRAM_BOT_TOKEN", data["token"])
    if "chat_id" in data:
        os.environ["TELEGRAM_CHAT_ID"] = data["chat_id"]
        set_key(env_path, "TELEGRAM_CHAT_ID", data["chat_id"])
    if "interval" in data:
        os.environ["CHECK_INTERVAL_MINUTES"] = str(data["interval"])
        set_key(env_path, "CHECK_INTERVAL_MINUTES", str(data["interval"]))
    return jsonify({"ok": True})


@app.route("/api/monitor/start", methods=["POST"])
def start_monitor():
    global monitor_thread, monitor_running
    with monitor_lock:
        if monitor_running:
            return jsonify({"ok": False, "msg": "Уже запущен"})
        interval = int(os.getenv("CHECK_INTERVAL_MINUTES", "5"))
        monitor_running = True
        monitor_thread = threading.Thread(target=monitor_loop, args=(interval,), daemon=True)
        monitor_thread.start()
    return jsonify({"ok": True})


@app.route("/api/monitor/stop", methods=["POST"])
def stop_monitor():
    global monitor_running
    with monitor_lock:
        monitor_running = False
    return jsonify({"ok": True})


@app.route("/api/monitor/status", methods=["GET"])
def monitor_status():
    return jsonify({"running": monitor_running})


@app.route("/api/monitor/check", methods=["POST"])
def manual_check():
    t = threading.Thread(target=run_check, daemon=True)
    t.start()
    return jsonify({"ok": True})


@app.route("/api/log", methods=["GET"])
def get_log():
    return jsonify(activity_log[-50:])


@app.route("/api/listings", methods=["GET"])
def get_listings():
    return jsonify(load_recent_listings()[:100])


@app.route("/api/listings/clear", methods=["POST"])
def clear_listings():
    LISTINGS_FILE.write_text("[]")
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
