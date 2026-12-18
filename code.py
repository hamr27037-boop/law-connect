"""
LAW CONNECT — "Your Legal Journey Starts Here."
=================================================
A legal-tech platform (Egypt) connecting clients with lawyers.
Single-file Streamlit application. Run with:

    pip install streamlit pandas plotly scikit-learn
    streamlit run main.py

DEMO ACCOUNTS (also created automatically on first run):
    Client        -> username: client_demo   password: client123
    Lawyer        -> username: lawyer_demo    password: lawyer123
    Administrator -> username: admin          password: admin123

All data (users, lawyers, bookings, reviews, etc.) persists in a local
SQLite file called `law_connect.db` created next to this script.
No external/paid APIs, no API keys, no internet connection required.
"""

import streamlit as st
import sqlite3
import hashlib
import secrets
import random
import math
import json
from datetime import datetime, timedelta, date, time as dtime
from contextlib import contextmanager

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from sklearn.preprocessing import MinMaxScaler

# ======================================================================================
# 1. CONFIGURATION & CONSTANTS
# ======================================================================================

DB_PATH = "law_connect.db"

PRIMARY_NAVY = "#0B2447"
DEEP_NAVY = "#071A33"
GOLD = "#C9A24B"
LIGHT_GOLD = "#E4C271"
BG_LIGHT = "#F4F6F9"
CARD_WHITE = "#FFFFFF"
TEXT_DARK = "#1C2B45"
TEXT_MUTED = "#6B7585"
SUCCESS_GREEN = "#2E8B57"
DANGER_RED = "#C0392B"
WARNING_AMBER = "#D98E04"

SPECIALTY_SEED = [
    {
        "name_en": "Commercial Law", "name_ar": "القانون التجاري",
        "desc_en": "Contracts, companies, trade disputes and business formation.",
        "desc_ar": "العقود، الشركات، المنازعات التجارية، وتأسيس الأعمال.",
        "icon": "💼",
    },
    {
        "name_en": "Criminal Law", "name_ar": "القانون الجنائي",
        "desc_en": "Criminal defense, investigations, and prosecution representation.",
        "desc_ar": "الدفاع الجنائي، التحقيقات، والتمثيل أمام النيابة والمحاكم.",
        "icon": "⚖️",
    },
    {
        "name_en": "Family Law", "name_ar": "قانون الأسرة",
        "desc_en": "Divorce, custody, alimony, inheritance and personal status.",
        "desc_ar": "الطلاق، الحضانة، النفقة، الميراث والأحوال الشخصية.",
        "icon": "👨‍👩‍👧",
    },
    {
        "name_en": "Real Estate Law", "name_ar": "قانون العقارات",
        "desc_en": "Property sale, registration, leasing and real-estate disputes.",
        "desc_ar": "بيع وتسجيل العقارات، الإيجارات والمنازعات العقارية.",
        "icon": "🏠",
    },
    {
        "name_en": "Labor Law", "name_ar": "قانون العمل",
        "desc_en": "Employment contracts, termination, wages and labor disputes.",
        "desc_ar": "عقود العمل، الفصل، الأجور والمنازعات العمالية.",
        "icon": "👷",
    },
]

EGYPT_LOCATIONS = [
    # city, district, lat, lon
    ("Cairo", "Nasr City", 30.0597, 31.3460),
    ("Cairo", "Maadi", 29.9602, 31.2569),
    ("Cairo", "Heliopolis", 30.0884, 31.3221),
    ("Cairo", "Downtown", 30.0444, 31.2357),
    ("Cairo", "New Cairo", 30.0270, 31.4950),
    ("Cairo", "Zamalek", 30.0626, 31.2197),
    ("Giza", "Dokki", 30.0385, 31.2120),
    ("Giza", "Mohandessin", 30.0561, 31.2000),
    ("Giza", "6th of October", 29.9285, 30.9188),
    ("Giza", "Haram", 29.9890, 31.1480),
    ("Alexandria", "Smouha", 31.2089, 29.9456),
    ("Alexandria", "Miami", 31.2890, 30.0310),
]

LAWYER_FIRST_NAMES = [
    "Ahmed", "Mohamed", "Youssef", "Omar", "Khaled", "Mahmoud", "Tamer", "Sherif",
    "Karim", "Hassan", "Nour", "Mariam", "Sara", "Dina", "Heba", "Yasmin",
    "Rania", "Laila", "Aya", "Salma", "Amr", "Mostafa", "Walid", "Hany", "Nabil",
]
LAWYER_LAST_NAMES = [
    "El-Sayed", "Abdelrahman", "Mostafa", "Hassan", "Farouk", "El-Masry", "Kamel",
    "Shawky", "El-Gendy", "Fawzy", "Zaki", "Hamdy", "Abdallah", "El-Baz", "Soliman",
]

DEMO_BIO_TEMPLATES_EN = [
    "A dedicated legal professional with a strong record in {spec}, known for clear "
    "communication and practical, client-focused advice.",
    "Specializes in {spec}, helping individuals and businesses navigate complex legal "
    "matters with confidence and diligence.",
    "Experienced advocate in {spec}, committed to protecting client rights through "
    "thorough preparation and strong courtroom presence.",
]
DEMO_BIO_TEMPLATES_AR = [
    "محامٍ متخصص في {spec}، معروف بالتواصل الواضح والنصائح العملية التي تركز على مصلحة العميل.",
    "متخصص في {spec}، يساعد الأفراد والشركات على تجاوز المسائل القانونية المعقدة بثقة ودقة.",
    "محامٍ ذو خبرة في {spec}، ملتزم بحماية حقوق العملاء من خلال الإعداد الدقيق والحضور القوي بالمحكمة.",
]

QUALIFICATIONS_POOL = [
    "LL.B. Cairo University", "LL.B. Ain Shams University", "LL.M. Alexandria University",
    "Licensed - Egyptian Bar Association", "Certified Mediator",
    "Diploma in International Arbitration", "LL.B. Helwan University",
]

REVIEW_COMMENTS_POOL = [
    "Very professional and responsive. Explained everything clearly.",
    "Helped me resolve my case quickly. Highly recommended.",
    "Good communication but the consultation started a bit late.",
    "Excellent knowledge of the law and fair pricing.",
    "Was patient with all my questions. Would book again.",
    "Solid advice, though I wish there were more follow-up options.",
    "Outstanding service from booking to resolution.",
    "Clear, honest, and did not overpromise. Satisfied with the outcome.",
]

PLAN_PRICES = {"Basic Plan": 0, "Professional Plan": 350, "Premium Plan": 750}
DEFAULT_COMMISSION_PERCENT = 8.0

# ----- Simple bilingual UI dictionary (Arabic default / English toggle) ------------------
TXT = {
    "ar": {
        "app_name": "لو كونكت", "tagline": "رحلتك القانونية تبدأ هنا",
        "nav_home": "الرئيسية", "nav_login": "تسجيل الدخول", "nav_register": "حساب جديد",
        "nav_logout": "تسجيل الخروج", "nav_dashboard": "لوحة التحكم",
        "search": "بحث", "filters": "الفلاتر", "specialty": "التخصص", "city": "المدينة",
        "district": "الحي", "min_experience": "الحد الأدنى للخبرة", "max_price": "الحد الأقصى للسعر",
        "min_rating": "الحد الأدنى للتقييم", "consultation_type": "نوع الاستشارة",
        "online": "أونلاين", "office": "بالمكتب", "book_now": "احجز الآن",
        "compare": "قارن", "view_profile": "عرض الملف الشخصي", "lawyers": "المحامون",
        "experience_years": "سنوات الخبرة", "price": "السعر", "rating": "التقييم",
        "reviews": "التقييمات", "distance_km": "المسافة (كم)",
    },
    "en": {
        "app_name": "LAW CONNECT", "tagline": "Your Legal Journey Starts Here",
        "nav_home": "Home", "nav_login": "Login", "nav_register": "Register",
        "nav_logout": "Logout", "nav_dashboard": "Dashboard",
        "search": "Search", "filters": "Filters", "specialty": "Specialty", "city": "City",
        "district": "District", "min_experience": "Min. Experience", "max_price": "Max Price",
        "min_rating": "Min. Rating", "consultation_type": "Consultation Type",
        "online": "Online", "office": "Office", "book_now": "Book Now",
        "compare": "Compare", "view_profile": "View Profile", "lawyers": "Lawyers",
        "experience_years": "Years of Experience", "price": "Price", "rating": "Rating",
        "reviews": "Reviews", "distance_km": "Distance (km)",
    },
}


def t(key: str) -> str:
    lang = st.session_state.get("lang", "ar")
    return TXT.get(lang, TXT["ar"]).get(key, key)


# ======================================================================================
# 2. DATABASE LAYER
# ======================================================================================

@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        c = conn.cursor()
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('client','lawyer','admin')),
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                phone TEXT,
                city TEXT,
                district TEXT,
                lat REAL,
                lon REAL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS specialties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name_en TEXT NOT NULL UNIQUE,
                name_ar TEXT NOT NULL,
                desc_en TEXT,
                desc_ar TEXT,
                icon TEXT
            );

            CREATE TABLE IF NOT EXISTS lawyers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
                bio_en TEXT, bio_ar TEXT,
                qualifications TEXT,
                experience_years INTEGER NOT NULL DEFAULT 0,
                price REAL NOT NULL DEFAULT 0,
                office_address TEXT,
                city TEXT, district TEXT,
                lat REAL, lon REAL,
                photo_emoji TEXT DEFAULT '🧑‍⚖️',
                status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','rejected')),
                verification_status TEXT NOT NULL DEFAULT 'unverified' CHECK(verification_status IN ('unverified','verified')),
                plan TEXT NOT NULL DEFAULT 'Basic Plan',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS lawyer_specialties (
                lawyer_id INTEGER NOT NULL REFERENCES lawyers(id) ON DELETE CASCADE,
                specialty_id INTEGER NOT NULL REFERENCES specialties(id) ON DELETE CASCADE,
                PRIMARY KEY (lawyer_id, specialty_id)
            );

            CREATE TABLE IF NOT EXISTS slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                lawyer_id INTEGER NOT NULL REFERENCES lawyers(id) ON DELETE CASCADE,
                slot_date TEXT NOT NULL,
                slot_time TEXT NOT NULL,
                consultation_type TEXT NOT NULL CHECK(consultation_type IN ('online','office','both')),
                is_booked INTEGER NOT NULL DEFAULT 0,
                UNIQUE(lawyer_id, slot_date, slot_time)
            );

            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                lawyer_id INTEGER NOT NULL REFERENCES lawyers(id) ON DELETE CASCADE,
                slot_id INTEGER NOT NULL REFERENCES slots(id) ON DELETE CASCADE,
                consultation_type TEXT NOT NULL CHECK(consultation_type IN ('online','office')),
                status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','confirmed','completed','cancelled','rejected')),
                price REAL NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings(id) ON DELETE CASCADE,
                client_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                lawyer_id INTEGER NOT NULL REFERENCES lawyers(id) ON DELETE CASCADE,
                rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                comment TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                message TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS admin_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )


# ---------------------------------------------------------------------------- security --

def hash_password(password: str, salt: str = None) -> tuple:
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.sha256((salt + password).encode("utf-8")).hexdigest()
    return digest, salt


def verify_password(password: str, salt: str, stored_hash: str) -> bool:
    digest, _ = hash_password(password, salt)
    return secrets.compare_digest(digest, stored_hash)


# ------------------------------------------------------------------------- geo distance --

def haversine_km(lat1, lon1, lat2, lon2) -> float:
    """Offline great-circle distance in km (no external API / geopy network calls)."""
    if None in (lat1, lon1, lat2, lon2):
        return 9999.0
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


# ======================================================================================
# 3. DEMO DATA GENERATION
# ======================================================================================

def seed_specialties():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM specialties")
        if c.fetchone()[0] > 0:
            return
        for s in SPECIALTY_SEED:
            c.execute(
                "INSERT INTO specialties (name_en, name_ar, desc_en, desc_ar, icon) VALUES (?,?,?,?,?)",
                (s["name_en"], s["name_ar"], s["desc_en"], s["desc_ar"], s["icon"]),
            )


def seed_demo_accounts_and_lawyers():
    with get_conn() as conn:
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM users")
        if c.fetchone()[0] > 0:
            return  # already seeded

        now = datetime.now().isoformat()

        # --- demo fixed accounts -------------------------------------------------------
        def make_user(username, password, role, full_name, email, phone, city, district, lat, lon):
            h, salt = hash_password(password)
            c.execute(
                """INSERT INTO users (username, password_hash, salt, role, full_name, email, phone,
                   city, district, lat, lon, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (username, h, salt, role, full_name, email, phone, city, district, lat, lon, now),
            )
            return c.lastrowid

        client_id = make_user("client_demo", "client123", "client", "Client Demo",
                               "client_demo@lawconnect.test", "01000000001",
                               "Cairo", "Nasr City", 30.0597, 31.3460)

        admin_id = make_user("admin", "admin123", "admin", "Platform Administrator",
                              "admin@lawconnect.test", "01000000002",
                              "Cairo", "Downtown", 30.0444, 31.2357)

        lawyer_user_id = make_user("lawyer_demo", "lawyer123", "lawyer", "Ahmed El-Sayed",
                                    "lawyer_demo@lawconnect.test", "01000000003",
                                    "Cairo", "Heliopolis", 30.0884, 31.3221)

        c.execute("SELECT id, name_en, name_ar FROM specialties")
        specialties = c.fetchall()

        c.execute(
            """INSERT INTO lawyers (user_id, bio_en, bio_ar, qualifications, experience_years, price,
               office_address, city, district, lat, lon, photo_emoji, status, verification_status, plan, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (lawyer_user_id,
             "Demo lawyer account used to showcase the Lawyer Dashboard features.",
             "حساب محامٍ تجريبي لعرض ميزات لوحة تحكم المحامي.",
             "LL.B. Cairo University; Licensed - Egyptian Bar Association",
             9, 450.0, "12 Al-Orouba St, Heliopolis, Cairo", "Cairo", "Heliopolis",
             30.0884, 31.3221, "🧑‍⚖️", "approved", "verified", "Professional Plan", now),
        )
        demo_lawyer_id = c.lastrowid
        c.execute("INSERT OR IGNORE INTO lawyer_specialties (lawyer_id, specialty_id) VALUES (?,?)",
                   (demo_lawyer_id, specialties[0]["id"]))

        lawyer_ids = [demo_lawyer_id]

        # --- 25+ synthetic lawyers -------------------------------------------------------
        used_names = set()
        n_lawyers = 27
        for i in range(n_lawyers):
            while True:
                fname = random.choice(LAWYER_FIRST_NAMES)
                lname = random.choice(LAWYER_LAST_NAMES)
                full_name = f"{fname} {lname}"
                if full_name not in used_names:
                    used_names.add(full_name)
                    break
            username = f"lawyer{i+1}_{fname.lower()}"
            email = f"{username}@lawconnect.test"
            city, district, lat, lon = random.choice(EGYPT_LOCATIONS)
            # jitter coordinates slightly so lawyers in the same district aren't identical
            lat += random.uniform(-0.01, 0.01)
            lon += random.uniform(-0.01, 0.01)

            user_id = make_user(username, "demo123", "lawyer", full_name, email,
                                 f"010{random.randint(10000000, 99999999)}",
                                 city, district, lat, lon)

            primary_spec = random.choice(specialties)
            bio_en = random.choice(DEMO_BIO_TEMPLATES_EN).format(spec=primary_spec["name_en"])
            bio_ar = random.choice(DEMO_BIO_TEMPLATES_AR).format(spec=primary_spec["name_ar"])
            experience = random.randint(1, 25)
            price = round(random.choice([150, 200, 250, 300, 350, 400, 500, 600, 750]) * 1.0, 2)
            qualifications = "; ".join(random.sample(QUALIFICATIONS_POOL, k=random.randint(1, 3)))
            status = "approved" if random.random() > 0.08 else "pending"
            verification = "verified" if status == "approved" and random.random() > 0.2 else "unverified"
            plan = random.choices(list(PLAN_PRICES.keys()), weights=[0.5, 0.35, 0.15])[0]

            c.execute(
                """INSERT INTO lawyers (user_id, bio_en, bio_ar, qualifications, experience_years, price,
                   office_address, city, district, lat, lon, photo_emoji, status, verification_status, plan, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (user_id, bio_en, bio_ar, qualifications, experience, price,
                 f"{random.randint(1,120)} {district} St, {city}", city, district, lat, lon,
                 random.choice(["🧑‍⚖️", "👩‍⚖️", "🧑🏽‍⚖️", "👨🏻‍⚖️"]), status, verification, plan, now),
            )
            lawyer_id = c.lastrowid
            lawyer_ids.append(lawyer_id)

            # 1-2 specialties per lawyer
            chosen_specs = random.sample(specialties, k=random.choice([1, 1, 2]))
            for sp in chosen_specs:
                c.execute("INSERT OR IGNORE INTO lawyer_specialties (lawyer_id, specialty_id) VALUES (?,?)",
                          (lawyer_id, sp["id"]))

            # availability slots: next 10 days, 2-4 slots/day
            base_day = date.today()
            for day_offset in range(1, 11):
                if random.random() < 0.55:
                    continue  # not every day has slots
                slot_day = base_day + timedelta(days=day_offset)
                n_slots = random.randint(1, 3)
                hours = random.sample(["09:00", "10:30", "12:00", "14:00", "16:00", "17:30"], k=n_slots)
                for h in hours:
                    ctype = random.choice(["online", "office", "both"])
                    try:
                        c.execute(
                            "INSERT INTO slots (lawyer_id, slot_date, slot_time, consultation_type, is_booked) VALUES (?,?,?,?,0)",
                            (lawyer_id, slot_day.isoformat(), h, ctype),
                        )
                    except sqlite3.IntegrityError:
                        pass

        # slots for the demo lawyer too
        base_day = date.today()
        for day_offset in range(1, 8):
            slot_day = base_day + timedelta(days=day_offset)
            for h in ["09:00", "11:00", "15:00"]:
                try:
                    c.execute(
                        "INSERT INTO slots (lawyer_id, slot_date, slot_time, consultation_type, is_booked) VALUES (?,?,?,?,0)",
                        (demo_lawyer_id, slot_day.isoformat(), h, "both"),
                    )
                except sqlite3.IntegrityError:
                    pass

        conn.commit()

        # --- synthetic completed bookings + reviews for realism -------------------------
        c.execute("SELECT id, lawyer_id, slot_date, slot_time FROM slots WHERE slot_date < ?",
                   (date.today().isoformat(),))
        # (none yet, since all slots are future — instead create a few PAST pseudo-slots for completed bookings)
        approved_lawyers = [lid for lid in lawyer_ids]
        sample_clients = []
        for i in range(6):
            uname = f"client_sample_{i+1}"
            cid = make_user(uname, "demo123", "client", f"Client {i+1}",
                             f"{uname}@lawconnect.test", f"011{random.randint(10000000,99999999)}",
                             *random.choice(EGYPT_LOCATIONS)[0:2], 30.05, 31.25)
            sample_clients.append(cid)

        for _ in range(40):
            lawyer_id = random.choice(approved_lawyers)
            past_day = date.today() - timedelta(days=random.randint(3, 120))
            slot_time = random.choice(["09:00", "10:30", "12:00", "14:00", "16:00"])
            try:
                c.execute(
                    "INSERT INTO slots (lawyer_id, slot_date, slot_time, consultation_type, is_booked) VALUES (?,?,?,?,1)",
                    (lawyer_id, past_day.isoformat(), slot_time, random.choice(["online", "office", "both"])),
                )
            except sqlite3.IntegrityError:
                continue
            slot_id = c.lastrowid
            client_choice = random.choice(sample_clients + [client_id])
            c.execute("SELECT price FROM lawyers WHERE id=?", (lawyer_id,))
            price = c.fetchone()["price"]
            status = random.choices(["completed", "cancelled", "pending", "confirmed"],
                                     weights=[0.65, 0.1, 0.1, 0.15])[0]
            booking_created = (past_day - timedelta(days=1)).isoformat()
            c.execute(
                """INSERT INTO bookings (client_id, lawyer_id, slot_id, consultation_type, status, price, created_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (client_choice, lawyer_id, slot_id,
                 random.choice(["online", "office"]), status, price, booking_created),
            )
            booking_id = c.lastrowid
            if status == "completed" and random.random() > 0.15:
                rating = random.choices([5, 4, 3, 2, 1], weights=[0.4, 0.3, 0.15, 0.1, 0.05])[0]
                comment = random.choice(REVIEW_COMMENTS_POOL)
                review_day = (past_day + timedelta(days=1)).isoformat()
                try:
                    c.execute(
                        """INSERT INTO reviews (booking_id, client_id, lawyer_id, rating, comment, created_at)
                           VALUES (?,?,?,?,?,?)""",
                        (booking_id, client_choice, lawyer_id, rating, comment, review_day),
                    )
                except sqlite3.IntegrityError:
                    pass

        # --- admin settings ---------------------------------------------------------------
        c.execute("INSERT OR REPLACE INTO admin_settings (key, value) VALUES (?,?)",
                  ("commission_percent", str(DEFAULT_COMMISSION_PERCENT)))
        c.execute("INSERT OR REPLACE INTO admin_settings (key, value) VALUES (?,?)",
                  ("plan_prices", json.dumps(PLAN_PRICES)))

        conn.commit()


def bootstrap():
    init_db()
    seed_specialties()
    seed_demo_accounts_and_lawyers()


# ======================================================================================
# 4. DATA ACCESS HELPERS
# ======================================================================================

def df_query(query, params=()):
    with get_conn() as conn:
        return pd.read_sql_query(query, conn, params=params)


def get_user_by_username(username):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        return dict(row) if row else None


def get_user_by_id(uid):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        return dict(row) if row else None


def create_user(username, password, role, full_name, email, phone, city, district, lat, lon):
    h, salt = hash_password(password)
    now = datetime.now().isoformat()
    try:
        with get_conn() as conn:
            cur = conn.execute(
                """INSERT INTO users (username, password_hash, salt, role, full_name, email, phone,
                   city, district, lat, lon, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (username, h, salt, role, full_name, email, phone, city, district, lat, lon, now),
            )
            return cur.lastrowid, None
    except sqlite3.IntegrityError as e:
        msg = str(e)
        if "username" in msg:
            return None, "username_taken"
        if "email" in msg:
            return None, "email_taken"
        return None, "unknown"


def create_lawyer_profile(user_id, experience_years, price, office_address, city, district, lat, lon):
    now = datetime.now().isoformat()
    with get_conn() as conn:
        cur = conn.execute(
            """INSERT INTO lawyers (user_id, bio_en, bio_ar, qualifications, experience_years, price,
               office_address, city, district, lat, lon, photo_emoji, status, verification_status, plan, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (user_id, "", "", "", experience_years, price, office_address, city, district, lat, lon,
             "🧑‍⚖️", "pending", "unverified", "Basic Plan", now),
        )
        return cur.lastrowid


def get_specialties():
    return df_query("SELECT * FROM specialties ORDER BY id")


def get_lawyer_full(lawyer_id):
    with get_conn() as conn:
        row = conn.execute(
            """SELECT l.*, u.full_name, u.email, u.phone, u.username
               FROM lawyers l JOIN users u ON u.id = l.user_id WHERE l.id=?""",
            (lawyer_id,),
        ).fetchone()
        if not row:
            return None
        lw = dict(row)
        specs = conn.execute(
            """SELECT s.* FROM specialties s
               JOIN lawyer_specialties ls ON ls.specialty_id = s.id
               WHERE ls.lawyer_id = ?""",
            (lawyer_id,),
        ).fetchall()
        lw["specialties"] = [dict(s) for s in specs]
        rating_row = conn.execute(
            "SELECT AVG(rating) avg_r, COUNT(*) cnt FROM reviews WHERE lawyer_id=?", (lawyer_id,)
        ).fetchone()
        lw["avg_rating"] = round(rating_row["avg_r"], 1) if rating_row["avg_r"] else 0.0
        lw["review_count"] = rating_row["cnt"] or 0
        return lw


def get_lawyer_by_user_id(user_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM lawyers WHERE user_id=?", (user_id,)).fetchone()
        return dict(row) if row else None


def search_lawyers(filters: dict):
    """Returns a DataFrame of approved lawyers matching the given filters."""
    query = """
        SELECT l.id AS lawyer_id, u.full_name, l.experience_years, l.price, l.city, l.district,
               l.lat, l.lon, l.photo_emoji, l.verification_status, l.plan
        FROM lawyers l JOIN users u ON u.id = l.user_id
        WHERE l.status = 'approved'
    """
    params = []
    if filters.get("keyword"):
        query += " AND (u.full_name LIKE ? OR l.city LIKE ? OR l.district LIKE ?)"
        kw = f"%{filters['keyword']}%"
        params += [kw, kw, kw]
    if filters.get("city") and filters["city"] != "All":
        query += " AND l.city = ?"
        params.append(filters["city"])
    if filters.get("district") and filters["district"] != "All":
        query += " AND l.district = ?"
        params.append(filters["district"])
    if filters.get("min_experience"):
        query += " AND l.experience_years >= ?"
        params.append(filters["min_experience"])
    if filters.get("max_price"):
        query += " AND l.price <= ?"
        params.append(filters["max_price"])

    df = df_query(query, params)
    if df.empty:
        return df

    # specialty filter (join table)
    if filters.get("specialty_id"):
        with get_conn() as conn:
            valid_ids = {r["lawyer_id"] for r in conn.execute(
                "SELECT lawyer_id FROM lawyer_specialties WHERE specialty_id=?",
                (filters["specialty_id"],)
            ).fetchall()}
        df = df[df["lawyer_id"].isin(valid_ids)]

    # ratings + review counts
    with get_conn() as conn:
        ratings = {}
        for lid in df["lawyer_id"]:
            r = conn.execute("SELECT AVG(rating) a, COUNT(*) c FROM reviews WHERE lawyer_id=?", (lid,)).fetchone()
            ratings[lid] = (round(r["a"], 1) if r["a"] else 0.0, r["c"] or 0)
    df["avg_rating"] = df["lawyer_id"].map(lambda x: ratings[x][0])
    df["review_count"] = df["lawyer_id"].map(lambda x: ratings[x][1])

    if filters.get("min_rating"):
        df = df[df["avg_rating"] >= filters["min_rating"]]

    # distance
    if filters.get("client_lat") is not None and filters.get("client_lon") is not None:
        df["distance_km"] = df.apply(
            lambda r: round(haversine_km(filters["client_lat"], filters["client_lon"], r["lat"], r["lon"]), 1),
            axis=1,
        )
        if filters.get("max_distance"):
            df = df[df["distance_km"] <= filters["max_distance"]]
    else:
        df["distance_km"] = None

    # availability filter
    if filters.get("consultation_type") and filters["consultation_type"] != "Any":
        ctype = filters["consultation_type"]
        with get_conn() as conn:
            available_ids = set()
            for lid in df["lawyer_id"]:
                q = """SELECT COUNT(*) c FROM slots WHERE lawyer_id=? AND is_booked=0
                       AND (consultation_type=? OR consultation_type='both')"""
                cnt = conn.execute(q, (lid, ctype)).fetchone()["c"]
                if cnt > 0:
                    available_ids.add(lid)
        df = df[df["lawyer_id"].isin(available_ids)]

    return df.reset_index(drop=True)


def get_available_slots(lawyer_id, consultation_type=None):
    query = "SELECT * FROM slots WHERE lawyer_id=? AND is_booked=0 AND slot_date >= ?"
    params = [lawyer_id, date.today().isoformat()]
    if consultation_type and consultation_type != "Any":
        query += " AND (consultation_type=? OR consultation_type='both')"
        params.append(consultation_type)
    query += " ORDER BY slot_date, slot_time"
    return df_query(query, params)


def create_booking(client_id, lawyer_id, slot_id, consultation_type):
    with get_conn() as conn:
        slot = conn.execute("SELECT * FROM slots WHERE id=? AND lawyer_id=?", (slot_id, lawyer_id)).fetchone()
        if not slot:
            return None, "slot_not_found"
        if slot["is_booked"]:
            return None, "already_booked"
        lawyer = conn.execute("SELECT * FROM lawyers WHERE id=?", (lawyer_id,)).fetchone()
        conn.execute("UPDATE slots SET is_booked=1 WHERE id=?", (slot_id,))
        now = datetime.now().isoformat()
        cur = conn.execute(
            """INSERT INTO bookings (client_id, lawyer_id, slot_id, consultation_type, status, price, created_at)
               VALUES (?,?,?,?,?,?,?)""",
            (client_id, lawyer_id, slot_id, consultation_type, "pending", lawyer["price"], now),
        )
        booking_id = cur.lastrowid
        conn.execute(
            "INSERT INTO notifications (user_id, message, is_read, created_at) VALUES (?,?,0,?)",
            (lawyer["user_id"], f"New booking request (#{booking_id}) received.", now),
        )
        return booking_id, None


def cancel_booking(booking_id, by_user_id):
    with get_conn() as conn:
        bk = conn.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
        if not bk:
            return False, "not_found"
        if bk["status"] in ("completed", "cancelled", "rejected"):
            return False, "not_cancellable"
        conn.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (booking_id,))
        conn.execute("UPDATE slots SET is_booked=0 WHERE id=?", (bk["slot_id"],))
        return True, None


def update_booking_status(booking_id, new_status, by_lawyer_id=None):
    with get_conn() as conn:
        bk = conn.execute("SELECT * FROM bookings WHERE id=?", (booking_id,)).fetchone()
        if not bk:
            return False, "not_found"
        if by_lawyer_id and bk["lawyer_id"] != by_lawyer_id:
            return False, "forbidden"
        conn.execute("UPDATE bookings SET status=? WHERE id=?", (new_status, booking_id))
        if new_status == "rejected":
            conn.execute("UPDATE slots SET is_booked=0 WHERE id=?", (bk["slot_id"],))
        now = datetime.now().isoformat()
        conn.execute(
            "INSERT INTO notifications (user_id, message, is_read, created_at) VALUES (?,?,0,?)",
            (bk["client_id"], f"Your booking #{booking_id} status changed to '{new_status}'.", now),
        )
        return True, None


def get_client_bookings(client_id):
    query = """
        SELECT b.*, u.full_name AS lawyer_name, s.slot_date, s.slot_time, l.id as lawyer_id
        FROM bookings b
        JOIN lawyers l ON l.id = b.lawyer_id
        JOIN users u ON u.id = l.user_id
        JOIN slots s ON s.id = b.slot_id
        WHERE b.client_id = ?
        ORDER BY s.slot_date DESC, s.slot_time DESC
    """
    return df_query(query, (client_id,))


def get_lawyer_bookings(lawyer_id):
    query = """
        SELECT b.*, u.full_name AS client_name, s.slot_date, s.slot_time
        FROM bookings b
        JOIN users u ON u.id = b.client_id
        JOIN slots s ON s.id = b.slot_id
        WHERE b.lawyer_id = ?
        ORDER BY s.slot_date DESC, s.slot_time DESC
    """
    return df_query(query, (lawyer_id,))


def can_review(client_id, booking_id):
    with get_conn() as conn:
        bk = conn.execute(
            "SELECT * FROM bookings WHERE id=? AND client_id=? AND status='completed'",
            (booking_id, client_id),
        ).fetchone()
        if not bk:
            return False
        existing = conn.execute("SELECT 1 FROM reviews WHERE booking_id=?", (booking_id,)).fetchone()
        return existing is None


def submit_review(booking_id, client_id, lawyer_id, rating, comment):
    if not can_review(client_id, booking_id):
        return False, "not_eligible"
    now = datetime.now().isoformat()
    try:
        with get_conn() as conn:
            conn.execute(
                """INSERT INTO reviews (booking_id, client_id, lawyer_id, rating, comment, created_at)
                   VALUES (?,?,?,?,?,?)""",
                (booking_id, client_id, lawyer_id, rating, comment, now),
            )
        return True, None
    except sqlite3.IntegrityError:
        return False, "duplicate"


def get_lawyer_reviews(lawyer_id):
    query = """
        SELECT r.*, u.full_name AS client_name
        FROM reviews r JOIN users u ON u.id = r.client_id
        WHERE r.lawyer_id = ? ORDER BY r.created_at DESC
    """
    return df_query(query, (lawyer_id,))


# ======================================================================================
# 5. AI RECOMMENDATION ENGINE  (weighted scoring + scikit-learn normalization)
# ======================================================================================

def recommend_lawyers(specialty_id=None, client_lat=None, client_lon=None, top_n=5,
                       weight_experience=0.2, weight_rating=0.3, weight_price=0.2,
                       weight_distance=0.2, weight_availability=0.1):
    """
    Produces a ranked list of approved lawyers with an explainable recommendation score.
    Uses MinMaxScaler (scikit-learn) to normalize heterogeneous features (experience,
    rating, price, distance) onto a common 0-1 scale before combining them with
    configurable weights. Returns a DataFrame with a 'score' and 'reason' column.
    """
    query = """
        SELECT l.id AS lawyer_id, u.full_name, l.experience_years, l.price, l.city, l.district,
               l.lat, l.lon
        FROM lawyers l JOIN users u ON u.id = l.user_id
        WHERE l.status='approved'
    """
    params = []
    if specialty_id:
        query = """
            SELECT l.id AS lawyer_id, u.full_name, l.experience_years, l.price, l.city, l.district,
                   l.lat, l.lon
            FROM lawyers l
            JOIN users u ON u.id = l.user_id
            JOIN lawyer_specialties ls ON ls.lawyer_id = l.id
            WHERE l.status='approved' AND ls.specialty_id = ?
        """
        params = [specialty_id]

    df = df_query(query, params)
    if df.empty:
        return df

    with get_conn() as conn:
        ratings, avail = {}, {}
        for lid in df["lawyer_id"]:
            r = conn.execute("SELECT AVG(rating) a, COUNT(*) c FROM reviews WHERE lawyer_id=?", (lid,)).fetchone()
            ratings[lid] = r["a"] if r["a"] else 0.0
            cnt = conn.execute("SELECT COUNT(*) c FROM slots WHERE lawyer_id=? AND is_booked=0 AND slot_date>=?",
                                (lid, date.today().isoformat())).fetchone()["c"]
            avail[lid] = cnt
    df["avg_rating"] = df["lawyer_id"].map(ratings)
    df["available_slots"] = df["lawyer_id"].map(avail)

    if client_lat is not None and client_lon is not None:
        df["distance_km"] = df.apply(lambda r: haversine_km(client_lat, client_lon, r["lat"], r["lon"]), axis=1)
    else:
        df["distance_km"] = 0.0

    # Normalize with MinMaxScaler (guard against single-row / zero-variance cases)
    feature_cols = ["experience_years", "avg_rating", "price", "distance_km", "available_slots"]
    scaled = df[feature_cols].astype(float).copy()
    if len(df) > 1:
        scaler = MinMaxScaler()
        scaled_values = scaler.fit_transform(scaled)
        scaled = pd.DataFrame(scaled_values, columns=feature_cols, index=df.index)
    else:
        scaled[:] = 0.5  # neutral score when there's nothing to compare against

    df["score"] = (
        weight_experience * scaled["experience_years"]
        + weight_rating * scaled["avg_rating"]
        + weight_price * (1 - scaled["price"])          # cheaper => higher score
        + weight_distance * (1 - scaled["distance_km"])  # closer => higher score
        + weight_availability * scaled["available_slots"]
    )
    df["score"] = (df["score"] * 100).round(1)

    def explain(row):
        reasons = []
        if row["avg_rating"] >= 4:
            reasons.append(f"highly rated ({row['avg_rating']:.1f}★)")
        if row["experience_years"] >= 10:
            reasons.append(f"{int(row['experience_years'])}+ years experience")
        if client_lat is not None and row["distance_km"] <= 10:
            reasons.append(f"nearby ({row['distance_km']:.1f} km)")
        if row["available_slots"] > 0:
            reasons.append("has open slots")
        if not reasons:
            reasons.append("good overall balance of price & experience")
        return ", ".join(reasons)

    df["reason"] = df.apply(explain, axis=1)
    df = df.sort_values("score", ascending=False).head(top_n).reset_index(drop=True)
    return df


# --- Simple rule-based "AI Legal Assistant" (keyword matching, no external AI API) -------
ASSISTANT_KEYWORDS = {
    "Family Law": ["divorce", "custody", "alimony", "inheritance", "marriage", "طلاق", "حضانة",
                    "ميراث", "زواج", "نفقة"],
    "Criminal Law": ["arrest", "crime", "theft", "assault", "police", "charge", "جريمة", "سرقة",
                      "اعتقال", "شرطة", "اتهام"],
    "Commercial Law": ["company", "contract", "business", "partnership", "trade", "شركة", "عقد",
                         "تجارة", "شراكة"],
    "Real Estate Law": ["property", "apartment", "land", "lease", "rent", "عقار", "شقة", "أرض",
                          "إيجار"],
    "Labor Law": ["salary", "fired", "employer", "employee", "termination", "work", "راتب",
                   "فصل", "عمل", "موظف"],
}


def ai_suggest_specialty(problem_text: str):
    text = problem_text.lower()
    scores = {spec: 0 for spec in ASSISTANT_KEYWORDS}
    for spec, keywords in ASSISTANT_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text:
                scores[spec] += 1
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return None, scores
    return best, scores


# ======================================================================================
# 6. STYLING (custom CSS — navy / gold, RTL-aware)
# ======================================================================================

def inject_css():
    lang = st.session_state.get("lang", "ar")
    direction = "rtl" if lang == "ar" else "ltr"
    text_align = "right" if lang == "ar" else "left"
    st.markdown(
        f"""
        <style>
        html, body, [class*="css"] {{
            direction: {direction};
            text-align: {text_align};
            font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
        }}
        #MainMenu, footer, header {{visibility: hidden;}}
        .stApp {{
            background-color: {BG_LIGHT};
        }}
        .lc-topbar {{
            background: linear-gradient(135deg, {DEEP_NAVY} 0%, {PRIMARY_NAVY} 100%);
            padding: 22px 28px;
            border-radius: 14px;
            color: white;
            margin-bottom: 22px;
            box-shadow: 0 6px 18px rgba(11,36,71,0.25);
        }}
        .lc-topbar h1 {{
            color: {LIGHT_GOLD};
            margin: 0;
            font-size: 28px;
            font-weight: 700;
            letter-spacing: 0.5px;
        }}
        .lc-topbar p {{
            margin: 4px 0 0 0;
            color: #D9E1EC;
            font-size: 14px;
        }}
        .lc-card {{
            background: {CARD_WHITE};
            border-radius: 14px;
            padding: 18px 20px;
            box-shadow: 0 2px 10px rgba(11,36,71,0.08);
            border: 1px solid #E7EAF0;
            margin-bottom: 16px;
        }}
        .lc-card:hover {{
            box-shadow: 0 6px 18px rgba(11,36,71,0.14);
        }}
        .lc-badge {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
        }}
        .lc-badge-gold {{ background: {LIGHT_GOLD}; color: {DEEP_NAVY}; }}
        .lc-badge-green {{ background: #DDF3E4; color: {SUCCESS_GREEN}; }}
        .lc-badge-red {{ background: #FBE2DE; color: {DANGER_RED}; }}
        .lc-badge-amber {{ background: #FCEFD6; color: {WARNING_AMBER}; }}
        .lc-badge-navy {{ background: #E3E9F3; color: {PRIMARY_NAVY}; }}
        .lc-section-title {{
            color: {PRIMARY_NAVY};
            font-weight: 700;
            font-size: 20px;
            margin: 10px 0 14px 0;
            border-{"right" if direction=="rtl" else "left"}: 5px solid {GOLD};
            padding-{"right" if direction=="rtl" else "left"}: 10px;
        }}
        .lc-lawyer-name {{
            color: {TEXT_DARK};
            font-weight: 700;
            font-size: 17px;
            margin-bottom: 2px;
        }}
        .lc-muted {{ color: {TEXT_MUTED}; font-size: 13px; }}
        .lc-price {{ color: {GOLD}; font-weight: 700; font-size: 16px; }}
        .stButton>button {{
            background: {PRIMARY_NAVY};
            color: white;
            border-radius: 8px;
            border: none;
            padding: 8px 18px;
            font-weight: 600;
        }}
        .stButton>button:hover {{
            background: {GOLD};
            color: {DEEP_NAVY};
        }}
        div[data-testid="stSidebar"] {{
            background: {DEEP_NAVY};
        }}
        div[data-testid="stSidebar"] * {{
            color: #EAEFF7 !important;
        }}
        .lc-disclaimer {{
            background: #FFF7E6;
            border: 1px solid {LIGHT_GOLD};
            border-radius: 10px;
            padding: 10px 14px;
            font-size: 13px;
            color: {DEEP_NAVY};
            margin: 10px 0;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def topbar():
    st.markdown(
        f"""
        <div class="lc-topbar">
            <h1>⚖️ {t('app_name')}</h1>
            <p>{t('tagline')}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def rating_stars(rating: float) -> str:
    full = int(round(rating))
    return "★" * full + "☆" * (5 - full)


# ======================================================================================
# 7. SESSION / AUTH HELPERS
# ======================================================================================

def init_session_state():
    defaults = {
        "lang": "ar", "page": "landing", "user": None, "compare_list": [],
        "selected_lawyer_id": None, "booking_lawyer_id": None,
        "client_filter_lat": None, "client_filter_lon": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def login(username, password):
    user = get_user_by_username(username)
    if not user:
        return False, "user_not_found"
    if not verify_password(password, user["salt"], user["password_hash"]):
        return False, "wrong_password"
    if user["role"] == "lawyer":
        lw = get_lawyer_by_user_id(user["id"])
        if lw and lw["status"] == "pending":
            st.session_state["pending_lawyer_warning"] = True
    st.session_state["user"] = user
    st.session_state["page"] = "dashboard"
    return True, None


def logout():
    st.session_state["user"] = None
    st.session_state["page"] = "landing"
    st.session_state["compare_list"] = []


def require_login():
    if not st.session_state.get("user"):
        st.warning(t("nav_login") + " " + ("مطلوب" if st.session_state.get("lang") == "ar" else "required"))
        st.stop()


# ======================================================================================
# 8. PAGES — PUBLIC
# ======================================================================================

def page_landing():
    topbar()
    specs = get_specialties()
    lang = st.session_state["lang"]

    st.markdown(f'<div class="lc-section-title">{t("specialty")}</div>', unsafe_allow_html=True)
    cols = st.columns(5)
    for i, row in specs.iterrows():
        with cols[i % 5]:
            name = row["name_ar"] if lang == "ar" else row["name_en"]
            desc = row["desc_ar"] if lang == "ar" else row["desc_en"]
            st.markdown(
                f"""<div class="lc-card" style="text-align:center;">
                        <div style="font-size:34px;">{row['icon']}</div>
                        <div class="lc-lawyer-name">{name}</div>
                        <div class="lc-muted">{desc}</div>
                    </div>""",
                unsafe_allow_html=True,
            )
            if st.button(("تصفح" if lang == "ar" else "Browse"), key=f"land_spec_{row['id']}"):
                st.session_state["landing_specialty_id"] = int(row["id"])
                st.session_state["page"] = "search"
                st.rerun()

    st.markdown(f'<div class="lc-section-title">{t("lawyers")}</div>', unsafe_allow_html=True)
    top_lawyers = search_lawyers({})
    if not top_lawyers.empty:
        top_lawyers = top_lawyers.sort_values("avg_rating", ascending=False).head(6)
        render_lawyer_grid(top_lawyers, allow_compare=False)

    st.markdown(
        f"""<div class="lc-disclaimer">
            {"لو كونكت منصة توضيحية (مشروع جامعي) ولا تقدم تمثيلاً قانونياً بذاتها." if lang=="ar" else
             "LAW CONNECT is a demonstration platform (university project) and does not itself provide legal representation."}
        </div>""",
        unsafe_allow_html=True,
    )


def render_lawyer_grid(df: pd.DataFrame, allow_compare=True):
    cols = st.columns(3)
    for i, row in df.reset_index(drop=True).iterrows():
        with cols[i % 3]:
            badge = ""
            if row.get("verification_status") == "verified":
                badge = '<span class="lc-badge lc-badge-green">✔ Verified</span>'
            dist_html = ""
            if "distance_km" in row and pd.notna(row.get("distance_km")):
                dist_html = f'<span class="lc-muted"> · {row["distance_km"]} km</span>'
            st.markdown(
                f"""<div class="lc-card">
                    <div style="font-size:40px;">{row.get('photo_emoji','🧑‍⚖️')}</div>
                    <div class="lc-lawyer-name">{row['full_name']} {badge}</div>
                    <div class="lc-muted">{row.get('city','')} - {row.get('district','')}{dist_html}</div>
                    <div>{rating_stars(row.get('avg_rating',0))} ({row.get('review_count',0)})</div>
                    <div class="lc-muted">{t('experience_years')}: {row.get('experience_years','-')}</div>
                    <div class="lc-price">{row.get('price','-')} EGP</div>
                </div>""",
                unsafe_allow_html=True,
            )
            c1, c2 = st.columns(2)
            with c1:
                if st.button(t("view_profile"), key=f"view_{row['lawyer_id']}_{i}"):
                    st.session_state["selected_lawyer_id"] = int(row["lawyer_id"])
                    st.session_state["page"] = "lawyer_profile"
                    st.rerun()
            with c2:
                if allow_compare:
                    in_list = int(row["lawyer_id"]) in st.session_state["compare_list"]
                    label = ("✓ " + t("compare")) if in_list else t("compare")
                    if st.button(label, key=f"cmp_{row['lawyer_id']}_{i}"):
                        toggle_compare(int(row["lawyer_id"]))
                        st.rerun()


def toggle_compare(lawyer_id):
    lst = st.session_state["compare_list"]
    if lawyer_id in lst:
        lst.remove(lawyer_id)
    elif len(lst) < 3:
        lst.append(lawyer_id)
    else:
        st.toast("You can compare up to 3 lawyers only." if st.session_state["lang"] == "en"
                 else "يمكنك مقارنة 3 محامين كحد أقصى.")
    st.session_state["compare_list"] = lst


def page_login():
    topbar()
    lang = st.session_state["lang"]
    st.markdown(f'<div class="lc-section-title">{t("nav_login")}</div>', unsafe_allow_html=True)
    with st.form("login_form"):
        username = st.text_input("Username / اسم المستخدم")
        password = st.text_input("Password / كلمة المرور", type="password")
        submitted = st.form_submit_button(t("nav_login"))
        if submitted:
            ok, err = login(username.strip(), password)
            if ok:
                st.success("Welcome back!" if lang == "en" else "أهلاً بعودتك!")
                st.rerun()
            else:
                msgs = {
                    "user_not_found": "User not found." if lang == "en" else "المستخدم غير موجود.",
                    "wrong_password": "Incorrect password." if lang == "en" else "كلمة المرور غير صحيحة.",
                }
                st.error(msgs.get(err, "Login failed."))

    st.info(
        "Demo accounts — Client: client_demo / client123 · Lawyer: lawyer_demo / lawyer123 · "
        "Admin: admin / admin123"
    )


def page_register():
    topbar()
    lang = st.session_state["lang"]
    st.markdown(f'<div class="lc-section-title">{t("nav_register")}</div>', unsafe_allow_html=True)

    role_label = st.radio(
        "I am a..." if lang == "en" else "أنا",
        options=["client", "lawyer"],
        format_func=lambda r: (("Client" if r == "client" else "Lawyer") if lang == "en"
                                else ("عميل" if r == "client" else "محامٍ")),
        horizontal=True,
    )

    with st.form("register_form"):
        c1, c2 = st.columns(2)
        with c1:
            full_name = st.text_input("Full name / الاسم الكامل")
            username = st.text_input("Username / اسم المستخدم")
            email = st.text_input("Email / البريد الإلكتروني")
            phone = st.text_input("Phone / الهاتف")
        with c2:
            password = st.text_input("Password / كلمة المرور", type="password")
            confirm = st.text_input("Confirm password / تأكيد كلمة المرور", type="password")
            city_options = sorted(set(c for c, d, la, lo in EGYPT_LOCATIONS))
            city = st.selectbox("City / المدينة", city_options)
            district_options = [d for c, d, la, lo in EGYPT_LOCATIONS if c == city]
            district = st.selectbox("District / الحي", district_options)

        experience_years, price, office_address = 0, 0.0, ""
        if role_label == "lawyer":
            st.markdown("---")
            experience_years = st.number_input("Years of experience", min_value=0, max_value=60, value=1)
            price = st.number_input("Consultation price (EGP)", min_value=0.0, value=200.0, step=50.0)
            office_address = st.text_input("Office address")

        agree = st.checkbox(
            "I understand LAW CONNECT is a demonstration platform and does not provide legal "
            "representation itself." if lang == "en" else
            "أتفهم أن لو كونكت منصة توضيحية ولا تقدم تمثيلاً قانونياً بذاتها."
        )
        submitted = st.form_submit_button(t("nav_register"))

        if submitted:
            errors = []
            if not full_name or not username or not email or not password:
                errors.append("All required fields must be filled." if lang == "en" else
                               "يجب ملء جميع الحقول المطلوبة.")
            if password != confirm:
                errors.append("Passwords do not match." if lang == "en" else "كلمتا المرور غير متطابقتين.")
            if len(password) < 6:
                errors.append("Password must be at least 6 characters." if lang == "en" else
                               "يجب ألا تقل كلمة المرور عن 6 أحرف.")
            if not agree:
                errors.append("You must accept the disclaimer." if lang == "en" else "يجب الموافقة على الإخلاء.")

            if errors:
                for e in errors:
                    st.error(e)
            else:
                loc = next(((c, d, la, lo) for c, d, la, lo in EGYPT_LOCATIONS if c == city and d == district), None)
                lat, lon = (loc[2], loc[3]) if loc else (None, None)
                user_id, err = create_user(username.strip(), password, role_label, full_name.strip(),
                                            email.strip(), phone.strip(), city, district, lat, lon)
                if err == "username_taken":
                    st.error("Username already taken." if lang == "en" else "اسم المستخدم مستخدم بالفعل.")
                elif err == "email_taken":
                    st.error("Email already registered." if lang == "en" else "البريد الإلكتروني مسجل بالفعل.")
                elif err:
                    st.error("Registration failed.")
                else:
                    if role_label == "lawyer":
                        create_lawyer_profile(user_id, experience_years, price, office_address, city, district, lat, lon)
                        st.success(
                            "Account created! Your lawyer profile is pending administrator approval."
                            if lang == "en" else
                            "تم إنشاء الحساب! ملفك كمحامٍ قيد مراجعة الإدارة للموافقة."
                        )
                    else:
                        st.success("Account created! You can now log in." if lang == "en" else
                                    "تم إنشاء الحساب بنجاح! يمكنك الآن تسجيل الدخول.")
                    st.session_state["page"] = "login"
                    st.rerun()


# ======================================================================================
# 9. PAGES — SEARCH / PROFILE / COMPARE / BOOKING
# ======================================================================================

def page_search():
    topbar()
    lang = st.session_state["lang"]
    st.markdown(f'<div class="lc-section-title">{t("search")} {t("lawyers")}</div>', unsafe_allow_html=True)

    specs = get_specialties()
    spec_map = {0: "All"}
    spec_name_to_id = {"All": None}
    for _, r in specs.iterrows():
        name = r["name_ar"] if lang == "ar" else r["name_en"]
        spec_name_to_id[name] = int(r["id"])

    default_index = 0
    spec_names = list(spec_name_to_id.keys())
    if st.session_state.get("landing_specialty_id"):
        target_id = st.session_state.pop("landing_specialty_id")
        for i, name in enumerate(spec_names):
            if spec_name_to_id[name] == target_id:
                default_index = i
                break

    with st.container():
        c1, c2, c3 = st.columns(3)
        with c1:
            keyword = st.text_input(t("search"), placeholder="Name, city, district / اسم، مدينة، حي")
        with c2:
            spec_choice = st.selectbox(t("specialty"), spec_names, index=default_index)
        with c3:
            city_opts = ["All"] + sorted(set(c for c, d, la, lo in EGYPT_LOCATIONS))
            city_choice = st.selectbox(t("city"), city_opts)

        c4, c5, c6 = st.columns(3)
        with c4:
            district_opts = ["All"] + ([d for c, d, la, lo in EGYPT_LOCATIONS if c == city_choice]
                                        if city_choice != "All" else [d for c, d, la, lo in EGYPT_LOCATIONS])
            district_choice = st.selectbox(t("district"), sorted(set(district_opts)))
        with c5:
            min_experience = st.slider(t("min_experience"), 0, 30, 0)
        with c6:
            max_price = st.slider(t("max_price"), 0, 1000, 1000, step=50)

        c7, c8, c9 = st.columns(3)
        with c7:
            min_rating = st.slider(t("min_rating"), 0.0, 5.0, 0.0, step=0.5)
        with c8:
            ctype = st.selectbox(t("consultation_type"), ["Any", "online", "office"])
        with c9:
            use_distance = st.checkbox("Filter by distance from me" if lang == "en" else "فلترة حسب المسافة مني")

    client_lat = client_lon = max_distance = None
    if use_distance:
        user = st.session_state.get("user")
        client_lat = user["lat"] if user else 30.0444
        client_lon = user["lon"] if user else 31.2357
        max_distance = st.slider("Max distance (km)" if lang == "en" else "أقصى مسافة (كم)", 1, 200, 50)

    filters = {
        "keyword": keyword.strip(), "specialty_id": spec_name_to_id.get(spec_choice),
        "city": city_choice, "district": district_choice, "min_experience": min_experience,
        "max_price": max_price, "min_rating": min_rating, "consultation_type": ctype,
        "client_lat": client_lat, "client_lon": client_lon, "max_distance": max_distance,
    }
    results = search_lawyers(filters)

    st.markdown(f"**{len(results)}** {t('lawyers')}")
    if results.empty:
        st.info("No lawyers match your filters." if lang == "en" else "لا يوجد محامون مطابقون لهذه الفلاتر.")
    else:
        render_lawyer_grid(results, allow_compare=True)

    if st.session_state["compare_list"]:
        st.markdown("---")
        if st.button(f"{t('compare')} ({len(st.session_state['compare_list'])})"):
            st.session_state["page"] = "compare"
            st.rerun()


def page_lawyer_profile():
    topbar()
    lang = st.session_state["lang"]
    lawyer_id = st.session_state.get("selected_lawyer_id")
    if not lawyer_id:
        st.warning("No lawyer selected.")
        return
    lw = get_lawyer_full(lawyer_id)
    if not lw:
        st.error("Lawyer not found.")
        return

    c1, c2 = st.columns([1, 2])
    with c1:
        st.markdown(
            f"""<div class="lc-card" style="text-align:center;">
                <div style="font-size:70px;">{lw['photo_emoji']}</div>
                <div class="lc-lawyer-name" style="font-size:22px;">{lw['full_name']}</div>
                <div>{rating_stars(lw['avg_rating'])} {lw['avg_rating']} ({lw['review_count']} {t('reviews')})</div>
                <div class="lc-muted">{lw['city']} - {lw['district']}</div>
                <div class="lc-price">{lw['price']} EGP</div>
                {"<span class='lc-badge lc-badge-green'>✔ Verified</span>" if lw['verification_status']=='verified' else "<span class='lc-badge lc-badge-amber'>Unverified</span>"}
            </div>""",
            unsafe_allow_html=True,
        )
        if st.session_state.get("user") and st.session_state["user"]["role"] == "client":
            if st.button(t("book_now"), type="primary", use_container_width=True):
                st.session_state["booking_lawyer_id"] = lawyer_id
                st.session_state["page"] = "booking"
                st.rerun()

    with c2:
        bio = lw["bio_ar"] if lang == "ar" and lw["bio_ar"] else lw["bio_en"]
        st.markdown(f'<div class="lc-section-title">{"نبذة" if lang=="ar" else "Biography"}</div>',
                    unsafe_allow_html=True)
        st.write(bio or "—")

        st.markdown(f'<div class="lc-section-title">{"المؤهلات" if lang=="ar" else "Qualifications"}</div>',
                    unsafe_allow_html=True)
        st.write(lw["qualifications"] or "—")

        st.markdown(f'<div class="lc-section-title">{t("specialty")}</div>', unsafe_allow_html=True)
        chips = " ".join(
            f"<span class='lc-badge lc-badge-navy'>{s['icon']} {(s['name_ar'] if lang=='ar' else s['name_en'])}</span>"
            for s in lw["specialties"]
        )
        st.markdown(chips or "—", unsafe_allow_html=True)

        st.markdown(f'<div class="lc-section-title">{"العنوان" if lang=="ar" else "Office Address"}</div>',
                    unsafe_allow_html=True)
        st.write(lw["office_address"] or "—")

    st.markdown(f'<div class="lc-section-title">{t("reviews")}</div>', unsafe_allow_html=True)
    reviews = get_lawyer_reviews(lawyer_id)
    if reviews.empty:
        st.info("No reviews yet." if lang == "en" else "لا توجد تقييمات بعد.")
    else:
        for _, r in reviews.iterrows():
            st.markdown(
                f"""<div class="lc-card">
                    <b>{r['client_name']}</b> — {rating_stars(r['rating'])}
                    <div class="lc-muted">{r['created_at'][:10]}</div>
                    <div>{r['comment'] or ''}</div>
                </div>""",
                unsafe_allow_html=True,
            )


def page_compare():
    topbar()
    lang = st.session_state["lang"]
    st.markdown(f'<div class="lc-section-title">{t("compare")} {t("lawyers")}</div>', unsafe_allow_html=True)
    ids = st.session_state["compare_list"]
    if not ids:
        st.info("Add up to 3 lawyers to compare from the search page." if lang == "en" else
                "أضف حتى 3 محامين للمقارنة من صفحة البحث.")
        return

    lawyers = [get_lawyer_full(lid) for lid in ids]
    cols = st.columns(len(lawyers))
    fields = [
        ("full_name", "Name" if lang == "en" else "الاسم"),
        ("experience_years", t("experience_years")),
        ("price", t("price") + " (EGP)"),
        ("avg_rating", t("rating")),
        ("review_count", t("reviews")),
        ("city", t("city")),
        ("district", t("district")),
        ("verification_status", "Verification" if lang == "en" else "التوثيق"),
        ("qualifications", "Qualifications" if lang == "en" else "المؤهلات"),
    ]
    for col, lw in zip(cols, lawyers):
        with col:
            st.markdown(f"### {lw['photo_emoji']} {lw['full_name']}")
            for key, label in fields[1:]:
                val = lw.get(key, "—")
                st.markdown(f"**{label}:** {val}")
            specs_str = ", ".join((s['name_ar'] if lang == 'ar' else s['name_en']) for s in lw["specialties"])
            st.markdown(f"**{t('specialty')}:** {specs_str}")
            if st.button(t("view_profile"), key=f"cmp_view_{lw['id']}"):
                st.session_state["selected_lawyer_id"] = lw["id"]
                st.session_state["page"] = "lawyer_profile"
                st.rerun()
            if st.button("✕ Remove" if lang == "en" else "✕ إزالة", key=f"cmp_rm_{lw['id']}"):
                toggle_compare(lw["id"])
                st.rerun()


def page_booking():
    topbar()
    lang = st.session_state["lang"]
    require_login()
    user = st.session_state["user"]
    if user["role"] != "client":
        st.warning("Only clients can book consultations." if lang == "en" else
                    "الحجز متاح للعملاء فقط.")
        return

    lawyer_id = st.session_state.get("booking_lawyer_id")
    if not lawyer_id:
        st.warning("No lawyer selected for booking.")
        return
    lw = get_lawyer_full(lawyer_id)
    st.markdown(f'<div class="lc-section-title">{t("book_now")} — {lw["full_name"]}</div>', unsafe_allow_html=True)

    ctype_choice = st.radio(t("consultation_type"), ["online", "office"], horizontal=True,
                             format_func=lambda x: t(x))
    slots = get_available_slots(lawyer_id, ctype_choice)
    if slots.empty:
        st.info("No available slots for this consultation type." if lang == "en" else
                "لا توجد مواعيد متاحة لهذا النوع من الاستشارة.")
        return

    slots["label"] = slots["slot_date"] + "  •  " + slots["slot_time"]
    choice = st.selectbox("Select a date & time" if lang == "en" else "اختر التاريخ والوقت", slots["label"])
    slot_row = slots[slots["label"] == choice].iloc[0]

    st.markdown(
        f"""<div class="lc-card">
            <b>{"Summary" if lang=="en" else "ملخص"}:</b><br/>
            {lw['full_name']} — {t(ctype_choice)} — {slot_row['slot_date']} {slot_row['slot_time']}<br/>
            <span class="lc-price">{lw['price']} EGP</span>
        </div>""",
        unsafe_allow_html=True,
    )

    if st.button(t("book_now"), type="primary"):
        booking_id, err = create_booking(user["id"], lawyer_id, int(slot_row["id"]), ctype_choice)
        if err:
            st.error("Booking failed: " + err)
        else:
            st.success(f"Booking #{booking_id} submitted — status: pending lawyer confirmation." if lang == "en"
                        else f"تم إرسال الحجز رقم {booking_id} — الحالة: في انتظار تأكيد المحامي.")
            st.session_state["page"] = "dashboard"
            st.rerun()


# ======================================================================================
# 10. CLIENT DASHBOARD
# ======================================================================================

def page_client_dashboard():
    user = st.session_state["user"]
    lang = st.session_state["lang"]
    topbar()
    st.markdown(f"### 👋 {user['full_name']}")

    tabs = st.tabs([
        t("nav_dashboard"), t("search"), "AI Assistant / المساعد الذكي",
        "My Bookings / حجوزاتي", "My Reviews / تقييماتي", "My Profile / ملفي الشخصي",
    ])

    with tabs[0]:
        bookings = get_client_bookings(user["id"])
        c1, c2, c3 = st.columns(3)
        c1.metric("Total bookings" if lang == "en" else "إجمالي الحجوزات", len(bookings))
        c2.metric("Completed" if lang == "en" else "مكتملة", int((bookings["status"] == "completed").sum()) if not bookings.empty else 0)
        c3.metric("Upcoming" if lang == "en" else "القادمة",
                   int(bookings["status"].isin(["pending", "confirmed"]).sum()) if not bookings.empty else 0)

        st.markdown(f'<div class="lc-section-title">AI Recommendations / توصيات ذكية</div>', unsafe_allow_html=True)
        specs = get_specialties()
        spec_names = ["Any / أي تخصص"] + [(r["name_ar"] if lang == "ar" else r["name_en"]) for _, r in specs.iterrows()]
        spec_choice = st.selectbox("Specialty for recommendations", spec_names, key="rec_spec")
        spec_id = None
        if spec_choice != "Any / أي تخصص":
            for _, r in specs.iterrows():
                if (r["name_ar"] if lang == "ar" else r["name_en"]) == spec_choice:
                    spec_id = int(r["id"])
        recs = recommend_lawyers(specialty_id=spec_id, client_lat=user["lat"], client_lon=user["lon"])
        if recs.empty:
            st.info("No recommendations available yet." if lang == "en" else "لا توجد توصيات متاحة بعد.")
        else:
            for _, r in recs.iterrows():
                st.markdown(
                    f"""<div class="lc-card">
                        <b>{r['full_name']}</b> — <span class="lc-badge lc-badge-gold">Score: {r['score']}</span><br/>
                        <span class="lc-muted">{r['reason']}</span><br/>
                        {t('experience_years')}: {int(r['experience_years'])} · {t('price')}: {r['price']} EGP ·
                        {t('rating')}: {r['avg_rating']:.1f}
                    </div>""",
                    unsafe_allow_html=True,
                )
                if st.button(t("view_profile"), key=f"rec_view_{r['lawyer_id']}"):
                    st.session_state["selected_lawyer_id"] = int(r["lawyer_id"])
                    st.session_state["page"] = "lawyer_profile"
                    st.rerun()

    with tabs[1]:
        page_search()

    with tabs[2]:
        st.markdown(f'<div class="lc-section-title">AI Legal Assistant / المساعد القانوني الذكي</div>',
                    unsafe_allow_html=True)
        st.markdown(
            """<div class="lc-disclaimer">
            This assistant gives an informational suggestion only and is <b>not</b> a substitute
            for professional legal advice. / هذا المساعد يقدم اقتراحاً معلوماتياً فقط وليس بديلاً عن
            الاستشارة القانونية المتخصصة.
            </div>""",
            unsafe_allow_html=True,
        )
        problem = st.text_area("Describe your legal problem / صف مشكلتك القانونية", height=120)
        if st.button("Get suggestion / احصل على اقتراح"):
            if not problem.strip():
                st.warning("Please describe your situation." if lang == "en" else "من فضلك اكتب وصف المشكلة.")
            else:
                best, scores = ai_suggest_specialty(problem)
                if not best:
                    st.info("Could not determine a specialty from your description. Try adding more detail, "
                            "or browse all specialties." if lang == "en" else
                            "تعذر تحديد التخصص المناسب من الوصف. حاول إضافة تفاصيل أكثر أو تصفح كل التخصصات.")
                else:
                    st.success(f"Suggested specialty: **{best}**" if lang == "en" else
                               f"التخصص المقترح: **{best}**")
                    st.caption("Keyword match scores: " + ", ".join(f"{k}={v}" for k, v in scores.items()))

    with tabs[3]:
        st.markdown(f'<div class="lc-section-title">{"My Bookings" if lang=="en" else "حجوزاتي"}</div>',
                    unsafe_allow_html=True)
        bookings = get_client_bookings(user["id"])
        if bookings.empty:
            st.info("No bookings yet." if lang == "en" else "لا توجد حجوزات بعد.")
        else:
            status_colors = {
                "pending": "lc-badge-amber", "confirmed": "lc-badge-navy", "completed": "lc-badge-green",
                "cancelled": "lc-badge-red", "rejected": "lc-badge-red",
            }
            for _, b in bookings.iterrows():
                badge_cls = status_colors.get(b["status"], "lc-badge-navy")
                st.markdown(
                    f"""<div class="lc-card">
                        <b>#{b['id']} — {b['lawyer_name']}</b>
                        <span class="lc-badge {badge_cls}">{b['status']}</span><br/>
                        <span class="lc-muted">{b['slot_date']} {b['slot_time']} · {t(b['consultation_type'])} ·
                        {b['price']} EGP</span>
                    </div>""",
                    unsafe_allow_html=True,
                )
                c1, c2 = st.columns(2)
                with c1:
                    if b["status"] in ("pending", "confirmed"):
                        if st.button("Cancel / إلغاء", key=f"cancel_{b['id']}"):
                            ok, err = cancel_booking(int(b["id"]), user["id"])
                            if ok:
                                st.success("Booking cancelled." if lang == "en" else "تم إلغاء الحجز.")
                                st.rerun()
                            else:
                                st.error(err)
                with c2:
                    if b["status"] == "completed" and can_review(user["id"], int(b["id"])):
                        if st.button("Leave review / أضف تقييم", key=f"review_btn_{b['id']}"):
                            st.session_state[f"show_review_{b['id']}"] = True
                if st.session_state.get(f"show_review_{b['id']}"):
                    with st.form(f"review_form_{b['id']}"):
                        rating = st.slider(t("rating"), 1, 5, 5, key=f"rating_{b['id']}")
                        comment = st.text_area("Comment / تعليق", key=f"comment_{b['id']}")
                        if st.form_submit_button("Submit / إرسال"):
                            ok, err = submit_review(int(b["id"]), user["id"], int(b["lawyer_id"]), rating, comment)
                            if ok:
                                st.success("Review submitted!" if lang == "en" else "تم إرسال التقييم!")
                                st.session_state[f"show_review_{b['id']}"] = False
                                st.rerun()
                            else:
                                st.error(err)

    with tabs[4]:
        st.markdown(f'<div class="lc-section-title">{"My Reviews" if lang=="en" else "تقييماتي"}</div>',
                    unsafe_allow_html=True)
        my_reviews = df_query(
            """SELECT r.*, u.full_name AS lawyer_name FROM reviews r
               JOIN lawyers l ON l.id = r.lawyer_id JOIN users u ON u.id = l.user_id
               WHERE r.client_id = ? ORDER BY r.created_at DESC""",
            (user["id"],),
        )
        if my_reviews.empty:
            st.info("You haven't written any reviews yet." if lang == "en" else "لم تكتب أي تقييمات بعد.")
        else:
            for _, r in my_reviews.iterrows():
                st.markdown(
                    f"""<div class="lc-card"><b>{r['lawyer_name']}</b> — {rating_stars(r['rating'])}
                        <div class="lc-muted">{r['created_at'][:10]}</div>
                        <div>{r['comment'] or ''}</div></div>""",
                    unsafe_allow_html=True,
                )

    with tabs[5]:
        page_edit_profile()


def page_edit_profile():
    user = st.session_state["user"]
    lang = st.session_state["lang"]
    st.markdown(f'<div class="lc-section-title">{"My Profile" if lang=="en" else "ملفي الشخصي"}</div>',
                unsafe_allow_html=True)
    with st.form("edit_profile_form"):
        full_name = st.text_input("Full name", value=user["full_name"])
        email = st.text_input("Email", value=user["email"])
        phone = st.text_input("Phone", value=user["phone"] or "")
        city_options = sorted(set(c for c, d, la, lo in EGYPT_LOCATIONS))
        city = st.selectbox("City", city_options, index=city_options.index(user["city"]) if user["city"] in city_options else 0)
        district_options = sorted(set(d for c, d, la, lo in EGYPT_LOCATIONS if c == city))
        district = st.selectbox("District", district_options,
                                 index=district_options.index(user["district"]) if user["district"] in district_options else 0)
        if st.form_submit_button("Save changes / حفظ التغييرات"):
            loc = next(((c, d, la, lo) for c, d, la, lo in EGYPT_LOCATIONS if c == city and d == district), None)
            lat, lon = (loc[2], loc[3]) if loc else (user["lat"], user["lon"])
            with get_conn() as conn:
                try:
                    conn.execute(
                        "UPDATE users SET full_name=?, email=?, phone=?, city=?, district=?, lat=?, lon=? WHERE id=?",
                        (full_name, email, phone, city, district, lat, lon, user["id"]),
                    )
                    st.session_state["user"] = get_user_by_id(user["id"])
                    st.success("Profile updated." if lang == "en" else "تم تحديث الملف الشخصي.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("Email already in use." if lang == "en" else "البريد الإلكتروني مستخدم بالفعل.")


# ======================================================================================
# 11. LAWYER DASHBOARD
# ======================================================================================

def page_lawyer_dashboard():
    user = st.session_state["user"]
    lang = st.session_state["lang"]
    topbar()
    lw = get_lawyer_by_user_id(user["id"])
    if not lw:
        st.error("Lawyer profile not found.")
        return

    if lw["status"] == "pending":
        st.warning("Your profile is pending administrator approval and is not yet visible in public search."
                   if lang == "en" else
                   "ملفك قيد مراجعة الإدارة وغير ظاهر بعد في نتائج البحث العامة.")
    elif lw["status"] == "rejected":
        st.error("Your lawyer application was rejected by the administrator." if lang == "en" else
                 "تم رفض طلب انضمامك كمحامٍ من قبل الإدارة.")

    st.markdown(f"### 👋 {user['full_name']}")

    tabs = st.tabs([
        "Overview / نظرة عامة", "Profile / الملف الشخصي", "Availability / المواعيد المتاحة",
        "Bookings / الحجوزات", "Reviews / التقييمات", "Earnings / الأرباح",
    ])

    with tabs[0]:
        bookings = get_lawyer_bookings(lw["id"])
        reviews = get_lawyer_reviews(lw["id"])
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total bookings" if lang == "en" else "إجمالي الحجوزات", len(bookings))
        c2.metric("Pending" if lang == "en" else "قيد الانتظار", int((bookings["status"] == "pending").sum()) if not bookings.empty else 0)
        c3.metric("Completed" if lang == "en" else "مكتملة", int((bookings["status"] == "completed").sum()) if not bookings.empty else 0)
        avg_r = round(reviews["rating"].mean(), 1) if not reviews.empty else 0
        c4.metric(t("rating"), f"{avg_r} / 5")

        if not bookings.empty:
            status_counts = bookings["status"].value_counts().reset_index()
            status_counts.columns = ["status", "count"]
            fig = px.pie(status_counts, names="status", values="count", title="Bookings by status",
                         color_discrete_sequence=[PRIMARY_NAVY, GOLD, SUCCESS_GREEN, DANGER_RED, WARNING_AMBER])
            st.plotly_chart(fig, use_container_width=True)

    with tabs[1]:
        with st.form("lawyer_profile_form"):
            bio_en = st.text_area("Biography (English)", value=lw["bio_en"] or "")
            bio_ar = st.text_area("نبذة (عربي)", value=lw["bio_ar"] or "")
            qualifications = st.text_input("Qualifications", value=lw["qualifications"] or "")
            experience_years = st.number_input("Years of experience", 0, 60, value=lw["experience_years"])
            price = st.number_input("Consultation price (EGP)", 0.0, value=float(lw["price"]), step=50.0)
            office_address = st.text_input("Office address", value=lw["office_address"] or "")
            photo_emoji = st.selectbox("Profile icon", ["🧑‍⚖️", "👩‍⚖️", "🧑🏽‍⚖️", "👨🏻‍⚖️"],
                                        index=["🧑‍⚖️", "👩‍⚖️", "🧑🏽‍⚖️", "👨🏻‍⚖️"].index(lw["photo_emoji"]) if lw["photo_emoji"] in ["🧑‍⚖️", "👩‍⚖️", "🧑🏽‍⚖️", "👨🏻‍⚖️"] else 0)

            all_specs = get_specialties()
            current_spec_ids = {s["specialty_id"] for s in df_query(
                "SELECT specialty_id FROM lawyer_specialties WHERE lawyer_id=?", (lw["id"],)
            ).to_dict("records")}
            spec_choices = st.multiselect(
                t("specialty"),
                options=list(all_specs["id"]),
                default=list(current_spec_ids),
                format_func=lambda i: all_specs[all_specs["id"] == i].iloc[0]["name_en"],
            )
            plan = st.selectbox("Subscription plan", list(PLAN_PRICES.keys()),
                                 index=list(PLAN_PRICES.keys()).index(lw["plan"]) if lw["plan"] in PLAN_PRICES else 0)

            if st.form_submit_button("Save profile / حفظ الملف"):
                with get_conn() as conn:
                    conn.execute(
                        """UPDATE lawyers SET bio_en=?, bio_ar=?, qualifications=?, experience_years=?,
                           price=?, office_address=?, photo_emoji=?, plan=? WHERE id=?""",
                        (bio_en, bio_ar, qualifications, experience_years, price, office_address,
                         photo_emoji, plan, lw["id"]),
                    )
                    conn.execute("DELETE FROM lawyer_specialties WHERE lawyer_id=?", (lw["id"],))
                    for sid in spec_choices:
                        conn.execute("INSERT OR IGNORE INTO lawyer_specialties (lawyer_id, specialty_id) VALUES (?,?)",
                                     (lw["id"], int(sid)))
                st.success("Profile saved." if lang == "en" else "تم حفظ الملف الشخصي.")
                st.rerun()

    with tabs[2]:
        st.markdown("#### Add new slot / إضافة موعد جديد")
        with st.form("add_slot_form"):
            c1, c2, c3 = st.columns(3)
            with c1:
                slot_date = st.date_input("Date", min_value=date.today(), value=date.today() + timedelta(days=1))
            with c2:
                slot_time = st.selectbox("Time", ["09:00", "10:00", "10:30", "11:00", "12:00",
                                                    "13:00", "14:00", "15:00", "16:00", "17:00", "17:30"])
            with c3:
                ctype = st.selectbox("Type", ["online", "office", "both"])
            if st.form_submit_button("Add slot / إضافة"):
                try:
                    with get_conn() as conn:
                        conn.execute(
                            "INSERT INTO slots (lawyer_id, slot_date, slot_time, consultation_type, is_booked) VALUES (?,?,?,?,0)",
                            (lw["id"], slot_date.isoformat(), slot_time, ctype),
                        )
                    st.success("Slot added." if lang == "en" else "تمت إضافة الموعد.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("This slot already exists." if lang == "en" else "هذا الموعد موجود بالفعل.")

        st.markdown("#### Upcoming availability / المواعيد القادمة")
        slots = df_query(
            "SELECT * FROM slots WHERE lawyer_id=? AND slot_date>=? ORDER BY slot_date, slot_time",
            (lw["id"], date.today().isoformat()),
        )
        if slots.empty:
            st.info("No upcoming slots." if lang == "en" else "لا توجد مواعيد قادمة.")
        else:
            for _, s in slots.iterrows():
                c1, c2 = st.columns([4, 1])
                with c1:
                    status_txt = "Booked" if s["is_booked"] else "Free"
                    st.write(f"{s['slot_date']} — {s['slot_time']} ({s['consultation_type']}) — **{status_txt}**")
                with c2:
                    if not s["is_booked"]:
                        if st.button("Remove", key=f"rm_slot_{s['id']}"):
                            with get_conn() as conn:
                                conn.execute("DELETE FROM slots WHERE id=?", (int(s["id"]),))
                            st.rerun()

    with tabs[3]:
        bookings = get_lawyer_bookings(lw["id"])
        if bookings.empty:
            st.info("No bookings yet." if lang == "en" else "لا توجد حجوزات بعد.")
        else:
            status_colors = {
                "pending": "lc-badge-amber", "confirmed": "lc-badge-navy", "completed": "lc-badge-green",
                "cancelled": "lc-badge-red", "rejected": "lc-badge-red",
            }
            for _, b in bookings.iterrows():
                badge_cls = status_colors.get(b["status"], "lc-badge-navy")
                st.markdown(
                    f"""<div class="lc-card">
                        <b>#{b['id']} — {b['client_name']}</b>
                        <span class="lc-badge {badge_cls}">{b['status']}</span><br/>
                        <span class="lc-muted">{b['slot_date']} {b['slot_time']} · {t(b['consultation_type'])} ·
                        {b['price']} EGP</span>
                    </div>""",
                    unsafe_allow_html=True,
                )
                if b["status"] == "pending":
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("Confirm / تأكيد", key=f"confirm_{b['id']}"):
                            update_booking_status(int(b["id"]), "confirmed", lw["id"])
                            st.rerun()
                    with c2:
                        if st.button("Reject / رفض", key=f"reject_{b['id']}"):
                            update_booking_status(int(b["id"]), "rejected", lw["id"])
                            st.rerun()
                elif b["status"] == "confirmed":
                    if st.button("Mark completed / تحديد كمكتمل", key=f"complete_{b['id']}"):
                        update_booking_status(int(b["id"]), "completed", lw["id"])
                        st.rerun()

    with tabs[4]:
        reviews = get_lawyer_reviews(lw["id"])
        if reviews.empty:
            st.info("No reviews yet." if lang == "en" else "لا توجد تقييمات بعد.")
        else:
            st.metric(t("rating"), f"{reviews['rating'].mean():.1f} / 5 ({len(reviews)})")
            for _, r in reviews.iterrows():
                st.markdown(
                    f"""<div class="lc-card"><b>{r['client_name']}</b> — {rating_stars(r['rating'])}
                        <div class="lc-muted">{r['created_at'][:10]}</div>
                        <div>{r['comment'] or ''}</div></div>""",
                    unsafe_allow_html=True,
                )

    with tabs[5]:
        bookings = get_lawyer_bookings(lw["id"])
        completed = bookings[bookings["status"] == "completed"] if not bookings.empty else bookings
        gross = completed["price"].sum() if not completed.empty else 0.0

        with get_conn() as conn:
            setting = conn.execute("SELECT value FROM admin_settings WHERE key='commission_percent'").fetchone()
        commission_pct = float(setting["value"]) if setting else DEFAULT_COMMISSION_PERCENT
        commission_amount = gross * commission_pct / 100
        net = gross - commission_amount

        c1, c2, c3 = st.columns(3)
        c1.metric("Gross earnings (EGP)" if lang == "en" else "إجمالي الأرباح", f"{gross:,.0f}")
        c2.metric(f"Platform commission ({commission_pct:.1f}%)" if lang == "en" else "عمولة المنصة",
                   f"{commission_amount:,.0f}")
        c3.metric("Net earnings (EGP)" if lang == "en" else "صافي الأرباح", f"{net:,.0f}")

        if not completed.empty:
            completed = completed.copy()
            completed["month"] = completed["slot_date"].str[:7]
            monthly = completed.groupby("month")["price"].sum().reset_index()
            fig = px.bar(monthly, x="month", y="price", title="Monthly earnings" if lang == "en" else "الأرباح الشهرية",
                         color_discrete_sequence=[PRIMARY_NAVY])
            st.plotly_chart(fig, use_container_width=True)


# ======================================================================================
# 12. ADMIN DASHBOARD
# ======================================================================================

def page_admin_dashboard():
    topbar()
    lang = st.session_state["lang"]
    st.markdown("### 🛡️ Administrator Dashboard")

    tabs = st.tabs([
        "Overview", "Lawyer Approvals", "Specialties", "Bookings", "Reviews",
        "Users", "Business Analytics",
    ])

    with tabs[0]:
        users_df = df_query("SELECT * FROM users")
        lawyers_df = df_query("SELECT * FROM lawyers")
        bookings_df = df_query("SELECT * FROM bookings")
        reviews_df = df_query("SELECT * FROM reviews")

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total users", len(users_df))
        c2.metric("Registered lawyers", len(lawyers_df))
        c3.metric("Total bookings", len(bookings_df))
        c4.metric("Total reviews", len(reviews_df))

        c5, c6, c7 = st.columns(3)
        c5.metric("Pending approvals", int((lawyers_df["status"] == "pending").sum()) if not lawyers_df.empty else 0)
        c6.metric("Completed bookings", int((bookings_df["status"] == "completed").sum()) if not bookings_df.empty else 0)
        gross_rev = bookings_df[bookings_df["status"] == "completed"]["price"].sum() if not bookings_df.empty else 0
        c7.metric("Gross revenue processed (EGP)", f"{gross_rev:,.0f}")

        if not bookings_df.empty:
            status_counts = bookings_df["status"].value_counts().reset_index()
            status_counts.columns = ["status", "count"]
            fig = px.bar(status_counts, x="status", y="count", title="Bookings by status",
                         color_discrete_sequence=[PRIMARY_NAVY])
            st.plotly_chart(fig, use_container_width=True)

        if not lawyers_df.empty:
            city_counts = lawyers_df["city"].value_counts().reset_index()
            city_counts.columns = ["city", "count"]
            fig2 = px.pie(city_counts, names="city", values="count", title="Lawyers by city",
                          color_discrete_sequence=px.colors.sequential.Agsunset)
            st.plotly_chart(fig2, use_container_width=True)

    with tabs[1]:
        pending = df_query(
            """SELECT l.*, u.full_name, u.email FROM lawyers l JOIN users u ON u.id=l.user_id
               WHERE l.status='pending'"""
        )
        st.markdown(f"**{len(pending)}** pending applications")
        for _, lw in pending.iterrows():
            st.markdown(
                f"""<div class="lc-card">
                    <b>{lw['full_name']}</b> ({lw['email']})<br/>
                    Experience: {lw['experience_years']} yrs · Price: {lw['price']} EGP ·
                    {lw['city']} - {lw['district']}
                </div>""",
                unsafe_allow_html=True,
            )
            c1, c2 = st.columns(2)
            with c1:
                if st.button("✅ Approve", key=f"approve_{lw['id']}"):
                    with get_conn() as conn:
                        conn.execute("UPDATE lawyers SET status='approved' WHERE id=?", (int(lw["id"]),))
                    st.success("Approved.")
                    st.rerun()
            with c2:
                if st.button("❌ Reject", key=f"reject_lawyer_{lw['id']}"):
                    with get_conn() as conn:
                        conn.execute("UPDATE lawyers SET status='rejected' WHERE id=?", (int(lw["id"]),))
                    st.warning("Rejected.")
                    st.rerun()

        st.markdown("---")
        st.markdown("#### All lawyers")
        all_lawyers = df_query(
            """SELECT l.id, u.full_name, l.status, l.verification_status, l.plan, l.city
               FROM lawyers l JOIN users u ON u.id=l.user_id ORDER BY l.id DESC"""
        )
        st.dataframe(all_lawyers, use_container_width=True, hide_index=True)
        toggle_id = st.number_input("Lawyer ID to toggle verification", min_value=0, step=1, value=0)
        if st.button("Toggle verified / unverified") and toggle_id:
            with get_conn() as conn:
                row = conn.execute("SELECT verification_status FROM lawyers WHERE id=?", (int(toggle_id),)).fetchone()
                if row:
                    new_status = "unverified" if row["verification_status"] == "verified" else "verified"
                    conn.execute("UPDATE lawyers SET verification_status=? WHERE id=?", (new_status, int(toggle_id)))
                    st.success(f"Lawyer #{toggle_id} is now {new_status}.")
                    st.rerun()
                else:
                    st.error("Lawyer not found.")

    with tabs[2]:
        specs = get_specialties()
        st.dataframe(specs, use_container_width=True, hide_index=True)
        st.markdown("#### Add new specialty")
        with st.form("add_specialty_form"):
            c1, c2 = st.columns(2)
            with c1:
                name_en = st.text_input("Name (English)")
                desc_en = st.text_area("Description (English)")
            with c2:
                name_ar = st.text_input("Name (Arabic)")
                desc_ar = st.text_area("Description (Arabic)")
            icon = st.text_input("Icon (emoji)", value="⚖️")
            if st.form_submit_button("Add specialty"):
                if not name_en or not name_ar:
                    st.error("Both English and Arabic names are required.")
                else:
                    try:
                        with get_conn() as conn:
                            conn.execute(
                                "INSERT INTO specialties (name_en, name_ar, desc_en, desc_ar, icon) VALUES (?,?,?,?,?)",
                                (name_en, name_ar, desc_en, desc_ar, icon),
                            )
                        st.success("Specialty added.")
                        st.rerun()
                    except sqlite3.IntegrityError:
                        st.error("A specialty with this English name already exists.")

    with tabs[3]:
        bookings = df_query(
            """SELECT b.id, cu.full_name AS client, lu.full_name AS lawyer, b.status, b.price,
                      s.slot_date, s.slot_time
               FROM bookings b
               JOIN users cu ON cu.id = b.client_id
               JOIN lawyers l ON l.id = b.lawyer_id
               JOIN users lu ON lu.id = l.user_id
               JOIN slots s ON s.id = b.slot_id
               ORDER BY b.id DESC"""
        )
        st.dataframe(bookings, use_container_width=True, hide_index=True)
        bid = st.number_input("Booking ID to force-cancel", min_value=0, step=1, value=0)
        if st.button("Force cancel booking") and bid:
            ok, err = cancel_booking(int(bid), None)
            if ok:
                st.success(f"Booking #{bid} cancelled.")
                st.rerun()
            else:
                st.error(err)

    with tabs[4]:
        reviews = df_query(
            """SELECT r.id, cu.full_name AS client, lu.full_name AS lawyer, r.rating, r.comment, r.created_at
               FROM reviews r
               JOIN users cu ON cu.id = r.client_id
               JOIN lawyers l ON l.id = r.lawyer_id
               JOIN users lu ON lu.id = l.user_id
               ORDER BY r.created_at DESC"""
        )
        st.dataframe(reviews, use_container_width=True, hide_index=True)
        rid = st.number_input("Review ID to remove", min_value=0, step=1, value=0)
        if st.button("Remove review") and rid:
            with get_conn() as conn:
                conn.execute("DELETE FROM reviews WHERE id=?", (int(rid),))
            st.success(f"Review #{rid} removed.")
            st.rerun()

    with tabs[5]:
        users = df_query("SELECT id, username, full_name, email, role, city, district, created_at FROM users ORDER BY id")
        st.dataframe(users, use_container_width=True, hide_index=True)

    with tabs[6]:
        st.markdown("#### Revenue streams simulation")
        with get_conn() as conn:
            setting = conn.execute("SELECT value FROM admin_settings WHERE key='commission_percent'").fetchone()
        commission_pct = float(setting["value"]) if setting else DEFAULT_COMMISSION_PERCENT
        new_commission = st.slider("Booking commission (%)", 0.0, 30.0, commission_pct, step=0.5)
        if st.button("Update commission rate"):
            with get_conn() as conn:
                conn.execute("INSERT OR REPLACE INTO admin_settings (key, value) VALUES ('commission_percent', ?)",
                             (str(new_commission),))
            st.success(f"Commission set to {new_commission}%.")
            st.rerun()

        bookings_df = df_query("SELECT * FROM bookings WHERE status='completed'")
        gross = bookings_df["price"].sum() if not bookings_df.empty else 0
        commission_revenue = gross * commission_pct / 100

        lawyers_df = df_query("SELECT plan FROM lawyers WHERE status='approved'")
        plan_counts = lawyers_df["plan"].value_counts().to_dict() if not lawyers_df.empty else {}
        subscription_revenue = sum(PLAN_PRICES.get(p, 0) * cnt for p, cnt in plan_counts.items())

        c1, c2, c3 = st.columns(3)
        c1.metric("Commission revenue (EGP)", f"{commission_revenue:,.0f}")
        c2.metric("Subscription revenue (EGP/mo)", f"{subscription_revenue:,.0f}")
        c3.metric("Total simulated revenue", f"{commission_revenue + subscription_revenue:,.0f}")

        plan_df = pd.DataFrame({"plan": list(plan_counts.keys()), "count": list(plan_counts.values())})
        if not plan_df.empty:
            fig = px.bar(plan_df, x="plan", y="count", title="Lawyers per subscription plan",
                         color_discrete_sequence=[GOLD])
            st.plotly_chart(fig, use_container_width=True)

        st.caption("All figures are simulated for the university demonstration. No real payment "
                   "processing is implemented.")


# ======================================================================================
# 13. ROUTER / MAIN
# ======================================================================================

def sidebar_nav():
    lang = st.session_state["lang"]
    with st.sidebar:
        st.markdown(f"## ⚖️ {t('app_name')}")
        new_lang = st.radio("Language / اللغة", ["ar", "en"], index=0 if lang == "ar" else 1,
                             format_func=lambda x: "العربية" if x == "ar" else "English", horizontal=True)
        if new_lang != lang:
            st.session_state["lang"] = new_lang
            st.rerun()

        st.markdown("---")
        user = st.session_state.get("user")
        if not user:
            if st.button(t("nav_home")):
                st.session_state["page"] = "landing"; st.rerun()
            if st.button(t("nav_login")):
                st.session_state["page"] = "login"; st.rerun()
            if st.button(t("nav_register")):
                st.session_state["page"] = "register"; st.rerun()
            if st.button(t("search")):
                st.session_state["page"] = "search"; st.rerun()
        else:
            st.markdown(f"**{user['full_name']}**")
            st.caption(f"{user['role'].capitalize()}")
            if st.button(t("nav_dashboard")):
                st.session_state["page"] = "dashboard"; st.rerun()
            if user["role"] == "client":
                if st.button(t("search")):
                    st.session_state["page"] = "search"; st.rerun()
                if st.button(t("compare") + f" ({len(st.session_state['compare_list'])})"):
                    st.session_state["page"] = "compare"; st.rerun()
            st.markdown("---")
            if st.button(t("nav_logout")):
                logout(); st.rerun()

        st.markdown("---")
        st.caption("⚠️ Demonstration platform only / منصة توضيحية فقط. "
                    "LAW CONNECT does not itself provide legal representation.")


def main():
    st.set_page_config(page_title="LAW CONNECT", page_icon="⚖️", layout="wide")
    init_session_state()
    bootstrap()
    inject_css()
    sidebar_nav()

    page = st.session_state["page"]
    user = st.session_state.get("user")

    if page == "dashboard":
        if not user:
            st.session_state["page"] = "login"
            st.rerun()
        if user["role"] == "client":
            page_client_dashboard()
        elif user["role"] == "lawyer":
            page_lawyer_dashboard()
        elif user["role"] == "admin":
            page_admin_dashboard()
    elif page == "login":
        page_login()
    elif page == "register":
        page_register()
    elif page == "search":
        topbar_already = False
        page_search()
    elif page == "lawyer_profile":
        page_lawyer_profile()
    elif page == "compare":
        page_compare()
    elif page == "booking":
        page_booking()
    else:
        page_landing()


if __name__ == "__main__":
    main()
