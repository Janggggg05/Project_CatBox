#-------------------------------------
#          library for use
#-------------------------------------
import streamlit as st 
import os
import pandas as pd
from pypdf import PdfReader
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
import mysql.connector
from services.db_data import get_db_conn , upsert_parcel
load_dotenv()

#-------------------------------------
#          MySQL connection
#-------------------------------------

def parcel_db(tracking_number):
    conn = get_db_conn()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            tracking_number,
            receiver_name,
            parcel_status,
            last_update,
            carrier_name
        FROM parcels
        WHERE tracking_number = %s
    """, (tracking_number,))

    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result

#-------------------------------------
#        Read file helpers
#-------------------------------------
def read_xlsx(file):
    df = pd.read_excel(file)
    return df.to_string(index=False)

def read_pdf(file):
    reader = PdfReader(file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

def extract_text(file):
    if file.type == "text/plain":
        return file.read().decode("utf-8")

    elif file.type == "application/pdf":
        return read_pdf(file)

    elif file.type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":
        return read_xlsx(file)

    else:
        return None

#-------------------------------------
#          AI Setting
#-------------------------------------

@st.cache_data(show_spinner=False)
def ai_extract_parcels(prompt):
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0,
        google_api_key=os.getenv("GOOGLE_API_KEY")
    )
    result = llm.invoke(prompt)
    return result.content

#-------------------------------------
#          Tracking Page
#-------------------------------------
def tracking_rd():
    st.markdown("## 📦 อัปโหลดไฟล์เลขพัสดุของคุณที่นี่", text_alignment="center")

    file_upload = st.file_uploader(
        "",
        type=["txt", "pdf", "xlsx"]
    )

    if not file_upload:
        return

    with st.spinner("กำลังอ่านไฟล์..."):
        text_data = extract_text(file_upload)

    if not text_data:
        st.error("ขออภัย เรายังไม่รองรับไฟล์ประเภทนี้")
        return


    #-------------------------------------
    #          AI Prompt
    #-------------------------------------
    prompt = f"""
คุณคือระบบแยกข้อมูลพัสดุจากเอกสาร

หน้าที่ของคุณ:
1. ตรวจสอบว่าเอกสารนี้เกี่ยวกับ "พัสดุการจัดส่ง" หรือไม่
2. ถ้าไม่ใช่ ให้ตอบ JSON โดย valid_file = false
3. ถ้าใช่ ให้ดึงข้อมูลพัสดุทั้งหมดออกมา

กติกา:
- ตอบเป็น JSON เท่านั้น
- ห้ามอธิบาย
- ห้ามมีข้อความอื่นนอก JSON
- หากข้อมูลใดไม่ปรากฏชัดเจน ให้ใส่ค่าเป็น "ไม่ระบุ"
- ห้ามเดาหรือแต่งข้อมูลเพิ่มเติม

รูปแบบ JSON:
{{
  "valid_file": boolean,
  "parcels": [
    {{
      "Tracking Number": string,
      "ชื่อผู้รับพัสดุ": string,
      "ที่อยู่": string
    }}
  ]
}}

เอกสาร:
{text_data}
"""
    raw = ai_extract_parcels(prompt).strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    raw = raw.replace("'", '"')

    try:
        data = json.loads(raw)
    except Exception:
        st.warning("ไม่สามารถประมวลผลข้อมูลจาก AI ได้")
        return

    if not data.get("valid_file"):
        st.error("ไฟล์ไม่ถูกต้อง หรือไม่ใช่ข้อมูลพัสดุ")
        return


    #-------------------------------------
    #          DB Lookup
    #-------------------------------------
    rows = []

    for item in data.get("parcels", []):
        tracking = item.get("Tracking Number", "").strip()

        if not tracking:
            continue

        db_data = parcel_db(tracking)

        if db_data:
            rows.append({
                "Tracking Number": db_data["tracking_number"],
                "ชื่อผู้รับพัสดุ": db_data["receiver_name"],
                "สถานะพัสดุ": db_data["parcel_status"],
                "อัปเดตล่าสุด": db_data["last_update"],
                "ขนส่ง": db_data["carrier_name"]
            })
        else:
            rows.append({
                "Tracking Number": tracking,
                "ชื่อผู้รับพัสดุ": item.get("ชื่อผู้รับพัสดุ", "ไม่ระบุ"),
                "สถานะพัสดุ": item.get("สถานะการจัดส่ง", "ไม่ระบุ"),
                "อัปเดตล่าสุด": item.get("อัปเดตล่าสุด", "-"),
                "ขนส่ง": item.get("ขนส่ง", "-")
            })


    if not rows:
        st.warning("ไม่พบเลขพัสดุที่ใช้งานได้")
        return

    df = pd.DataFrame(rows, index=range(1, len(rows) + 1))

    st.success("ประมวลผลสำเร็จ")
    st.dataframe(df, use_container_width=True)

    #-------------------------------------
    #          Save to session
    #-------------------------------------
    if st.button("บันทึกข้อมูล"):
        for _, row in df.iterrows():
            upsert_parcel(row)

        st.session_state["track_df"] = None
        st.session_state["page"] = "Home"
        st.success("บันทึกข้อมูลลงฐานข้อมูลเรียบร้อย")
        st.rerun()

        