import os
import requests
from datetime import datetime

# --- Настройки (токены берутся из GitHub Secrets) ---
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
TRAVELPAYOUTS_TOKEN = os.environ.get("TRAVELPAYOUTS_TOKEN", "")

CURRENCY = "rub"

# --- Список маршрутов для мониторинга ---
ROUTES = [
    {
        "origin": "GOJ",
        "destination": "LED",
        "departure_date": "2027-01-03",
        "max_price": 5000,
        "name": "Нижний Новгород → Санкт-Петербург",
    },
    {
        "origin": "LED",
        "destination": "GOJ",
        "departure_date": "2027-01-10",
        "max_price": 5000,
        "name": "Санкт-Петербург → Нижний Новгород",
    },
]

# Справочник частых авиакомпаний (можно дополнять)
AIRLINES = {
    "SU": "Аэрофлот",
    "5N": "Smartavia",
    "FV": "Россия",
    "DP": "Победа",
    "UT": "ЮТэйр",
    "S7": "S7 Airlines",
    "U6": "Уральские авиалинии",
    "WZ": "Red Wings",
    "A4": "Азимут",
}


def search_cheapest_flight(origin: str, destination: str, departure_date: str):
    url = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"
    params = {
        "origin": origin,
        "destination": destination,
        "departure_at": departure_date,
        "currency": CURRENCY,
        "token": TRAVELPAYOUTS_TOKEN,
        "limit": 20,
        "sorting": "price",
        "direct": "false",
        "one_way": "true",
    }
    try:
        r = requests.get(url, params=params, timeout=25)
        r.raise_for_status()
        data = r.json().get("data", [])
        offers = []
        for item in data:
            dep = str(item.get("departure_at", ""))
            if dep.startswith(departure_date) and "price" in item:
                offers.append(item)
        if not offers:
            return None
        offers.sort(key=lambda x: x["price"])
        return offers[0]
    except Exception as e:
        print(f"Ошибка запроса к API ({origin}->{destination}): {e}")
        return None


def build_link(link: str) -> str:
    if not link:
        return "https://www.aviasales.ru"
    if link.startswith("http"):
        return link
    return "https://www.aviasales.ru" + link


def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    r = requests.post(url, json=payload, timeout=20)
    r.raise_for_status()


def format_route_message(route: dict, offer: dict | None) -> str:
    date = route["departure_date"]
    max_price = route["max_price"]

    if not offer:
        return (
            f"✈️ <b>{route['name']}</b>\n"
            f"Дата: {date}\n"
            f"Билеты на эту дату не найдены."
        )

    price = offer["price"]
    airline_code = offer.get("airline", "")
    airline = AIRLINES.get(airline_code, airline_code)
    flight_number = f"{airline_code}{offer.get('flight_number', '')}"
    transfers = offer.get("transfers", 0)
    transfers_text = "прямой" if transfers == 0 else f"пересадок: {transfers}"
    dep_at = str(offer.get("departure_at", ""))
    dep_time = dep_at.split("T")[1][:5] if "T" in dep_at else ""
    link = build_link(offer.get("link", ""))

    if price <= max_price:
        return (
            f"🔥 <b>{route['name']} — ЦЕНА НИЖЕ ПОРОГА!</b>\n"
            f"Дата: {date}\n"
            f"Цена: <b>{price} ₽</b> (порог: {max_price} ₽)\n"
            f"Авиакомпания: {airline} ({airline_code})\n"
            f"Рейс: {flight_number}\n"
            f"Пересадки: {transfers_text}\n"
            f"Вылет: {dep_time}\n"
            f"🔗 <a href=\"{link}\">Открыть на Aviasales</a>"
        )
    else:
        return (
            f"✈️ <b>{route['name']}</b>\n"
            f"Дата: {date}\n"
            f"Минимальная цена сейчас: <b>{price} ₽</b>\n"
            f"Порог: {max_price} ₽ (пока выше порога)."
        )


def main():
    print(f"[{datetime.now()}] Запуск проверки по {len(ROUTES)} маршрутам...")
    blocks = []

    for route in ROUTES:
        print(f"Проверка {route['origin']} → {route['destination']} на {route['departure_date']}...")
        offer = search_cheapest_flight(
            route["origin"], route["destination"], route["departure_date"]
        )
        if offer:
            print(f"  Найдена цена: {offer['price']} ₽ (порог: {route['max_price']} ₽)")
        else:
            print("  Билеты не найдены.")
        blocks.append(format_route_message(route, offer))

    full_message = "\n\n➖➖➖➖➖\n\n".join(blocks)
    send_telegram(full_message)
    print("Сводное уведомление отправлено в Telegram.")


if __name__ == "__main__":
    main()
