import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import json
from dotenv import load_dotenv
import openai
import os
from supabase import create_client, Client
from datetime import date, datetime

# 1. Ładowanie zmiennych z pliku .env
load_dotenv()

url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(url, key)

st.logo("logo_klb.png")
st.set_page_config(layout='wide')
st.title("Dynamika Sprawozdań")

load_dotenv()
openai_client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])

emails_list = [
    "zdankowski.karol@gmail.com",
    'mpretki@fairpackaging.pl',
    'j.kalus@kancelaria-klb.pl',
    'a.wszolek@kancelaria-klb.pl',
]
is_logged_in = st.user.get("is_logged_in")
if is_logged_in == False:
    st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")
    st.stop()

dummy_email = st.user.get("email")
response = supabase.table("users").select("email_google").eq("email_google", dummy_email).execute()
subscription =0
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
        
    df0 = None

    # Zabezpieczenie domyślnej metody i mapowanie tabel
    method = st.session_state.get('bilans_method', 'standardowy bilans')
    table_map = {
        'standardowy bilans': 'bilans_standardowy',
        'mały bilans': 'bilans_maly',
        'mikro bilans': 'bilans_mikro'
    }
    table_name = table_map.get(method, 'bilans_standardowy')

    # --- 1. PRÓBA POBRANIA DANYCH Z BAZY ---
    try:
        res = supabase.table(table_name).select("*").eq("user_id", current_user_id).execute()
        if res.data:
            df0 = pd.DataFrame(res.data)
            df0['rok'] = df0['rok'].astype(int)
            df0['miesiąc'] = df0['miesiąc'].astype(int)
            df0['time'] = pd.to_datetime(df0['rok'].astype(str) + '-' + df0['miesiąc'].astype(str), format='%Y-%m')
            df0 = df0.sort_values('time')
    except Exception as e:
        st.error(f"Błąd bazy: {e}")

    # --- 2. JEŚLI BRAK W BAZIE -> SZUKAJ W SESJI (Fallback z poprzednich wersji) ---
    if df0 is None:
        if 'concatenated_df' in st.session_state:
            df0 = st.session_state.concatenated_df.copy()
            df0['time'] = pd.to_datetime(df0['rok'].astype(str) + '-' + df0['miesiąc'].astype(str), format='%Y-%m')
            df0 = df0.sort_values('time')
        elif 'df_bilans' in st.session_state:
            df0 = st.session_state.df_bilans.copy()
            days_per_period = 30
            df0['time'] = pd.Timestamp.now() - pd.to_timedelta((df0['miesiąc'] - 1) * days_per_period, unit='D')
            df0 = df0.sort_values('time', ascending=False)

    if df0 is None or df0.empty:
        st.warning("Najpierw wczytaj dane z Bilansu")
        return

    # --- 3. WYBÓR OKRESÓW DO ANALIZY ---
    st.write("### Bilans")
    
    # Wyciągamy dostępne okresy do ładnej listy ['2023-12', '2023-11'...]
    unikalne_okresy = df0['time'].dt.strftime('%Y-%m').unique().tolist()
    two_recent_okresy = unikalne_okresy[-2:]
    
    # Multiselect domyślnie wybiera wszystko
    wybrane_okresy = st.multiselect(
        "Zaznacz 2 okresy, które chcesz uwzględnić w analizie:",
        options=unikalne_okresy,
        default=two_recent_okresy,
        max_selections=2
    )
    
    if not wybrane_okresy:
        st.warning("Musisz wybrać co najmniej jeden okres z listy, aby wyświetlić analizę.")
        st.stop()
        
    # Przycinamy główny DataFrame tylko do wybranych przez użytkownika dat
    df0 = df0[df0['time'].dt.strftime('%Y-%m').isin(wybrane_okresy)].copy()
    
    st.divider()

    # Wymuszamy float na wartościach dla pewności
    df0['Value'] = df0['Value'].astype(float)

    # miejsce na tabelke bilansową
    # 1. Sprawdzamy, czy użytkownik wybrał dokładnie 2 okresy do porównania
    if len(wybrane_okresy) == 2:
        # Sortujemy okresy tekstowo, aby upewnić się, który jest aktualniejszy
        okresy_sorted = sorted(wybrane_okresy)  # Np. ['2023-11', '2023-12']
        okres_starszy = okresy_sorted[0]        # Okres B
        okres_nowszy = okresy_sorted[1]         # Okres A
    elif len(wybrane_okresy) == 1:
        okres_nowszy = wybrane_okresy[0]
        okres_starszy = None
        st.info(f"Wybrałeś tylko jeden okres ({okres_nowszy}). Wybierz drugi, aby zobaczyć dynamikę i różnice.")
    else:
        st.warning("Zaznacz okresy w multiselect, aby wygenerować tabelę.")
        st.stop()

    # 2. Przygotowanie struktury unikalnych pozycji bilansowych zachowując oryginalną kolejność z bazy
    # Sortujemy df0 po 'id', aby mieć pewność, że układ pozycji jest identyczny jak w bazie danych
    # 2. Przygotowanie struktury unikalnych pozycji bilansowych
    # Sortujemy po 'id', aby zachować kolejność księgową
    
    df0_sorted_by_id = df0.sort_values('id')
    
    if table_name == 'bilans_standardowy':
        # Tworzymy unikalne pary (Pozycja, Typ a/p)
        unikalne_pary = df0_sorted_by_id[['Longest String', 'a/p']].drop_duplicates().values.tolist()
    else:
        # 1. ZAPEWNIENIE KOLEJNOŚCI: Sortujemy df0 po kolumnie 'id'
        if 'id' in df0.columns:
            df0 = df0.sort_values(by='id').reset_index(drop=True)
            
        # 2. Dynamiczne tworzenie kolumny 'a/p' w df0 z pełnymi nazwami
        ap_column_values = []
        biezacy_typ = 'Aktywa'
        
        for idx, row in df0.iterrows():
            poz_clean = str(row['Longest String']).strip().lower()
            
            # Najpierw przypisujemy obecny typ do wiersza
            ap_column_values.append(biezacy_typ)
            
            # Jeżeli ten wiersz to "Aktywa razem", to KAŻDY KOLEJNY wiersz poniżej będzie Pasywami
            if 'aktywa razem' in poz_clean:
                biezacy_typ = 'Pasywa'
            
        df0['a/p'] = ap_column_values

        # 3. Dynamiczne określanie unikalnych par z zachowaniem kolejności
        unikalne_pary = []
        biezacy_typ = 'Aktywa'
        unikalne_pozycje_oryginalne = df0['Longest String'].unique()
        
        for pozycja in unikalne_pozycje_oryginalne:
            pozycja_clean = str(pozycja).strip().lower()
            
            if pozycja_clean and pozycja_clean not in ['nazwa pozycji', 'wiersz', 'aktywa', 'pasywa']:
                unikalne_pary.append([pozycja, biezacy_typ])
                
            # Jeśli właśnie dodaliśmy do par "Aktywa razem", przełączamy na Pasywa dla kolejnych pozycji
            if 'aktywa razem' in pozycja_clean:
                biezacy_typ = 'Pasywa'
        
    tabela_dane = []

    for pozycja, typ_ap in unikalne_pary:
        if str(pozycja).strip() in ['Nazwa pozycji', 'PASYWA', 'AKTYWA']:
            continue
            
        # Filtrowanie po pełnych nazwach 'Aktywa' / 'Pasywa'
        mask_nowszy = (df0['Longest String'] == pozycja) & (df0['a/p'] == typ_ap) & (df0['time'].dt.strftime('%Y-%m') == okres_nowszy)
        val_nowszy = df0[mask_nowszy]['Value'].values[0] if not df0[mask_nowszy].empty else 0.0
        
        val_starszy = 0.0
        if okres_starszy:
            mask_starszy = (df0['Longest String'] == pozycja) & (df0['a/p'] == typ_ap) & (df0['time'].dt.strftime('%Y-%m') == okres_starszy)
            val_starszy = df0[mask_starszy]['Value'].values[0] if not df0[mask_starszy].empty else 0.0
        
        roznica_kwotowa = val_nowszy - val_starszy
        
        if val_starszy != 0:
            roznica_procentowa = (roznica_kwotowa / abs(val_starszy)) * 100
        else:
            roznica_procentowa = np.nan

        tabela_dane.append({
            "Typ": typ_ap,  # Zwróci pełne słowo 'Aktywa' lub 'Pasywa'
            "Pozycja Bilansowa": pozycja,
            f"Wartość {okres_starszy if okres_starszy else 'Poprzedni'}": val_starszy,
            f"Wartość {okres_nowszy}": val_nowszy,
            "Różnica kwotowa": roznica_kwotowa,
            "Różnica %": roznica_procentowa
        })

    # 3. Konwersja na DataFrame i wyświetlenie tabeli
    df_tabelka_bilans = pd.DataFrame(tabela_dane)
    
    # Formatowanie wyświetlania kolumn w Streamlit
    st.dataframe(
        df_tabelka_bilans,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Typ": st.column_config.TextColumn("Typ", width="small"),
            "Pozycja Bilansowa": st.column_config.TextColumn("Pozycja Bilansowa", width="large"),
            f"Wartość {okres_starszy if okres_starszy else 'Poprzedni'}": st.column_config.NumberColumn(format="%.2f zł"),
            f"Wartość {okres_nowszy}": st.column_config.NumberColumn(format="%.2f zł"),
            "Różnica kwotowa": st.column_config.NumberColumn(format="%.2f zł"),
            "Różnica %": st.column_config.NumberColumn(format="%.2f %%")
        }
    )

    # -------------------------------
    
    #RZIS
    # Zabezpieczenie domyślnej metody i mapowanie tabel
    df = None
    method_1 = st.session_state.get('rw_method', 'Standardowy Porównawczy')
    table_map_1 = {
        'Standardowy Porównawczy': 'rzis_standard_porownawczy',
        'Standardowy Kalkulacyjny': 'rzis_standard_kalkulacyjny',
        'Mały Kalkulacyjny': 'rzis_maly_kalkulacyjny',
        'Mały Porównawczy': 'rzis_maly_porownawczy',
        'Mikro': 'rzis_mikro'
    }
    table_name_1 = table_map_1.get(method_1, 'rzis_standard_porownawczy')

    # --- 1. PRÓBA POBRANIA DANYCH Z BAZY ---
    try:
        res = supabase.table(table_name_1).select("*").eq("user_id", current_user_id).execute()
        if res.data:
            df = pd.DataFrame(res.data)
            df['rok'] = df['rok'].astype(int)
            df['miesiąc'] = df['miesiąc'].astype(int)
            df['time'] = pd.to_datetime(df['rok'].astype(str) + '-' + df['miesiąc'].astype(str), format='%Y-%m')
            df = df.sort_values('time', ascending=False)
    except Exception as e:
        st.error(f"Błąd bazy: {e}")

    # --- 2. JEŚLI BRAK W BAZIE -> SZUKAJ W SESJI (Fallback) ---
    if df is None:
        if 'rw_concatenated_df' in st.session_state:
            df = st.session_state.rw_concatenated_df.copy()
            df['miesiąc'] = df['miesiąc'].astype(int)
            df['time'] = pd.to_datetime(df['rok'].astype(str) + '-' + df['miesiąc'].astype(str), format='%Y-%m')
            df = df.sort_values('time', ascending=False)
        elif 'rw_df' in st.session_state:
            df = st.session_state.rw_df.copy()
            days_per_period = 30
            df['time'] = pd.Timestamp.now() - pd.to_timedelta((df['miesiąc'] - 1) * days_per_period, unit='D')
            df = df.sort_values('time', ascending=False)

    if df is None or df.empty:
        st.warning("Najpierw wczytaj dane z Rachunku Wyników")
        return

    # Wymuszamy float na wartościach dla pewności
    df['Value'] = df['Value'].astype(float)

    # --- 3. WYBÓR OKRESÓW DO ANALIZY ---
    st.write("### RZiS")
    
    # Wyciągamy dostępne okresy
    unikalne_okresy_1 = df['time'].dt.strftime('%Y-%m').sort_values(ascending=False).unique().tolist()
    recent_okresy_1 = unikalne_okresy_1[:2]
    
    wybrane_okresy_1 = st.multiselect(
        "Zaznacz 2 okresy, które chcesz uwzględnić w analizie:",
        options=unikalne_okresy_1,
        default=recent_okresy_1,
        max_selections=2
    )
    
    if not wybrane_okresy_1:
        st.warning("Musisz wybrać co najmniej jeden okres z listy, aby wyświetlić analizę.")
        st.stop()
        
    # Przycinamy DataFrame tylko do wybranych przez użytkownika dat
    df = df[df['time'].dt.strftime('%Y-%m').isin(wybrane_okresy_1)].copy()
    
    st.divider()

    # --- 4. GLOBALNE ZMIENNE DLA WSZYSTKICH METOD ---
    # Pobieramy okresy prosto z kolumny 'time' z bazy danych
    periods = df['time'].dt.strftime('%Y-%m').sort_values(ascending=False).unique().tolist()
    st.session_state.liczba_okresow_rzis = len(periods)

    # Nowa, globalna funkcja do pobierania wartości z formatu bazodanowego
    def get_value(position, period_str):
        mask = (df['Longest String'] == position) & (df['time'].dt.strftime('%Y-%m') == period_str)
        res = df[mask]['Value']
        if not res.empty:
            return float(res.values[0])
        return 0.0

    # 1. Sprawdzamy, czy użytkownik wybrał dokładnie 2 okresy do porównania dla RZiS
    if len(wybrane_okresy_1) == 2:
        okresy_rzis_sorted = sorted(wybrane_okresy_1)  # Np. ['2023-11', '2023-12']
        okres_starszy_rzis = okresy_rzis_sorted[0]      # Okres B
        okres_nowszy_rzis = okresy_rzis_sorted[1]       # Okres A
    elif len(wybrane_okresy_1) == 1:
        okres_nowszy_rzis = wybrane_okresy_1[0]
        okres_starszy_rzis = None
        st.info(f"Wybrałeś tylko jeden okres ({okres_nowszy_rzis}). Wybierz drugi, aby zobaczyć dynamikę RZiS.")
    else:
        st.warning("Zaznacz okresy w multiselect dla RZiS, aby wygenerować tabelę.")
        st.stop()

    # 2. Przygotowanie struktury unikalnych pozycji RZiS z zachowaniem kolejności według 'db_id'
    df_rzis_sorted = df.sort_values('db_id')
    pozycje_rzis = list(dict.fromkeys(df_rzis_sorted['Longest String']))
    
    tabela_rzis_dane = []

    for pozycja in pozycje_rzis:
        # Filtrowanie wierszy nagłówkowych/szablonowych, które nie są właściwymi pozycjami
        if str(pozycja).strip() in ['Nazwa pozycji', 'PRZYCHODY', 'KOSZTY']:
            continue
            
        # Pobieramy wartość dla okresu nowszego (A)
        mask_nowszy = (df['Longest String'] == pozycja) & (df['time'].dt.strftime('%Y-%m') == okres_nowszy_rzis)
        val_nowszy = df[mask_nowszy]['Value'].values[0] if not df[mask_nowszy].empty else 0.0
        
        # Pobieramy wartość dla okresu starszego (B)
        val_starszy = 0.0
        if okres_starszy_rzis:
            mask_starszy = (df['Longest String'] == pozycja) & (df['time'].dt.strftime('%Y-%m') == okres_starszy_rzis)
            val_starszy = df[mask_starszy]['Value'].values[0] if not df[mask_starszy].empty else 0.0
        
        # Obliczanie różnic (Aktualny - Poprzedni)
        roznica_kwotowa = val_nowszy - val_starszy
        
        # Zabezpieczenie przed dzieleniem przez zero
        if val_starszy != 0:
            roznica_procentowa = (roznica_kwotowa / abs(val_starszy)) * 100
        else:
            roznica_procentowa = np.nan

        tabela_rzis_dane.append({
            "Pozycja RZiS": pozycja,
            f"Wartość {okres_starszy_rzis if okres_starszy_rzis else 'Poprzedni'}": val_starszy,
            f"Wartość {okres_nowszy_rzis}": val_nowszy,
            "Różnica kwotowa": roznica_kwotowa,
            "Różnica %": roznica_procentowa
        })

    # 3. Konwersja na DataFrame i wyświetlenie tabeli RZiS
    df_tabelka_rzis = pd.DataFrame(tabela_rzis_dane)
    
    st.dataframe(
        df_tabelka_rzis,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Pozycja RZiS": st.column_config.TextColumn("Pozycja RZiS", width="large"),
            f"Wartość {okres_starszy_rzis if okres_starszy_rzis else 'Poprzedni'}": st.column_config.NumberColumn(format="%.2f zł"),
            f"Wartość {okres_nowszy_rzis}": st.column_config.NumberColumn(format="%.2f zł"),
            "Różnica kwotowa": st.column_config.NumberColumn(format="%.2f zł"),
            "Różnica %": st.column_config.NumberColumn(format="%.2f %%")
        }
    )
    
if __name__ == "__main__":
    main()
