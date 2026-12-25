import sqlite3
from flask import Flask, jsonify, redirect, render_template_string, request

app = Flask(__name__)
FIELDS = ["name", "age", "department", "framework", "email"]

def run(sql, args=()):
    con = sqlite3.connect("student_api.db")
    con.row_factory = sqlite3.Row
    with con:
        rows = [dict(r) for r in con.execute(sql, args)]
    con.close()
    return rows

run("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT, age INTEGER, department TEXT, email TEXT)")
if "framework" not in [c["name"] for c in run("PRAGMA table_info(students)")]:
    run("ALTER TABLE students ADD COLUMN framework TEXT DEFAULT ''")

PAGE = """
<h1>Student Management</h1>
<form method="post" action="/add">
<input name="name" placeholder="Name" required>
<input name="age" type="number" placeholder="Age" required>
<input name="department" placeholder="Department" required>
<input name="framework" placeholder="Framework" required>
<input name="email" type="email" placeholder="Email" required>
<button>Add</button>
</form>
<table border="1" cellpadding="8">
<tr><th>ID</th><th>Name</th><th>Age</th><th>Department</th><th>Framework</th><th>Email</th><th>Action</th></tr>
{% for s in students %}
<tr><td>{{s.id}}</td><td>{{s.name}}</td><td>{{s.age}}</td><td>{{s.department}}</td><td>{{s.framework}}</td><td>{{s.email}}</td>
<td><form method="post" action="/delete/{{s.id}}"><button>Delete</button></form></td></tr>
{% endfor %}
</table>
"""

def values(d):
    return [d.get(f, "") for f in FIELDS]

def add(d):
    run("INSERT INTO students (name,age,department,framework,email) VALUES (?,?,?,?,?)", values(d))

@app.route("/")
def home():
    return render_template_string(PAGE, students=run("SELECT * FROM students"))

@app.route("/add", methods=["POST"])
def add_form():
    add(request.form)
    return redirect("/")

@app.route("/delete/<int:sid>", methods=["POST"])
def delete_form(sid):
    run("DELETE FROM students WHERE id=?", [sid])
    return redirect("/")

@app.route("/students", methods=["GET", "POST"])
def students():
    if request.method == "POST":
        add(request.get_json())
        return jsonify(message="Student added"), 201
    return jsonify(run("SELECT * FROM students"))

@app.route("/students/<int:sid>", methods=["GET", "PUT", "DELETE"])
def student(sid):
    rows = run("SELECT * FROM students WHERE id=?", [sid])
    if not rows:
        return jsonify(error="Student not found"), 404
    if request.method == "PUT":
        run("UPDATE students SET name=?,age=?,department=?,framework=?,email=? WHERE id=?", values(request.get_json()) + [sid])
        return jsonify(message="Student updated")
    if request.method == "DELETE":
        run("DELETE FROM students WHERE id=?", [sid])
        return jsonify(message="Student deleted")
    return jsonify(rows[0])

if __name__ == "__main__":
    app.run(debug=True)
