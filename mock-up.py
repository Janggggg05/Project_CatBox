#-------------------------------------
#          library for use
#-------------------------------------

import mysql.connector
import random
import string
import time
from datetime import datetime
import os
from dotenv import load_dotenv
load_dotenv()

# -----------------------------
#       MySQL connection
# -----------------------------
db = mysql.connector.connect(
    host="127.0.0.1",
    port=3306,
    user="root",
    password=os.getenv("SQL_KEY"),
    database="catbox_post"
)
cursor = db.cursor()

# -----------------------------
#     Helper functions
# -----------------------------
def generate_tracking():
    prefix = random.choice(["TH", "RX", "EMS"])
    number = ''.join(random.choices(string.digits, k=10))
    return f"{prefix}{number}"

statuses = [
    "รับพัสดุแล้ว",
    "กำลังคัดแยก",
    "ระหว่างขนส่ง",
    "ถึงศูนย์ปลายทาง",
    "กำลังนำจ่าย",
    "ส่งสำเร็จ"
]

FAIL_STATUS = "จัดส่งไม่สำเร็จ"

def next_status(current):
    if current not in statuses:
        return statuses[0]

    idx = statuses.index(current)
    return statuses[min(idx + 1, len(statuses) - 1)]

# -----------------------------
#      Seed data (run once)
# -----------------------------
cursor.execute("SELECT COUNT(*) FROM parcels")
count = cursor.fetchone()[0]

if count == 0:
    for i in range(120):
        cursor.execute("""
            INSERT INTO parcels
            (tracking_number, receiver_name, parcel_status, last_update, carrier_name)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            generate_tracking(),
            f"Customer_{i+1}",
            "รับพัสดุแล้ว",
            datetime.now(),
            random.choice(["Kerry", "J&T", "ไปรษณีย์ไทย"])
        ))
    db.commit()
    print("Seeded 120 parcels")
else:
    print(f"Found {count} existing parcels")

# -----------------------------
#        Update loop
# -----------------------------
while True:
    cursor.execute("""
        SELECT tracking_number, parcel_status
        FROM parcels
        WHERE parcel_status NOT IN (%s, %s)
    """, ("ส่งสำเร็จ", FAIL_STATUS))

    parcels = cursor.fetchall()
    updated = 0

    for tracking, status in parcels:
        if random.random() > 0.6:
            continue
        if status in ["ถึงศูนย์ปลายทาง", "กำลังนำจ่าย"]:
            if random.random() < 0.15:  # 15% fail
                new_status = FAIL_STATUS
            else:
                new_status = next_status(status)
        else:
            new_status = next_status(status)

        cursor.execute("""
            UPDATE parcels
            SET parcel_status = %s,
                last_update = %s
            WHERE tracking_number = %s
        """, (new_status, datetime.now(), tracking))

        updated += 1

    db.commit()
    print(f"Updated {updated} parcels at {datetime.now()}")

    time.sleep(100) 
