import sqlite3
from flask import Flask, jsonify, render_template, request
from database import get_db_connection as get_connection, init_db

app = Flask(__name__)
app.url_map.strict_slashes = False
init_db()


def error(message, status):
    return jsonify({"error": message}), status


def validate(data):
    if not isinstance(data, dict):
        return "Request body must be a JSON object"
    for field in ("name", "email", "course"):
        if not isinstance(data.get(field), str) or not data[field].strip():
            return f"'{field}' is required and must be text"
    if "@" not in data["email"]:
        return "'email' is not valid"
    if type(data.get("age")) is not int or not 1 <= data["age"] <= 120:
        return "'age' must be a whole number from 1 to 120"
    return None


def run(sql, params=()):
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute(sql, params)
            return cur.fetchall(), cur.lastrowid, cur.rowcount
    finally:
        conn.close()


def find(student_id):
    rows, _, _ = run("SELECT * FROM students WHERE id = ?", (student_id,))
    return dict(rows[0]) if rows else None


def values(data):
    return (
        data["name"].strip(),
        data["email"].strip().lower(),
        data["age"],
        data["course"].strip(),
    )


@app.get("/")
def home():
    return jsonify({"message": "Student API is running"})


@app.get("/ping")
def ping():
    return "App is working!"


@app.get("/view")
def view_students():
    rows, _, _ = run("SELECT * FROM students ORDER BY id")
    return render_template("students.html", students=[dict(r) for r in rows])


@app.post("/students")
def create_student():
    data = request.get_json(silent=True)
    problem = validate(data)
    if problem:
        return error(problem, 400)
    try:
        _, new_id, _ = run(
            "INSERT INTO students (name, email, age, course) VALUES (?, ?, ?, ?)",
            values(data),
        )
    except sqlite3.IntegrityError:
        return error("Email already exists", 409)
    return jsonify(find(new_id)), 201


@app.get("/students")
def list_students():
    rows, _, _ = run("SELECT * FROM students ORDER BY id")
    return jsonify([dict(r) for r in rows])


@app.get("/students/<int:student_id>")
def get_student(student_id):
    student = find(student_id)
    return jsonify(student) if student else error("Student not found", 404)


@app.put("/students/<int:student_id>")
def update_student(student_id):
    data = request.get_json(silent=True)
    problem = validate(data)
    if problem:
        return error(problem, 400)
    try:
        _, _, changed = run(
            "UPDATE students SET name=?, email=?, age=?, course=? WHERE id=?",
            (*values(data), student_id),
        )
    except sqlite3.IntegrityError:
        return error("Email already exists", 409)
    return jsonify(find(student_id)) if changed else error("Student not found", 404)


@app.delete("/students/<int:student_id>")
def delete_student(student_id):
    _, _, changed = run("DELETE FROM students WHERE id = ?", (student_id,))
    if not changed:
        return error("Student not found", 404)
    return jsonify({"message": "Student deleted"})


if __name__ == "__main__":
    from waitress import serve
    print(app.url_map)
    print("Server running on http://127.0.0.1:5001")
    serve(app, host="127.0.0.1", port=5001)
