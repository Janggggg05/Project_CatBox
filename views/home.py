#-------------------------------------
#          libary for use
#-------------------------------------
import streamlit as st 
import pandas as pd
from io import BytesIO
from services.AI_Summary import build_summary,build_prompt,gemini_run
from services.db_data import load_parcels_from_db, clear_parcels


#-------------------------------------
#      แสดงสถานะยอดพัสดุทั้งหมด
#-------------------------------------

def homepage_rd():

    if "track_df" not in st.session_state:
        st.session_state["track_df"] = None

    if "view_cleared" not in st.session_state:
        st.session_state["view_cleared"] = False

    if st.session_state["track_df"] is None:
        df = load_parcels_from_db()
        st.session_state["track_df"] = df
        st.session_state["view_cleared"] = False
    else:
        df = st.session_state["track_df"]

    if df.empty:
        st.info("ยังไม่มีข้อมูลพัสดุ")
        return

    track_c = len(df)

    status_count = df["สถานะพัสดุ"].value_counts()

    track_complete = status_count.get("ส่งสำเร็จ", 0)
    track_fail = status_count.get("จัดส่งไม่สำเร็จ", 0)
    track_in = track_c - track_complete - track_fail

#-------------------------------------
#              UX/UI
#-------------------------------------
    st.markdown("## ยอดพัสดุทั้งหมดของคุณ",text_alignment="center")
    st.space("small")
    
    col1,col2,col3,col4 = st.columns(4)
    
    with col1:
        st.markdown("พัสดุทั้งหมด", text_alignment="center")
        st.markdown(f"# {track_c}", text_alignment="center")

    with col2:
        st.markdown("กำลังจัดส่ง", text_alignment="center")
        st.markdown(f"# {track_in}", text_alignment="center")

    with col3:
        st.markdown("จัดส่งสำเร็จ", text_alignment="center")
        st.markdown(f"# {track_complete}", text_alignment="center")

    with col4:
        st.markdown("จัดส่งไม่สำเร็จ", text_alignment="center")
        st.markdown(f"# {track_fail}", text_alignment="center")

    st.divider()
    st.markdown("## 📦 รายการพัสดุทั้งหมด")
    
    col5,col6,col7 = st.columns([5,3,3])
    show_df = df
    
    with col5:
        
        keyword = st.text_input("กรอกข้อมูลที่ท่านต้องการค้นหา:")
    
        if keyword:
            keyword = keyword.lower()

            show_df = df[
                df["Tracking Number"].astype(str).str.lower().str.contains(keyword)
                |
                df["ชื่อผู้รับพัสดุ"].astype(str).str.lower().str.contains(keyword)
                |
                df["สถานะพัสดุ"].astype(str).str.lower().str.contains(keyword)
                |
                df["ขนส่ง"].astype(str).str.lower().str.contains(keyword)
            ]

    st.dataframe(show_df, width="stretch")
    st.space("medium")
    col8,col9 = st.columns(2)
    
#-------------------------------------
#           กราฟสถานะพัสดุ
#-------------------------------------

    with col8:
        st.markdown("### 📊 สถานะการจัดส่ง")

        # รวมทุกสถานะที่ยังไม่จบเป็น "กำลังจัดส่ง" ให้ตรงกับตัวเลขด้านบน
        # (เดิมกราฟแสดงแค่สำเร็จ/ไม่สำเร็จ พัสดุที่กำลังส่งหายไปจากกราฟ)
        chart_df = pd.DataFrame({
            "สถานะ": ["กำลังจัดส่ง", "ส่งสำเร็จ", "จัดส่งไม่สำเร็จ"],
            "จำนวนพัสดุ": [track_in, track_complete, track_fail]
        }).set_index("สถานะ")

        st.bar_chart(chart_df)

    with col9:
        st.markdown("### 📊 สถานะการจัดส่งแยกตามขนส่ง")

        carrier_status = (
            df.groupby("ขนส่ง")["สถานะพัสดุ"]
            .value_counts()
            .unstack(fill_value=0)
            .reindex(columns=["ส่งสำเร็จ", "จัดส่งไม่สำเร็จ"], fill_value=0)
        )

        st.bar_chart(carrier_status)

#-------------------------------------
#         แจ้งเตือนพัสดุมีปัญหา
#-------------------------------------
    st.divider()
    st.markdown("### 🚨 พัสดุที่มีปัญหา")

    problem_df = df[df["สถานะพัสดุ"] == "จัดส่งไม่สำเร็จ"]

    if problem_df.empty:
        st.success("🎉 ไม่พบพัสดุที่มีปัญหา")
    else:
        st.warning(f"พบ {len(problem_df)} รายการ")
        st.dataframe(
            problem_df[[
                "Tracking Number",
                "ชื่อผู้รับพัสดุ",
                "ขนส่ง"
            ]],
            width="stretch"
        )
    st.space("small")
    st.divider()
    col10, col11 ,col12 = st.columns(3)

    with col10:
        ai_bt = st.button("🤖 สรุปภาพรวมโดย AI")

#-------------------------------------
#      ปุ่มดาวน์โหลด / ปุ่มลบข้อมูล
#-------------------------------------

    with col11:
        buffer = BytesIO()
        show_df.to_excel(buffer, index=False, engine="openpyxl")
        buffer.seek(0)

        st.download_button(
            label="📥 ดาวน์โหลดข้อมูล (Excel)",
            data=buffer,
            file_name="parcel_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    with col12:
        # ปุ่มนี้ลบข้อมูลใน Database จริง (ไม่ใช่แค่ล้าง Session) จึงต้องยืนยันก่อน
        confirm_delete = st.checkbox("ยืนยันการลบข้อมูลทั้งหมดในฐานข้อมูล")
        delete = st.button("🧹 ล้างข้อมูล", disabled=not confirm_delete)
        if delete:
            clear_parcels()         
            st.session_state["track_df"] = None
            st.session_state["view_cleared"] = True
            st.rerun()


    if ai_bt:
        with st.spinner("AI กำลังสรุปภาพรวม..."):
            summary = build_summary(df)
            prompt = build_prompt(summary)
            insight = gemini_run(prompt)
        st.markdown("### 🧠 AI Insight")
        st.write(insight)
