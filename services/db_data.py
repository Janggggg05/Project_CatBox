#-------------------------------------
#          library for use
#-------------------------------------

import mysql.connector
import pandas as pd
import os

def get_db_conn():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("SQL_KEY"),
        database=os.getenv("DB_NAME", "catbox_post")
    )

def load_parcels_from_db():
    conn = get_db_conn()
    query = """
        SELECT
            tracking_number AS 'Tracking Number',
            receiver_name AS 'ชื่อผู้รับพัสดุ',
            parcel_status AS 'สถานะพัสดุ',
            last_update AS 'อัปเดตล่าสุด',
            carrier_name AS 'ขนส่ง'
        FROM parcels
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df


def clear_parcels():
    conn = get_db_conn()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM parcels")
    conn.commit()
    cursor.close()
    conn.close()
    
UPSERT_SQL = """
    INSERT INTO parcels
    (tracking_number, receiver_name, parcel_status, last_update, carrier_name)
    VALUES (%s, %s, %s, %s, %s)
    ON DUPLICATE KEY UPDATE
        receiver_name = VALUES(receiver_name),
        parcel_status = VALUES(parcel_status),
        last_update = VALUES(last_update),
        carrier_name = VALUES(carrier_name)
"""


def _parcel_values(parcel):
    # last_update อาจเป็น "-" (ไม่มีข้อมูล) ซึ่ง MySQL แปลงเป็น DATETIME ไม่ได้
    last_update = parcel["อัปเดตล่าสุด"]
    if last_update in ("-", "ไม่ระบุ", ""):
        last_update = None

    return (
        parcel["Tracking Number"],
        parcel["ชื่อผู้รับพัสดุ"],
        parcel["สถานะพัสดุ"],
        last_update,
        parcel["ขนส่ง"]
    )


def upsert_parcels(parcels):
    """บันทึกหลายรายการด้วย connection เดียว แทนการเปิด-ปิดทีละแถว"""
    conn = get_db_conn()
    cursor = conn.cursor()
    cursor.executemany(UPSERT_SQL, [_parcel_values(p) for p in parcels])
    conn.commit()
    cursor.close()
    conn.close()


def upsert_parcel(parcel):
    upsert_parcels([parcel])

