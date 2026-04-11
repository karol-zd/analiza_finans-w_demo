import streamlit as st
import os
from dotenv import load_dotenv
from openai import OpenAI
import requests
from supabase import create_client, Client
import os
from datetime import datetime, date

st.set_page_config(layout="wide")
st.logo("logo_klb.png")
st.title("Analiza Finansów 🕵🏼")

load_dotenv()

url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(url, key)

if not st.user.get("is_logged_in"):
    if st.button("Zaloguj się"):
        st.login("google")

is_logged_in = st.user.get("is_logged_in")

def is_valid_image(url):
    try:
        response = requests.get(url, timeout=3)
        return response.status_code == 200 and 'image' in response.headers['Content-Type']
    except:
        return False

if is_logged_in == True and st.user.get("email_verified"):
    user_picture = st.user.picture
    fallback_image = "kb_logo_tsp.png" 

    
    avatar = user_picture if is_valid_image(user_picture) else fallback_image

    st.image(avatar, width=50)
    st.text(f"Cześć, {st.user.name}")
    with st.sidebar:
        if st.button("Wyloguj się"):
            st.logout()

emails_list = [
    "zdankowski.karol@gmail.com",
    'mpretki@fairpackaging.pl',
    'j.kalus@kancelaria-klb.pl',
    'a.wszolek@kancelaria-klb.pl',
    'rafal.rakoczy@youngmedia.pl',
]

dummy_email = st.user.get("email")
response = supabase.table("users").select("email_google").eq("email_google", dummy_email).execute()
subscription = 0
if dummy_email:
    subscription = supabase.table("users").select("subscription_until").eq("email_google", dummy_email).execute()

    try:
        # 1. Wyciągamy stringa z listy i słownika
        raw_date = subscription.data[0]['subscription_until']
    except:
        st.error("To konto google nie ma dostępu do tej aplikacji")
        st.stop()
        
    # 2. Zamieniamy string na obiekt daty (Python sam ogarnie format ISO)
    date_obj = datetime.fromisoformat(raw_date)

    # 3. Formatujemy na ładny polski zapis (Dzień.Miesiąc.Rok)
    formatted_date = date_obj.strftime("%d.%m.%Y")

if dummy_email and len(response.data) == 0:

    st.error("To konto google nie ma dostępu do tej aplikacji")
    st.stop()

if dummy_email and date_obj.date() < date.today():
    st.error(f"Subskrypcja wygasła dnia: {formatted_date}")
    st.stop()


if dummy_email and date_obj.date() >= date.today():
    st.info(f"Subskrypcja aktywna do: {formatted_date}")

if is_logged_in == True and st.user.get("email_verified") and dummy_email and len(response.data) == 0:

    #OpenAi config
    load_dotenv()

    openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

# Pobieramy user_id oraz flagę biura rachunkowego
response = supabase.table("users").select("user_id, biuro_rachunkowe").eq("email_google", dummy_email).execute()

if response.data:
    current_uuid = response.data[0]["user_id"]
    # get() używamy bezpiecznie, w razie gdyby kolumna miała null
    is_biuro = response.data[0].get("biuro_rachunkowe", False)

if is_biuro:
    st.markdown("#### 🏢 Panel Biura Rachunkowego")
    st.write("Wybierz klienta, na którym chcesz teraz pracować.")
    
    # Pobierasz z bazy TYLKO RAZ
    companies_res = supabase.table("companies").select("company_id, company_name").eq("owner_user_id", current_uuid).execute()
    
    comp_dict = {c['company_name']: c['company_id'] for c in companies_res.data}
    
    selected_name = st.selectbox("Wybierz firmę:", options=list(comp_dict.keys()))
    
    # Zapisujesz wybór do globalnej pamięci Streamlit
    st.session_state.active_company_id = comp_dict[selected_name]
    st.session_state.active_company_name = selected_name
    st.session_state.is_biuro = is_biuro
    
    st.success(f"Aktywna firma to teraz: **{selected_name}**. Możesz przejść do zakładek z analizami z menu po lewej.")

else:
    # Zwykły user
    st.session_state.active_company_id = current_uuid
    st.markdown("## Witaj w aplikacji finansowej!")
    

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