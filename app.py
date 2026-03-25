import os
import sqlite3
from functools import wraps
from typing import Any, Callable

from flask import Flask, g, jsonify, redirect, request, session
from werkzeug.security import check_password_hash, generate_password_hash

import database as db

app = Flask(__name__, static_folder="static")
app.secret_key = os.environ.get('SECRET_KEY')
if not app.secret_key:
    import warnings
    warnings.warn("SECRET_KEY не задан, используется случайный ключ. Сессии не переживут рестарт.")
    app.secret_key = os.urandom(24).hex()

DB_PATH = os.environ.get("DB_PATH", "data/notes.db")


def get_connection() -> sqlite3.Connection:
    if "db_conn" not in g:
        g.db_conn = db.get_connection(DB_PATH)
    return g.db_conn


@app.teardown_appcontext
def close_connection(exc: BaseException | None) -> None:
    conn = g.pop("db_conn", None)
    if conn is not None:
        conn.close()


def login_required(f: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(f)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if not session.get("user_id"):
            return jsonify({"error": "Требуется авторизация"}), 401
        return f(*args, **kwargs)
    return wrapper


@app.route("/")
def index() -> Any:
    return redirect("/static/login.html")


@app.post("/api/register")
def register() -> Any:
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()

    if not username or not password:
        return jsonify({"error": "Имя пользователя и пароль обязательны"}), 400

    if len(username) > 64 or len(password) > 128:
        return jsonify({"error": "Слишком длинное имя или пароль"}), 400

    conn = get_connection()
    password_hash = generate_password_hash(password)
    try:
        db.create_user(conn, username, password_hash)
    except sqlite3.IntegrityError:
        return jsonify({"error": "Пользователь уже существует"}), 409
    return jsonify({"ok": True}), 201


@app.post("/api/login")
def login() -> Any:
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()

    if not username or not password:
        return jsonify({"error": "Имя пользователя и пароль обязательны"}), 400

    conn = get_connection()
    user = db.get_user_by_username(conn, username)
    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Неверное имя пользователя или пароль"}), 401

    session["user_id"] = user["id"]
    return jsonify({"ok": True})


@app.post("/api/logout")
def logout() -> Any:
    session.clear()
    return jsonify({"ok": True})


@app.get("/api/notes")
@login_required
def list_notes() -> Any:
    conn = get_connection()
    notes = db.get_notes_by_user(conn, session["user_id"])
    return jsonify(notes)


@app.post("/api/notes")
@login_required
def create_note() -> Any:
    data = request.get_json(silent=True) or {}
    title = data.get("title", "")[:256]
    body = data.get("body", "")[:50000]

    conn = get_connection()
    note = db.create_note(conn, session["user_id"], title, body)
    return jsonify(note), 201


@app.put("/api/notes/<int:note_id>")
@login_required
def update_note(note_id: int) -> Any:
    data = request.get_json(silent=True) or {}
    title = data.get("title", "")[:256]
    body = data.get("body", "")[:50000]

    conn = get_connection()
    note = db.update_note(conn, note_id, session["user_id"], title, body)
    if note is None:
        return jsonify({"error": "Заметка не найдена"}), 404
    return jsonify(note)


@app.delete("/api/notes/<int:note_id>")
@login_required
def delete_note(note_id: int) -> Any:
    conn = get_connection()
    if not db.delete_note(conn, note_id, session["user_id"]):
        return jsonify({"error": "Заметка не найдена"}), 404
    return jsonify({"ok": True})


def create_test_data() -> None:
    conn = db.get_connection(DB_PATH)
    try:
        existing = db.get_user_by_username(conn, 'demo')
        if existing:
            return

        password_hash = generate_password_hash('demo')
        user_id = db.create_user(conn, 'demo', password_hash)

        test_notes = [
            ('Идеи для проекта', 'Собрать структуру вводного модуля, продумать формат первой недели,\nвыписать список обязательных тем и отдельно отметить, какие задания\nстоит дать в качестве базовой домашней практики.'),
            ('План статьи', 'Выписать тезисы для вступления, сократить длинный первый абзац,\nдобавить блок с примерами и после этого еще раз проверить общий тон,\nчтобы текст не выглядел слишком перегруженным.'),
            ('Созвон с командой', 'Обсудить главный сценарий пользователя, уточнить, как будут храниться\nзаметки, какие действия нужны на основном экране, и зафиксировать,\nчто по дизайну берем текущий стиль платформы без новых решений.'),
            ('Личные тезисы', 'Нужен спокойный экран без перегруза: темный фон, одинаковые карточки,\nчистая типографика, минимум лишних элементов и только базовые действия.'),
            ('Список покупок', 'Молоко, хлеб, яйца, сыр, помидоры, огурцы, куриная грудка,\nрис, макароны, оливковое масло, лимон, зелень.'),
            ('Книги для чтения', '1. Стивен Кинг — Сияние\n2. Харуки Мураками — Норвежский лес\n3. Фёдор Достоевский — Идиот\n4. Габриэль Маркес — Сто лет одиночества'),
            ('Рецепт пасты', 'Отварить пасту аль денте. На сковороде обжарить чеснок в оливковом масле,\nдобавить помидоры черри, базилик, соль и перец.\nСмешать с пастой, посыпать пармезаном.'),
        ]

        for title, body in test_notes:
            db.create_note(conn, user_id, title, body)
    except sqlite3.IntegrityError:
        pass
    finally:
        conn.close()


with app.app_context():
    db.init_db(DB_PATH)
    if os.environ.get('FLASK_DEBUG') == '1':
        create_test_data()

@app.route('/health')
def health() -> Any:
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "0") == "1")
