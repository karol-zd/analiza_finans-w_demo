import streamlit as st
import pandas as pd
from utils import dataframe_manipulation ,process_balance_sheet, mikro_bilans_conversion , mały_bilans_conversion,transform_large_bilans
from langfuse import openai
import re
from dotenv import load_dotenv
from supabase import create_client, Client
import os
from datetime import datetime, date

# 1. Ładowanie zmiennych z pliku .env
load_dotenv()

url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(url, key)


is_logged_in = st.user.get("is_logged_in")
if is_logged_in == False:
    st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")
    st.stop()


st.set_page_config(layout="wide")
st.logo("logo_klb.png")

emails_list = [
    "zdankowski.karol@gmail.com",
    'mpretki@fairpackaging.pl',
    'j.kalus@kancelaria-klb.pl',
    'a.wszolek@kancelaria-klb.pl',
]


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

    if "df1" not in st.session_state:
        st.session_state.df1 = None
    
    st.title("Wczytanie danych z Bilansu")
    if "error" not in st.session_state:
        st.session_state.error = None

    st.session_state.liczba_okresow = None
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

    # Odczytujemy wybraną metodę na starcie
    metoda_aktualna = st.session_state.get('accounting_method', "Standardowy bilans").lower()

    mapa_tabel = {
        'standardowy bilans': 'bilans_standardowy',
        'mały bilans': 'bilans_maly',
        'mikro bilans': 'bilans_mikro'
    }
    tabela_do_odczytu = mapa_tabel.get(metoda_aktualna, 'bilans_standardowy')

    # --- POBIERANIE I WYŚWIETLANIE HISTORII OKRESÓW Z BAZY ---
    try:
        res = supabase.table(tabela_do_odczytu).select("rok, miesiąc").eq("user_id", current_user_id).execute()
        istniejace_okresy = {(int(row['rok']), int(row['miesiąc'])) for row in res.data} if res.data else set()
    except Exception as e:
        istniejace_okresy = set()
        st.error(f"Nie udało się pobrać historii okresów: {e}")

    # UI: Wyświetlanie posiadanych okresów dla wybranej metody
    if istniejace_okresy:
        st.success(f"📊 **Twoje wczytane okresy ({metoda_aktualna.capitalize()}) w bazie:**")
        tagi = [f"**{m:02d}/{r}**" for r, m in sorted(istniejace_okresy, key=lambda x: (x[0], x[1]))]
        st.markdown(" | ".join(tagi))
    else:
        st.info(f"Brak wczytanych okresów dla wariantu: {metoda_aktualna}. Czas dodać pierwsze dane!")
        
    st.divider()

    # Add accounting method selection
    st.markdown("## Metoda sporządzania bilansu")
    accounting_method = st.radio(
        "Jaki typ bilansu chcesz przeanalizwoać:",
        ("Standardowy bilans","Mały Bilans","Mikro Bilans"),
        index=0,
        key="accounting_method"
    )
    if accounting_method == "Standardowy bilans":
        st.session_state.bilans_method = 'standardowy bilans'

        nazwy_pozycji= [
            "Aktywa trwałe", "Wartości niematerialne i prawne", "Koszty zakończonych prac rozwojowych", "Wartosc firmy", "Inne wartości niematerialne i prawne", "Zaliczki na wartości niematerialne i prawne", "Rzeczowe Aktywa trwałe", "Środki trwałe", "grunty (w tym prawo użytkowania wieczystego gruntu)", "budynki, lokale, prawa do lokali i obiekty inżynierii lądowej i wodnej", "urządzenia techniczne i maszyny", "środki transportu", "inne środki trwałe", "Środki trwałe w budowie", "Zaliczki na środki trwałe w budowie", "Należności długoterminowe", "Od jednostek powiązanych", "Od pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale",
            "Od pozostałych jednostek", "Inwestycje długoterminowe", "Nieruchomości", "Wartości niematerialne i prawne", "Długoterminowe aktywa finansowe", "w jednostkach powiązanych", "udziały lub akcje", "inne papiery wartościowe", "udzielone pożyczki", "inne długoterminowe aktywa finansowe", "w pozostałych jednostkach, w których jednostka posiada zaangażowanie w kapitale", "udziały lub akcje", "inne papiery wartościowe", "udzielone pożyczki", "inne długoterminowe aktywa finansowe", "w pozostałych jednostkach", "udziały lub akcje", "inne papiery wartościowe", "udzielone pożyczki", "inne długoterminowe aktywa finansowe", "Inne inwestycje długoterminowe", "Długoterminowe rozliczenia międzyokresowe", "Aktywa z tytułu odroczonego podatku dochodowego", "Inne rozliczenia międzyokresowe", "Aktywa obrotowe", "Zapasy", "Materiały", "Półprodukty i produkty w toku", "Produkty gotowe", "Towary", "Zaliczki na dostawy i usługi", "Należności krótkoterminowe", "Należności od jednostek powiązanych",
            "z tytułu dostaw i usług, o okresie spłaty:", "do 12 miesięcy", "powyżej roku", "inne", "Należności od pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale", "z tytułu dostaw i usług, o okresie spłaty:", "do 12 miesięcy", "powyżej 12 miesięcy", "inne", "Należności od pozostałych jednostek", "z tytułu dostaw i usług, o okresie spłaty:", "do 12 miesięcy", "powyżej 12 miesięcy", "z tytułu podatków, dotacji, ceł, ubezpieczeń społecznych i zdrowotnych oraz innych tytułów publicznoprawnych", "inne", "dochodzone na drodze sądowej", "Inwestycje krótkoterminowe", "Krótkoterminowe aktywa finansowe", "w jednostkach powiązanych", "udziały lub akcje", "inne papiery wartościowe",
            "udzielone pożyczki", "inne krótkoterminowe aktywa finansowe", "w pozostałych jednostkach", "udziały lub akcje", "inne papiery wartościowe", "udzielone pożyczki", "inne krótkoterminowe aktywa finansowe", "środki pieniężne i inne aktywa pieniężne", "środki pieniężne w kasie i na rachunkach", "inne środki pieniężne", "inne aktywa pieniężne", "Inne inwestycje krótkoterminowe", "Krótkoterminowe rozliczenia międzyokresowe", "Należne wpłaty na kapitał (fundusz) podstawowy", "Udziały (akcje) własne", "Suma", "Kapitał (fundusz) własny", "Kapitał (fundusz) podstawowy", "Kapitał (fundusz) zapasowy, w tym:",
            "nadwyżka wartości sprzedaży (wartości emisyjnej) nad wartością nominalną udziałów (akcji)", "Kapitał (fundusz) z aktualizacji wyceny, w tym:", "z tytułu aktualizacji wartości godziwej", "Pozostałe kapitały (fundusze) rezerwowe, w tym:", "tworzone zgodnie z umową (statutem) spółki", "na udziały (akcje) własne", "Zysk (strata) z lat ubiegłych", "Zysk (strata) netto", "Odpisy z zysku netto w ciągu roku obrotowego (wielkość ujemna)", "Zobowiązania i rezerwy na zobowiązania", "Rezerwy na zobowiązania", "Rezerwa z tytułu odroczonego podatku dochodowego", "Rezerwa na świadczenia emerytalne i podobne", "długoterminowa",
            "krótkoterminowa", "Pozostałe rezerwy", "długoterminowe", "krótkoterminowe", "Zobowiązania długoterminowe", "Wobec jednostek powiązanych", "Wobec pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale", "Wobec pozostałych jednostek", "kredyty i pożyczki", "z tytułu emisji dłużnych papierów wartościowych", "inne zobowiązania finansowe", "zobowiązania wekslowe", "inne", "Zobowiązania krótkoterminowe", "Zobowiązania wobec jednostek powiązanych", "z tytułu dostaw i usług, o okresie wymagalności:", "do 12 miesięcy", "powyżej 12 miesięcy", "inne", "Zobowiązania wobec pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale", "z tytułu dostaw i usług, w okresie wymagalności:", "do 12 miesięcy", "powyżej 12 miesięcy", "inne", "Zobowiązania wobec pozostałych jednostek", "kredyty i pożyczki", "z tytułu emisji dłużnych papierów wartościowych", "inne zobowiązania finansowe", "z tytułu dostaw i usług, o okresie wymagalności:", "do 12 miesięcy", "powyżej 12 miesięcy", "zaliczki otrzymane na dostawy i usługi", "zobowiązania wekslowe", 
            "z tytułu podatków, ceł, ubezpieczeń społecznych i zdrowotnych oraz innych tytułów publicznoprawnych", "z tytułu wynagrodzeń", "inne", "Fundusze specjalne", "Rozliczenia międzyokresowe", "Ujemna wartość firmy", "Inne rozliczenia międzyokresowe", "długoterminowe", "krótkoterminowe", "Suma"
        ]

        # UI: Rozwijany panel (jeśli pusto w bazie -> od razu otwarty)
        with st.expander("Dodawanie Danych z Plików",icon='➕', expanded=len(istniejace_okresy)==0):
            uploaded_files = st.file_uploader(
                "Wybierz pliki Excel (Bilans)",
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
                                page="Wczytanie danych z bilansu"
                            )
                            modified_dfs.append(modified_df)

                        except Exception as e:
                            st.error(f"Błąd podczas przetwarzania, proszę skorzystać z drugiej opcji")
                            st.session_state.error = 'True'
                        progress_bar.progress(int(((i + 1) / total_files) * 100))

                    if modified_dfs:
                        concatenated_df = pd.concat(modified_dfs, ignore_index=True)
                        st.session_state.concatenated_df = concatenated_df
                        st.dataframe(concatenated_df)
                        
                        # --- FILTROWANIE DANYCH PRZED WYSYŁKĄ (Wzmocnione) ---
                        try:
                            df_to_send = concatenated_df.copy()
                            
                            # 1. Wymuszamy typ integer dla kolumn w DataFrame, żeby uniknąć problemu 2023.0 != 2023
                            df_to_send['rok'] = df_to_send['rok'].astype(int)
                            df_to_send['miesiąc'] = df_to_send['miesiąc'].astype(int)
                            
                            # 2. Pobieramy AKTUALNĄ listę z bazy bezpośrednio przed wysyłką (świeże dane)
                            res_sync = supabase.table("bilans_standardowy").select("rok, miesiąc").eq("user_id", current_user_id).execute()
                            # Rzutujemy na int również dane z bazy dla pewności
                            istniejace_okresy_v2 = {(int(row['rok']), int(row['miesiąc'])) for row in res_sync.data} if res_sync.data else set()

                            # 3. Logika sprawdzająca
                            maska_nowe = df_to_send.apply(lambda row: (int(row['rok']), int(row['miesiąc'])) not in istniejace_okresy_v2, axis=1)
                            
                            df_nowe = df_to_send[maska_nowe].copy()
                            df_odrzucone = df_to_send[~maska_nowe]

                            if not df_odrzucone.empty:
                                unikalne_odrzucone = df_odrzucone[['rok', 'miesiąc']].drop_duplicates()
                                tagi_odrzuconych = [f"{int(m):02d}/{int(r)}" for r, m in zip(unikalne_odrzucone['rok'], unikalne_odrzucone['miesiąc'])]
                                st.warning(f"⚠️ Pominięto dane z: {', '.join(tagi_odrzuconych)} (już istnieją w bazie).")

                            if not df_nowe.empty:
                                df_nowe['user_id'] = current_user_id
                                records = df_nowe.to_dict('records')
                                supabase.table("bilans_standardowy").insert(records).execute()
                                st.success(f"✅ Dodano nowe rekordy ({len(df_nowe)} wierszy).")
                                
                                
                                

                        except Exception as e:
                            st.error(f"Błąd podczas filtrowania/zapisu: {e}")
                                                    
                    if st.session_state.error == None:
                        st.success("Przetwarzanie zakończone! Możesz już przejść do Analizy :)")
                        st.write('')
                        


    if accounting_method == "Mikro Bilans":
        st.session_state.bilans_method = 'mikro bilans'
        nazwy_pozycji = [
            "Aktywa trwałe, w tym środki trwałe", "Aktywa obrotowe, w tym:", "-zapasy", "-należności krótkoterminowe", "Należne wpłaty na kapitał (fundusz) podstawowy", "Udziały (akcje) własne", "Aktywa razem", "Kapitał (fundusz) własny, w tym:", "-kapitał (fundusz) podstawowy", "Zobowiązania i rezerwy na zobowiązania, w tym:", "-rezerwy na zobowiązania", "-zobowiązania z tytułu kredytów i pożyczek", "Pasywa razem"
        ]
        
         


    if accounting_method == "Mały Bilans":
        st.session_state.bilans_method = 'mały bilans'
        nazwy_pozycji=[
            "Aktywa trwałe", "Wartości niematerialne i prawne", "Rzeczowe aktywa trwałe, w tym:", "środki trwałe", "środki trwałe w budowie", "Należności długoterminowe", "Inwestycje długoterminowe, w tym:", "nieruchomości", "długoterminowe aktywa finansowe", "Długoterminowe rozliczenia międzokresowe", "Aktywa obrotowe", "Zapasy", "Należności krótkoterminowe, w tym:", "z tytułu dostaw i usług, w tym:", "do 12 miesięcy", "powyżej 12 miesięcy", "Inwestycje krótkoterminowe. w tym:", "krótkoterminowe aktywa finansowe, w tym:", "środki pieniężne w kasie i na rachunkach", "Krótkoterminowe rozliczenia międzyokresowe", "Należne wpłaty na kapitał (fundusz) podstawowy", "Udział (akcje) własne", "AKTYWA razem (suma poz. A i B i C i D)", "Kapitał (fundusz) własny", "Kapitał (fundusz) podstawowy", "Kapitał (fundusz) zapasowy, w tym:", "nadwyżka wartości sprzedaży (wartości emisyjnej) nad wartością nominalną udziałów (akcji)", "Kapitał (fundusz) z aktualizacji wyceny, w tym:", "z tytułu aktualizacji wartości godziwej", "Pozostałe kapitały (fundusze) rezerwowe", "Zysk (strata) z lat ubiegłych", "Zysk (strata) netto", "Odpisy z zysku netto w ciągu roku obrotowego(wielkość ujemna)", "Zobowiązania i rezerwy na zobowiązania", "Rezerwy na zobowiązania, w tym:", "rezerwa na świadczenia emerytalne i podobne", "Zobowiązania długoterminowe, w tym:", "z tytułu kredytów i pożyczek", "Zobowiązania krótkoterminowe, w tym:", "z tytułu kredytów i pożyczek", "z tytułu dostaw i usług, w tym:", "do 12 miesięcy", "powyżej 12 miesięcy", "fundusze specjalne", "Rozliczenia międzyokresowe", "PASYWA razem (suma poz. A i B)"
        ]
        

    
    if accounting_method != "Standardowy bilans":
        with st.expander("Dodawanie Danych z Plików", icon='➕', expanded=len(istniejace_okresy) == 0):
            uploaded_files = st.file_uploader(
                "Wybierz pliki Excel / CSV (Bilans)",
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
                            target_table = "bilans_maly" if accounting_method == "Mały Bilans" else "bilans_mikro"
                            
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
                                oczekiwana_liczba_wierszy = 46 if accounting_method == "Mały Bilans" else 13

                                for (r, m), group in okresy_grupy:
                                    liczba_wierszy = len(group)
                                    if liczba_wierszy != oczekiwana_liczba_wierszy:
                                        walidacja_ok = False
                                        bledne_okresy.append(f"{m:02d}/{r} (wykryto {liczba_wierszy} wierszy, wymagane {oczekiwana_liczba_wierszy})")

                                if not walidacja_ok:
                                    st.error(
                                        f"❌ **Błąd walidacji struktury!** Wgrany plik nie pasuje do metody **{accounting_method}**.\n\n"
                                        f"👉 **Zmień metodę bilansu na poprawną w menu powyżej** i spróbuj ponownie."
                                    )
                                else:
                                    # --- JEŚLI WALIDACJA PRZEBIEGŁA POMYŚLNIE, WYŚLIJ DO BAZY ---
                                    df_nowe['user_id'] = current_user_id
                                    records = df_nowe.to_dict('records')
                                    
                                    if accounting_method == "Mały Bilans":
                                        supabase.table("bilans_maly").insert(records).execute()
                                        st.success(f"✅ Pomyślnie dodano nowe rekordy dla Małego Bilansu ({len(df_nowe)} wierszy).")
                                        
                                    elif accounting_method == "Mikro Bilans":
                                        supabase.table("bilans_mikro").insert(records).execute()
                                        st.success(f"✅ Pomyślnie dodano nowe rekordy dla Mikro Bilansu ({len(df_nowe)} wierszy).")
                
                            else:
                                st.info("Brak nowych okresów do dodania.")

                        except Exception as e:
                            st.error(f"Błąd podczas weryfikacji danych: {e}")
#---------------------------------------------------------------------------------------------------------------------                

    with st.expander("Uzupełnianie danych finansowych (kopiowanie z pliku excel)", icon='➕'):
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


        # Wybór liczby okresów (np. miesięcy)
        liczba_okresow = st.selectbox("Ile punktów danych chcesz dodać (np. miesięcy)?", list(range(1, 13)))
        st.session_state.liczba_okresow = liczba_okresow
        # Przycisk do przetwarzania danych
        if st.button("Utwórz tabelę"):
            # Podział na bloki (każdy blok = dane z jednego okresu)
            bloki = input_kwoty.strip().split("\n\n")

            if len(bloki) != st.session_state.liczba_okresow:
                st.error(f"Podano {len(bloki)} bloków danych, ale wybrano {st.session_state.liczba_okresow} okresów. Oddziel każdy blok pustą linią.")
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
                    data = {"Nazwa pozycji": nazwy_pozycji}
                    for i in range(st.session_state.liczba_okresow):
                        data[f"Kwota {i+1}"] = kolumny_kwot[i]
                    st.session_state.df1 = pd.DataFrame(data)

        # Wyświetlenie edytowalnej tabeli, jeśli już jest zainicjowana
        if st.session_state.get("df1") is not None:
            st.subheader("Zweryfikuj lub edytuj dane:")
            st.session_state.df1 = st.data_editor(
                st.session_state.df1,
                num_rows="fixed",
                use_container_width=True
            )

        # Przycisk do zatwierdzenia danych
        if st.session_state.get("df1") is not None:
            st.divider()
            st.subheader("📅 Przypisz daty do wczytanych okresów")
            st.info("Aby baza danych mogła śledzić historię i unikać duplikatów, wskaż z jakiego roku i miesiąca pochodzą poszczególne kolumny z kwotami.")
            
            # Dynamiczne tworzenie inputów w rzędach (po 4 w rzędzie, by ładnie wyglądało)
            import math
            cols_per_row = 4
            rows = math.ceil(st.session_state.liczba_okresow / cols_per_row)
            okresy_daty = []
            
            for r in range(rows):
                kolumny_ui = st.columns(cols_per_row)
                for c in range(cols_per_row):
                    idx = r * cols_per_row + c
                    if idx < st.session_state.liczba_okresow:
                        with kolumny_ui[c]:
                            st.write(f"**Kwota {idx+1}**")
                            rok = st.number_input("Rok", min_value=2000, max_value=2050, value=datetime.now().year, key=f"r_{idx}")
                            miesiac = st.number_input("Miesiąc", min_value=1, max_value=12, value=datetime.now().month, key=f"m_{idx}")
                            okresy_daty.append((rok, miesiac))

            st.write("")
            if st.button("Zatwierdź i wyślij do bazy"):
                df_manual = st.session_state.df1.copy()
                melted_rows = []
                
                # Transformacja ("Topienie") kolumn Kwota 1, Kwota 2 na format bazodanowy
                for i, (r, m) in enumerate(okresy_daty):
                    kwota_col = f"Kwota {i+1}"
                    if kwota_col in df_manual.columns:
                        temp_df = df_manual[["Nazwa pozycji", kwota_col]].copy()
                        # Zmiana nazw kolumn by pasowały do reszty aplikacji
                        temp_df.rename(columns={"Nazwa pozycji": "Longest String", kwota_col: "Value"}, inplace=True)
                        temp_df["rok"] = r
                        temp_df["miesiąc"] = m
                        melted_rows.append(temp_df)
                
                final_df = pd.concat(melted_rows, ignore_index=True)
                
                # --- WYSYŁKA DO ODPOWIEDNIEJ TABELI ---
                try:
                    tabela_docelowa = mapa_tabel.get(st.session_state.bilans_method, 'bilans_standardowy')
                    final_df['user_id'] = current_user_id
                    
                    # Świeże pobranie z bazy (na wypadek duplikatów)
                    res_sync = supabase.table(tabela_docelowa).select("rok, miesiąc").eq("user_id", current_user_id).execute()
                    istniejace_okresy_v2 = {(int(row['rok']), int(row['miesiąc'])) for row in res_sync.data} if res_sync.data else set()

                    # Sprawdzanie i filtrowanie nowych
                    maska_nowe = final_df.apply(lambda row: (int(row['rok']), int(row['miesiąc'])) not in istniejace_okresy_v2, axis=1)
                    
                    df_nowe = final_df[maska_nowe].copy()
                    df_odrzucone = final_df[~maska_nowe]

                    if not df_odrzucone.empty:
                        unikalne_odrzucone = df_odrzucone[['rok', 'miesiąc']].drop_duplicates()
                        tagi_odrzuconych = [f"{int(m):02d}/{int(r)}" for r, m in zip(unikalne_odrzucone['rok'], unikalne_odrzucone['miesiąc'])]
                        if "flash_messages" not in st.session_state: st.session_state.flash_messages = []
                        st.session_state.flash_messages.append({'type': 'warning', 'text': f"⚠️ Pominięto dane z: {', '.join(tagi_odrzuconych)} (już istnieją w bazie)."})

                    if not df_nowe.empty:
                        records = df_nowe.to_dict('records')
                        supabase.table(tabela_docelowa).insert(records).execute()
                        if "flash_messages" not in st.session_state: st.session_state.flash_messages = []
                        st.session_state.flash_messages.append({'type': 'success', 'text': f"✅ Dodano nowe rekordy do bazy ({len(df_nowe)} wierszy)."})
                    else:
                        if "flash_messages" not in st.session_state: st.session_state.flash_messages = []
                        st.session_state.flash_messages.append({'type': 'info', 'text': "Wszystkie zaznaczone okresy są już w bazie."})

                    

                except Exception as e:
                    st.error(f"Błąd podczas zapisu do bazy: {e}")


if __name__ == "__main__":
    main()
