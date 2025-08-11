"""
Hotel Management System (SQLite + CLI)
--------------------------------------
- Creates a hotel management database in SQLite (hotel.db)
- Tables: Hotel, Room, Guest, Reservation, Payment, Service, ReservationService,
         Staff, StaffPhone, HotelStaff, Supervision
- Enforces PK/FK constraints and provides interaction functions for common ops
- Includes availability search, overlap checks, billing (room + services), check-in/out

Run: python hotel_db_sqlite_cli.py
"""

import sqlite3
from datetime import date, datetime

DB_PATH = "hotel.db"
ROOM_TAX_RATE = 0.0  # set to e.g. 0.10 for 10% if needed

SCHEMA_SQL = r"""
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS Hotel (
    hotel_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL,
    street    TEXT,
    city      TEXT,
    state     TEXT,
    zip       TEXT
);

CREATE TABLE IF NOT EXISTS Room (
    room_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    hotel_id    INTEGER NOT NULL,
    room_number TEXT NOT NULL,
    room_type   TEXT NOT NULL, -- e.g., 'Single', 'Double', 'Suite'
    base_rate   REAL NOT NULL CHECK (base_rate >= 0),
    status      TEXT NOT NULL DEFAULT 'Active', -- Active/Out-of-Service
    UNIQUE (hotel_id, room_number),
    FOREIGN KEY (hotel_id) REFERENCES Hotel(hotel_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Guest (
    guest_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL,
    email    TEXT UNIQUE,
    phone    TEXT
);

CREATE TABLE IF NOT EXISTS Reservation (
    reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    hotel_id       INTEGER NOT NULL,
    room_id        INTEGER NOT NULL,
    guest_id       INTEGER NOT NULL,
    check_in_date  TEXT NOT NULL,  -- YYYY-MM-DD
    check_out_date TEXT NOT NULL,  -- YYYY-MM-DD (exclusive)
    adults         INTEGER NOT NULL DEFAULT 1,
    children       INTEGER NOT NULL DEFAULT 0,
    status         TEXT NOT NULL DEFAULT 'Booked', -- Booked / Checked-In / Checked-Out / Cancelled
    created_on     TEXT NOT NULL DEFAULT (DATE('now')),
    FOREIGN KEY (hotel_id) REFERENCES Hotel(hotel_id) ON DELETE CASCADE,
    FOREIGN KEY (room_id)  REFERENCES Room(room_id) ON DELETE CASCADE,
    FOREIGN KEY (guest_id) REFERENCES Guest(guest_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Payment (
    payment_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL,
    amount         REAL NOT NULL CHECK (amount >= 0),
    paid_on        TEXT NOT NULL, -- YYYY-MM-DD
    method         TEXT,          -- Cash / Card / etc.
    FOREIGN KEY (reservation_id) REFERENCES Reservation(reservation_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Service (
    service_code TEXT PRIMARY KEY, -- e.g., 'BFST', 'SPA1'
    name         TEXT NOT NULL,
    unit_price   REAL NOT NULL CHECK (unit_price >= 0)
);

CREATE TABLE IF NOT EXISTS ReservationService (
    reservation_id INTEGER NOT NULL,
    service_code   TEXT NOT NULL,
    quantity       INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    note           TEXT,
    PRIMARY KEY (reservation_id, service_code),
    FOREIGN KEY (reservation_id) REFERENCES Reservation(reservation_id) ON DELETE CASCADE,
    FOREIGN KEY (service_code)   REFERENCES Service(service_code)   ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS Staff (
    staff_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name     TEXT NOT NULL,
    role     TEXT NOT NULL -- Manager/Front-Desk/Housekeeping/etc.
);

CREATE TABLE IF NOT EXISTS StaffPhone (
    staff_id INTEGER NOT NULL,
    phone    TEXT NOT NULL,
    PRIMARY KEY (staff_id, phone),
    FOREIGN KEY (staff_id) REFERENCES Staff(staff_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS HotelStaff (
    hotel_id         INTEGER NOT NULL,
    staff_id         INTEGER NOT NULL,
    employment_status TEXT NOT NULL, -- Full-Time/Part-Time/Contract
    start_date       TEXT,
    end_date         TEXT,
    PRIMARY KEY (hotel_id, staff_id),
    FOREIGN KEY (hotel_id) REFERENCES Hotel(hotel_id) ON DELETE CASCADE,
    FOREIGN KEY (staff_id) REFERENCES Staff(staff_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Supervision (
    supervisor_id INTEGER NOT NULL,
    supervisee_id INTEGER NOT NULL,
    start_date    TEXT,
    end_date      TEXT,
    PRIMARY KEY (supervisor_id, supervisee_id),
    FOREIGN KEY (supervisor_id) REFERENCES Staff(staff_id) ON DELETE CASCADE,
    FOREIGN KEY (supervisee_id) REFERENCES Staff(staff_id) ON DELETE CASCADE,
    CHECK (supervisor_id <> supervisee_id)
);
"""

# ---------------------------
# DB INIT
# ---------------------------

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(SCHEMA_SQL)

# ---------------------------
# HELPERS
# ---------------------------

def _parse_date(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def _nights(d1: str, d2: str) -> int:
    return (_parse_date(d2) - _parse_date(d1)).days

# ---------------------------
# CRUD FUNCTIONS
# ---------------------------

def add_hotel(name, street=None, city=None, state=None, zip_code=None):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "INSERT INTO Hotel(name, street, city, state, zip) VALUES (?, ?, ?, ?, ?)",
            (name, street, city, state, zip_code)
        )
        return cur.lastrowid


def add_room(hotel_id, room_number, room_type, base_rate, status="Active"):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            INSERT INTO Room(hotel_id, room_number, room_type, base_rate, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (hotel_id, room_number, room_type, base_rate, status)
        )
        return cur.lastrowid


def add_guest(name, email=None, phone=None):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "INSERT INTO Guest(name, email, phone) VALUES (?, ?, ?)",
            (name, email, phone)
        )
        return cur.lastrowid


def add_service(service_code, name, unit_price):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO Service(service_code, name, unit_price) VALUES (?, ?, ?)",
            (service_code, name, unit_price)
        )

# Availability & Reservations

def is_room_available(room_id, check_in_date, check_out_date):
    """Return True if no overlapping active bookings for the given room/date range."""
    with sqlite3.connect(DB_PATH) as conn:
        (cnt,) = conn.execute(
            """
            SELECT COUNT(*)
            FROM Reservation r
            WHERE r.room_id = ?
              AND r.status IN ('Booked','Checked-In')
              AND NOT (r.check_out_date <= ? OR r.check_in_date >= ?)
            """,
            (room_id, check_in_date, check_out_date)
        ).fetchone()
        return cnt == 0


def list_available_rooms(hotel_id, check_in_date, check_out_date, room_type=None):
    with sqlite3.connect(DB_PATH) as conn:
        params = [hotel_id, check_in_date, check_out_date]
        type_filter = ""
        if room_type:
            type_filter = " AND rm.room_type = ?"
            params.append(room_type)
        cur = conn.execute(
            f"""
            SELECT rm.room_id, rm.room_number, rm.room_type, rm.base_rate
            FROM Room rm
            WHERE rm.hotel_id = ? AND rm.status = 'Active' {type_filter}
              AND NOT EXISTS (
                SELECT 1 FROM Reservation r
                WHERE r.room_id = rm.room_id
                  AND r.status IN ('Booked','Checked-In')
                  AND NOT (r.check_out_date <= ? OR r.check_in_date >= ?)
              )
            ORDER BY rm.room_type, rm.room_number
            """,
            params
        )
        return cur.fetchall()


def make_reservation(hotel_id, room_id, guest_id, check_in_date, check_out_date, adults=1, children=0):
    if _nights(check_in_date, check_out_date) <= 0:
        raise ValueError("check_out_date must be after check_in_date")
    if not is_room_available(room_id, check_in_date, check_out_date):
        raise ValueError("Room is not available for the selected dates")
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            INSERT INTO Reservation(hotel_id, room_id, guest_id, check_in_date, check_out_date, adults, children)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (hotel_id, room_id, guest_id, check_in_date, check_out_date, adults, children)
        )
        return cur.lastrowid


def add_service_to_reservation(reservation_id, service_code, quantity=1, note=None):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT OR REPLACE INTO ReservationService(reservation_id, service_code, quantity, note) VALUES (?, ?, ?, ?)",
            (reservation_id, service_code, quantity, note)
        )


def set_reservation_status(reservation_id, new_status):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "UPDATE Reservation SET status = ? WHERE reservation_id = ?",
            (new_status, reservation_id)
        )


def check_in(reservation_id):
    set_reservation_status(reservation_id, 'Checked-In')


def check_out(reservation_id):
    set_reservation_status(reservation_id, 'Checked-Out')

# Billing

def compute_room_charges(reservation_id):
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            """
            SELECT r.check_in_date, r.check_out_date, rm.base_rate
            FROM Reservation r
            JOIN Room rm ON rm.room_id = r.room_id
            WHERE r.reservation_id = ?
            """,
            (reservation_id,)
        ).fetchone()
        if not row:
            raise ValueError("Reservation not found")
        nights = _nights(row[0], row[1])
        room_total = nights * float(row[2])
        tax = room_total * ROOM_TAX_RATE
        return room_total, tax


def compute_service_charges(reservation_id):
    with sqlite3.connect(DB_PATH) as conn:
        (total,) = conn.execute(
            """
            SELECT COALESCE(SUM(rs.quantity * s.unit_price), 0)
            FROM ReservationService rs
            JOIN Service s ON s.service_code = rs.service_code
            WHERE rs.reservation_id = ?
            """,
            (reservation_id,)
        ).fetchone()
        return float(total or 0)


def compute_bill(reservation_id):
    room_total, tax = compute_room_charges(reservation_id)
    service_total = compute_service_charges(reservation_id)
    subtotal = room_total + service_total
    total = subtotal + tax
    return {
        "room_total": round(room_total, 2),
        "service_total": round(service_total, 2),
        "tax": round(tax, 2),
        "total": round(total, 2)
    }


def record_payment(reservation_id, amount, paid_on=None, method=None):
    paid_on = paid_on or date.today().isoformat()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "INSERT INTO Payment(reservation_id, amount, paid_on, method) VALUES (?, ?, ?, ?)",
            (reservation_id, amount, paid_on, method)
        )
        return cur.lastrowid

# Queries

def list_reservations_for_guest(guest_id):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            """
            SELECT r.reservation_id, h.name AS hotel, rm.room_number, r.check_in_date, r.check_out_date, r.status
            FROM Reservation r
            JOIN Hotel h ON h.hotel_id = r.hotel_id
            JOIN Room rm ON rm.room_id  = r.room_id
            WHERE r.guest_id = ?
            ORDER BY r.check_in_date DESC
            """,
            (guest_id,)
        )
        return cur.fetchall()


def list_rooms(hotel_id):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(
            "SELECT room_id, room_number, room_type, base_rate, status FROM Room WHERE hotel_id = ? ORDER BY room_number",
            (hotel_id,)
        )
        return cur.fetchall()

# ---------------------------
# SEED DATA
# ---------------------------

def seed_sample_data():
    hid = add_hotel("Lakeside Inn", "1 Lake Rd", "Cincinnati", "OH", "45202")
    hid2 = add_hotel("City Center Hotel", "500 Main St", "Cincinnati", "OH", "45202")

    r1 = add_room(hid,  "101", "Single", 99.0)
    r2 = add_room(hid,  "102", "Double", 129.0)
    r3 = add_room(hid2, "201", "Suite", 199.0)

    g1 = add_guest("Aarohi Shah", "aarohi@example.com", "513-000-1111")
    g2 = add_guest("Bhavesh Shah", "bhavesh@example.com", "513-000-2222")

    add_service("BFST", "Breakfast", 15.00)
    add_service("PKNG", "Parking (per night)", 10.00)

    # Make a sample reservation if available
    if is_room_available(r1, "2025-09-01", "2025-09-04"):
        res_id = make_reservation(hid, r1, g1, "2025-09-01", "2025-09-04", adults=2)
        add_service_to_reservation(res_id, "PKNG", quantity=3)
    if is_room_available(r2, "2025-09-02", "2025-09-03"):
        make_reservation(hid, r2, g2, "2025-09-02", "2025-09-03")


def list_guests_with_expensive_rooms(min_rate=100):
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("""
            SELECT g.name, h.name, rm.room_number, rm.room_type, r.check_in_date, r.check_out_date
            FROM Reservation r
            JOIN Guest g ON g.guest_id = r.guest_id
            JOIN Room rm ON rm.room_id = r.room_id
            JOIN Hotel h ON h.hotel_id = r.hotel_id
            WHERE rm.base_rate > ?
        """, (min_rate,))
        for row in cur.fetchall():
            print(row)


# ---------------------------
# CLI
# ---------------------------

def menu():
    print("\nHotel Management - Menu")
    print("1) Add Hotel")
    print("2) Add Room")
    print("3) Add Guest")
    print("4) Check Availability & List Rooms")
    print("5) Make Reservation")
    print("6) Add Service to Reservation")
    print("7) Compute Bill")
    print("8) Record Payment")
    print("9) Check-In Reservation")
    print("10) Check-Out Reservation")
    print("11) List Guest Reservations")
    print("12) Seed Sample Data")
    print("13) List guests with rooms over $100/night")
    print("0) Exit")


def main():
    init_db()
    while True:
        menu()
        choice = input("Select an option: ").strip()
        try:
            if choice == "1":
                name = input("Hotel name: ")
                street = input("Street: ")
                city = input("City: ")
                state = input("State: ")
                zip_code = input("ZIP: ")
                hid = add_hotel(name, street, city, state, zip_code)
                print(f"Hotel added with id={hid}")

            elif choice == "2":
                hid = int(input("Hotel id: "))
                num = input("Room number: ")
                rtype = input("Room type (Single/Double/Suite): ")
                rate = float(input("Base rate: "))
                rid = add_room(hid, num, rtype, rate)
                print(f"Room added with id={rid}")

            elif choice == "3":
                name = input("Guest name: ")
                email = input("Email (optional): ") or None
                phone = input("Phone (optional): ") or None
                gid = add_guest(name, email, phone)
                print(f"Guest added with id={gid}")

            elif choice == "4":
                hid = int(input("Hotel id: "))
                ci = input("Check-in date (YYYY-MM-DD): ")
                co = input("Check-out date (YYYY-MM-DD): ")
                rtype = input("Room type filter (optional): ") or None
                rows = list_available_rooms(hid, ci, co, rtype)
                if not rows:
                    print("No available rooms for given criteria.")
                else:
                    print("Available rooms:")
                    for room_id, number, rtype, rate in rows:
                        print(f"  - #{room_id} Room {number} [{rtype}] ${rate}/night")

            elif choice == "5":
                hid = int(input("Hotel id: "))
                rid = int(input("Room id: "))
                gid = int(input("Guest id: "))
                ci = input("Check-in date (YYYY-MM-DD): ")
                co = input("Check-out date (YYYY-MM-DD): ")
                adults = int(input("Adults (default 1): ") or 1)
                children = int(input("Children (default 0): ") or 0)
                res_id = make_reservation(hid, rid, gid, ci, co, adults, children)
                print(f"Reservation created with id={res_id}")

            elif choice == "6":
                res_id = int(input("Reservation id: "))
                scode = input("Service code: ")
                qty = int(input("Quantity (default 1): ") or 1)
                note = input("Note (optional): ") or None
                add_service_to_reservation(res_id, scode, qty, note)
                print("Service added.")

            elif choice == "7":
                res_id = int(input("Reservation id: "))
                bill = compute_bill(res_id)
                print("Bill:")
                print(f"  Room total:   ${bill['room_total']}")
                print(f"  Services:     ${bill['service_total']}")
                print(f"  Tax:          ${bill['tax']}")
                print(f"  -----------------------")
                print(f"  TOTAL:        ${bill['total']}")

            elif choice == "8":
                res_id = int(input("Reservation id: "))
                amount = float(input("Amount: "))
                method = input("Method (Cash/Card/etc.): ") or None
                pid = record_payment(res_id, amount, method=method)
                print(f"Payment recorded with id={pid}")

            elif choice == "9":
                res_id = int(input("Reservation id: "))
                check_in(res_id)
                print("Checked in.")

            elif choice == "10":
                res_id = int(input("Reservation id: "))
                check_out(res_id)
                print("Checked out.")

            elif choice == "11":
                gid = int(input("Guest id: "))
                rows = list_reservations_for_guest(gid)
                if not rows:
                    print("No reservations found.")
                else:
                    for (rid, hotel, room, ci, co, status) in rows:
                        print(f"  - #{rid} {hotel} Room {room} {ci}→{co} [{status}]")

            elif choice == "12":
                seed_sample_data()
                print("Seed data inserted.")

            elif choice == "13":
                list_guests_with_expensive_rooms()

            elif choice == "0":
                print("Goodbye!")
                break
            else:
                print("Invalid choice. Try again.")
        except sqlite3.IntegrityError as e:
            print(f"DB Integrity error: {e}")
        except ValueError as e:
            print(f"Validation error: {e}")
        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
