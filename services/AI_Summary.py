#-------------------------------------
#          library for use
#-------------------------------------
import os
import pandas as pd
from langchain_google_genai import ChatGoogleGenerativeAI

# -----------------------------
#        สรุปข้อมูลตัวเลข 
# -----------------------------
def build_summary(df: pd.DataFrame) -> dict:
    total = len(df)

    status_count = df["สถานะพัสดุ"].value_counts()
    success = status_count.get("ส่งสำเร็จ", 0)
    fail = status_count.get("จัดส่งไม่สำเร็จ", 0)
    in_transit = total - success - fail

    carrier_stats = (
        df.groupby("ขนส่ง")["สถานะพัสดุ"]
        .value_counts()
        .unstack(fill_value=0)
    )

    return {
        "total": total,
        "success": success,
        "fail": fail,
        "in_transit": in_transit,
        "carrier_stats": carrier_stats
    }


# -----------------------------
#     Prompt สำหรับ Gemini
# -----------------------------
def build_prompt(summary: dict) -> str:
    carrier_lines = []
    for carrier, row in summary["carrier_stats"].iterrows():
        carrier_lines.append(
            f"- {carrier}: ส่งสำเร็จ {row.get('ส่งสำเร็จ', 0)} รายการ, "
            f"จัดส่งไม่สำเร็จ {row.get('จัดส่งไม่สำเร็จ', 0)} รายการ"
        )

    carrier_text = "\n".join(carrier_lines)

    return f"""
ข้อมูลต่อไปนี้คือผลการจัดส่งพัสดุจากระบบจริง (ไม่ใช่เอกสาร ไม่ใช่บทสนทนา)

สรุปตัวเลข:
- พัสดุทั้งหมด {summary['total']} รายการ
- ส่งสำเร็จ {summary['success']} รายการ
- กำลังจัดส่ง {summary['in_transit']} รายการ
- จัดส่งไม่สำเร็จ {summary['fail']} รายการ

แยกตามบริษัทขนส่ง:
{carrier_text}

หน้าที่ของคุณ:
สรุปภาพรวมการจัดส่ง พร้อมข้อสังเกตและคำแนะนำในการเลือกบริษัทขนส่ง

เงื่อนไข:
- ตอบเป็นภาษาไทย
- ไม่เกิน 5–6 บรรทัด
- ห้ามถามคำถามกลับ
- ห้ามอธิบายว่าเป็นเอกสารหรือโปรเจกต์
"""


# -----------------------------
#          Gemini API
# -----------------------------
def gemini_run(prompt: str) -> str:
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash-lite",
        temperature=0.2,
        google_api_key=os.getenv("GOOGLE_API_KEY")
    )

    try:
        result = llm.invoke(prompt)
        return result.content.strip()
    except Exception as e:
        return f"AI Error: {e}"
