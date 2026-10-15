#-------------------------------------
#          libary for use
#-------------------------------------
import streamlit as st 
from streamlit_cookies_manager import EncryptedCookieManager 
from dotenv import load_dotenv
import os

#-------------------------------------
# หน้า log in / log out สำหรับผู้ใช้งาน
#-------------------------------------

def login(cookies):
    st.markdown("# Welcome to CATBOX!", text_alignment = "center") 
    col1, col2, col3 = st.columns([10,5,10])
    with col2:
        username = st.text_input("Username")
        password = st.text_input("password", type="password")
        login_bt = st.button("login",width="stretch")
        remem_user = st.checkbox("Remember me")
        
    if login_bt:
        if username == "admin" and password == os.getenv("passzaza"):
            if remem_user:
                cookies["user_id"] = "1"
                cookies.save()
                
            st.session_state["authenticated"] = True
            st.session_state["user_id"] = 1
            st.rerun()
        else:
            st.error("Login failed")

def logout(cookies):
    cookies.pop("user_id", None)
    cookies.save()
    st.session_state["authenticated"] = False
    st.session_state.pop("user_id", None)
    st.rerun()
