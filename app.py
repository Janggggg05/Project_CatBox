#-------------------------------------
#          libary for use
#-------------------------------------
import os
import streamlit as st 
from dotenv import load_dotenv
from streamlit_option_menu import option_menu
from streamlit_cookies_manager import EncryptedCookieManager 
load_dotenv()

#---------------------------
#       ตกแต่ง Homepage 
#---------------------------

st.set_page_config(
    page_title="𝐂𝐚𝐭𝐁𝐨𝐱",
    page_icon="C:/WorkandProject/NPL/Project_NLP/CatBoxLogo.png",
    layout="wide"
) 

#-------------------------------------
#    ตั้งค่า Cookie เดี๋ยวเว็บหาย
#-------------------------------------
import auth
from auth import login,logout

cookies = EncryptedCookieManager(
    prefix="catbox_", 
    password=os.getenv("CATBOX_COOKIE_KEY"))

if not cookies.ready():
    st.stop()

if "authenticated" not in st.session_state:
    user_id = cookies.get("user_id")
    if user_id:
        st.session_state["authenticated"] = True
        st.session_state["user_id"] = int(user_id)
    else:
        st.session_state["authenticated"] = False

if not st.session_state["authenticated"]:
    login(cookies)
    st.stop()
    
#-------------------------------------
#          ตั้งค่า Menu bar
#-------------------------------------

def sidebar_bt():
    with st.sidebar:
        selected = option_menu(
            "Menu", 
            ["Home", 'Tracking', 'Log out'], 
            icons=['house', 'arrow-bar-down','box-arrow-right'], 
            menu_icon="box-seam", 
            default_index=0)
    return selected

#-------------------------------------
#         ส่วนการทำงานของแอพ
#-------------------------------------

page = sidebar_bt()

if page == "Log out":
    logout(cookies)

elif page == "Tracking":
    from views.tracking import tracking_rd
    tracking_rd()
    
elif page == "Home":
    from views.home import homepage_rd
    homepage_rd()
