import streamlit as st
import os
from dotenv import load_dotenv
from openai import OpenAI

import auth  # import modułu autoryzacji

# Sprawdzenie, czy użytkownik wpisał poprawne hasło
auth.check_password()



st.logo("logo_klb.png")




#OpenAi config
load_dotenv()

openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])


# Configure main page
st.set_page_config(
    page_title="Finance Analyzer",
    page_icon="🕵🏼",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("Analiza Finansów 🕵🏼")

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
    5. Rachunek + Bilans  

    """
)

st.write('')
st.write('')
st.write('')
st.write('')

st.markdown(
    """
    ---
    **Autor:** *KLB CFO Management sp. z o.o.*  
    **Wersja:** 1.0  
    """
)
