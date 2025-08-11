-- HOTEL MANAGEMENT DATABASE IMPLEMENTATION (SQLite)
-- -------------------------------------------------
PRAGMA foreign_keys = ON;
BEGIN TRANSACTION;

-- 1) Core tables
CREATE TABLE IF NOT EXISTS Hotel (
  hotel_id INTEGER PRIMARY KEY AUTOINCREMENT,
  name     TEXT NOT NULL,
  street   TEXT,
  city     TEXT,
  state    TEXT,
  zip      TEXT
);

CREATE TABLE IF NOT EXISTS Room (
  room_id     INTEGER PRIMARY KEY AUTOINCREMENT,
  hotel_id    INTEGER NOT NULL,
  room_number TEXT NOT NULL,
  room_type   TEXT NOT NULL, -- Single/Double/Suite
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
  status         TEXT NOT NULL DEFAULT 'Booked', -- Booked/Checked-In/Checked-Out/Cancelled
  created_on     TEXT NOT NULL DEFAULT (DATE('now')),
  FOREIGN KEY (hotel_id) REFERENCES Hotel(hotel_id) ON DELETE CASCADE,
  FOREIGN KEY (room_id)  REFERENCES Room(room_id)   ON DELETE CASCADE,
  FOREIGN KEY (guest_id) REFERENCES Guest(guest_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Payment (
  payment_id     INTEGER PRIMARY KEY AUTOINCREMENT,
  reservation_id INTEGER NOT NULL,
  amount         REAL NOT NULL CHECK (amount >= 0),
  paid_on        TEXT NOT NULL, -- YYYY-MM-DD
  method         TEXT,          -- Cash/Card/etc.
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
  FOREIGN KEY (service_code)   REFERENCES Service(service_code)       ON DELETE RESTRICT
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
  hotel_id          INTEGER NOT NULL,
  staff_id          INTEGER NOT NULL,
  employment_status TEXT NOT NULL, -- Full-Time/Part-Time/Contract
  start_date        TEXT,
  end_date          TEXT,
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

-- Helpful indexes
CREATE INDEX IF NOT EXISTS idx_res_room_dates
  ON Reservation(room_id, check_in_date, check_out_date);
CREATE INDEX IF NOT EXISTS idx_res_guest
  ON Reservation(guest_id);
CREATE INDEX IF NOT EXISTS idx_payment_res
  ON Payment(reservation_id);
CREATE INDEX IF NOT EXISTS idx_room_hotel
  ON Room(hotel_id);

-- -------------------------------------------------
-- SAMPLE DATA
-- -------------------------------------------------

-- Hotels
INSERT INTO Hotel(name, street, city, state, zip) VALUES
('Lakeside Inn',      '1 Lake Rd',    'Cincinnati', 'OH', '45202'),
('City Center Hotel', '500 Main St',  'Cincinnati', 'OH', '45202');

-- Rooms
INSERT INTO Room(hotel_id, room_number, room_type, base_rate, status) VALUES
(1, '101', 'Single',  99.00, 'Active'),
(1, '102', 'Double', 129.00, 'Active'),
(2, '201', 'Suite',  199.00, 'Active'),
(2, '202', 'Single', 109.00, 'Active');

-- Guests
INSERT INTO Guest(name, email, phone) VALUES
('Aarohi Shah',  'aarohi@example.com',  '513-000-1111'),
('Bhavesh Shah', 'bhavesh@example.com', '513-000-2222'),
('Sonal Shah',   'sonal@example.com',   '513-000-3333');

-- Services
INSERT INTO Service(service_code, name, unit_price) VALUES
('BFST', 'Breakfast',            15.00),
('PKNG', 'Parking (per night)',  10.00),
('SPA1', 'Spa - 60 min',         55.00),
('LDry', 'Laundry (per load)',   12.00);

-- Reservations
INSERT INTO Reservation(hotel_id, room_id, guest_id, check_in_date, check_out_date, adults, children, status) VALUES
(1, 1, 1, '2025-09-01', '2025-09-04', 2, 0, 'Booked'),
(1, 2, 2, '2025-09-02', '2025-09-03', 1, 0, 'Booked'),
(2, 3, 3, '2025-09-05', '2025-09-07', 2, 1, 'Booked');

-- Reservation Services
INSERT INTO ReservationService(reservation_id, service_code, quantity, note) VALUES
(1, 'PKNG', 3, 'Parking for entire stay'),
(1, 'BFST', 2, 'Two breakfasts per day'),
(2, 'BFST', 1, NULL),
(3, 'SPA1', 1, 'Spa on 2025-09-06');

-- Payments
INSERT INTO Payment(reservation_id, amount, paid_on, method) VALUES
(1, 150.00, '2025-08-15', 'Card'),
(2,  50.00, '2025-08-20', 'Cash');

-- Staff
INSERT INTO Staff(name, role) VALUES
('Alice Manager',     'Manager'),
('Bob Frontdesk',     'Front-Desk'),
('Cara Housekeeping', 'Housekeeping');

-- Staff phones
INSERT INTO StaffPhone(staff_id, phone) VALUES
(1, '513-111-1111'),
(2, '513-222-2222');

-- HotelStaff
INSERT INTO HotelStaff(hotel_id, staff_id, employment_status, start_date) VALUES
(1, 1, 'Full-Time', '2024-01-01'),
(1, 2, 'Full-Time', '2024-02-01'),
(2, 3, 'Part-Time', '2024-03-01');

-- Supervision
INSERT INTO Supervision(supervisor_id, supervisee_id, start_date) VALUES
(1, 2, '2024-02-01');

COMMIT;
