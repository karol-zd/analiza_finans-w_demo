import openai
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from langfuse.decorators import observe
from langfuse import openai
import json
import os
from dotenv import load_dotenv
import fpdf

load_dotenv()
openai_client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])

st.set_page_config(layout='wide')

emails_list = [
    "zdankowski.karol@gmail.com",
    'mpretki@fairpackaging.pl',
    'j.kalus@kancelaria-klb.pl',
    'a.wszolek@kancelaria-klb.pl',
]

is_logged_in = st.experimental_user.get("is_logged_in")
if is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") in emails_list:

    def main():
        st.title("Raport AI")
        st.text("Wypełnij formularz i wygeneruj raport")
        if "json_bilans" not in st.session_state and 'json_rw' not in st.session_state:
             st.warning("Sporządzenie raportu jest możliwe tylko po wczytaniu danych z Bilansu oraz RZiS , oraz po przejsciu przez zakładki z analizą.")
             st.stop()

        if "json_bilans" not in st.session_state or 'json_rw' not in st.session_state:
            if "json_bilans" not in st.session_state:
                st.info("Wczytane są dane z RZiS ale nie ma danych z Bilansu, raport może zostać wygenerowany ale nie będzie pełny, jeżeli chcesz, uzupełnij dane")
                json_bilans = None
            if "json_rw" not in st.session_state:
                st.info("Wczytane są dane z Bilansu ale nie ma danych z RZiS, raport może zostać wygenerowany ale nie będzie pełny, jeżeli chcesz, uzupełnij dane")
                json_rw = None


        if 'kontekst_data' not in st.session_state:
            kontekst_str=None

        if "json_bilans" in st.session_state or 'json_rw' in st.session_state:

            if "json_bilans" in st.session_state:
                json_bilans = st.session_state.json_bilans
            if 'json_rw' in st.session_state:
               # json_rw = json.dumps(st.session_state.json_rw)
                json_rw = st.session_state.json_rw

            # 1) Zainicjalizuj domyślne klucze w session_state (tylko raz)
            if 'kontekst_data' not in st.session_state:
                st.session_state.kontekst_data = {
                    "Branża": None,
                    "Ilość pracowników": None,
                    "Kontekst": None
                }

            # 2) Definiujemy funkcję callback, która zapisze dane po submitcie
            def zapisz_dane():
                st.session_state.kontekst_data = {
                    "Branża": st.session_state.branża,
                    "Ilość pracowników": st.session_state.wielkosc,
                    "Kontekst": st.session_state.kontekst
                }

            # 3) Rysujemy formularz
            with st.form("formularz", clear_on_submit=False):
                st.selectbox(
                    "Branża",
                    ["IT", "Finanse", "Produkcja", "Usługi", "Handel", "Nieruchomości",
                    "Inżynieria", "Agencja Marketingowa", "Handel/E-commerce",
                    "Software House", "Firma Usługowa", "SaaS",
                    "Inna (Wpisz ją wtedy do pola 'Kontekst')"],
                    key="branża",
                    placeholder="Wybierz branżę"
                )
                st.selectbox(
                    "Ilość pracowników",
                    ["JDG", "2-10", "11-50", "51-150", "151-300", "301-500",
                    "501-1000", "Więcej niż 1000"],
                    key="wielkosc",
                    placeholder="Wybierz wielkość"
                )
                st.text_area(
                    "Dodaj kontekst o firmie",
                    height=100,
                    placeholder='Tutaj wpisz pare słów o firmie, jak nie masz pomysłu - możesz pominąć ten krok i po prostu zatwierdzić formularz',
                    key="kontekst"
                )

                # 4) Formularz wywoła zapisz_dane() przy submitcie
                st.form_submit_button("Zatwierdź dane", on_click=zapisz_dane)

            # 5) Dopiero teraz odczytujemy i wyświetlamy zapisane dane
            if st.session_state.kontekst_data["Branża"] is not None:
                kontekst_str = json.dumps(st.session_state.kontekst_data, ensure_ascii=False)
                kontekst_str = st.session_state.kontekst_data

            prompt2= f"""
            You are a world-class financial analyst with over 5 years of CFO-level experience. Using *only* the data provided in the following variables make a financial raport in Polish:

            • {json_bilans} – zawiera wszystkie dostępne dane z bilansu, wraz z metadanymi o okresach, obliczonymi wskaźnikami i surowymi wartościami na wykresach czasowych.  
            • {json_rw} – zawiera wszystkie dostępne dane z rachunku wyników, wraz z metadanymi o okresach, obliczonymi wskaźnikami i surowymi wartościami na wykresach czasowych.  
            • {kontekst_str} – podstawowe informacje o firmie (branża, model biznesowy, cele strategiczne).

            **Zadanie:**  
            1. **Wstęp / Executive Summary**  
            - Krótkie podsumowanie najważniejszych wniosków (2–3 zdania), z uwzględnieniem kondycji finansowej i kluczowych sygnałów ostrzegawczych.  

            2. **Analiza Bilansu**  
            - Omów strukturę aktywów i pasywów, wskaźniki płynności, zadłużenia i kapitału.  
            - Wskaż zarówno mocne punkty (np. wzrost kapitału obrotowego), jak i obszary do poprawy (np. nadmierne zadłużenie krótkoterminowe).  

            3. **Analiza Rachunku Wyników**  
            - Przeanalizuj przychody, koszty i marże (brutto, operacyjną, netto).  
            - Zidentyfikuj trendy: rosnące/kurczące się koszty, fluktuacje marż.  

            4. **Wnioski Łączące Obie Analizy**  
            - Porównaj wskaźniki z bilansu i rachunku wyników (np. rotacja aktywów vs. przychody).  
            - Jeśli jedna z sekcji (`json_bilans` lub `json_rw`) jest pusta lub niekompletna, wykonaj analizę na podstawie dostępnych danych i wyraźnie o tym poinformuj.  

            5. **Wykrywanie Anomalii**  
            - Sprawdź, czy aktywa równe są pasywom; czy płynność obrotowa nie schodzi poniżej bezpiecznego progu; czy nie występują nagłe skoki lub spadki w kluczowych wskaźnikach.  
            - Jeżeli wykryjesz nieprawidłowości, zasugeruj wykonanie *audytu księgowego*.

            6. **Wskazówki Branżowe**  
            - Dopasowane do `kontekst_str`: co w tej branży jest standardem, gdzie inne firmy zwykle inwestują, jakie KPI śledzą.

            7. **Konkretnie Spersonalizowane Wdrożenie**  
            - Dla każdego kluczowego wniosku:  
                - *Co dokładnie zrobić* (np. renegocjacja warunków kredytu, optymalizacja zapasów o X%, redukcja kosztu COGS o Y zł),  
                - *Kto w organizacji* (finanse, operacje, sprzedaż) odpowiada za zadanie,  
                - *Harmonogram* w miesiącach,  
                - *Oczekiwany efekt finansowy* (np. +2 pp marży EBITDA, oszczędność 100 tys. PLN/rok).

            8. **Prognoza Długoterminowa**  
            - Powiąż obserwowane trendy z ryzykami (np. „Jeżeli marża EBITDA nie wzrośnie o co najmniej 1 pkt proc. w ciągu 6 mies., firma może stanąć przed ryzykiem niewypłacalności do 2025-12-31”).  
            - Podaj konkretne terminy i liczby.

            9. **Dodatkowe Uwagi**  
            - Jeżeli uważasz, że warto zwrócić uwagę na inne kwestie (np. sezonowość, wpływ makroekonomii, potrzeba hedge’u walutowego) – dodaj własny akapit.

            **Styl i ton:**  
            Profesjonalny, decyzyjny, ale przystępny – jak rekomendacja dla zarządu. Używaj konkretów i liczb, unikaj ogólników.

            **Uwaga techniczna:**  
            Jeżeli chcesz obliczyć dodatkowy wskaźnik lub wykonać nietypową analizę (np. Du Pont Analysis), poinformuj w raporcie, że obliczenia zostały wykonane na podstawie dostępnych danych, i pokaż formułę.


            """
            

            prompt1= f"""
            **Zadanie:** 
            Stwórz profesjonalną analizę finansową łączącą dane z {json_bilans} i {json_rw} (uwzględnij przypadki gdy brakuje jednego źródła). Wykorzystaj {kontekst_str} do personalizacji. Raport ma być ekstraktem decyzyjnym dla zarządu - konkretny, operacyjny i strategiczny.

            **Wymagania:**
            1. Weryfikacja spójności danych:
            - Natychmiast sprawdź czy aktywa = pasywa w każdym okresie
            - Zidentyfikuj okresy z anomaliami (np. >15% zmiana YoY bez logicznego uzasadnienia w RW)
            - Jeśli znajdziesz niepokojące zjawiska → rekomenduj audyt księgowy w punkcie 5.2

            2. Analiza merytoryczna:
            - Porównaj kluczowe wskaźniki z branżą z kontekst_str (np. marże, rotacje, płynność itp.)
            - Wskaż 3 najsilniejsze i 3 najsłabsze strony firmy z dowodami z wykresów
            - Zidentyfikuj 2-3 punkty krytyczne (np. spadająca płynność + rosnące zobowiązania)

            3. Rekomendacje wdrożeniowe:
            - Dla każdej słabości → konkretny action plan z timeline'm (np. "Renegocjuj warunki za płatności w najbliższym miesiącu z dostawcami - efekt: poprawa Wolnych przepływów pieniężnych  o 20% w następnym kwartale")
            - Dla mocnych stron → plan utrzymania/eskalacji (np. "Zwiększ o 40% twoją marżę brutto poprzez...")
            - Prognoza skutków braku działań (np. "Przy obecnym 'burn rate' rezerwy gotówki wyczerpią się do 3 miesięcy")

            4. Format raportu:
            [Executive Summary: 3 zdania z esencją]
            [Analiza strategiczna: tabele porównawcze wskaźników z porządanymi wartościami/optymalnymi]
            [Diagnoza problemów: powiąż z konkretnymi pozycjami w bilansie/RW]
            [Scenariusze: najlepszy/neutralny/najgorszy case z harmonogramami]
            [Sygnatura ryzyk: lista kontrolna do monitorowania]

            **Reguły:**
            - Używaj TYLKO danych z podanych zmiennych - jeśli brakuje danych do obliczeń → zaznacz to wyraźnie
            - Każda teza musi mieć przypis do konkretnego wskaźnika/wykresu/okresu
            - Zakaz ogólników - każde stwierdzenie musi zawierać liczby i okresy
            - Ton: jak konsultant C-level (np. "Proponuję natychmiastową optymalizację kosztów stałych poprzez X - szacowana oszczędność: Y") 

            """


            prompt = f"""
            Jesteć CFO z 8 latami doswiadczenia w analizie rachunków finansowych i tworzeniu raportów finansowych dla zarządów firm.
            Twoje zadanie:  

            1. **Przejrzyj dane wejściowe i połącz dwa pliki json które dostaniesz i wyciągnij z obydwu wspólne wnioski (są one z tej samej firmy), informacje o firmie znajdują się tu: {kontekst_str} **  
            - Zawarte w zmiennych {json_bilans} i {json_rw} obiekty:  (jeżeli widzisz tylko jeden, trudno, i tak wykonaj analizę)
                - `metrics`albo metryki: kluczowe wskaźniki finansowe (przychody, marże, koszty, płynność, zadłużenie).  
                - `charts` albo wykresy: wykresy wizualizująće dane.  
                - `notes` albo uwagi: dodatkowe uwagi i wytyczne od użytkownika.
                -'periods' albo okresy: okresy czasowe danych , 'Kwota 1' jest zawsze tą aktualną kwotą(aktualnym okresem), a 'Kwota 2' jest kwotą z poprzedniego okresu i tak dalej kwoty 3,4,5 są te coraz dalsze

            2. **Wygeneruj raport w formacie Markdown**  
            - Sekcja 1: **Podsumowanie wykonania** (krótkie, 2–3 zdania).  
            - Sekcja 2: **Pięć kluczowych wniosków** (lista numerowana).  
            - Sekcja 3: **Rekomendacje CFO**  
                - Podpunkt A: Co poprawić (z odniesieniem do konkretnego wskaźnika lub wykresu).  
                - Podpunkt B: Co kontynuować / wzmacniać.  
            - Sekcja 4: **Wskazówki wdrożeniowe** (krótki plan działania, 2–3 kroki).

            3. **Styl i ton**  
            - Profesjonalny, decyzyjny, ale przystępny – jakbyś radził zarządowi.  
            - Używaj konkretów, unikaj ogólników.

            pamiętaj aby w analizie korzystać tylko z danych wejsciowych, jeżeli samodzielnie obliczasz jakieś wskaźniki to musisz o tym poinformować użytkownika.

            w przypadku kłócących się danych, dziwnych zależności zaproponuj audyt księgowości (np. gdy aktywa nie są równe pasywom) bo to może oznaczać błąd księgowy
            4. **Przykład odpowiedzi**  
            ```markdown
            ### Podsumowanie wykonania
            Spółka odnotowała stabilny wzrost marży brutto o 1,5 p.p., ale płynność bieżąca spadła poniżej 1,2.

            ### 5 kluczowych wniosków
            1. …  
            2. …

            ### Rekomendacje CFO
            **Co poprawić:**  
            - Poprawić cykl rotacji zapasów (wykres „Inventory Turnover”) poprzez…

            **Co kontynuować:**  
            - Utrzymuj poziom EBITDA na poziomie ≥15%.

            ### Wskazówki wdrożeniowe Spersonalizowane
            1. Ustal plan optymalizacji kapitału obrotowego.  
            2. Wdroż system monitoringu płynności w czasie rzeczywistym.
            3. W twojej branży ważne jest x więc musisz pamiętać o y
            """
            
            @observe()
            def generate_financial_raport():
                with st.spinner("Generowanie raportu..."):
                    try:
                        response = openai_client.chat.completions.create(
                            model="gpt-4o",  
                            messages=[{"role": "user", "content": prompt2}]
                        )
                        csh_text = response.choices[0].message.content
                        st.session_state.generated_raport = csh_text
                    except Exception as e:
                        st.error(f"Błąd przy komunikacji z OpenAI: {str(e)}")

            if st.button('Wygeneruj raport finansowy'):
                generate_financial_raport()

            if 'generated_raport' in st.session_state:
                st.write(st.session_state.generated_raport)


    if __name__ == "__main__":
        main()
elif is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") not in emails_list:
        st.warning("Twoje konto nie ma dostępu do tej aplikacji :/")
else:
    st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")