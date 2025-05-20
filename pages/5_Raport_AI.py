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
             st.warning("Bilans i rachunek wyników nie zostały wczytane. Nie da się sporządzić raportu.")
             st.stop()

        if "json_bilans" not in st.session_state or 'json_rw' not in st.session_state:
            if "json_bilans" not in st.session_state:
                st.info("Wczytane są dane z RZiS ale nie ma danych z Bilansu, raport może zostać wygenerowany ale nie będzie pełny, jeżeli chcesz, uzupełnij dane")
                json_bilans = None
            if "json_rw" not in st.session_state:
                st.info("Wczytane są dane z Bilansu ale nie ma danych z RZiS, raport może zostać wygenerowany ale nie będzie pełny, jeżeli chcesz, uzupełnij dane")
                json_rw = None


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


            prompt1=f"wymien te dane{kontekst_str}, co jest tam napisane?"
        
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
            st.session_state.generated_raport = None
            @observe()
            def generate_financial_raport():
                with st.spinner("Generowanie raportu..."):
                    try:
                        response = openai_client.chat.completions.create(
                            model="gpt-4o-mini",  
                            messages=[{"role": "user", "content": prompt}]
                        )
                        csh_text = response.choices[0].message.content
                        st.session_state.generated_raport = csh_text
                    except Exception as e:
                        st.error(f"Błąd przy komunikacji z OpenAI: {str(e)}")
                        st.session_state.generated_raport = None

            if st.button('Pobierz raport finansowy'):
                generate_financial_raport()

            if st.session_state.generated_raport:
                st.write(st.session_state.generated_raport)






    if __name__ == "__main__":
        main()
elif is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") not in emails_list:
        st.warning("Twoje konto nie ma dostępu do tej aplikacji :/")
else:
    st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")