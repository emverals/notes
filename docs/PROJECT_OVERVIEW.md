# Полное описание проекта

## Что это за проект

Веб-приложение для ведения личных заметок. Каждый пользователь регистрируется, входит в систему и работает со своим набором заметок: создает, редактирует, удаляет, ищет по тексту. Заметки других пользователей недоступны.

Стек технологий:
- **Backend:** Python 3, Flask
- **Frontend:** HTML, CSS, JavaScript (без фреймворков)
- **База данных:** SQLite
- **Хеширование паролей:** werkzeug.security

---

## Архитектура

Проект построен по трехслойной модели:

```mermaid
graph TD
    A[Браузер пользователя] -->|HTTP запросы / JSON| B[Flask backend - app.py]
    B -->|SQL запросы| C[SQLite - data/notes.db]
    B -->|Вызовы функций| D[database.py - слой данных]
    D -->|sqlite3| C
```

### Слои

1. **Frontend (статические HTML-файлы)** -- отвечает за интерфейс. Отправляет HTTP-запросы к API и отображает данные.
2. **Backend (app.py)** -- Flask-приложение. Обрабатывает HTTP-запросы, управляет сессиями, валидирует входные данные, вызывает функции database.py.
3. **Data Access Layer (database.py)** -- слой доступа к данным. Содержит все SQL-запросы, управляет подключением к SQLite.

---

## Структура файлов

```
DB_Miroslav/
|-- app.py                  # Flask-приложение: роуты, сессии, валидация
|-- database.py             # Слой данных: SQL-запросы, инициализация БД
|-- requirements.txt        # Зависимости Python (flask)
|-- Dockerfile              # Конфигурация Docker-контейнера
|-- data/
|   |-- notes.db            # Файл базы данных SQLite (создается автоматически)
|-- static/
|   |-- login.html          # Страница входа и регистрации
|   |-- notes.html          # Основная страница с заметками
|-- docs/
    |-- SCHEMA.md           # Схема базы данных
    |-- PROJECT_OVERVIEW.md # Этот документ
```

### Что делает каждый файл

**app.py** -- точка входа приложения. Создает Flask-приложение, определяет все API-эндпоинты, управляет жизненным циклом подключения к БД (открытие при запросе, закрытие после), реализует декоратор `login_required` для защиты маршрутов, создает тестовые данные при первом запуске.

**database.py** -- изолирует всю работу с базой данных. Содержит функции для инициализации схемы (`init_db`), CRUD-операции над пользователями и заметками. Все SQL-запросы параметризованы. Этот файл не знает ничего про HTTP -- только про SQLite.

**static/login.html** -- страница авторизации. Содержит переключатель "Enter / Register", два (или три) поля ввода и кнопку "Go". Валидирует ввод на клиенте перед отправкой. После успешного входа перенаправляет на notes.html.

**static/notes.html** -- основная рабочая страница. Загружает заметки пользователя, отображает их в виде карточек в адаптивной сетке. Содержит редактор заметок (выдвигающаяся панель), поиск, модальное окно подтверждения удаления.

---

## Как работает авторизация

### Регистрация

```mermaid
sequenceDiagram
    participant B as Браузер
    participant S as Flask (app.py)
    participant D as database.py
    participant DB as SQLite

    B->>S: POST /api/register {"username": "ivan", "password": "secret"}
    S->>S: Валидация (не пустые, длина <= 64/128)
    S->>S: generate_password_hash("secret")
    S->>D: create_user(conn, "ivan", "$pbkdf2-sha256$...")
    D->>DB: INSERT INTO users (username, password_hash) VALUES (?, ?)
    DB-->>D: lastrowid
    D-->>S: user_id
    S-->>B: 201 {"ok": true}
```

1. Пользователь вводит имя и пароль, подтверждает пароль.
2. Фронтенд проверяет, что пароли совпадают, и отправляет `POST /api/register`.
3. Backend проверяет, что поля не пустые и не слишком длинные.
4. Пароль хешируется через `werkzeug.security.generate_password_hash`. Используется алгоритм PBKDF2 с солью -- даже при утечке базы пароли нельзя восстановить.
5. Запись сохраняется в таблицу `users`. Если username уже занят, SQLite выбросит `IntegrityError` (constraint `UNIQUE`), и сервер вернет ошибку 409.
6. После успешной регистрации фронтенд автоматически выполняет логин (вызывает `POST /api/login`).

### Логин

1. Пользователь вводит имя и пароль, нажимает "Go".
2. Фронтенд отправляет `POST /api/login` с JSON.
3. Backend ищет пользователя по username в базе (`SELECT * FROM users WHERE username = ?`).
4. Если пользователь найден, проверяет пароль через `werkzeug.security.check_password_hash` -- сравнивает хеш введенного пароля с сохраненным.
5. При успехе записывает `user_id` в Flask-сессию: `session["user_id"] = user["id"]`.
6. Flask-сессия -- это подписанный cookie. Данные сессии сериализуются, подписываются `secret_key` и отправляются клиенту в cookie. При каждом следующем запросе браузер автоматически отправляет этот cookie обратно.

### Защита маршрутов

Декоратор `login_required` оборачивает все API-эндпоинты, требующие авторизации:

```python
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error": "Требуется авторизация"}), 401
        return f(*args, **kwargs)
    return wrapper
```

Если в сессии нет `user_id`, возвращается ошибка 401. Фронтенд при получении 401 перенаправляет на страницу логина.

### Выход

`POST /api/logout` вызывает `session.clear()`, что удаляет все данные из серверной сессии.

---

## Как работает CRUD заметок

### Создание (Create)

```
POST /api/notes
Body: {"title": "Note 26.03", "body": ""}
Response: 201 {"id": 5, "user_id": 1, "title": "Note 26.03", "body": "", "edited_at": "2026-03-26T12:00:00"}
```

При нажатии "New note" фронтенд отправляет запрос с заголовком вида "Note ДД.ММ" и пустым телом. Сервер вставляет запись в таблицу `notes` с текущим UTC-временем в поле `edited_at`. Новая заметка сразу появляется в сетке и открывается в редакторе.

### Чтение (Read)

```
GET /api/notes
Response: 200 [{"id": 5, "title": "...", "body": "...", "edited_at": "..."}, ...]
```

При загрузке notes.html вызывается `loadNotes()`, который запрашивает все заметки текущего пользователя. Сервер возвращает их отсортированными по `edited_at DESC` (новые сверху). Фронтенд отображает каждую заметку как карточку в CSS Grid.

### Обновление (Update)

```
PUT /api/notes/5
Body: {"title": "Новый заголовок", "body": "Текст"}
Response: 200 {"id": 5, "title": "Новый заголовок", ...}
```

Сохранение происходит при закрытии редактора (кнопка "Back", клик на затемненный фон или нажатие Escape). Фронтенд отправляет `PUT` с текущим содержимым полей. Сервер обновляет запись и устанавливает новое `edited_at`. Запрос включает `user_id` в WHERE-условие -- нельзя обновить чужую заметку.

### Удаление (Delete)

```
DELETE /api/notes/5
Response: 200 {"ok": true}
```

При нажатии "Delete" в редакторе появляется модальное окно подтверждения. При подтверждении фронтенд отправляет `DELETE`, сервер удаляет запись. Запрос также проверяет `user_id` -- можно удалить только свою заметку.

---

## Flow запроса: от клика до ответа

Рассмотрим полный путь запроса на примере создания заметки.

```mermaid
sequenceDiagram
    participant U as Пользователь
    participant JS as JavaScript (notes.html)
    participant F as Flask (app.py)
    participant DAL as database.py
    participant DB as SQLite

    U->>JS: Клик по "New note"
    JS->>JS: createNote() вызывается
    JS->>JS: Формирует заголовок "Note ДД.ММ"
    JS->>F: POST /api/notes (fetch API, JSON body)
    Note over JS,F: Cookie с session_id отправляется автоматически
    F->>F: login_required проверяет session["user_id"]
    F->>F: Извлекает title и body из JSON, обрезает по длине
    F->>DAL: create_note(conn, user_id, title, body)
    DAL->>DAL: Генерирует edited_at = datetime.now(timezone.utc).isoformat()
    DAL->>DB: INSERT INTO notes (...) VALUES (?, ?, ?, ?)
    DB-->>DAL: lastrowid = 5
    DAL-->>F: {"id": 5, "user_id": 1, "title": "...", ...}
    F-->>JS: HTTP 201, JSON body
    JS->>JS: notes.unshift(newNote) -- добавляет в начало массива
    JS->>JS: renderNotes() -- перерисовывает карточки
    JS->>JS: openEditor(5) -- открывает редактор
    U->>U: Видит новую заметку и открытый редактор
```

### Пошагово

1. **Клик пользователя** -- браузер вызывает обработчик `createNote()`.
2. **JavaScript формирует запрос** -- использует `fetch()` с методом POST, заголовком `Content-Type: application/json` и JSON-телом.
3. **Браузер добавляет cookie** -- Flask-сессия хранится в подписанном cookie, который браузер автоматически прикладывает к каждому запросу на тот же домен.
4. **Flask принимает запрос** -- маршрут `POST /api/notes` срабатывает, декоратор `login_required` проверяет наличие `user_id` в сессии.
5. **Валидация** -- Flask извлекает JSON из тела запроса, обрезает title до 256 символов и body до 50000 символов.
6. **Вызов database.py** -- Flask вызывает `db.create_note()`, передавая подключение, `user_id` из сессии, title и body.
7. **SQL-запрос** -- database.py выполняет параметризованный INSERT и фиксирует транзакцию (`conn.commit()`).
8. **Ответ поднимается обратно** -- database.py возвращает dict, Flask оборачивает его в `jsonify()` и отправляет HTTP 201.
9. **JavaScript обрабатывает ответ** -- парсит JSON, добавляет заметку в массив `notes`, перерисовывает сетку карточек, открывает редактор.

---

## Как фронтенд общается с бэкендом

Все взаимодействие происходит через **fetch API** и **JSON**.

### API-эндпоинты

| Метод | URL | Тело запроса | Ответ | Защита |
|-------|-----|-------------|-------|--------|
| `POST` | `/api/register` | `{"username", "password"}` | `201 {"ok": true}` | Нет |
| `POST` | `/api/login` | `{"username", "password"}` | `200 {"ok": true}` | Нет |
| `POST` | `/api/logout` | -- | `200 {"ok": true}` | Нет |
| `GET` | `/api/notes` | -- | `200 [...]` | `login_required` |
| `POST` | `/api/notes` | `{"title", "body"}` | `201 {note}` | `login_required` |
| `PUT` | `/api/notes/<id>` | `{"title", "body"}` | `200 {note}` | `login_required` |
| `DELETE` | `/api/notes/<id>` | -- | `200 {"ok": true}` | `login_required` |

### Паттерн взаимодействия

Фронтенд использует обертку `api()` для всех запросов:

```javascript
async function api(url, options = {}) {
  const res = await fetch(url, options);
  if (res.status === 401) {
    window.location.href = '/static/login.html';
    return null;
  }
  if (!res.ok) {
    console.error('API error:', res.status);
    return null;
  }
  return res;
}
```

Если сервер возвращает 401 (сессия истекла или отсутствует), пользователь автоматически перенаправляется на страницу входа. Остальные ошибки логируются в консоль.

### Пример вызова

```javascript
const res = await fetch('/api/notes', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ title: 'Заголовок', body: 'Текст' })
});
const note = await res.json();
```

---

## Как устроена база данных

Используется **SQLite** -- файловая база данных, не требующая отдельного сервера. Файл базы создается автоматически в `data/notes.db` при первом запуске.

### Таблицы

```mermaid
erDiagram
    users {
        INTEGER id PK
        TEXT username UK
        TEXT password_hash
    }

    notes {
        INTEGER id PK
        INTEGER user_id FK
        TEXT title
        TEXT body
        TEXT edited_at
    }

    users ||--o{ notes : "владеет"
```

Подробное описание полей, индексов и SQL DDL находится в [SCHEMA.md](SCHEMA.md).

### Ключевые особенности

- **Внешние ключи** включаются явно при каждом подключении (`PRAGMA foreign_keys = ON`), потому что SQLite по умолчанию их не проверяет.
- **WAL-режим** (`PRAGMA journal_mode=WAL`) обеспечивает конкурентное чтение во время записи.
- **Каскадное удаление** -- при удалении пользователя все его заметки удаляются автоматически.
- **Подключение на запрос** -- Flask создает подключение к БД при первом обращении в рамках запроса (через `g`) и закрывает его после отправки ответа (`teardown_appcontext`).

---

## Безопасность

### Хеширование паролей

Пароли никогда не хранятся в открытом виде. При регистрации пароль обрабатывается функцией `generate_password_hash()` из werkzeug, которая использует алгоритм PBKDF2-SHA256 с уникальной солью для каждого пользователя. Результат -- строка вида `pbkdf2:sha256:600000$salt$hash`.

При логине `check_password_hash()` хеширует введенный пароль с той же солью и сравнивает результат.

### Параметризованные SQL-запросы

Все SQL-запросы используют плейсхолдеры `?`, а данные передаются как параметры:

```python
conn.execute(
    "SELECT * FROM users WHERE username = ?", (username,)
)
```

Это полностью исключает SQL-инъекции -- даже если в username передать `'; DROP TABLE users;--`, это будет обработано как обычная строка.

### Валидация входных данных

- Username: не пустой, максимум 64 символа
- Password: не пустой, максимум 128 символов
- Title заметки: обрезается до 256 символов
- Body заметки: обрезается до 50 000 символов
- Совпадение паролей при регистрации проверяется на фронтенде

### Изоляция данных пользователей

Все запросы к заметкам включают `user_id` в WHERE-условие. Пользователь не может прочитать, изменить или удалить чужие заметки:

```python
conn.execute(
    "DELETE FROM notes WHERE id = ? AND user_id = ?", (note_id, user_id)
)
```

### Подписанные сессии

Flask подписывает cookie с данными сессии секретным ключом (`secret_key`). Подделать или изменить cookie без знания ключа невозможно.

### XSS-защита на фронтенде

При рендеринге заметок в HTML все данные проходят через функцию `escapeHtml()`, которая экранирует спецсимволы (`<`, `>`, `&`, `"`, `'`). Это предотвращает внедрение вредоносного JavaScript через текст заметки.

---

## Как запустить проект

### Локальный запуск

```bash
# 1. Установить зависимости
pip install -r requirements.txt

# 2. Запустить сервер
python app.py
```

Приложение запустится на `http://127.0.0.1:5000`. При первом запуске автоматически:
- создастся директория `data/` и файл `notes.db`
- создадутся таблицы `users` и `notes`
- если установлена переменная `FLASK_DEBUG=1`, создастся демо-пользователь `demo` с паролем `demo` и семью тестовыми заметками (в production-режиме демо-данные не создаются)

### Переменные окружения

| Переменная | Умолчание | Описание |
|-----------|-----------|----------|
| `SECRET_KEY` | Случайное значение | Секретный ключ для подписи сессий. При перезапуске без указания все сессии сбросятся |
| `DB_PATH` | `data/notes.db` | Путь к файлу базы данных |
| `FLASK_DEBUG` | `0` | Установить `1` для режима отладки с автоперезагрузкой |

### Запуск с Docker

```bash
docker build -t notes-app .
docker run -p 5000:5000 notes-app
```

---

## Как добавить новую фичу

Рассмотрим на примере: **добавление тегов к заметкам**. Пользователь сможет присвоить заметке один или несколько тегов и фильтровать заметки по тегу.

### Шаг 1. Изменить схему БД (database.py)

Добавить новую таблицу `tags` и junction-таблицу `note_tags` для связи M2M:

```python
conn.execute("""CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE(user_id, name)
)""")

conn.execute("""CREATE TABLE IF NOT EXISTS note_tags (
    note_id INTEGER NOT NULL,
    tag_id INTEGER NOT NULL,
    PRIMARY KEY (note_id, tag_id),
    FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
)""")
```

Написать функции для работы с тегами:

```python
def add_tag_to_note(conn, note_id, user_id, tag_name):
    # Создать тег если не существует, привязать к заметке
    ...

def get_tags_for_note(conn, note_id, user_id):
    # Получить все теги заметки
    ...

def get_notes_by_tag(conn, user_id, tag_name):
    # Получить все заметки с данным тегом
    ...
```

### Шаг 2. Добавить API-эндпоинты (app.py)

```python
@app.post("/api/notes/<int:note_id>/tags")
@login_required
def add_tag(note_id):
    data = request.get_json(silent=True) or {}
    tag_name = (data.get("name") or "").strip()
    if not tag_name:
        return jsonify({"error": "Имя тега обязательно"}), 400
    # Вызвать db.add_tag_to_note(...)
    ...

@app.get("/api/notes/<int:note_id>/tags")
@login_required
def list_tags(note_id):
    # Вызвать db.get_tags_for_note(...)
    ...
```

### Шаг 3. Обновить фронтенд (static/notes.html)

- Добавить UI для отображения тегов на карточке заметки (небольшие метки под заголовком).
- В редакторе добавить поле ввода для тегов.
- Добавить fetch-вызовы к новым эндпоинтам.
- Добавить фильтрацию по тегу (например, клик по тегу показывает только заметки с этим тегом).

### Шаг 4. Протестировать

- Создать заметку, добавить тег, проверить что он сохраняется.
- Проверить что теги привязаны к пользователю (другой пользователь не видит чужих тегов).
- Проверить каскадное удаление: удаление заметки должно удалить связи в `note_tags`.
- Проверить валидацию: пустой тег, слишком длинный тег, дублирование.

### Общий принцип

Для любой новой фичи порядок одинаковый:

1. **database.py** -- изменить схему, написать SQL-функции
2. **app.py** -- добавить эндпоинты, валидацию, вызвать функции из database.py
3. **static/*.html** -- обновить интерфейс, добавить fetch-вызовы
4. **Тесты** -- проверить все сценарии
