# NoteKeeper

[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.x-lightgrey?logo=flask)](https://flask.palletsprojects.com)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)](https://sqlite.org)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)](https://docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Веб-приложение для персональных заметок с авторизацией. Минималистичный темный интерфейс, REST API, хранение в SQLite.

<!-- ![Screenshot](docs/screenshot.png) -->

---

## Возможности

- Регистрация и авторизация пользователей (хеширование паролей через Werkzeug)
- Создание, редактирование, удаление заметок
- Привязка заметок к пользователю (изоляция данных)
- Полнотекстовый поиск по заголовку и содержимому (клиентский)
- Адаптивный темный интерфейс с анимациями
- Автосохранение при закрытии редактора
- Демо-данные при первом запуске в debug-режиме (пользователь `demo` / пароль `demo`, создаётся только при `FLASK_DEBUG=1`)
- Валидация входных данных на сервере (длина логина, пароля, заголовка, тела)
- WAL-режим SQLite и foreign keys по умолчанию

---

## Технологии

| Компонент | Технология |
|-----------|------------|
| Backend | Python 3.11, Flask |
| База данных | SQLite 3 (WAL mode) |
| Аутентификация | Flask sessions + Werkzeug password hashing |
| Frontend | Vanilla JS, CSS (dark theme) |
| Контейнеризация | Docker, Docker Compose |

---

## Быстрый старт

### Локально

```bash
# Клонировать репозиторий
git clone <repo-url> && cd DB_Miroslav

# Создать виртуальное окружение
python3 -m venv .venv
source .venv/bin/activate

# Установить зависимости
pip install -r requirements.txt

# Запустить
python app.py
```

Приложение доступно на `http://localhost:5000`.

### Docker

```bash
# Собрать образ
docker build -t notekeeper .

# Запустить контейнер
docker run -d \
  -p 5000:5000 \
  -v notekeeper_data:/app/data \
  -e SECRET_KEY=your-secret-key \
  --name notekeeper \
  notekeeper
```

### Docker Compose

```bash
# Запуск
docker compose up -d

# Остановка
docker compose down

# Пересборка после изменений
docker compose up -d --build
```

Подробная конфигурация -- в файле `docker-compose.yml`.

---

## API Endpoints

Все эндпоинты принимают и возвращают JSON. Аутентификация через cookie-сессии Flask.

| Метод | Путь | Описание | Auth |
|-------|------|----------|------|
| `GET` | `/` | Редирект на страницу входа | Нет |
| `POST` | `/api/register` | Регистрация нового пользователя | Нет |
| `POST` | `/api/login` | Авторизация, создание сессии | Нет |
| `POST` | `/api/logout` | Завершение сессии | Нет |
| `GET` | `/api/notes` | Список заметок текущего пользователя | Да |
| `POST` | `/api/notes` | Создание новой заметки | Да |
| `PUT` | `/api/notes/<id>` | Обновление заметки по ID | Да |
| `DELETE` | `/api/notes/<id>` | Удаление заметки по ID | Да |

### Примеры запросов

**Регистрация:**
```bash
curl -X POST http://localhost:5000/api/register \
  -H "Content-Type: application/json" \
  -d '{"username": "user1", "password": "secret123"}'
```

**Авторизация:**
```bash
curl -X POST http://localhost:5000/api/login \
  -H "Content-Type: application/json" \
  -c cookies.txt \
  -d '{"username": "user1", "password": "secret123"}'
```

**Получение заметок:**
```bash
curl http://localhost:5000/api/notes \
  -b cookies.txt
```

**Создание заметки:**
```bash
curl -X POST http://localhost:5000/api/notes \
  -H "Content-Type: application/json" \
  -b cookies.txt \
  -d '{"title": "Заголовок", "body": "Текст заметки"}'
```

---

## Структура проекта

```
DB_Miroslav/
├── app.py                 # Точка входа, роуты, middleware
├── database.py            # Слой работы с БД (repository)
├── requirements.txt       # Python-зависимости
├── Dockerfile             # Сборка Docker-образа
├── docker-compose.yml     # Конфигурация Compose
├── Makefile               # Команды для разработки
├── backup.sh              # Скрипт резервного копирования БД
├── .env.example           # Шаблон переменных окружения
├── static/
│   ├── login.html         # Страница входа и регистрации
│   └── notes.html         # Основной интерфейс заметок
├── data/
│   └── notes.db           # Файл базы данных SQLite (создается автоматически)
└── docs/
    ├── SCHEMA.md           # Описание схемы базы данных
    └── PROJECT_OVERVIEW.md # Обзор архитектуры проекта
```

---

## Переменные окружения

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `SECRET_KEY` | Секретный ключ для подписи сессий Flask | Случайная строка (генерируется при старте) |
| `DB_PATH` | Путь к файлу базы данных SQLite | `data/notes.db` |
| `FLASK_DEBUG` | Режим отладки (`1` -- включен, `0` -- выключен) | `0` |
| `FLASK_APP` | Имя модуля приложения | `app.py` |

Скопируйте `.env.example` в `.env` и отредактируйте значения:

```bash
cp .env.example .env
```

---

## Бэкапы

Скрипт `backup.sh` создает timestamped-копию базы данных:

```bash
# Запуск вручную
./backup.sh

# Бэкапы сохраняются в директорию backups/
# Формат имени: notes_YYYY-MM-DD_HH-MM-SS.db.gz
```

Для автоматических бэкапов добавьте в crontab:

```bash
# Ежедневный бэкап в 03:00
0 3 * * * /path/to/DB_Miroslav/backup.sh
```

---

## Makefile

Доступные команды:

```bash
make run            # Локальный запуск (pip install + python app.py)
make build          # Сборка Docker-образа
make up             # Запуск контейнеров (docker compose up -d)
make down           # Остановка контейнеров
make backup         # Бэкап БД (локально)
make backup-docker  # Бэкап БД (через Docker)
make logs           # Логи контейнеров (docker compose logs -f)
make clean          # Удалить __pycache__ и .pyc
make help           # Эта справка
```

---

## Схема базы данных

Подробное описание -- в [`docs/SCHEMA.md`](docs/SCHEMA.md).

Краткая сводка:

```
users              notes
┌──────────────┐   ┌──────────────────┐
│ id (PK)      │   │ id (PK)          │
│ username (UQ)│   │ user_id (FK)     │──→ users.id
│ password_hash│   │ title            │
└──────────────┘   │ body             │
                   │ edited_at        │
                   └──────────────────┘
```

---

## Лицензия

Распространяется под лицензией MIT.
