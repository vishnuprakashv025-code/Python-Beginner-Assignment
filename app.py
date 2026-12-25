import os, sqlite3
from flask import Flask, jsonify, redirect, render_template_string, request, session

app = Flask(__name__)
app.secret_key = os.urandom(24)

def run(sql, args=()):
    con = sqlite3.connect("student_api.db")
    con.row_factory = sqlite3.Row
    with con:
        rows = [dict(r) for r in con.execute(sql, args)]
    con.close()
    return rows

run("CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY, name TEXT, age INTEGER, department TEXT, email TEXT)")

HEAD = """<meta name="viewport" content="width=device-width, initial-scale=1">
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">"""

LOGIN = HEAD + """
<body class="bg-primary-subtle"><div class="container mt-5" style="max-width:360px">
<form method="post" class="card card-body shadow">
<h3 class="text-primary">Login</h3>
<p class="text-danger">{{error}}</p>
<input class="form-control mb-2" name="username" placeholder="Username" required>
<input class="form-control mb-3" name="password" type="password" placeholder="Password" required>
<button class="btn btn-primary">Login</button>
</form></div></body>"""

PAGE = HEAD + """
<body class="bg-light"><nav class="navbar navbar-dark bg-primary px-3">
<span class="navbar-brand">Student Management</span><a class="btn btn-warning" href="/logout">Logout</a></nav>
<div class="container mt-4">
<form method="post" action="/add" class="row g-2 mb-3">
<div class="col-md"><input class="form-control" name="name" placeholder="Name" required></div>
<div class="col-md"><input class="form-control" name="age" type="number" placeholder="Age" required></div>
<div class="col-md"><input class="form-control" name="department" placeholder="Department" required></div>
<div class="col-md"><input class="form-control" name="email" type="email" placeholder="Email" required></div>
<div class="col-md-auto"><button class="btn btn-success">Add</button></div>
</form>
<div class="table-responsive"><table class="table table-striped table-bordered">
<tr class="table-primary"><th>ID</th><th>Name</th><th>Age</th><th>Department</th><th>Email</th><th>Action</th></tr>
{% for s in students %}
<tr><td>{{s.id}}</td><td>{{s.name}}</td><td>{{s.age}}</td><td>{{s.department}}</td><td>{{s.email}}</td>
<td><form method="post" action="/delete/{{s.id}}"><button class="btn btn-danger btn-sm">Delete</button></form></td></tr>
{% endfor %}
</table></div></div></body>"""

def values(d):
    return [d.get(f, "") for f in ["name", "age", "department", "email"]]

def add(d):
    run("INSERT INTO students (name,age,department,email) VALUES (?,?,?,?)", values(d))

@app.before_request
def check_login():
    if request.endpoint in ("home", "add_form", "delete_form") and not session.get("user"):
        return redirect("/login")

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "admin123":
            session["user"] = "admin"
            return redirect("/")
        error = "Wrong username or password"
    return render_template_string(LOGIN, error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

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
        run("UPDATE students SET name=?,age=?,department=?,email=? WHERE id=?", values(request.get_json()) + [sid])
        return jsonify(message="Student updated")
    if request.method == "DELETE":
        run("DELETE FROM students WHERE id=?", [sid])
        return jsonify(message="Student deleted")
    return jsonify(rows[0])

if __name__ == "__main__":
    app.run(debug=True)
