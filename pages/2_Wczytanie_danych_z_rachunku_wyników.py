import os
import streamlit as st
import pandas as pd
from utils import dataframe_manipulation, transform_rw, process_balance_sheet
import re
from supabase import create_client, Client
from dotenv import load_dotenv
from datetime import date,datetime
import math


# Konfiguracja Supabase
load_dotenv()
url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(url, key)

st.set_page_config(layout="wide")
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
    # --- 1. OBSŁUGA KOMUNIKATÓW (Musi być na samym początku) ---
    if "flash_messages" in st.session_state:
        for msg in st.session_state.flash_messages:
            if msg['type'] == 'success': st.success(msg['text'])
            if msg['type'] == 'warning': st.warning(msg['text'])
            if msg['type'] == 'info': st.info(msg['text'])
        del st.session_state.flash_messages

    st.title("Wczytanie danych z Rachunku Wyników")
    st.session_state.error_rw = 0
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

    # --- ROZWIĄZANIE "OPÓŹNIENIA O 1 KLIK" I "ZAPOMINANIA" ---
    # 1. Przechwytujemy zmianę z widgetu NA SAMEJ GÓRZE, zanim poleci zapytanie do bazy
    if "rw_method_widget" in st.session_state:
        st.session_state['rw_method'] = st.session_state["rw_method_widget"]

    # 2. Odczytujemy aktualną (najświeższą) metodę
    metoda_aktualna = st.session_state.get('rw_method', "Standardowy Porównawczy")

    # 3. Jeśli dopiero weszliśmy na stronę, ustawiamy widget na zapamiętaną wartość,
    # żeby po powrocie z innej zakładki radio button pamiętał, co kliknęliśmy
    if "rw_method_widget" not in st.session_state:
        st.session_state["rw_method_widget"] = metoda_aktualna

    # --- 2. MAPOWANIE TABEL ---
    mapa_tabel = {
        'Standardowy Porównawczy': 'rzis_standard_porownawczy',
        'Standardowy Kalkulacyjny': 'rzis_standard_kalkulacyjny',
        'Mały Kalkulacyjny': 'rzis_maly_kalkulacyjny',
        'Mały Porównawczy': 'rzis_maly_porownawczy',
        'Mikro': 'rzis_mikro'
    }
    tabela_do_odczytu = mapa_tabel.get(metoda_aktualna, 'rzis_standard_porownawczy')

    # --- 3. POBIERANIE I WYŚWIETLANIE HISTORII OKRESÓW Z BAZY ---
    try:
        res = supabase.table(tabela_do_odczytu).select("rok, miesiąc").eq("user_id", current_user_id).execute()
        istniejace_okresy = {(int(row['rok']), int(row['miesiąc'])) for row in res.data} if res.data else set()
    except Exception as e:
        istniejace_okresy = set()
        st.error(f"Nie udało się pobrać historii okresów: {e}")

    # UI: Informacja o okresach (Zawsze zgodna z tym, co zaznaczone poniżej)
    if istniejace_okresy:
        st.success(f"📊 **Twoje wczytane okresy ({metoda_aktualna}) w bazie:**")
        tagi = [f"**{m:02d}/{r}**" for r, m in sorted(istniejace_okresy, key=lambda x: (x[0], x[1]))]
        st.markdown(" | ".join(tagi))
    else:
        st.info(f"Brak wczytanych okresów RZiS dla wariantu: {metoda_aktualna}.")
        
    st.divider()

    # 1. Zmieniamy klucz widgetu na inny (np. z dopiskiem _widget)
    rzis_method = st.radio(
        "Jaki typ RZiS chcesz przeanalizować:",
        ("Standardowy Porównawczy","Standardowy Kalkulacyjny","Mały Kalkulacyjny","Mały Porównawczy","Mikro"),
        index=0,
        key="rw_method_widget" 
    )
    
    # 2. Ręcznie przypisujemy wybór do trwałego klucza w sesji, 
    # który NIE zniknie po przejściu na stronę analizy
    st.session_state['rw_method'] = rzis_method
    if rzis_method == "Mały Kalkulacyjny":
        

        # Stałe: nazwy pozycji
        nazwy_pozycji = [
            "Przychody netto ze sprzedaży produktów, towarów i materialów",
            "Koszty sprzedanych produktów, towarów i materialów",
            "Koszty sprzedaży",
            "Koszty ogólnego zarządu",
            "Zysk (strata) ze sprzedaży (A - B - C - D)",
            "Pozostale przychody operacyjne, w tym:",
            "-  aktualizacja wartosci aktywów niefinansowych",
            "Pozostale koszty operacyjne, w tym:",
            "-  aktualizacja wartosci aktywów niefinansowych",
            "Przychody finansowe, w tym:",
            "Dywidendy i udzialy w zyskach od jednostek, w których jednostka posiada zaangażowanie w kapitale, w tym:",
            "-  od jednostek powiązanych, w których jednostka posiada zaangażowanie w kapitale",
            "Odsetki, w tym:",
            "-  od jednostek powiązanych",
            "Zysk z tytulu rozchodu aktywów finansowych, w tym:",
            "-  w jednostkach powiązanych",
            "Aktualizacja wartosci aktywów finansowych",
            "Koszty finansowe, w tym:",
            "Odsetki, w tym:",
            "-  dla jednostek powiązanych",
            "Strata z tytulu rozchodu aktywów finansowych, w tym:",
            "-  w jednostkach powiązanych",
            "Aktualizacja wartosci aktywów finansowych",
            "Zysk (strata) brutto (E + F - G + H - I)",
            "Podatek dochodowy",
            "Zysk (strata) netto (J - K)"
        ]

    if rzis_method == "Mały Porównawczy":
        
        nazwy_pozycji = [
            'Przychody netto ze sprzedaży i zrównane z nimi',
            'Przychody netto ze sprzedaży',
            'Zmiana stanu produktów (zwiększenie - wartość dodatnia, zmniejszenie - wartość ujemna)',
            'Koszt wytworzenia produktów na własne potrzeby jednostki',
        'Koszty działalności operacyjnej',
            'Amortyzacja',
            'Zużycie materiałów i energii',
            'Usługi obce',
            'Wynagrodzenia',
            'Ubezpieczenia społeczne i inne świadczenia, w tym:',
            '- emerytalne',
            'Pozostałe koszty, w tym:',
            '- wartość sprzedanych',
            'Zysk (strata) ze sprzedaży (A - B)',
            'Pozostałe przychody operacyjne, w tym:',
            '- aktualizacja wartości aktywów niefinansowych',
            'Pozostałe koszty operacyjne, w tym:',
            '- aktualizacja wartości aktywów niefinansowych',
            'Przychody finansowe, w tym:',
            'Dywidendy i udziały w zyskach od jednostek, w których w jednostka posiada zaangażowanie w kapitale',
            '- od jednostek powiązanych, w których jednostka posiada zaangażowanie w kapitale',
            'Odsetki, w tym:',
            '- od jednostek powiązanych',
            'Zysk z tytułu rozchodu aktywów finansowych, w tym:',
            '- w jednostkach powiązanych',
            'Aktualizacja wartości aktywów finansowych, w tym:',
            'Koszty finansowe, w tym:',
            'Odsetki, w tym:',
            '- dla jednostek powiązanych',
            'Strata z tytułu rozchodu aktywów finansowych, w tym:',
            '- w jednostkach powiązanych',
            'Aktualizacja wartości aktywów finansowych, w tym:',
            'Zysk (strata) brutto (C + D + E + F - G)',
            'Podatek dochodowy',
            'Zysk (strata) netto (H - I)'
        ]

    if rzis_method == "Mikro":
        
        nazwy_pozycji = [
            'Przychody podstawowej działalności operacyjnej',
            '- zmiana stanu produktów (zwiększenie - wartość dodatnia, zmniejszenie - wartość ujemna)',
            'Koszty podstawowej działalności operacyjnej',
            'Amortyzacja',
            'Zużycie materiałów i energii',
            'Wynagrodzenia, ubezpieczenia społeczne i inne świadczenia',
            'Pozostałe koszty',
            'Pozostałe przychody i zyski, w tym:',
            '- aktualizacja wartośći aktywów',
            'Pozostałe koszty i straty, w tym:',
            '- aktualizacja wartośći aktywów',
            'Podatek dochodowy',
            'Zysk/strata netto (A-B+C-D-E) (dla jednostek mikro, o których mowa w art.3 ust la pkt 1,2a,3, 4 i 5  oraz ust. 1b ustawy o rachunkowości)',
            'Wynik finansowy netto ogółem',
            'Nadwyżka przychodów nad kosztami (wartość dodatnia)',
            'Nadwyżka kosztów nad przychodami (wartość ujemna)'
        ]
    if rzis_method == "Standardowy Kalkulacyjny":
        
        nazwy_pozycji = [
            'Przychody netto ze sprzedaży produktów, towarów i materiałów, w tym:',		
            '-  od jednostek powiązanych',		
            'Przychody netto ze sprzedaży  produktów',		
            'Przychody netto ze sprzedaży towarów i materiałów',		
            'Koszty sprzedanych produktów, towarów i materiałów, w tym:',		
            '-  jednostkom powiązanym',		
            'Koszt wytworzenia  sprzedanych produktów',		
            'Wartość sprzedanych towarów i materiałów',		
            'Zysk (strata) brutto ze sprzedaży (A -  B)',		
            'Koszty sprzedaży',		
            'Koszty ogólnego zarządu',		
            'Zysk (strata) ze sprzedaży (C -  D -  E)',		
            'Pozostałe przychody operacyjne',		
            'Zysk z tytułu rozchodu niefinansowych aktywów trwałych',		
            'Dotacje',		
            'Aktualizacja wartości aktywów niefinansowych',		
            'Inne przychody operacyjne',		
            'Pozostałe koszty operacyjne',		
            'Strata z tytułu rozchodu  niefinansowych aktywów trwałych',		
            'Aktualizacja  wartości aktywów niefinansowych',		
            'Inne koszty operacyjne',		
            'Zysk (strata) z działalności operacyjnej (F + G -  H)',		
            'Przychody finansowe',		
            'Dywidendy  i udziały w zyskach, w tym:',		
            'a) od jednostek powiązanych, w tym:',		
            '-  w których jednostka  posiada zaangażowanie  w kapitale',		
            'b) od jednostek pozostałych, w tym:',		
            '-  w których jednostka posiada zaangażowanie  w kapitale',		
            'Odsetki, w tym:',		
            '-  od jednostek powiązanych',		
            'Zysk z tytułu rozchodu aktywów finansowych, w tym:',		
            '-  w jednostkach powiązanych',		
            'Aktualizacja  wartości aktywów finansowych',		
            'Inne',		
            'Koszty finansowe',		
            'Odsetki, w tym:',		
            '-  dla jednostek powiązanych',		
            'Strata z tytułu rozchodu aktywów finansowych, w tym:',		
            '-  w jednostkach  powiązanych',		
            'Aktualizacja  wartości aktywów finansowych',		
            'Inne',		
            'Zysk (strata) brutto (I+J-K)',		
            'Podatek dochodowy',		
            'Pozostałe obowiązkowe zmniejszenia zysku (zwiększenia straty)',		
            'Zysk (strata) netto (L-M-N)'		
        ]

    if rzis_method == "Standardowy Porównawczy":
        

        nazwy_pozycji = [
            # ... Twoja długa lista 'nazwy_pozycji' zostaje bez zmian ...
            'Przychody netto ze sprzedaży i zrównane z nimi, w tym:', 
            'od jednostek powiązanych', 
            'Przychody netto ze sprzedaży produktów', 
            'Zmiana stanu produktów (zwiększenie - wartość dodatnia, zmniejszenie - wartość ujemna)', 
            'Koszt wytworzenia produktów na własne potrzeby jednostki', 
            'Przychody netto ze sprzedaży towarów i materiałów', 
            'Koszty działalności operacyjnej', 
            'Amortyzacja', 
            'Zużycie materiałów i energii', 
            'Usługi obce', 
            'Podatki i opłaty, w tym:', 
            'podatek akcyzowy', 
            'Wynagrodzenia', 
            'Ubezpieczenia społeczne i inne świadczenia w tym:', 
            'emerytalne', 
            'Pozostałe koszty rodzajowe', 
            'Wartość sprzedanych towarów i materiałów', 
            'Zysk (strata) ze sprzedaży (A-B)', 
            'Pozostałe przychody operacyjne', 
            'Zysk z tytułu rozchodu niefinansowych aktywów trwałych', 
            'Dotacje', 
            'Aktualizacja wartości aktywów niefinansowych', 
            'Inne przychody operacyjne', 
            'Pozostałe koszty operacyjne', 
            'Strata z tytułu rozchodu niefinansowych aktywów trwałych', 
            'Aktualizacja wartości aktywów niefinansowych', 
            'Inne koszty operacyjne', 
            'Zysk (strata) z działalności operacyjnej (C+D-E)', 
            'Przychody finansowe', 
            'Dywidendy i udziały w zyskach, w tym:', 
            'od jednostek powiązanych, w tym:', 
            'w których jednostka posiada zaangażowanie w kapitale', 
            'od jednostek pozostałych, w tym:', 
            'w których jednostka posiada zaangażowanie w kapitale', 
            'Odsetki, w tym:', 
            'od jednostek powiązanych', 
            'Zysk z tytułu rozchodu aktywów finansowych, w tym:', 
            'w jednostkach powiązanych', 
            'Aktualizacja wartości aktywów finansowych', 
            'Inne', 
            'Koszty finansowe', 
            'Odsetki, w tym:', 
            'dla jednostek powiązanych', 
            'Strata z tytułu rozchodu aktywów finansowych, w tym:', 
            'w jednostkach powiązanych', 
            'Aktualizacja wartości aktywów finansowych', 
            'Inne', 
            'Zysk (strata) brutto (F+G-H)', 
            'Podatek dochodowy', 
            'Pozostałe obowiązkowe zmniejszenia zysku (zwiększenia straty)', 
            'Zysk (strata) netto (I-J-K)'
        ]

        with st.expander("Chcesz wczytać więcej okresów danych z pliku Excel?",icon='➕', expanded=len(istniejace_okresy)==0):
            uploaded_files = st.file_uploader(
                "Wybierz pliki Excel (Rachunek Wyników)",
                type=["xlsx", "xls"],
                accept_multiple_files=True
            )

            if uploaded_files:
                if st.button("Konwertuj dane"):
                    modified_dfs = []
                    progress_bar = st.progress(0)
                    total_files = len(uploaded_files)

                    for i, uploaded_file in enumerate(uploaded_files):
                        try:
                            df = pd.read_excel(uploaded_file)
                            modified_df = dataframe_manipulation(
                                df,
                                page="Wczytanie danych z rachunku wyników"
                            )
                            modified_dfs.append(modified_df)
                        except Exception as e:
                            st.warning(f"Niepoprawny plik excel: '{uploaded_file.name}'")
                            st.session_state.error_rw = 1
                            st.info('Proszę uzupełnić dane metodą znajdującą się poniżej.')
                        
                        progress_percentage = int(((i + 1) / total_files) * 100)
                        progress_bar.progress(progress_percentage)
                    
                    if modified_dfs:
                        rw_concatenated_df = pd.concat(modified_dfs, ignore_index=True)
                        st.session_state.rw_concatenated_df = rw_concatenated_df
                        st.dataframe(rw_concatenated_df)

                        # --- FILTROWANIE DANYCH PRZED WYSYŁKĄ DO BAZY ---
                        try:
                            df_to_send = rw_concatenated_df.copy()
                            
                            # Wymuszamy typ integer
                            df_to_send['rok'] = df_to_send['rok'].astype(int)
                            df_to_send['miesiąc'] = df_to_send['miesiąc'].astype(int)
                            
                            # Świeże pobranie z bazy (na wypadek zmian)
                            res_sync = supabase.table("rzis_standard_porownawczy").select("rok, miesiąc").eq("user_id", current_user_id).execute()
                            istniejace_okresy_v2 = {(int(row['rok']), int(row['miesiąc'])) for row in res_sync.data} if res_sync.data else set()

                            # Sprawdzanie i filtrowanie nowych
                            maska_nowe = df_to_send.apply(lambda row: (int(row['rok']), int(row['miesiąc'])) not in istniejace_okresy_v2, axis=1)
                            
                            df_nowe = df_to_send[maska_nowe].copy()
                            df_odrzucone = df_to_send[~maska_nowe]

                            # Komunikat o pominiętych
                            if not df_odrzucone.empty:
                                unikalne_odrzucone = df_odrzucone[['rok', 'miesiąc']].drop_duplicates()
                                tagi_odrzuconych = [f"{int(m):02d}/{int(r)}" for r, m in zip(unikalne_odrzucone['rok'], unikalne_odrzucone['miesiąc'])]
                                st.warning(f"⚠️ Pominięto dane z: {', '.join(tagi_odrzuconych)} (już istnieją w bazie).")

                            # Wysyłka do bazy
                            if not df_nowe.empty:
                                df_nowe['user_id'] = current_user_id
                                records = df_nowe.to_dict('records')
                                supabase.table("rzis_standard_porownawczy").insert(records).execute()
                                
                            

                        except Exception as e:
                            st.error(f"Błąd podczas zapisu do bazy: {e}")

                    if st.session_state.error_rw == 0:
                        st.success("Przetwarzanie zakończone! Możesz już przejść do Analizy :)")
                        st.write('')

    if rzis_method != "Standardowy Porównawczy":
        with st.expander("Dodawanie Danych z Plików", icon='➕', expanded=len(istniejace_okresy) == 0):
            uploaded_files = st.file_uploader(
                "Wybierz pliki Excel / CSV (RZiS)",
                type=["xlsx", "xls", "csv"],
                accept_multiple_files=True
            )

            if uploaded_files:
                if st.button("Konwertuj dane"):
                    modified_dfs = []
                    progress_bar = st.progress(0)
                    total_files = len(uploaded_files)

                    for i, uploaded_file in enumerate(uploaded_files):
                        try:
                            # Wywołanie Twojej zaimportowanej funkcji z utils.py
                            modified_df = process_balance_sheet(uploaded_file)
                            modified_dfs.append(modified_df)

                        except Exception as e:
                            st.error(f"Błąd podczas przetwarzania pliku {uploaded_file.name}: {e}")
                            st.session_state.error = 'True'
                        
                        progress_bar.progress(int(((i + 1) / total_files) * 100))

                    if modified_dfs:
                        concatenated_df = pd.concat(modified_dfs, ignore_index=True)
                        st.session_state.concatenated_df = concatenated_df
                        st.dataframe(concatenated_df)
                        
                        # --- FILTROWANIE DANYCH PRZED WYSYŁKĄ ---
                        # --- FILTROWANIE DANYCH PRZED WYSYŁKĄ ---
                        try:
                            df_to_send = concatenated_df.copy()
                            
                            # 1. Wymuszenie typów int dla roku i miesiąca (odrzucamy ewentualne NaN)
                            df_to_send = df_to_send.dropna(subset=['rok', 'miesiąc'])
                            df_to_send['rok'] = df_to_send['rok'].astype(int)
                            df_to_send['miesiąc'] = df_to_send['miesiąc'].astype(int)
                            
                            # === DYNAMICZNY WYBÓR TABELI DO SYNCHRONIZACJI ===
                            if rzis_method == "Standardowy Kalkulacyjny":
                                target_table = "rzis_standard_kalkulacyjny" 
                            if rzis_method == "Mały Kalkulacyjny":
                                target_table = "rzis_maly_kalkulacyjny"
                            if rzis_method == "Mały Porównawczy":
                                target_table = "rzis_maly_porownawczy"
                            if rzis_method == "Mikro":
                                target_table = "rzis_mikro"

                            # 2. Pobranie aktualnej listy okresów z ODPOWIEDNIEJ tabeli w bazie
                            res_sync = supabase.table(target_table).select("rok, miesiąc").eq("user_id", current_user_id).execute()
                            istniejace_okresy_v2 = {(int(row['rok']), int(row['miesiąc'])) for row in res_sync.data} if res_sync.data else set()

                            # 3. Rozdzielenie na nowe i powtarzające się okresy
                            maska_nowe = df_to_send.apply(lambda row: (int(row['rok']), int(row['miesiąc'])) not in istniejace_okresy_v2, axis=1)
                            
                            df_nowe = df_to_send[maska_nowe].copy()
                            df_odrzucone = df_to_send[~maska_nowe]

                            if not df_odrzucone.empty:
                                unikalne_odrzucone = df_odrzucone[['rok', 'miesiąc']].drop_duplicates()
                                tagi_odrzuconych = [f"{int(m):02d}/{int(r)}" for r, m in zip(unikalne_odrzucone['rok'], unikalne_odrzucone['miesiąc'])]
                                st.warning(f"⚠️ Pominięto dane z: {', '.join(tagi_odrzuconych)} (już istnieją w bazie).")

                            if not df_nowe.empty:
                                # --- WALIDACJA LICZBY WIERSZY NA OKRES ---
                                okresy_grupy = df_nowe.groupby(['rok', 'miesiąc'])
                                walidacja_ok = True
                                bledne_okresy = []

                                # Określenie oczekiwanej liczby wierszy na jeden okres sprawozdawczy
                                if rzis_method == "Standardowy Kalkulacyjny":
                                        oczekiwana_liczba_wierszy = 45
                                if rzis_method == "Mały Kalkulacyjny":
                                    oczekiwana_liczba_wierszy = 26
                                if rzis_method == "Mały Porównawczy":
                                    oczekiwana_liczba_wierszy = 35
                                if rzis_method == "Mikro":
                                    oczekiwana_liczba_wierszy = 16
                                     
                                for (r, m), group in okresy_grupy:
                                    liczba_wierszy = len(group)
                                    if liczba_wierszy != oczekiwana_liczba_wierszy:
                                        walidacja_ok = False
                                        bledne_okresy.append(f"{m:02d}/{r} (wykryto {liczba_wierszy} wierszy, wymagane {oczekiwana_liczba_wierszy})")

                                if not walidacja_ok:
                                    st.error(
                                        f"❌ **Błąd walidacji struktury!** Wgrany plik nie pasuje do metody **{rzis_method}**.\n\n"
                                        f"👉 **Zmień metodę bilansu na poprawną w menu powyżej** i spróbuj ponownie."
                                    )
                                else:
                                    # --- JEŚLI WALIDACJA PRZEBIEGŁA POMYŚLNIE, WYŚLIJ DO BAZY ---
                                    df_nowe['user_id'] = current_user_id
                                    records = df_nowe.to_dict('records')
                                    
                                    # === DYNAMICZNY WYBÓR TABELI DO SYNCHRONIZACJI ===
                                    if rzis_method == "Standardowy Kalkulacyjny":
                                        target_table1 = "rzis_standard_kalkulacyjny" 
                                    if rzis_method == "Mały Kalkulacyjny":
                                        target_table1 = "rzis_maly_kalkulacyjny"
                                    if rzis_method == "Mały Porównawczy":
                                        target_table1 = "rzis_maly_porownawczy"
                                    if rzis_method == "Mikro":
                                        target_table1 = "rzis_mikro"
                                    
                                    supabase.table(target_table1).insert(records).execute()
                                    st.success(f"✅ Pomyślnie dodano nowe rekordy RZiS {rzis_method} ({len(df_nowe)} wierszy).")
                                        
                                    
                
                            else:
                                st.info("Brak nowych okresów do dodania.")

                        except Exception as e:
                            st.error(f"Błąd podczas weryfikacji danych: {e}")
    
    with st.expander("Uzupełnianie danych finansowych",icon='➕'):

        # 🔁 Inicjalizacja danych w session_state
        if "df" not in st.session_state:
            st.session_state.df = None

        col1, col2  = st.columns([2,4])
        with col1:
            # Wklejone liczby
            input_kwoty = st.text_area(
                "Wklej kolumnę z liczbami", 
                height=300,
                placeholder="W takim formacie:\n10000\n8500\n1200\n...\n\n\n\n (Przy kilku okresach, pierwszy wklej ten aktualny)"
            )
            if input_kwoty and not re.match("^[0-9\s\.,-]+(\.[0-9]+)?$", input_kwoty):
                st.warning("Wklejone dane zawierają litery. Proszę wkleić tylko liczby.")
                input_kwoty = None
        with col2:
            st.write('W taki sposób należy skopiować liczby:')
            data = 'Nagrywanie ekranu 2025-05-20 141811.mp4'
            st.video(open(data, 'rb'), format="video/mp4", start_time=0,loop=True,autoplay=True,muted=True, end_time=52)



        liczba_okresow_rzis = st.selectbox("Ile punktów danych chcesz dodać (np. miesięcy)?", list(range(1, 13)))
        st.session_state.liczba_okresow_rzis = liczba_okresow_rzis
        # Przycisk do przetwarzania danych
        if st.button("Utwórz tabelę"):
            # Podział na bloki (każdy blok = dane z jednego okresu)
            bloki = input_kwoty.strip().split("\n\n")

            if len(bloki) != st.session_state.liczba_okresow_rzis:
                st.error(f"Podano {len(bloki)} bloków danych, ale wybrano {st.session_state.liczba_okresow_rzis} okresów. Oddziel każdy blok pustą linią.")
            else:
                poprawne = True
                kolumny_kwot = []

                for i, blok in enumerate(bloki):
                    linie = [l.strip().replace(" ", "").replace(",", ".") for l in blok.strip().split("\n") if l.strip()]
                    if len(linie) != len(nazwy_pozycji):
                        st.error(f"Blok {i+1} zawiera {len(linie)} wartości zamiast {len(nazwy_pozycji)}.")
                        poprawne = False
                        break
                    kolumny_kwot.append([float(k) if k.replace('.', '', 1).isdigit() else k for k in linie])

                if poprawne:
                    data = {"Nazwa Pozycji": nazwy_pozycji}
                    for i in range(st.session_state.liczba_okresow_rzis):
                        data[f"Kwota {i+1}"] = kolumny_kwot[i]
                    st.session_state.df = pd.DataFrame(data)

        # Wyświetlenie edytowalnej tabeli, jeśli już jest zainicjowana
        if st.session_state.get("df") is not None:
            st.subheader("Zweryfikuj lub edytuj dane:")
            st.session_state.df = st.data_editor(
                st.session_state.df,
                num_rows="fixed",
                use_container_width=True
            )

        # Przycisk do zatwierdzenia danych
        # Przycisk do zatwierdzenia danych
        # Przycisk do zatwierdzenia danych i nadania dat
        if st.session_state.get("df") is not None:
            
            st.divider()
            st.subheader("📅 Przypisz daty do wczytanych okresów")
            st.info("Aby baza danych mogła śledzić historię i unikać duplikatów, wskaż z jakiego roku i miesiąca pochodzą poszczególne kolumny z kwotami.")
            
            
            cols_per_row = 4
            rows = math.ceil(st.session_state.liczba_okresow_rzis / cols_per_row)
            okresy_daty = []
            
            for r in range(rows):
                kolumny_ui = st.columns(cols_per_row)
                for c in range(cols_per_row):
                    idx = r * cols_per_row + c
                    if idx < st.session_state.liczba_okresow_rzis:
                        with kolumny_ui[c]:
                            st.write(f"**Kwota {idx+1}**")
                            rok = st.number_input("Rok", min_value=2000, max_value=2050, value=datetime.now().year, key=f"r_rw_{idx}")
                            miesiac = st.number_input("Miesiąc", min_value=1, max_value=12, value=datetime.now().month, key=f"m_rw_{idx}")
                            okresy_daty.append((rok, miesiac))

            st.write("")
            if st.button("Zatwierdź i wyślij do bazy"):
                df_manual = st.session_state.df.copy()
                melted_rows = []
                
                # Transformacja kolumn Kwota na bazodanowy format
                for i, (r, m) in enumerate(okresy_daty):
                    kwota_col = f"Kwota {i+1}"
                    if kwota_col in df_manual.columns:
                        temp_df = df_manual[["Nazwa Pozycji", kwota_col]].copy()
                        temp_df.rename(columns={"Nazwa Pozycji": "Longest String", kwota_col: "Value"}, inplace=True)
                        temp_df["rok"] = r
                        temp_df["miesiąc"] = m
                        melted_rows.append(temp_df)
                
                final_df = pd.concat(melted_rows, ignore_index=True)
                
                # WYSYŁKA DO BAZY
                try:
                    tabela_docelowa = mapa_tabel.get(st.session_state.rw_method, 'rzis_standard_porownawczy')
                    final_df['user_id'] = current_user_id
                    
                    # Świeże pobranie w celu sprawdzenia duplikatów
                    res_sync = supabase.table(tabela_docelowa).select("rok, miesiąc").eq("user_id", current_user_id).execute()
                    istniejace_okresy_v2 = {(int(row['rok']), int(row['miesiąc'])) for row in res_sync.data} if res_sync.data else set()

                    maska_nowe = final_df.apply(lambda row: (int(row['rok']), int(row['miesiąc'])) not in istniejace_okresy_v2, axis=1)
                    
                    df_nowe = final_df[maska_nowe].copy()
                    df_odrzucone = final_df[~maska_nowe]

                    if "flash_messages" not in st.session_state: st.session_state.flash_messages = []

                    if not df_odrzucone.empty:
                        unikalne_odrzucone = df_odrzucone[['rok', 'miesiąc']].drop_duplicates()
                        tagi_odrzuconych = [f"{int(m):02d}/{int(r)}" for r, m in zip(unikalne_odrzucone['rok'], unikalne_odrzucone['miesiąc'])]
                        st.session_state.flash_messages.append({'type': 'warning', 'text': f"⚠️ Pominięto dane z: {', '.join(tagi_odrzuconych)} (już istnieją w bazie)."})

                    if not df_nowe.empty:
                        records = df_nowe.to_dict('records')
                        supabase.table(tabela_docelowa).insert(records).execute()
                        st.session_state.flash_messages.append({'type': 'success', 'text': f"✅ Dodano nowe rekordy do bazy ({len(df_nowe)} wierszy)."})
                    else:
                        st.session_state.flash_messages.append({'type': 'info', 'text': "Wszystkie zaznaczone okresy są już w bazie."})

                    st.rerun()

                except Exception as e:
                    st.error(f"Błąd podczas zapisu do bazy: {e}")

if __name__ == "__main__":
    main()

