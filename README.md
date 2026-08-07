# 🏔️ Trekking Management Application

A role-based Trekking Management System built with Flask, Flask-SQLAlchemy, Flask-Login, Jinja2, Bootstrap 5, and SQLite.

> Developed as part of the IIT Madras BS Degree - App Development Project.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Flask](https://img.shields.io/badge/Flask-3.x-black)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5-purple)
![SQLite](https://img.shields.io/badge/SQLite-Database-blue)
![License](https://img.shields.io/badge/License-Educational-green)

---

## ✨ Highlights

- Multi-role authentication (Admin / Staff / User)
- Dedicated dashboards for each role
- Trek CRUD with status workflow
- Booking system with slot management
- Staff approval workflow
- Responsive Bootstrap UI
- Secure password hashing
- SQLite database, created automatically on first run

---

## 📑 Table of Contents

1. [Overview](#overview)
2. [Features](#features)
3. [Security](#security)
4. [Tech Stack](#tech-stack)
5. [Project Structure](#project-structure)
6. [Database Schema](#database-schema)
7. [Setup Instructions](#setup-instructions)
8. [Demo Accounts](#demo-accounts)
9. [Application Screenshots](#application-screenshots)
10. [Known Limitations](#known-limitations)
11. [Future Enhancements](#future-enhancements)
12. [About](#about)
13. [License](#license)
14. [Author](#author)

---

## Overview

Many trekking organizations still manage registrations and trek planning manually, through spreadsheets or phone calls. This project provides a web-based system to manage treks, bookings, staff, and users in one place, with three roles working together:

- **Admins** manage the platform - treks, staff approvals, user moderation, and bookings.
- **Trek Staff** manage the treks assigned to them - updating slots, status, and viewing participants.
- **Users (Trekkers)** browse, search, and book open treks, and manage their own bookings and profile.

---

## Features

### Authentication
- Registration for Users and Trek Staff (role selected at signup)
- Staff accounts require admin approval before login is allowed
- Secure password hashing (Werkzeug `pbkdf2:sha256`)
- Session-based login via Flask-Login, with CSRF protection on all state-changing forms (Flask-WTF)
- A blacklisted account is force-logged-out immediately on its next request, even mid-session

### Admin
- View live platform statistics: total users, staff, treks, bookings, and pending staff approvals
- Recent bookings table
- Full trek CRUD (create, edit, delete) with validation on difficulty, dates, and slot counts
- Trek status workflow: Pending → Approved → Open → Closed/Completed (with the ability to reopen a closed or completed trek)
- Assign, reassign, or unassign staff to a trek
- Approve or blacklist staff registrations
- Blacklist or reactivate user accounts
- Trek deletion is blocked while active bookings exist, to protect data integrity

### Trek Staff
- Manage assigned treks, shown as cards with status and participant counts
- Update available slots and trek status (Open / Closed / Completed) with server-side bounds checking
- View the list of users registered for each assigned trek
- Cannot access or modify a trek that isn't assigned to them - enforced on the server to prevent unauthorized access

### User (Trekker)
- Track bookings and upcoming treks from a personal dashboard
- Browse and search open treks by name, location, and difficulty
- View full trek details
- Book a trek (blocked automatically if full, not open, or already booked)
- Cancel a booking (slot is returned to availability; blocked once a trek is marked Completed)
- View complete booking history with status badges
- Edit profile (name, contact number - validated as a 10-digit mobile number)

---

## Security

- Password hashing using Werkzeug
- CSRF protection on all forms
- Role-based access control (custom decorators)
- Session management via Flask-Login
- Server-side validation on every form and action
- Duplicate booking prevention
- Authorization checks on ownership (e.g. staff can't manage another staff member's trek)

---

## Tech Stack

- Python
- Flask
- Flask-SQLAlchemy
- Flask-Login
- Flask-WTF / WTForms
- SQLite
- Jinja2
- Bootstrap 5 + Bootstrap Icons

No JavaScript is used for core application logic. The only client-side scripts present are Bootstrap's own bundled behavior (navbar collapse, dismissible alerts) and a small cosmetic auto-dismiss timer for flash messages - all data operations are handled server-side by Flask.

---

## Project Structure

```text
trekking-management-application/
│
├── app.py                  # Main application entry point and all routes
├── config.py               # App configuration (secret key, DB path)
├── extensions.py           # Shared db and login_manager instances
├── decorators.py           # Custom @admin_required / @staff_required decorators
├── requirements.txt
├── .gitignore
├── README.md
│
├── models/
│   ├── __init__.py
│   ├── user.py             # User model (admin / staff / user roles)
│   ├── trek.py             # Trek model
│   └── booking.py          # Booking model
│
├── forms/
│   ├── __init__.py
│   ├── auth_forms.py       # Registration, Login, Profile, CSRF forms
│   └── trek_forms.py       # Trek create/edit, staff assignment forms
│
├── routes/
│   ├── __init__.py
│   └── auth.py             # Register / Login / Logout routes (blueprint)
│
├── templates/
│   ├── base.html           # Shared layout, navbar, footer
│   ├── index.html          # Public home page
│   ├── dashboard.html      # User dashboard
│   ├── auth/               # Login, Register
│   ├── admin/              # Admin pages
│   ├── staff/              # Staff pages
│   └── user/               # User pages
│
├── screenshots/
│   ├── home_hero.png
│   ├── home_features.png
│   ├── user_dashboard.png
│   ├── admin_dashboard.png
│   ├── staff_dashboard.png
│   └── browse_treks.png
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── images/
│
└── instance/
    └── trekking.db  # SQLite database (created automatically, git-ignored)
```

---

## Database Schema

**User**
| Field | Type | Notes |
|---|---|---|
| id | Integer, PK | |
| name | String(120) | |
| email | String(120) | Unique |
| password_hash | String(255) | Hashed, never stored in plain text |
| contact | String(50) | 10-digit mobile number |
| role | String(20) | `admin` / `staff` / `user` |
| status | String(20) | `pending` / `approved` / `active` / `blacklisted` (meaning varies by role) |
| created_at | DateTime | |

**Trek**
| Field | Type | Notes |
|---|---|---|
| id | Integer, PK | |
| name, location, description | String / Text | |
| difficulty | String(20) | Easy / Moderate / Hard |
| duration | Integer | In days |
| total_slots, available_slots | Integer | |
| assigned_staff_id | Integer, FK → users.id | Nullable |
| status | String(20) | Pending / Approved / Open / Closed / Completed |
| start_date, end_date | Date | |
| created_at | DateTime | |

**Booking**
| Field | Type | Notes |
|---|---|---|
| id | Integer, PK | |
| user_id | Integer, FK → users.id | |
| trek_id | Integer, FK → treks.id | |
| booking_date | DateTime | |
| status | String(20) | Booked / Cancelled / Completed |

**Relationships:** One `User` (staff) can be assigned to many `Trek`s. One `User` (trekker) can have many `Booking`s. One `Trek` can have many `Booking`s.

A full ER diagram is included separately in the project report.

---

## Requirements

- Python 3.10+
- pip
- Git

## Setup Instructions

**Prerequisites:** Python 3.10+ installed and available on your PATH.

*Estimated setup time: 5 minutes*

```bash
# 1. Clone the repository
git clone https://github.com/25f2005396/trekking-management-application.git
cd trekking-management-application

# 2. Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python app.py
```

Open **http://127.0.0.1:5000** in your browser.

The SQLite database and a default admin account are created automatically on first run - no manual database setup is required.

---

## Demo Accounts

Since admin registration is intentionally disabled (admins must pre-exist per the assignment spec), a default admin account is seeded automatically the first time the app runs on a fresh database:

| Role | Email | Password |
|---|---|---|
| Admin | admin@trekking.com | Admin@123 |

Staff and User accounts can be created through the Register page - staff accounts will need approval from this admin account before they can log in.

**It is strongly recommended to change this password after first login**, or update the seed values in `app.py` (`seed_default_admin()`) before deploying anywhere beyond local demo use.

---

## 📸 Application Screenshots

| Screen | Preview |
|--------|---------|
| 🏠 Home Page | ![](screenshots/home_hero.png) |
| ✨ Home Features | ![](screenshots/home_features.png) |
| 👤 User Dashboard | ![](screenshots/user_dashboard.png) |
| 👨‍💼 Admin Dashboard | ![](screenshots/admin_dashboard.png) |
| 🧑‍💼 Staff Dashboard | ![](screenshots/staff_dashboard.png) |
| 🥾 Browse Treks | ![](screenshots/browse_treks.png) |

---

## Known Limitations

- No email verification on registration (out of scope for this assignment)
- No payment integration; booking is a direct slot-reservation action
- The homepage's "Popular Treks" section shows real open treks but is limited to the first 3 found, with no dedicated ranking logic
- API resource endpoints (optional per the assignment) are not implemented; all functionality is served through server-rendered Flask views

---

## Future Enhancements

- Email verification
- Online payment integration
- Google Maps integration
- Weather API for trek locations
- Trek reviews and ratings
- Image uploads for treks
- Notifications
- REST API

---

## About

This project was developed as part of the IIT Madras BS Degree in Data Science and Applications (Application Development course). It demonstrates role-based authentication, trek management, booking workflows, and responsive web application development using Flask.

---

## License

This project was developed for educational purposes as part of the IIT Madras BS Degree in Data Science and Applications.

---

## Author

Venkata Naga Teja Neelisetty
Student ID: 25f2005396

---