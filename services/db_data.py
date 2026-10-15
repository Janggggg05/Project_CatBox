#-------------------------------------
#          library for use
#-------------------------------------

import mysql.connector
import pandas as pd
import os

def get_db_conn():
    return mysql.connector.connect(
        host="127.0.0.1",
        port=3306,
        user="root",
        password=os.getenv("SQL_KEY"),
        database="catbox_post"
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
    
def upsert_parcel(parcel):
    conn = mysql.connector.connect(
        host="127.0.0.1",
        port=3306,
        user="root",
        password=os.getenv("SQL_KEY"),
        database="catbox_post"
    )
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO parcels 
        (tracking_number, receiver_name, parcel_status, last_update, carrier_name)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            receiver_name = VALUES(receiver_name),
            parcel_status = VALUES(parcel_status),
            last_update = VALUES(last_update),
            carrier_name = VALUES(carrier_name)
    """, (
        parcel["Tracking Number"],
        parcel["ชื่อผู้รับพัสดุ"],
        parcel["สถานะพัสดุ"],
        parcel["อัปเดตล่าสุด"],
        parcel["ขนส่ง"]
    ))

    conn.commit()
    cursor.close()
    conn.close()

