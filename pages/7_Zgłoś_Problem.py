import os
import streamlit as st
import pandas as pd
import re
from supabase import create_client, Client
from dotenv import load_dotenv
from datetime import date,datetime
import math
import stripe

# Konfiguracja Supabase
load_dotenv()
url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_KEY")
stripe_key: str = os.getenv("STRIPE_API_KEY")
supabase: Client = create_client(url, key)

stripe.api_key = stripe_key

st.set_page_config(layout="wide")
st.logo("logo_klb.png")

is_logged_in = st.user.get("is_logged_in")
if is_logged_in == False:
    st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")
    st.stop()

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
    def create_customer_portal_session(email):
        try:
            # Szukamy klienta w Stripe
            customers = stripe.Customer.list(email=email, limit=1)
            if not customers.data:
                return None # Jeśli nie ma go w Stripe, zwraca None
                
            customer_id = customers.data[0].id
            session = stripe.billing_portal.Session.create(
                customer=customer_id,
                return_url="https://finance-analyzer-cfo-klb-iptxw.ondigitalocean.app/", 
            )
            return session.url
        except Exception as e:
            # Wypisz błąd w konsoli, żebyś widział co jest nie tak
            print(f"DEBUG: Błąd portalu: {e}")
            return None

    def bug_report_form():
        st.subheader("🐞 Zgłoś problem lub sugestię")
        st.write("Twoje zgłoszenie pomoże nam ulepszyć analizy finansowe.")

        # Kategorie dopasowane do Twojej aplikacji
        bug_categories = [
            "Błąd wczytywania pliku (Excel/CSV)",
            "Trudności we wklejeniu danych",
            "Niezgodność w obliczeniach finansowych",
            "Problem z generowaniem wykresów",
            "Problem z logowaniem / uprawnieniami",
            "Powolne działanie aplikacji",
            "Sugestia ulepszenia",
            "Inne"
        ]

        with st.form("bug_report_form", clear_on_submit=True):
            # Wybór kategorii
            category = st.selectbox("Typ problemu", options=bug_categories)
            
            # Opis problemu
            description = st.text_area(
                "Opisz błąd", 
                placeholder="Np. Podczas wgrywania pliku excel wyskakuje błąd: 'IndexError: list index out of range'.",
            )

            submit_button = st.form_submit_button("Wyślij zgłoszenie")

            if submit_button:
                if not description:
                    st.error("Proszę podaj opis problemu przed wysłaniem.")
                else:
                    try:
                        user_id = current_uuid

                        # Przygotowanie danych do zapisu
                        data = {
                            "user_id": user_id,
                            "category": category,
                            "description": description
                        }

                        # Wysłanie do bazy
                        response = supabase.table("bug_reports").insert(data).execute()

                        st.success("Dziękujemy! Zgłoszenie zostało zapisane. Zajmiemy się tym jak najszybciej.")
                        st.balloons()
                        
                    except Exception as e:
                        st.error(f"Wystąpił błąd podczas wysyłania: {e}")

    # Uruchomienie formularza
    bug_report_form()

    # Sprawdzamy, czy w ogóle mamy maila użytkownika
    if is_logged_in and dummy_email:
        portal_url = create_customer_portal_session(dummy_email)
        
        if portal_url:
            st.divider()
            st.link_button("⚙️ Zarządzaj subskrypcją", portal_url, use_container_width=True)
        else:
            # DEBUG: Jeśli portal_url jest None, wyświetl to (potem usuń tę linię)
            st.sidebar.caption(f"Nie znaleziono profilu Stripe dla: {dummy_email}")

if __name__ == "__main__":
    main() 