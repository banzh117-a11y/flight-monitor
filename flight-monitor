import os
import json
import requests
from datetime import datetime

# --- Настройки (токены берутся из GitHub Secrets) ---
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
TRAVELPAYOUTS_TOKEN = os.environ.get("TRAVELPAYOUTS_TOKEN", "")

ORIGIN = "GOJ"                 # Нижний Новгород
DESTINATION = "LED"            # Санкт-Петербург
DEPARTURE_DATE = "2027-01-03"  # Дата вылета
MAX_PRICE = 5000               # Порог цены в рублях
CURRENCY = "rub"

STATE_FILE = "last_price.json"


def load_last_price():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f).get("price")
        except Exception:
            return None
    return None


def save_last_price(price: int):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump({"price": price, "updated_at": datetime.now().isoformat()}, f)


def search_cheapest_flight():
    url = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"
    params = {
        "origin": ORIGIN,
        "destination": DESTINATION,
        "departure_at": DEPARTURE_DATE,
        "currency": CURRENCY,
        "token": TRAVELPAYOUTS_TOKEN,
        "limit": 10,
        "sorting": "price",
        "direct": "false",
        "one_way": "true",
    }
    try:
        r = requests.get(url, params=params, timeout=25)
        r.raise_for_status()
        data = r.json().get("data", [])
        prices = []
        for item in data:
            dep = str(item.get("departure_at", ""))
            # Если API вернул цены за весь месяц — фильтруем нужную дату
            if dep.startswith(DEPARTURE_DATE) and "price" in item:
                prices.append(item["price"])
        return min(prices) if prices else None
    except Exception as e:
        print(f"Ошибка запроса к API: {e}")
        return None


def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
    }
    r = requests.post(url, json=payload, timeout=20)
    r.raise_for_status()


def main():
    print(f"[{datetime.now()}] Проверка цен {ORIGIN} → {DESTINATION} на {DEPARTURE_DATE}...")
    price = search_cheapest_flight()

    if price is None:
        print("Билеты на указанную дату не найдены.")
        return

    print(f"Найдена минимальная цена: {price} ₽ (порог: {MAX_PRICE} ₽)")
    last_price = load_last_price()

    if price <= MAX_PRICE:
        if last_price != price:
            message = (
                f"✈️ <b>Найден билет!</b>\n"
                f"Маршрут: {ORIGIN} → {DESTINATION}\n"
                f"Дата: {DEPARTURE_DATE}\n"
                f"Цена: <b>{price} ₽</b>\n"
                f"Порог: {MAX_PRICE} ₽"
            )
            send_telegram(message)
            save_last_price(price)
            print("Уведомление отправлено в Telegram.")
        else:
            print("Цена не изменилась с прошлой проверки.")
    else:
        print("Цена выше порога — уведомление не отправляется.")


if __name__ == "__main__":
    main()
