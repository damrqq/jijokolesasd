import requests
from bs4 import BeautifulSoup
import logging
from dataclasses import dataclass
from typing import Optional

logger = logging.getLogger(__name__)

BASE_URL = "https://kolesa.kz"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

CITY_SLUGS = {
    "almaty": "almaty",
    "astana": "astana",
    "shymkent": "shymkent",
    "karaganda": "karaganda",
    "aktobe": "aktobe",
    "taraz": "taraz",
    "pavlodar": "pavlodar",
    "oskemen": "ust-kamenogorsk",
    "semey": "semey",
    "atyrau": "atyrau",
}


@dataclass
class Listing:
    id: str
    title: str
    price: str
    year: Optional[int]
    city: str
    url: str
    image_url: Optional[str]
    mileage: Optional[str]
    description: Optional[str]

    def format_message(self) -> str:
        lines = [f"<b>{self.title}</b>"]
        if self.price:
            lines.append(f"💰 <b>{self.price}</b>")
        details = []
        if self.year:
            details.append(f"📅 {self.year} г.")
        if self.mileage:
            details.append(f"🛣 {self.mileage}")
        if self.city:
            details.append(f"📍 {self.city}")
        if details:
            lines.append(" | ".join(details))
        if self.description:
            lines.append(f"\n{self.description[:200]}{'...' if len(self.description) > 200 else ''}")
        lines.append(f"\n🔗 <a href='{self.url}'>Смотреть объявление</a>")
        return "\n".join(lines)


def build_search_url(filter_cfg: dict) -> str:
    make = filter_cfg.get("make", "")
    model = filter_cfg.get("model", "")
    city = filter_cfg.get("city", "")
    year_from = filter_cfg.get("year_from")
    year_to = filter_cfg.get("year_to")
    price_from = filter_cfg.get("price_from")
    price_to = filter_cfg.get("price_to")

    city_slug = CITY_SLUGS.get(city.lower(), "") if city else ""
    city_part = f"{city_slug}/" if city_slug else ""

    if make and model:
        path = f"/auto/{make}/{model}/"
    elif make:
        path = f"/auto/{make}/"
    else:
        path = "/auto/"

    params = []
    if year_from:
        params.append(f"year[from]={year_from}")
    if year_to:
        params.append(f"year[to]={year_to}")
    if price_from:
        params.append(f"price[from]={price_from}")
    if price_to:
        params.append(f"price[to]={price_to}")

    query = "?" + "&".join(params) if params else ""

    if city_slug:
        url = f"{BASE_URL}/{city_slug}{path}{query}"
    else:
        url = f"{BASE_URL}{path}{query}"

    return url


def fetch_listings(filter_cfg: dict) -> list[Listing]:
    url = build_search_url(filter_cfg)
    logger.info(f"Fetching: {url}")

    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except requests.RequestException as e:
        logger.error(f"Request failed for {url}: {e}")
        return []

    soup = BeautifulSoup(resp.text, "lxml")
    listings = []

    cards = soup.select("a.a-card__link") or soup.select(".list-item")
    if not cards:
        cards = soup.select("[data-id]")

    for card in cards:
        listing = _parse_card(card)
        if listing:
            listings.append(listing)

    if not listings:
        listings = _parse_page_fallback(soup)

    logger.info(f"Found {len(listings)} listings for filter '{filter_cfg.get('name', '')}'")
    return listings


def _parse_card(card) -> Optional[Listing]:
    try:
        link_el = card if card.name == "a" else card.select_one("a.a-card__link, a[href*='/auto/']")
        if not link_el:
            return None

        href = link_el.get("href", "")
        if not href or "/auto/" not in href:
            return None

        url = href if href.startswith("http") else BASE_URL + href

        listing_id = href.strip("/").split("/")[-1].split("-")[0]
        if not listing_id.isdigit():
            listing_id = href.strip("/").replace("/", "_")

        parent = card.parent if card.name == "a" else card

        title_el = parent.select_one(".a-card__title, .list-item__title, h2, h3")
        title = title_el.get_text(strip=True) if title_el else "Без названия"

        price_el = parent.select_one(".a-card__price, .list-item__price, [class*='price']")
        price = price_el.get_text(strip=True) if price_el else ""

        city_el = parent.select_one(".a-card__param, .list-item__location, [class*='location'], [class*='city']")
        city = city_el.get_text(strip=True) if city_el else ""

        img_el = parent.select_one("img[src], img[data-src]")
        image_url = None
        if img_el:
            image_url = img_el.get("src") or img_el.get("data-src")

        params = parent.select(".a-card__param")
        year = None
        mileage = None
        for p in params:
            text = p.get_text(strip=True)
            if text.isdigit() and 1990 <= int(text) <= 2030:
                year = int(text)
            elif "км" in text or "000" in text:
                mileage = text

        return Listing(
            id=listing_id,
            title=title,
            price=price,
            year=year,
            city=city,
            url=url,
            image_url=image_url,
            mileage=mileage,
            description=None,
        )
    except Exception as e:
        logger.debug(f"Error parsing card: {e}")
        return None


def _parse_page_fallback(soup: BeautifulSoup) -> list[Listing]:
    listings = []
    for link in soup.find_all("a", href=True):
        href = link["href"]
        if "/auto/" in href and href.count("/") >= 4:
            listing = _parse_card(link)
            if listing and listing.id not in [l.id for l in listings]:
                listings.append(listing)
    return listings[:30]
