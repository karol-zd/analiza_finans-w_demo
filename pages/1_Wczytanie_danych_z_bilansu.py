import streamlit as st
import pandas as pd
from utils import dataframe_manipulation , mikro_bilans_conversion , mały_bilans_conversion,transform_large_bilans
from openai import OpenAI

import auth  # import modułu autoryzacji

# Sprawdzenie, czy użytkownik wpisał poprawne hasło
auth.check_password()
st.set_page_config(layout="wide")
st.logo("logo_klb.png")

def main():
    if "df1" not in st.session_state:
            st.session_state.df1 = None
    
    st.header("Wczytanie danych z Bilansu")
    if "error" not in st.session_state:
        st.session_state.error = None

    st.session_state.liczba_okresow = None

     # Add accounting method selection
    accounting_method = st.radio(
        "Wybierz metodę sporządzania bilansu:",
        ("Standardowy bilans","Mały Bilans","Mikro Bilans"),
        index=0,
        key="accounting_method"
    )
    if accounting_method == "Standardowy bilans":
        st.session_state.bilans_method = 'standardowy bilans'

        nazwy_pozycji= [
             "Aktywa Trwałe", "Wartości niematerialne i prawne", "Koszty zakończonych prac rozwojowych", "Wartosc firmy", "Inne wartości niematerialne i prawne", "Zaliczki na wartości niematerialne i prawne", "Rzeczowe Aktywa trwałe", "Środki trwałe", "grunty (w tym prawo użytkowania wieczystego gruntu)", "budynki, lokale, prawa do lokali i obiekty inżynierii lądowej i wodnej", "urządzenia techniczne i maszyny", "środki transportu", "inne środki trwałe", "Środki trwałe w budowie", "Zaliczki na środki trwałe w budowie", "Należności długoterminowe", "Od jednostek powiązanych", "Od pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale",
             "Od pozostałych jednostek", "Inwestycje długoterminowe", "Nieruchomości", "Wartości niematerialne i prawne", "Długoterminowe aktywa finansowe", "w jednostkach powiązanych", "udziały lub akcje", "inne papiery wartościowe", "udzielone pożyczki", "inne długoterminowe aktywa finansowe", "w pozostałych jednostkach, w których jednostka posiada zaangażowanie w kapitale", "udziały lub akcje", "inne papiery wartościowe", "udzielone pożyczki", "inne długoterminowe aktywa finansowe", "w pozostałych jednostkach", "udziały lub akcje", "inne papiery wartościowe", "udzielone pożyczki", "inne długoterminowe aktywa finansowe", "Inne inwestycje długoterminowe", "Długoterminowe rozliczenia międzyokresowe", "Aktywa z tytułu odroczonego podatku dochodowego", "Inne rozliczenia międzyokresowe", "Aktywa obrotowe", "Zapasy", "Materiały", "Półprodukty i produkty w toku", "Produkty gotowe", "Towary", "Zaliczki na dostawy i usługi", "Należności krótkoterminowe", "Należności od jednostek powiązanych",
             "z tytułu dostaw i usług, o okresie spłaty:", "do 12 miesięcy", "powyżej roku", "inne", "Należności od pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale", "z tytułu dostaw i usług, o okresie spłaty:", "do 12 miesięcy", "powyżej 12 miesięcy", "inne", "Należności od pozostałych jednostek", "z tytułu dostaw i usług, o okresie spłaty:", "do 12 miesięcy", "powyżej 12 miesięcy", "z tytułu podatków, dotacji, ceł, ubezpieczeń społecznych i zdrowotnych oraz innych tytułów publicznoprawnych", "inne", "dochodzone na drodze sądowej", "Inwestycje krótkoterminowe", "Krótkoterminowe aktywa finansowe", "w jednostkach powiązanych", "udziały lub akcje", "inne papiery wartościowe",
             "udzielone pożyczki", "inne krótkoterminowe aktywa finansowe", "w pozostałych jednostkach", "udziały lub akcje", "inne papiery wartościowe", "udzielone pożyczki", "inne krótkoterminowe aktywa finansowe", "środki pieniężne i inne aktywa pieniężne", "środki pieniężne w kasie i na rachunkach", "inne środki pieniężne", "inne aktywa pieniężne", "Inne inwestycje krótkoterminowe", "Krótkoterminowe rozliczenia międzyokresowe", "Należne wpłaty na kapitał (fundusz) podstawowy", "Udziały (akcje) własne", "Suma", "Kapitał (fundusz) własny", "Kapitał (fundusz) podstawowy", "Kapitał (fundusz) zapasowy, w tym:",
             "nadwyżka wartości sprzedaży (wartości emisyjnej) nad wartością nominalną udziałów (akcji)", "Kapitał (fundusz) z aktualizacji wyceny, w tym:", "z tytułu aktualizacji wartości godziwej", "Pozostałe kapitały (fundusze) rezerwowe, w tym:", "tworzone zgodnie z umową (statutem) spółki", "na udziały (akcje) własne", "Zysk (strata) z lat ubiegłych", "Zysk (strata) netto", "Odpisy z zysku netto w ciągu roku obrotowego (wielkość ujemna)", "Zobowiązania i rezerwy na zobowiązania", "Rezerwy na zobowiązania", "Rezerwa z tytułu odroczonego podatku dochodowego", "Rezerwa na świadczenia emerytalne i podobne", "długoterminowa",
             "krótkoterminowa", "Pozostałe rezerwy", "długoterminowe", "krótkoterminowe", "Zobowiązania długoterminowe", "Wobec jednostek powiązanych", "Wobec pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale", "Wobec pozostałych jednostek", "kredyty i pożyczki", "z tytułu emisji dłużnych papierów wartościowych", "inne zobowiązania finansowe", "zobowiązania wekslowe", "inne", "Zobowiązania krótkoterminowe", "Zobowiązania wobec jednostek powiązanych", "z tytułu dostaw i usług, o okresie wymagalności:", "do 12 miesięcy", "powyżej 12 miesięcy", "inne", "Zobowiązania wobec pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale", "z tytułu dostaw i usług, w okresie wymagalności:", "do 12 miesięcy", "powyżej 12 miesięcy", "inne", "Zobowiązania wobec pozostałych jednostek", "kredyty i pożyczki", "z tytułu emisji dłużnych papierów wartościowych", "inne zobowiązania finansowe", "z tytułu dostaw i usług, o okresie wymagalności:", "do 12 miesięcy", "powyżej 12 miesięcy", "zaliczki otrzymane na dostawy i usługi", "zobowiązania wekslowe", 
             "z tytułu podatków, ceł, ubezpieczeń społecznych i zdrowotnych oraz innych tytułów publicznoprawnych", "z tytułu wynagrodzeń", "inne", "Fundusze specjalne", "Rozliczenia międzyokresowe", "Ujemna wartość firmy", "Inne rozliczenia międzyokresowe", "długoterminowe", "krótkoterminowe", "Suma"
        ]



        uploaded_files = st.file_uploader(
            "Wybierz pliki Excel (Bilans)",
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
                            page="Wczytanie danych z bilansu"
                        )
                        modified_dfs.append(modified_df)

                    except Exception as e:
                        st.error(f"Błąd podczas przetwarzania, proszę skorzystać z drugiej opcji")
                        st.session_state.error = 'True'
                    # Update progress bar
                    progress_percentage = int(((i + 1) / total_files) * 100)
                    progress_bar.progress(progress_percentage)

                # 3. Concatenate all dataframes if everything went well
                if modified_dfs:
                    concatenated_df = pd.concat(modified_dfs, ignore_index=True)
                    #st.write("Przetworzony i połączony DataFrame:")
                    #st.dataframe(concatenated_df)
                    st.session_state.concatenated_df = concatenated_df
                    st.dataframe(concatenated_df)

                


    if accounting_method == "Mikro Bilans":
        st.session_state.bilans_method = 'mikro bilans'
        nazwy_pozycji = [
            "Aktywa trwałe, w tym środki trwałe", "Aktywa obrotowe, w tym:", "-zapasy", "-należności krótkoterminowe", "Należne wpłaty na kapitał (fundusz) podstawowy", "Udziały (akcje) własne", "Aktywa razem", "Kapitał (fundusz) własny, w tym:", "-kapitał (fundusz) podstawowy", "Zobowiązania i rezerwy na zobowiązania, w tym:", "-rezerwy na zobowiązania", "-zobowiązania z tytułu kredytów i pożyczek", "Pasywa razem"
        ]
        uploaded_files = st.file_uploader(
            "Wybierz pliki Excel (Bilans)",
            type=["xlsx", "xls"],
            accept_multiple_files=False
        )

        if uploaded_files:
        
                # 1. Initialize progress bar
                progress_bar = st.progress(0)
                total_files = 1

                # 2. Loop through uploaded files
                if st.button("Konwertuj dane"):
                    try:
                        df = pd.read_excel(uploaded_files)
                        modified_df = mikro_bilans_conversion(
                            df
                        )
                        st.write("Przetworzony DataFrame:")
                        st.dataframe(modified_df)
                        st.session_state.modified_df = modified_df
                        st.success("Przetwarzanie zakończone! Możesz już przejść do następnego etapu.")
                    except Exception as e:
                        st.error(f"Błąd podczas przetwarzania, proszę skorzystać z drugiej opcji")
                        st.session_state.error = 'True'



    if accounting_method == "Mały Bilans":
        st.session_state.bilans_method = 'mały bilans'
        nazwy_pozycji=[
            "Aktywa trwałe", "Wartości niematerialne i prawne", "Rzeczowe aktywa trwałe, w tym:", "środki trwałe", "środki trwałe w budowie", "Należności długoterminowe", "Inwestycje długoterminowe, w tym:", "nieruchomości", "długoterminowe aktywa finansowe", "Długoterminowe rozliczenia międzokresowe", "Aktywa obrotowe", "Zapasy", "Należności krótkoterminowe, w tym:", "z tytułu dostaw i usług, w tym:", "do 12 miesięcy", "powyżej 12 miesięcy", "Inwestycje krótkoterminowe. w tym:", "krótkoterminowe aktywa finansowe, w tym:", "środki pieniężne w kasie i na rachunkach", "Krótkoterminowe rozliczenia międzyokresowe", "Należne wpłaty na kapitał (fundusz) podstawowy", "Udział (akcje) własne", "AKTYWA razem (suma poz. A i B i C i D)", "Kapitał (fundusz) własny", "Kapitał (fundusz) podstawowy", "Kapitał (fundusz) zapasowy, w tym:", "nadwyżka wartości sprzedaży (wartości emisyjnej) nad wartością nominalną udziałów (akcji)", "Kapitał (fundusz) z aktualizacji wyceny, w tym:", "z tytułu aktualizacji wartości godziwej", "Pozostałe kapitały (fundusze) rezerwowe", "Zysk (strata) z lat ubiegłych", "Zysk (strata) netto", "Odpisy z zysku netto w ciągu roku obrotowego(wielkość ujemna)", "Zobowiązania i rezerwy na zobowiązania", "Rezerwy na zobowiązania, w tym:", "rezerwa na świadczenia emerytalne i podobne", "Zobowiązania długoterminowe, w tym:", "z tytułu kredytów i pożyczek", "Zobowiązania krótkoterminowe, w tym:", "z tytułu kredytów i pożyczek", "z tytułu dostaw i usług, w tym:", "do 12 miesięcy", "powyżej 12 miesięcy", "fundusze specjalne", "Rozliczenia międzyokresowe", "PASYWA razem (suma poz. A i B)"
        ]
        uploaded_files = st.file_uploader(
            "Wybierz pliki Excel (Bilans)",
            type=["xlsx", "xls"],
            accept_multiple_files=False
        )

        if uploaded_files:
            total_files = 1
            progress_bar = st.progress(0)
                
                # 2. Loop through uploaded files
            if st.button("Konwertuj dane"):
                try:
                    df = pd.read_excel(uploaded_files)
                    modified_df = mały_bilans_conversion(
                        df
                    )
                    st.write("Przetworzony DataFrame:")
                    st.dataframe(modified_df)
                    st.session_state.modified_df = modified_df
                except Exception as e:
                    st.error(f"Błąd podczas przetwarzania, proszę skorzystać z drugiej opcji")
                    st.session_state.error = 'True'
                st.success("Przetwarzanie zakończone! Możesz już przejść do następnego etapu.")

    if st.session_state.error == "True":
        st.title("Uzupełnianie danych finansowych")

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
            obraz_excel = "excel.png"  # nazwa pliku obrazu
            st.image(obraz_excel)

        # Wybór liczby okresów (np. miesięcy)
        if st.session_state.bilans_method == 'standardowy bilans':
            liczba_okresow = st.selectbox("Ile punktów danych chcesz dodać (np. miesięcy)?", list(range(1, 13)))
            st.session_state.liczba_okresow = liczba_okresow
        if st.session_state.bilans_method == 'mały bilans'or st.session_state.bilans_method == 'mikro bilans':
            st.session_state.liczba_okresow = 1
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
            if st.button("Zatwierdź dane"):
                if st.session_state.bilans_method == 'mały bilans' or st.session_state.bilans_method == 'mikro bilans':
                    st.session_state.df_bilans = st.session_state.df1.copy()
                else:
                     st.session_state.df_bilans = transform_large_bilans(st.session_state.df1)
        
                st.dataframe(st.session_state.df_bilans)
                st.success("Dane zostały zatwierdzone!")


if __name__ == "__main__":
    main()
