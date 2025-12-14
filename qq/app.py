from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3

app = Flask(__name__)
CORS(app)

DB = "queue.db"

def get_db():
    # FIX: Set isolation_level to None to handle transactions manually
    conn = sqlite3.connect(DB, isolation_level=None)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                disability TEXT NOT NULL
            )
        """)

@app.route("/join", methods=["POST"])
def join_queue():
    data = request.get_json()
    name = data.get("name")
    disability = data.get("disability")

    if not name:
        return jsonify({"error": "Name is required"}), 400

    with get_db() as conn:
        conn.execute(
            "INSERT INTO queue (name, disability) VALUES (?, ?)",
            (name, disability)
        )
        # FIX: Explicitly commit the insert to ensure data is written immediately
        conn.commit()
        position = conn.execute("SELECT COUNT(*) FROM queue").fetchone()[0]

    return jsonify({
        "message": "Joined queue successfully",
        "name": name,
        "position": position
    })

@app.route("/next", methods=["POST"])
def next_user():
    with get_db() as conn:
        user = conn.execute(
            "SELECT * FROM queue ORDER BY id LIMIT 1"
        ).fetchone()

        if not user:
            return jsonify({"message": "Queue is empty", "user": None})

        conn.execute("DELETE FROM queue WHERE id = ?", (user["id"],))
        # FIX: Explicitly commit the delete to ensure data is written immediately
        conn.commit()
        remaining = conn.execute("SELECT COUNT(*) FROM queue").fetchone()[0]

    return jsonify({
        "message": "Next user called",
        "user": {
            "name": user["name"],
            "disability": user["disability"]
        },
        "remaining": remaining
    })

@app.route("/status", methods=["GET"])
def status():
    with get_db() as conn:
        users = conn.execute(
            "SELECT name, disability FROM queue"
        ).fetchall()

    return jsonify({
        "queue_length": len(users),
        "queue": [dict(u) for u in users]
    })

if __name__ == "__main__":
    init_db()
    # FINAL FIX: Disable the reloader to prevent SQLite concurrency issues in debug mode.
    app.run(debug=True, use_reloader=False)