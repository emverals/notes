# Схема базы данных

## ER-диаграмма

```mermaid
erDiagram
    users {
        INTEGER id PK "AUTOINCREMENT"
        TEXT username UK "NOT NULL, UNIQUE"
        TEXT password_hash "NOT NULL"
    }

    notes {
        INTEGER id PK "AUTOINCREMENT"
        INTEGER user_id FK "NOT NULL"
        TEXT title "NOT NULL, DEFAULT ''"
        TEXT body "NOT NULL, DEFAULT ''"
        TEXT edited_at "NOT NULL"
    }

    users ||--o{ notes : "has many"
```

## Описание таблиц

### users

Хранит учетные записи пользователей.

| Поле | Тип | Constraints | Описание |
|------|-----|-------------|----------|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Уникальный идентификатор пользователя |
| `username` | `TEXT` | `UNIQUE NOT NULL` | Имя пользователя для входа. Уникальное, максимум 64 символа (ограничение на уровне приложения) |
| `password_hash` | `TEXT` | `NOT NULL` | Хеш пароля, сгенерированный через `werkzeug.security.generate_password_hash` |

### notes

Хранит заметки пользователей. Каждая заметка принадлежит одному пользователю.

| Поле | Тип | Constraints | Описание |
|------|-----|-------------|----------|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Уникальный идентификатор заметки |
| `user_id` | `INTEGER` | `NOT NULL, FOREIGN KEY -> users(id)` | Ссылка на владельца заметки |
| `title` | `TEXT` | `NOT NULL DEFAULT ''` | Заголовок заметки. Максимум 256 символов (ограничение на уровне приложения) |
| `body` | `TEXT` | `NOT NULL DEFAULT ''` | Текст заметки. Максимум 50 000 символов (ограничение на уровне приложения) |
| `edited_at` | `TEXT` | `NOT NULL` | Дата и время последнего редактирования в формате ISO 8601 (UTC) |

## Индексы

| Индекс | Таблица | Поле | Назначение |
|--------|---------|------|------------|
| `idx_notes_user_id` | `notes` | `user_id` | Ускорение выборки заметок по пользователю (`WHERE user_id = ?`) |
| _(встроенный)_ | `users` | `username` | Автоматически создается SQLite для constraint `UNIQUE` |
| _(встроенный)_ | `users` | `id` | Автоматически создается для `PRIMARY KEY` |
| _(встроенный)_ | `notes` | `id` | Автоматически создается для `PRIMARY KEY` |

## Связи

### users -> notes (один ко многим)

- Тип: **1:N** -- один пользователь может иметь множество заметок
- Внешний ключ: `notes.user_id` ссылается на `users.id`
- Каскадное удаление: `ON DELETE CASCADE` -- при удалении пользователя все его заметки удаляются автоматически
- Внешние ключи включаются явно при каждом подключении через `PRAGMA foreign_keys = ON`

## SQL DDL

```sql
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    body TEXT NOT NULL DEFAULT '',
    edited_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_notes_user_id ON notes(user_id);
```

### PRAGMA-настройки при подключении

```sql
PRAGMA foreign_keys = ON;   -- включение поддержки внешних ключей (по умолчанию выключена в SQLite)
PRAGMA journal_mode = WAL;  -- Write-Ahead Logging для лучшей производительности при конкурентном доступе
```
