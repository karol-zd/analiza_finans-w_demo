import streamlit as st
import os
from dotenv import load_dotenv
from openai import OpenAI
import requests

st.set_page_config(layout="wide")
st.logo("logo_klb.png")
st.title("Analiza Finansów 🕵🏼")

if not st.experimental_user.get("is_logged_in"):
    if st.button("Zaloguj się"):
        st.login("google")

is_logged_in = st.experimental_user.get("is_logged_in")

def is_valid_image(url):
    try:
        response = requests.get(url, timeout=3)
        return response.status_code == 200 and 'image' in response.headers['Content-Type']
    except:
        return False

if is_logged_in == True and st.experimental_user.get("email_verified"):
    user_picture = st.experimental_user.picture
    fallback_image = "kb_logo_tsp.png" 

    # Choose avatar based on availability
    avatar = user_picture if is_valid_image(user_picture) else fallback_image

    st.image(avatar, width=50)
    st.text(f"Cześć, {st.experimental_user.name}")
    with st.sidebar:
        if st.button("Wyloguj się"):
            st.logout()

emails_list = [
    "zdankowski.karol@gmail.com",
    'mpretki@fairpackaging.pl',
    'j.kalus@kancelaria-klb.pl',
    'a.wszolek@kancelaria-klb.pl',
]
if is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") in emails_list:

    #OpenAi config
    load_dotenv()

    openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


    st.sidebar.info("Wybierz stronę powyżej.")

    st.write('')
    st.write('')

    st.markdown(
        """
        ##### Witamy w aplikacji do Analizy Finansów!

        

        **Wskazówka**: Użyj menu po lewej stronie, aby przechodzić pomiędzy różnymi etapami:
        1. Wczytanie danych z bilansu  
        2. Wczytanie danych z rachunku wyników 
        3. Analiza Bilansu 
        4. Analiza Rachunku wyników  
        5. Raport AI
        6. Kontakt z Ekspertem

        """
    )

    st.write('')
    st.write('')
    st.write('')
    st.write('')

    st.markdown(
        """
        ---
        **Autor:** *CFO Management KLB sp. z o.o.*  
        **Wersja Beta:** 0.8 
        """
    )
elif is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") not in emails_list:
        st.warning("Twoje konto nie ma dostępu do tej aplikacji :/")
else:
     st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")