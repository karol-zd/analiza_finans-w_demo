import streamlit as st
import pandas as pd
from utils import dataframe_manipulation , transform_rw


st.set_page_config(layout="wide")
st.logo("logo_klb.png")


emails_list = [
    "zdankowski.karol@gmail.com",
    'mpretki@fairpackaging.pl',
    'j.kalus@kancelaria-klb.pl',
    'a.wszolek@kancelaria-klb.pl',
]
is_logged_in = st.experimental_user.get("is_logged_in")
if is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") in emails_list:

    def main():
        st.title("Wczytanie danych z Rachunku Wyników")
        st.session_state.error_rw = 0



        # Add accounting method selection
        rzis_method = st.radio(
            "Wybierz wariant RZiS:",
            ("Standardowy Kalkulacyjny","Standardowy Porównawczy","Mały Kalkulacyjny","Mały Porównawczy","Mikro"),
            index=0,
            key="rzis_method"
        )
        

        if rzis_method == "Mały Kalkulacyjny":
            st.session_state.rw_method = "Mały Kalkulacyjny"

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
            st.session_state.rw_method = "Mały Porównawczy"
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
            st.session_state.rw_method = "Mikro"
            nazwy_pozycji = [
                'Przychody podstawowej działalności operacyjnej i zrównane z nimi, w tym:',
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
                'Wynik finansowy netto ogółem (A-B+C-D-E) (dla jednostek mikro, o których mowa w art.3 ust.1a pkt 2 ustawy o rachunkowości), w tym:',
                'Nadwyżka przychodów nad kosztami (wartość dodatnia)',
                'Nadwyżka kosztów nad przychodami (wartość ujemna)'
            ]
        if rzis_method == "Standardowy Kalkulacyjny":
            st.session_state.rw_method = "Standardowy Kalkulacyjny"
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
            st.session_state.rw_method = "Standardowy Porównawczy"

            nazwy_pozycji = [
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

            uploaded_files = st.file_uploader(
            "Wybierz pliki Excel (Rachunek Wyników)",
            type=["xlsx", "xls"],
            accept_multiple_files=True
        )

            if uploaded_files:
                if st.button("Konwertuj dane"):
                    modified_dfs = []

                    # 1. Initialize progress bar
                    progress_bar = st.progress(0)
                    total_files = len(uploaded_files)

                    # 2. Loop through uploaded files
                    for i, uploaded_file in enumerate(uploaded_files):
                        try:
                            df = pd.read_excel(uploaded_file)
                            modified_df = dataframe_manipulation(
                                df,
                                page="Wczytanie danych z rachunku wyników"
                            )
                            modified_dfs.append(modified_df)

                        except Exception as e:
                            st.error(f"Błąd w pliku {uploaded_file.name}: {e}")
                            st.session_state.error_rw = 1
                        # Update progress bar
                        progress_percentage = int(((i + 1) / total_files) * 100)
                        progress_bar.progress(progress_percentage)
                    
                    # 3. Concatenate final DataFrame
                    if modified_dfs:
                        rw_concatenated_df = pd.concat(modified_dfs, ignore_index=True)
                        #st.write("Przetworzony i połączony DataFrame:")
                        #st.dataframe(rw_concatenated_df)
                        st.session_state.rw_concatenated_df = rw_concatenated_df
                        st.dataframe(rw_concatenated_df)

                    if st.session_state.error_rw == 0:
                        st.success("Przetwarzanie zakończone! Możesz już przejść do Analizy :)")


            if st.session_state.error_rw == 1:
                
                st.subheader("Uzupełnianie danych finansowych")

                # 🔁 Inicjalizacja danych w session_state
                if "df" not in st.session_state:
                    st.session_state.df = None

                col1, col2  = st.columns([2,4])
                with col1:
                    # Wklejone liczby
                    input_kwoty = st.text_area(
                        "Wklej kolumnę z liczbami", 
                        height=300,
                        placeholder="W takim formacie:\n10000\n8500\n1200\n..."
                    )
                with col2:
                    st.write('W taki sposób należy skopiować liczby:')
                    data = 'Nagrywanie ekranu 2025-05-20 141811.mp4'
                    st.video(open(data, 'rb'), format="video/mp4", start_time=0,loop=True,autoplay=True,muted=True, end_time=52)
                    # obraz_excel = "excel.png"  # nazwa pliku obrazu
                    #st.image(obraz_excel)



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
                if st.session_state.get("df") is not None:
                    if st.button("Zatwierdź dane"):
                        st.session_state.rw_df = st.session_state.df.copy()
                        
            

        st.subheader("Uzupełnianie danych finansowych")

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
        if st.session_state.get("df") is not None:
            if st.button("Zatwierdź dane"):
                if st.session_state.rw_method == 'Standardowy Porównawczy':
                    # Wywołanie funkcji transformującej
                    st.session_state.rw_df = transform_rw(st.session_state.df.copy())
                        
                else:
                    st.session_state.rw_df = st.session_state.df.copy()
                st.success("Dane zostały zatwierdzone!")
                


    if __name__ == "__main__":
        main()
elif is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") not in emails_list:
        st.warning("Twoje konto nie ma dostępu do tej aplikacji :/")
else:
    st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")