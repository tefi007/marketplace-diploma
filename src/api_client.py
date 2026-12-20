"""Клиент для API маркетплейса.

Эндпоинт отдаёт продажи только за один день, дата передаётся
параметром date в формате yyyy-mm-dd. Если данных за дату нет,
API возвращает текст «Информация за более ранние периоды отсутствует».
"""

import time
import requests

BASE_URL = "http://final-project.simulative.ru/data/"

# Сколько раз повторяем запрос при сетевых ошибках
MAX_RETRIES = 5
# Пауза между повторами, секунды
RETRY_DELAY = 5


def fetch_day(date_str: str) -> list[dict]:
    """Возвращает список продаж за дату date_str ('yyyy-mm-dd').

    Если данных за дату нет — возвращает пустой список.
    При ошибке сети повторяет запрос до MAX_RETRIES раз.
    """
    url = f"{BASE_URL}?date={date_str}"
    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(url, timeout=120)
            response.raise_for_status()

            # Дней без данных API отвечает строкой, а не JSON
            if not response.text.lstrip().startswith("["):
                return []

            return response.json()

        except requests.RequestException as error:
            last_error = error
            print(f"  Попытка {attempt}/{MAX_RETRIES} за {date_str}: {error}")
            time.sleep(RETRY_DELAY)

    raise RuntimeError(f"Не удалось получить данные за {date_str}: {last_error}")
