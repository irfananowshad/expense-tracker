from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
import csv
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'supersecretkey'

FILENAME = "expenses.csv"
USERS_FILE = "users.csv"
DAILY_LIMIT = 500

# ======================= Initialization =======================
def initialize_file():
    if not os.path.exists(FILENAME):
        with open(FILENAME, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["Username", "Date", "Amount", "Tag", "Payment Mode", "Notes"])

def initialize_users():
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["Username", "Password"])

# ======================= Utility Functions =======================
def read_expenses(username):
    expenses = []
    with open(FILENAME, newline="") as file:
        reader = csv.reader(file)
        next(reader)
        for row in reader:
            if row[0] == username:
                expenses.append(row[1:])
    return expenses

def write_expense(username, data):
    with open(FILENAME, "a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([username] + data)

def clear_expenses(username):
    rows = []
    with open(FILENAME, newline="") as file:
        reader = csv.reader(file)
        rows = [row for row in reader if row[0] != username or row[0] == "Username"]
    with open(FILENAME, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerows(rows)

def get_today_total(username):
    today = datetime.now().strftime("%Y-%m-%d")
    total = 0
    for row in read_expenses(username):
        if row[0] == today:
            try:
                total += float(row[1])
            except ValueError:
                continue
    return total

def delete_expense(username, index):
    expenses = read_expenses(username)
    if 0 <= index < len(expenses):
        del expenses[index]
        with open(FILENAME, newline="") as file:
            reader = csv.reader(file)
            headers = next(reader)
            other_data = [row for row in reader if row[0] != username]
        with open(FILENAME, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            for row in other_data:
                writer.writerow(row)
            for row in expenses:
                writer.writerow([username] + row)

# ======================= Auth Routes =======================
@app.route("/login", methods=["GET", "POST"])
def login():
    initialize_users()
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        with open(USERS_FILE, newline="") as file:
            reader = csv.reader(file)
            next(reader)
            for row in reader:
                if row[0] == username and row[1] == password:
                    session['username'] = username
                    return redirect(url_for("index"))
        flash("Invalid credentials")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop('username', None)
    return redirect(url_for("login"))

# ======================= Main Page =======================
@app.route("/", methods=["GET", "POST"])
def index():
    initialize_file()
    if 'username' not in session:
        return redirect(url_for("login"))

    username = session['username']

    if request.method == "POST":
        if 'clear' in request.form:
            clear_expenses(username)
            flash("All expenses cleared.")
            return redirect(url_for("index"))
        else:
            date = datetime.now().strftime("%Y-%m-%d")
            amount = request.form['amount']
            tag = request.form['tag']
            mode = request.form['mode']
            notes = request.form['notes']

            try:
                float(amount)
            except ValueError:
                flash("Amount must be a number.")
                return redirect(url_for("index"))

            write_expense(username, [date, amount, tag, mode, notes])
            flash("Expense added successfully!")
            return redirect(url_for("index"))

    expenses = read_expenses(username)
    total = get_today_total(username)
    limit_exceeded = total > DAILY_LIMIT

    return render_template("index.html", expenses=expenses, total=total, limit=DAILY_LIMIT, exceeded=limit_exceeded)

@app.route("/delete/<int:index>", methods=["POST"])
def delete(index):
    if 'username' in session:
        delete_expense(session['username'], index)
        flash("Expense deleted successfully!")
    return redirect(url_for("index"))

@app.route("/chart-data")
def chart_data():
    if 'username' not in session:
        return jsonify({})
    data = {}
    for row in read_expenses(session['username']):
        tag = row[2]
        try:
            amount = float(row[1])
        except ValueError:
            continue
        data[tag] = data.get(tag, 0) + amount
    return jsonify(data)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
