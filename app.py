"""
Room Reservation System - Main Flask Application
For educational institution use
"""

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime, date

app = Flask(__name__)
app.secret_key = "room_reservation_secret_key_2024"

DATABASE = "database.db"

def get_db():
    """Connect to the SQLite database."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Create all tables if they don't exist."""
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            created_by_admin INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_name TEXT NOT NULL,
            room_type TEXT NOT NULL,
            availability_status TEXT DEFAULT 'Available'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reservations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            reservation_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            purpose TEXT,
            status TEXT DEFAULT 'pending',
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (room_id) REFERENCES rooms(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS deleted_accounts_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            role TEXT NOT NULL,
            deleted_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS deleted_reservations_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            room_id INTEGER,
            reservation_date TEXT,
            start_time TEXT,
            end_time TEXT,
            deleted_at TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            message TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

def auto_complete_reservations():
    """
    Automatically mark reservations as 'completed' if:
    - The reservation date has already passed, OR
    - The end time has passed on the current day
    Run this on dashboard, reservation list, and schedule page loads.
    """
    conn = get_db()
    cursor = conn.cursor()

    today = date.today().isoformat()
    now_time = datetime.now().strftime("%H:%M")

    cursor.execute("""
        UPDATE reservations
        SET status = 'completed'
        WHERE status = 'approved'
          AND (
            reservation_date < ?
            OR (reservation_date = ? AND end_time <= ?)
          )
    """, (today, today, now_time))

    conn.commit()
    conn.close()

def get_unread_notification_count():
    """Return count of unread notifications (for badge in nav)."""
    if session.get("role") not in ("admin", "moderator"):
        return 0
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM notifications WHERE is_read = 0")
    count = cursor.fetchone()[0]
    conn.close()
    return count

@app.route("/")
def index():
    """Redirect to dashboard if logged in, else to login page."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    """Handle user login."""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid username or password.", "error")

    return render_template("auth.html", page="login")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    """Handle student/teacher self-registration."""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        role = request.form.get("role", "").strip()

        if role not in ("student", "teacher"):
            flash("Invalid role. Only students and teachers can register.", "error")
            return render_template("auth.html", page="signup")

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cursor.fetchone():
            conn.close()
            flash("Username already exists. Please choose another.", "error")
            return render_template("auth.html", page="signup")

        hashed_pw = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO users (username, password, role, created_by_admin) VALUES (?, ?, ?, 0)",
            (username, hashed_pw, role)
        )
        conn.commit()
        conn.close()

        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("auth.html", page="signup")

@app.route("/logout")
def logout():
    """Clear session and redirect to login."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))

@app.route("/register_admin", methods=["GET", "POST"])
def register_admin():
    """Allow creation of admin ONLY if no admin exists yet."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE role = 'admin'")
    existing_admin = cursor.fetchone()
    conn.close()

    if existing_admin:
        flash("Admin account already exists.", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cursor.fetchone():
            conn.close()
            flash("Username already taken.", "error")
            return render_template("auth.html", page="register_admin")

        hashed_pw = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO users (username, password, role, created_by_admin) VALUES (?, ?, 'admin', 1)",
            (username, hashed_pw)
        )
        conn.commit()
        conn.close()
        flash("Admin account created! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("auth.html", page="register_admin")

@app.route("/dashboard")
def dashboard():
    """Main dashboard - accessible to all logged-in users."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    auto_complete_reservations()

    conn = get_db()
    cursor = conn.cursor()

    total_rooms = cursor.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
    total_users = cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_reservations = cursor.execute("SELECT COUNT(*) FROM reservations").fetchone()[0]
    pending_reservations = cursor.execute(
        "SELECT COUNT(*) FROM reservations WHERE status = 'pending'"
    ).fetchone()[0]

    if session["role"] in ("student", "teacher"):
        cursor.execute("""
            SELECT r.*, ro.room_name, ro.room_type
            FROM reservations r
            JOIN rooms ro ON r.room_id = ro.id
            WHERE r.user_id = ?
            ORDER BY r.reservation_date DESC LIMIT 5
        """, (session["user_id"],))
    else:

        cursor.execute("""
            SELECT r.*, ro.room_name, ro.room_type, u.username
            FROM reservations r
            JOIN rooms ro ON r.room_id = ro.id
            JOIN users u ON r.user_id = u.id
            ORDER BY r.reservation_date DESC LIMIT 5
        """)

    recent_reservations = cursor.fetchall()
    notif_count = get_unread_notification_count()
    conn.close()

    return render_template("pages.html", page="dashboard",
        total_rooms=total_rooms,
        total_users=total_users,
        total_reservations=total_reservations,
        pending_reservations=pending_reservations,
        recent_reservations=recent_reservations,
        notif_count=notif_count
    )

@app.route("/rooms")
def rooms():
    """Display all rooms in a grid layout."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM rooms ORDER BY room_name")
    all_rooms = cursor.fetchall()
    notif_count = get_unread_notification_count()
    conn.close()

    return render_template("pages.html", page="rooms", rooms=all_rooms, notif_count=notif_count)

@app.route("/room/<int:room_id>/schedule")
def room_schedule(room_id):
    """View the schedule/reservations for a specific room."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    auto_complete_reservations()

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    room = cursor.fetchone()
    if not room:
        flash("Room not found.", "error")
        return redirect(url_for("rooms"))

    cursor.execute("""
        SELECT r.*, u.username
        FROM reservations r
        JOIN users u ON r.user_id = u.id
        WHERE r.room_id = ?
        ORDER BY r.reservation_date DESC, r.start_time ASC
    """, (room_id,))
    schedules = cursor.fetchall()
    notif_count = get_unread_notification_count()
    conn.close()

    return render_template("pages.html", page="schedule", room=room, schedules=schedules, notif_count=notif_count)

@app.route("/create_room", methods=["GET", "POST"])
def create_room():
    if "user_id" not in session or session["role"] != "admin":
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        room_name = request.form.get("room_name", "").strip()
        room_type = request.form.get("room_type", "").strip()

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO rooms (room_name, room_type, availability_status) VALUES (?, ?, 'Available')",
            (room_name, room_type)
        )
        conn.commit()
        conn.close()
        flash(f"Room '{room_name}' created successfully.", "success")
        return redirect(url_for("rooms"))

    notif_count = get_unread_notification_count()
    return render_template("forms.html", page="create_room", notif_count=notif_count)

@app.route("/edit_room/<int:room_id>", methods=["GET", "POST"])
def edit_room(room_id):
    if "user_id" not in session or session["role"] != "admin":
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM rooms WHERE id = ?", (room_id,))
    room = cursor.fetchone()

    if not room:
        conn.close()
        flash("Room not found.", "error")
        return redirect(url_for("rooms"))

    if request.method == "POST":
        room_name = request.form.get("room_name", "").strip()
        room_type = request.form.get("room_type", "").strip()
        availability_status = request.form.get("availability_status", "Available").strip()

        cursor.execute("""
            UPDATE rooms SET room_name = ?, room_type = ?, availability_status = ?
            WHERE id = ?
        """, (room_name, room_type, availability_status, room_id))
        conn.commit()
        conn.close()
        flash("Room updated successfully.", "success")
        return redirect(url_for("rooms"))

    conn.close()
    notif_count = get_unread_notification_count()
    return render_template("forms.html", page="edit_room", room=room, notif_count=notif_count)

@app.route("/delete_room/<int:room_id>", methods=["POST"])
def delete_room(room_id):
    if "user_id" not in session or session["role"] != "admin":
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM rooms WHERE id = ?", (room_id,))
    conn.commit()
    conn.close()
    flash("Room deleted successfully.", "success")
    return redirect(url_for("rooms"))

@app.route("/reservations")
def reservations():
    """View reservations - admin/moderator see all, students/teachers see own."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    auto_complete_reservations()

    conn = get_db()
    cursor = conn.cursor()

    if session["role"] in ("admin", "moderator"):
        cursor.execute("""
            SELECT r.*, ro.room_name, u.username
            FROM reservations r
            JOIN rooms ro ON r.room_id = ro.id
            JOIN users u ON r.user_id = u.id
            ORDER BY r.reservation_date DESC
        """)
    else:
        cursor.execute("""
            SELECT r.*, ro.room_name, ro.room_type
            FROM reservations r
            JOIN rooms ro ON r.room_id = ro.id
            WHERE r.user_id = ?
            ORDER BY r.reservation_date DESC
        """, (session["user_id"],))

    all_reservations = cursor.fetchall()
    notif_count = get_unread_notification_count()
    conn.close()

    return render_template("pages.html", page="reservations", reservations=all_reservations, notif_count=notif_count)

@app.route("/create", methods=["GET", "POST"])
def create():
    """Students and teachers can submit a reservation request."""
    if "user_id" not in session:
        return redirect(url_for("login"))
    if session["role"] not in ("student", "teacher"):
        flash("Only students and teachers can make reservations.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM rooms WHERE availability_status = 'Available'")
    available_rooms = cursor.fetchall()

    if request.method == "POST":
        room_id = request.form.get("room_id")
        reservation_date = request.form.get("reservation_date", "").strip()
        start_time = request.form.get("start_time", "").strip()
        end_time = request.form.get("end_time", "").strip()
        purpose = request.form.get("purpose", "").strip()

        cursor.execute("""
            SELECT id FROM reservations
            WHERE room_id = ?
              AND reservation_date = ?
              AND status IN ('pending', 'approved')
              AND NOT (end_time <= ? OR start_time >= ?)
        """, (room_id, reservation_date, start_time, end_time))
        conflict = cursor.fetchone()

        if conflict:
            conn.close()
            flash("This room is already reserved for the selected time. Please choose another time.", "error")
            return redirect(url_for("create"))

        cursor.execute("""
            INSERT INTO reservations (user_id, room_id, reservation_date, start_time, end_time, purpose, status)
            VALUES (?, ?, ?, ?, ?, ?, 'pending')
        """, (session["user_id"], room_id, reservation_date, start_time, end_time, purpose))
        conn.commit()
        conn.close()
        flash("Reservation request submitted successfully!", "success")
        return redirect(url_for("reservations"))

    conn.close()
    notif_count = get_unread_notification_count()
    return render_template("forms.html", page="create_reservation", rooms=available_rooms, notif_count=notif_count)

@app.route("/read")
def read():
    """Alias for reservations list."""
    return redirect(url_for("reservations"))

@app.route("/update/<int:res_id>", methods=["GET", "POST"])
def update(res_id):
    """Admin/moderator can edit a reservation."""
    if "user_id" not in session or session["role"] not in ("admin", "moderator"):
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT r.*, ro.room_name
        FROM reservations r
        JOIN rooms ro ON r.room_id = ro.id
        WHERE r.id = ?
    """, (res_id,))
    reservation = cursor.fetchone()

    if not reservation:
        conn.close()
        flash("Reservation not found.", "error")
        return redirect(url_for("reservations"))

    if reservation["status"] in ("completed", "rejected"):
        conn.close()
        flash("Cannot edit a reservation that is already completed or rejected.", "error")
        return redirect(url_for("reservations"))

    cursor.execute("SELECT * FROM rooms")
    all_rooms = cursor.fetchall()

    if request.method == "POST":
        room_id = request.form.get("room_id")
        reservation_date = request.form.get("reservation_date", "").strip()
        start_time = request.form.get("start_time", "").strip()
        end_time = request.form.get("end_time", "").strip()
        purpose = request.form.get("purpose", "").strip()
        status = request.form.get("status", "pending").strip()

        cursor.execute("""
            UPDATE reservations
            SET room_id = ?, reservation_date = ?, start_time = ?,
                end_time = ?, purpose = ?, status = ?
            WHERE id = ?
        """, (room_id, reservation_date, start_time, end_time, purpose, status, res_id))
        conn.commit()
        conn.close()
        flash("Reservation updated successfully.", "success")
        return redirect(url_for("reservations"))

    conn.close()
    notif_count = get_unread_notification_count()
    return render_template("forms.html", page="edit_reservation",
        reservation=reservation, rooms=all_rooms, notif_count=notif_count
    )

@app.route("/delete/<int:res_id>", methods=["POST"])
def delete(res_id):
    """Admin/moderator can delete a reservation — but NOT if it is approved."""
    if "user_id" not in session or session["role"] not in ("admin", "moderator"):
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT status FROM reservations WHERE id = ?", (res_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        flash("Reservation not found.", "error")
        return redirect(url_for("reservations"))

    if row["status"] == "approved":
        conn.close()
        flash("Cannot delete an approved reservation.", "error")
        return redirect(url_for("reservations"))

    cursor.execute("DELETE FROM reservations WHERE id = ?", (res_id,))
    conn.commit()
    conn.close()
    flash("Reservation deleted.", "success")
    return redirect(url_for("reservations"))

@app.route("/approve/<int:res_id>", methods=["POST"])
def approve_reservation(res_id):
    if "user_id" not in session or session["role"] not in ("admin", "moderator"):
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE reservations SET status = 'approved' WHERE id = ?", (res_id,))
    conn.commit()
    conn.close()
    flash("Reservation approved.", "success")
    return redirect(url_for("reservations"))

@app.route("/reject/<int:res_id>", methods=["POST"])
def reject_reservation(res_id):
    """Can only reject a pending reservation — not an already-approved one."""
    if "user_id" not in session or session["role"] not in ("admin", "moderator"):
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT status FROM reservations WHERE id = ?", (res_id,))
    row = cursor.fetchone()

    if not row:
        conn.close()
        flash("Reservation not found.", "error")
        return redirect(url_for("reservations"))

    if row["status"] == "approved":
        conn.close()
        flash("Cannot reject an already-approved reservation.", "error")
        return redirect(url_for("reservations"))

    cursor.execute("UPDATE reservations SET status = 'rejected' WHERE id = ?", (res_id,))
    conn.commit()
    conn.close()
    flash("Reservation rejected.", "success")
    return redirect(url_for("reservations"))

@app.route("/create_moderator", methods=["GET", "POST"])
def create_moderator():
    """Admin-only: Create a new moderator account."""
    if "user_id" not in session or session["role"] != "admin":
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        if cursor.fetchone():
            conn.close()
            flash("Username already exists.", "error")
            return redirect(url_for("create_moderator"))

        hashed_pw = generate_password_hash(password)
        cursor.execute(
            "INSERT INTO users (username, password, role, created_by_admin) VALUES (?, ?, 'moderator', 1)",
            (username, hashed_pw)
        )
        conn.commit()
        conn.close()
        flash(f"Moderator '{username}' created successfully.", "success")
        return redirect(url_for("view_moderators"))

    notif_count = get_unread_notification_count()
    return render_template("forms.html", page="create_moderator", notif_count=notif_count)

@app.route("/view_moderators")
def view_moderators():
    """Admin-only: View all moderators."""
    if "user_id" not in session or session["role"] != "admin":
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE role = 'moderator'")
    moderators = cursor.fetchall()
    notif_count = get_unread_notification_count()
    conn.close()

    return render_template("admin.html", page="view_moderators", moderators=moderators, notif_count=notif_count)

@app.route("/delete_moderator/<int:mod_id>", methods=["POST"])
def delete_moderator(mod_id):
    """Admin-only: Delete a moderator account."""
    if "user_id" not in session or session["role"] != "admin":
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT role FROM users WHERE id = ?", (mod_id,))
    user = cursor.fetchone()
    if not user or user["role"] != "moderator":
        conn.close()
        flash("Invalid action.", "error")
        return redirect(url_for("view_moderators"))

    cursor.execute("DELETE FROM users WHERE id = ?", (mod_id,))
    conn.commit()
    conn.close()
    flash("Moderator deleted successfully.", "success")
    return redirect(url_for("view_moderators"))

@app.route("/manage_users")
def manage_users():
    """Admin: View all users."""
    if "user_id" not in session or session["role"] != "admin":
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, role, created_by_admin FROM users ORDER BY role, username")
    all_users = cursor.fetchall()
    notif_count = get_unread_notification_count()
    conn.close()

    return render_template("admin.html", page="manage_users", users=all_users, notif_count=notif_count)

@app.route("/delete_account", methods=["POST"])
def delete_account():
    """
    Students and teachers can delete their own account.
    - Logs the deleted account
    - Logs future (unused) reservations
    - Creates a notification
    - Deletes the account and reservations
    """
    if "user_id" not in session or session["role"] not in ("student", "teacher"):
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    user_id = session["user_id"]
    username = session["username"]
    role = session["role"]
    now = datetime.now().isoformat()
    today = date.today().isoformat()

    cursor.execute("""
        SELECT * FROM reservations
        WHERE user_id = ? AND status IN ('pending', 'approved')
          AND reservation_date >= ?
    """, (user_id, today))
    future_reservations = cursor.fetchall()
    unused_count = len(future_reservations)

    for res in future_reservations:
        cursor.execute("""
            INSERT INTO deleted_reservations_log
            (user_id, room_id, reservation_date, start_time, end_time, deleted_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (res["user_id"], res["room_id"], res["reservation_date"],
              res["start_time"], res["end_time"], now))

    cursor.execute("""
        INSERT INTO deleted_accounts_log (username, role, deleted_at)
        VALUES (?, ?, ?)
    """, (username, role, now))

    message = f"User {username} deleted their account with {unused_count} unused reservation(s)."
    cursor.execute("""
        INSERT INTO notifications (message, is_read, created_at)
        VALUES (?, 0, ?)
    """, (message, now))

    cursor.execute("DELETE FROM reservations WHERE user_id = ?", (user_id,))

    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))

    conn.commit()
    conn.close()

    session.clear()
    flash("Your account has been deleted.", "info")
    return redirect(url_for("login"))

@app.route("/notifications")
def notifications():
    """View all notifications (admin/moderator only)."""
    if "user_id" not in session or session["role"] not in ("admin", "moderator"):
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notifications ORDER BY created_at DESC")
    all_notifications = cursor.fetchall()
    notif_count = get_unread_notification_count()
    conn.close()

    return render_template("pages.html", page="notifications",
        notifications=all_notifications, notif_count=notif_count
    )

@app.route("/notifications/read/<int:notif_id>", methods=["POST"])
def mark_notification_read(notif_id):
    """Mark a notification as read."""
    if "user_id" not in session or session["role"] not in ("admin", "moderator"):
        return jsonify({"error": "Access denied"}), 403

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", (notif_id,))
    conn.commit()
    conn.close()
    flash("Notification marked as read.", "success")
    return redirect(url_for("notifications"))

@app.route("/notifications/delete/<int:notif_id>", methods=["POST"])
def delete_notification(notif_id):
    """Delete a notification."""
    if "user_id" not in session or session["role"] not in ("admin", "moderator"):
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM notifications WHERE id = ?", (notif_id,))
    conn.commit()
    conn.close()
    flash("Notification deleted.", "success")
    return redirect(url_for("notifications"))

@app.route("/deleted_accounts_log")
def deleted_accounts_log():
    """Admin-only: View deleted account logs."""
    if "user_id" not in session or session["role"] != "admin":
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM deleted_accounts_log ORDER BY deleted_at DESC")
    logs = cursor.fetchall()
    notif_count = get_unread_notification_count()
    conn.close()

    return render_template("admin.html", page="deleted_accounts_log", logs=logs, notif_count=notif_count)

@app.route("/deleted_reservations_log")
def deleted_reservations_log():
    """Admin-only: View deleted reservation logs."""
    if "user_id" not in session or session["role"] != "admin":
        flash("Access denied.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM deleted_reservations_log ORDER BY deleted_at DESC")
    logs = cursor.fetchall()
    notif_count = get_unread_notification_count()
    conn.close()

    return render_template("admin.html", page="deleted_reservations_log", logs=logs, notif_count=notif_count)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
