import openai
import streamlit as st
import pandas as pd
import json
import os
from dotenv import load_dotenv
from supabase import create_client, Client
from datetime import date, datetime

# 1. Konfiguracja i połączenie
load_dotenv()
openai_client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])

url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(url, key)

st.set_page_config(layout='wide')
st.logo("logo_klb.png")

is_logged_in = st.user.get("is_logged_in")
if is_logged_in == False:
    st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")
    st.stop()

emails_list = [
    "zdankowski.karol@gmail.com",
    'mpretki@fairpackaging.pl',
    'j.kalus@kancelaria-klb.pl',
    'a.wszolek@kancelaria-klb.pl',
]

dummy_email = st.user.get("email")
response = supabase.table("users").select("email_google").eq("email_google", dummy_email).execute()
subscription = 0
if dummy_email:
    subscription = supabase.table("users").select("subscription_until").eq("email_google", dummy_email).execute()

    if len(response.data) == 0:

        st.error("Nie masz dostępu do tej aplikacji")
        st.stop()

    # 1. Wyciągamy stringa z listy i słownika
    raw_date = subscription.data[0]['subscription_until']

    # 2. Zamieniamy string na obiekt daty (Python sam ogarnie format ISO)
    date_obj = datetime.fromisoformat(raw_date)

    # 3. Formatujemy na ładny polski zapis (Dzień.Miesiąc.Rok)
    formatted_date = date_obj.strftime("%d.%m.%Y")


if date_obj.date() < date.today():
    st.error("Twoja subskrypcja wygasła")
    st.stop()

#user_id dla danego maila
response = supabase.table("users").select("user_id").eq("email_google", dummy_email).execute()

if response.data:
    current_uuid = response.data[0]["user_id"]

def main():
    st.title(":material/insights: Inteligentny Raport Finansowy AI")
    st.markdown("---")

    is_biuro = st.session_state.get("is_biuro", False)
    
    if is_biuro:
        if "active_company_id" not in st.session_state:
            st.warning("⚠️ Zanim zaczniesz analizę, przejdź na Stronę Startową i wybierz firmę z listy!")
            st.stop() # Zatrzymuje renderowanie reszty strony!

        # 2. PRZYPISANIE ID
        current_user_id = st.session_state.active_company_id

        # 3. KOSMETYKA W SIDEBARZE (Tylko informacja, żadnych zapytań do bazy)
        st.sidebar.info(f"🏢 Pracujesz na danych:\n**{st.session_state.get('active_company_name', 'Twoja Firma')}**")
    else:
        current_user_id = current_uuid

    # --- KROK 1: ZAKRES RAPORTU ---
    st.sidebar.header("⚙️ Ustawienia Raportu")
    
    zakres_raportu = st.sidebar.radio(
        "Co chcesz przeanalizować?",
        ["Bilans + Rachunek Wyników", "Tylko Bilans", "Tylko Rachunek Wyników"]
    )

    st.sidebar.markdown("---")
    
    # Inicjalizacja zmiennych
    bilans_var = None
    rzis_var = None

    if zakres_raportu in ["Bilans + Rachunek Wyników", "Tylko Bilans"]:
        bilans_var = st.sidebar.selectbox("Wariant Bilansu:", ["Standardowy bilans", "Mały Bilans", "Mikro Bilans"])
        
    if zakres_raportu in ["Bilans + Rachunek Wyników", "Tylko Rachunek Wyników"]:
        rzis_var = st.sidebar.selectbox("Wariant RZiS:", ["Standardowy Porównawczy", "Standardowy Kalkulacyjny", "Mały Kalkulacyjny", "Mały Porównawczy", "Mikro"])

    # Mapowanie tabel
    table_map_bilans = {
        "Standardowy bilans": "bilans_standardowy",
        "Mały Bilans": "bilans_maly",
        "Mikro Bilans": "bilans_mikro"
    }
    table_map_rzis = {
        "Standardowy Porównawczy": "rzis_standard_porownawczy",
        "Standardowy Kalkulacyjny": "rzis_standard_kalkulacyjny",
        "Mały Kalkulacyjny": "rzis_maly_kalkulacyjny",
        "Mały Porównawczy": "rzis_maly_porownawczy",
        "Mikro": "rzis_mikro"
    }

    # Funkcja do pobierania dostępnych okresów dla danej tabeli
    def get_periods(table_name):
        try:
            res = supabase.table(table_name).select("rok, miesiąc").eq("user_id", current_user_id).execute()
            if res.data:
                df = pd.DataFrame(res.data)
                df['period'] = df['rok'].astype(str) + "-" + df['miesiąc'].astype(int).apply(lambda x: f"{x:02d}")
                return set(df['period'].unique())
        except Exception as e:
            st.sidebar.error(f"Błąd pobierania okresów: {e}")
        return set()

    # Pobieranie okresów na podstawie wybranego zakresu
    periods_bilans = get_periods(table_map_bilans[bilans_var]) if bilans_var else set()
    periods_rzis = get_periods(table_map_rzis[rzis_var]) if rzis_var else set()
    
    # Logika krzyżowania lub wybierania okresów
    if zakres_raportu == "Bilans + Rachunek Wyników":
        available_periods = sorted(list(periods_bilans.intersection(periods_rzis)), reverse=True)
        brak_wspolnych = len(available_periods) == 0
    elif zakres_raportu == "Tylko Bilans":
        available_periods = sorted(list(periods_bilans), reverse=True)
        brak_wspolnych = len(available_periods) == 0
    else: # Tylko RZiS
        available_periods = sorted(list(periods_rzis), reverse=True)
        brak_wspolnych = len(available_periods) == 0

    if brak_wspolnych:
        st.warning(f"⚠️ Nie znaleziono danych dla wybranego zakresu: **{zakres_raportu}**.")
        if zakres_raportu == "Bilans + Rachunek Wyników":
            st.info("Pamiętaj: Aby wygenerować pełny raport, musisz posiadać wczytane dane z tego samego miesiąca i roku ZARÓWNO w module Bilansu, jak i RZiS.")
        return
    with st.expander("📝 Kontekst Biznesowy (Zalecane)"):
        branza = st.text_input("Branża (np. IT, Produkcja, E-commerce):", placeholder="Wpisz branżę...")
        wielkosc = st.selectbox("Wielkość firmy:", ["Mniej niż 10 pracowników", "10 - 50", "51 - 250", "Powyżej 250"])
        etap_rozwoju = st.selectbox("Etap rozwoju:", ["Start-up / Wczesny", "Szybki rozwój / Skalowanie", "Dojrzała stabilna firma", "Restrukturyzacja / Spadek"])
        cel_analizy = st.selectbox("Główny cel raportu:", ["Ogólna ocena kondycji", "Przygotowanie pod kredyt/inwestora", "Szukanie oszczędności i cięcie kosztów", "Planowanie ekspansji"])
        opis_dodatkowy = st.text_area("Dodatkowy opis (np. specyfika modelu biznesowego, problemy):")
        
        # Kompresujemy to do słownika dla AI
        kontekst_biznesowy = {
            "Branża": branza if branza else "Nie określono",
            "Wielkość firmy": wielkosc,
            "Etap rozwoju": etap_rozwoju,
            "Cel raportu": cel_analizy,
            "Dodatkowy opis": opis_dodatkowy if opis_dodatkowy else "Brak dodatkowego kontekstu"
        }
    st.write("### 📅 Wybór okresów do analizy")
    st.info("💡 **Tip:** Wybierz 2 lub więcej okresów, aby sztuczna inteligencja mogła przeanalizować trendy, wzrosty i spadki w czasie.")
    
    selected_periods = st.multiselect(
        "Zaznacz okresy (chronologicznie lub dowolnie):",
        options=available_periods,
        default=[available_periods[0]] # Domyślnie zaznacza najnowszy
    )

    if not selected_periods:
        st.warning("Musisz wybrać co najmniej jeden okres z listy, aby wygenerować raport.")
        st.stop()

    # Sortujemy wybrane okresy chronologicznie dla ładnego układu JSON
    selected_periods = sorted(selected_periods)

    # --- KROK 2: POBIERANIE DANYCH DLA WYBRANYCH OKRESÓW ---
    
    def fetch_data(table, r, m):
        res = supabase.table(table).select("*").eq("user_id", current_user_id).eq("rok", int(r)).eq("miesiąc", int(m)).execute()
        return pd.DataFrame(res.data) if res.data else None

    bilans_context = []
    rzis_context = []

    with st.spinner("Pobieranie i kompresja danych z bazy..."):
        for sp in selected_periods:
            r, m = sp.split("-")
            
            if bilans_var:
                df_b = fetch_data(table_map_bilans[bilans_var], r, m)
                if df_b is not None and not df_b.empty:
                    bilans_context.append({
                        "okres": sp,
                        "wartosci": df_b[['Longest String', 'Value']].to_dict('records')
                    })

            if rzis_var:
                df_r = fetch_data(table_map_rzis[rzis_var], r, m)
                if df_r is not None and not df_r.empty:
                    rzis_context.append({
                        "okres": sp,
                        "wartosci": df_r[['Longest String', 'Value']].to_dict('records')
                    })

    st.divider()

    # --- KROK 3: GENEROWANIE RAPORTU AI ---
    
    # Dynamiczne budowanie polecenia (Promptu) w zależności od tego, czy są to trendy czy jeden okres
    tryb_analizy = "Analiza trendów i zmian w czasie (wielookresowa)" if len(selected_periods) > 1 else "Analiza punktowa (jeden okres)"
    
    prompt_bazowy = f"""
    Jesteś doświadczonym Dyrektorem Finansowym (CFO) i doradcą biznesowym. 
    Twoim zadaniem jest sporządzenie profesjonalnego, krytycznego i konkretnego raportu na podstawie dostarczonych danych finansowych.
    Raport musi być napisany w języku polskim, w formacie Markdown.

    DANE WEJŚCIOWE:
    Zakres raportu: {zakres_raportu}
    Wybrane okresy: {', '.join(selected_periods)}
    Tryb analizy: {tryb_analizy}
    
    KONTEKST BIZNESOWY FIRMY (Bardzo Ważne):
    {json.dumps(kontekst_biznesowy, ensure_ascii=False, indent=2)}
    
    (Pamiętaj, aby dostosować ton i rekomendacje do powyższego kontekstu. Inaczej oceniaj wskaźniki płynności dla startupu z branży IT, a inaczej dla dojrzałej firmy produkcyjnej ubiegającej się o kredyt).
    
    """
    
    if bilans_var:
        prompt_bazowy += f"Kontekst Bilans (Metoda: {bilans_var}): {json.dumps(bilans_context, ensure_ascii=False)}\n"
    if rzis_var:
        prompt_bazowy += f"Kontekst RZiS (Metoda: {rzis_var}): {json.dumps(rzis_context, ensure_ascii=False)}\n"

    # Wskazówki dla AI w zależności od wybranego zakresu
    wymagania = """
    WYMAGANIA DOTYCZĄCE STRUKTURY RAPORTU:
    1. **Podsumowanie Wykonawcze (Executive Summary)** - 3 najważniejsze, twarde wnioski oparte na liczbach.
    """
    
    if bilans_var:
        wymagania += "2. **Analiza Płynności i Stabilności** - oceń zadłużenie, majątek obrotowy i płynność bazując na Bilansie.\n"
    if rzis_var:
        wymagania += "3. **Analiza Rentowności i Kosztów** - oceń marże, zyskowność i strukturę kosztów bazując na RZiS.\n"
        
    wymagania += """
    4. **Analiza Trendów (Tylko jeśli podano więcej niż 1 okres)** - Zidentyfikuj co rośnie, a co maleje. Wskaż niepokojące dynamiki (np. koszty rosną szybciej niż przychody). Jeśli podano tylko 1 okres, pomiń ten punkt.
    5. **Czerwone Flagi (Ryzyka)** - wymień zjawiska zagrażające stabilności firmy.
    6. **Rekomendacje Strategiczne** - co zarząd musi zrobić w najbliższym kwartale (konkrety, a nie ogólniki).

    STYL: Bądź bezpośredni, unikaj lania wody. Jeśli wskaźniki są złe, napisz to wprost. Używaj wypunktowań dla czytelności.
    """

    final_prompt = prompt_bazowy + wymagania

    if st.button('🚀 Wygeneruj Raport AI', type="primary"):
        with st.spinner("Sztuczna Inteligencja analizuje Twoje dane (to może potrwać do 30 sekund)..."):
            try:
                response = openai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": "Jesteś wybitnym analitykiem finansowym i CFO."},
                        {"role": "user", "content": final_prompt}
                    ],
                    temperature=0.3 # Niższa temperatura dla bardziej analitycznych, rzeczowych odpowiedzi
                )
                st.session_state.generated_raport = response.choices[0].message.content
            except Exception as e:
                st.error(f"Błąd komunikacji z OpenAI: {str(e)}")

    if 'generated_raport' in st.session_state:
        st.markdown(st.session_state.generated_raport)
        

if __name__ == "__main__":
    main()