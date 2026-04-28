# Room-Reservation-System
Paper is out; Flask is in. This system digitizes school bookings with automated scheduling, role-based access, and conflict detection. Built with SQLite, it handles approvals and audit trails through a clean UI for students and staff. No more manual mess—just streamlined facility management and real-time notifications.

# 🏫 Room Reservation System
**Flask + SQLite + HTML/CSS/JS**

---

## 📁 Project Structure

```
room_reservation/
├── app.py                  ← Main Flask backend
├── database.db             ← Auto-created on first run
├── requirements.txt        ← Python dependencies
├── static/
│   ├── style.css           ← Pastel theme stylesheet
│   └── script.js           ← Frontend interactivity
└── templates/
    ├── base.html                    ← Shared layout (header/sidebar/footer)
    ├── login.html
    ├── signup.html
    ├── register_admin.html
    ├── dashboard.html
    ├── rooms.html
    ├── schedule.html
    ├── reservations.html
    ├── create_reservation.html
    ├── edit_reservation.html
    ├── create_room.html
    ├── edit_room.html
    ├── create_moderator.html
    ├── view_moderators.html
    ├── manage_users.html
    ├── notifications.html
    ├── deleted_accounts_log.html
    └── deleted_reservations_log.html
```

---

## ⚙️ Setup Instructions

### 1. Install Python
Make sure Python 3.8 or newer is installed.
Download from https://python.org

### 2. Install Dependencies
Open a terminal/command prompt inside the `room_reservation` folder and run:

```bash
pip install flask werkzeug
```

Or use the requirements file:

```bash
pip install -r requirements.txt
```

### 3. Run the Application

```bash
python app.py
```

The app will start at: **http://127.0.0.1:5000**

---

## 🚀 First-Time Setup (Important!)

1. Open your browser and go to: `http://127.0.0.1:5000/register_admin`
2. Create the **one-and-only Admin account**.
3. Log in as Admin.
4. Add rooms from the **Rooms** page.
5. Create moderators from the **Moderators** section.
6. Students and teachers can now register from the **Sign Up** page.

---

## 👤 User Roles

| Role       | Can Do |
|------------|--------|
| **Admin**      | Everything — manage rooms, users, moderators, approve/reject reservations, view logs |
| **Moderator**  | Approve/reject reservations, view notifications |
| **Teacher**    | Register, reserve rooms, delete own account |
| **Student**    | Register, reserve rooms, delete own account |

---

## ✅ Features

- 🔐 Secure login with hashed passwords (werkzeug)
- 🏫 Room grid with clickable cards and schedules
- 📝 Reservation request system with conflict detection
- ✔️ Admin/Moderator approve & reject reservations
- 🔄 Auto-complete past reservations on page load
- 🔔 Notification system for account deletions
- 🗑️ Full audit logs for deleted accounts and reservations
- 📊 Dashboard with stats and recent activity
- 🎨 Clean pastel-themed responsive UI

---

## 🛠️ Tech Stack

- **Backend:** Python + Flask
- **Database:** SQLite (no server needed)
- **Frontend:** HTML5, CSS3 (Grid layout), JavaScript
- **Auth:** Werkzeug password hashing

---

## ⚠️ Notes for Defense/Demo

- The `database.db` file is auto-created when you first run `app.py`.
- Only **one Admin** account is allowed — protected at the route level.
- Moderators **cannot** self-register; only Admin can create them.
- Reservation status auto-updates to **Completed** when past due.
- Deleting an account logs all unused reservations and sends a notification.
