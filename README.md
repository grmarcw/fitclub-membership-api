# FitClub Membership API

Небольшой backend для регистрации клиентов фитнес-клуба, продажи абонементов и учёта посещений.

## Стек
- Python 3.10+
- FastAPI + Pydantic
- SQLite + SQLAlchemy 2
- pytest

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate        # macOS/Linux
# .venv\Scripts\activate         # Windows

pip install -r requirements.txt
uvicorn main:app --reload
```

При первом запуске создаётся файл `fitclub.db`, таблицы и три стартовых тарифа.
При следующих запусках существующие тарифы и данные не перезаписываются.

Swagger: http://127.0.0.1:8000/docs

## Тесты

```bash
pytest -v
```

## Примеры запросов

Создать клиента:

```bash
curl -X POST http://127.0.0.1:8000/clients \
  -H "Content-Type: application/json" \
  -d '{"name":"Анна","phone":"79990000001"}'
```

Купить тариф №2:

```bash
curl -X POST http://127.0.0.1:8000/clients/1/memberships \
  -H "Content-Type: application/json" \
  -d '{"tariff_id":2}'
```

Отметить посещение:

```bash
curl -X POST http://127.0.0.1:8000/clients/1/visits
```

Получить клиента и его активный абонемент:

```bash
curl http://127.0.0.1:8000/clients/1
```

## Принятые решения

- `visits_limit = null` и `visits_left = null` означают безлимит.
- Абонемент действителен по дату `expires_at` включительно.
- `expires_at` вычисляется как дата покупки + количество дней тарифа.
- Активный абонемент — тот, у которого не истёк срок и осталось хотя бы одно занятие (или тариф безлимитный).
- Стартовые тарифы добавляются только при отсутствии соответствующих ID. При перезапуске приложения данные не сбрасываются.
- Бонусный поиск реализован как `GET /clients?phone=...`. Без параметра возвращает всех клиентов.