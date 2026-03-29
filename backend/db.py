import sqlite3
import os

BASE_DIR = os.path.dirname(__file__)
DB_PATH = os.path.join(BASE_DIR, "data.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def row_to_dict(row):
    if row is None:
        return None
    data = dict(row)
    if "tags" in data and data["tags"] is not None:
        data["tags"] = [tag for tag in data["tags"].split(",") if tag]
    return data


def get_table_columns(conn, table_name):
    cursor = conn.execute(f"PRAGMA table_info({table_name})")
    return [row[1] for row in cursor.fetchall()]


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS clubs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT,
            tags TEXT,
            description TEXT,
            recruitment_period TEXT,
            quota INTEGER,
            contact TEXT,
            hotness INTEGER
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            student_id TEXT,
            username TEXT,
            club_id INTEGER,
            club_name TEXT,
            reason TEXT,
            status TEXT,
            created_at TEXT
        )
        """
    )
    existing_columns = get_table_columns(conn, "applications")
    if existing_columns and "username" not in existing_columns:
        cursor.execute("ALTER TABLE applications ADD COLUMN username TEXT")
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
        """
    )
    cursor.execute("SELECT COUNT(1) FROM clubs")
    if cursor.fetchone()[0] == 0:
        clubs = [
            ("摄影与影像社", "艺术类", "摄影,创意,技术,活动策划", "面向热爱摄影的新生，提供外拍、剪辑、展览机会。", "3月-4月", 20, "photo_club@university.edu", 88),
            ("编程与创新社", "科技类", "编程,算法,产品,创新", "面向对技术和创业感兴趣的新生，组织项目孵化、算法训练营。", "3月-5月", 25, "code_club@university.edu", 92),
            ("志愿服务与公益社", "公益类", "公益,组织,沟通,实践", "将社会服务与校园活动结合，推动社区公益与志愿项目。", "3月-4月", 30, "volunteer_club@university.edu", 80),
        ]
        cursor.executemany(
            "INSERT INTO clubs (name, category, tags, description, recruitment_period, quota, contact, hotness) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            clubs,
        )
    cursor.execute("SELECT COUNT(1) FROM users")
    if cursor.fetchone()[0] == 0:
        users = [
            ("admin", "admin123", "admin"),
            ("student", "student123", "student"),
        ]
        cursor.executemany(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            users,
        )
    conn.commit()
    conn.close()


def get_user(username, password=None):
    conn = get_db_connection()
    if password is None:
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    else:
        user = conn.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password)).fetchone()
    conn.close()
    return dict(user) if user else None


def get_user_from_token(token):
    if not token:
        return None
    if not token.endswith("-token"):
        return None
    username = token[:-6]
    return get_user(username)


def add_user(username, password, role="student"):
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", (username, password, role))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return None
    user = get_user(username)
    conn.close()
    return user


def get_clubs():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM clubs ORDER BY hotness DESC").fetchall()
    conn.close()
    return [row_to_dict(row) for row in rows]


def get_club_by_id(club_id):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM clubs WHERE id = ?", (club_id,)).fetchone()
    conn.close()
    return row_to_dict(row)


def add_club(data):
    conn = get_db_connection()
    conn.execute(
        "INSERT INTO clubs (name, category, tags, description, recruitment_period, quota, contact, hotness) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            data["name"],
            data["category"],
            ",".join(data["tags"]),
            data["description"],
            data["recruitment_period"],
            data["quota"],
            data["contact"],
            data.get("hotness", 80),
        ),
    )
    conn.commit()
    conn.close()


def get_applications():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM applications ORDER BY id DESC").fetchall()
    conn.close()
    return [row_to_dict(row) for row in rows]


def get_applications_by_user(username):
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM applications WHERE username = ? ORDER BY id DESC", (username,)).fetchall()
    conn.close()
    return [row_to_dict(row) for row in rows]


def add_application(data):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO applications (name, student_id, username, club_id, club_name, reason, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            data["name"],
            data["student_id"],
            data.get("username"),
            data["club_id"],
            data["club_name"],
            data.get("reason", ""),
            "待审核",
            data["created_at"],
        ),
    )
    conn.commit()
    application_id = cursor.lastrowid
    conn.close()
    return application_id


def update_application_status(application_id, status):
    conn = get_db_connection()
    conn.execute("UPDATE applications SET status = ? WHERE id = ?", (status, application_id))
    conn.commit()
    conn.close()
