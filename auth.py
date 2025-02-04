import streamlit as st

# Configure main page
st.set_page_config(
    page_title="Finance Analyzer",
    page_icon="🕵🏼",
    layout="wide",
    initial_sidebar_state="expanded"
)




# Definiujemy prawidłowe hasło (pamiętaj, że to rozwiązanie nie jest zalecane w środowiskach produkcyjnych)
CORRECT_PASSWORD = "stół_z_powyłamywanymi_nogami99"

def check_password():
    # Inicjalizacja stanu sesji, jeśli jeszcze nie istnieje
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False

    # Jeśli użytkownik nie jest uwierzytelniony, wyświetlamy pole hasła
    if not st.session_state["authenticated"]:
        password = st.text_input("Podaj hasło", type="password")
        if password:
            if password == CORRECT_PASSWORD:
                st.session_state["authenticated"] = True
                st.success('Poprawne hasło , możesz przejśc dalej')
                # Opcjonalnie: możesz wymusić ponowne załadowanie strony, np.:
                # st.experimental_rerun()
            else:
                st.error("Hasło nieprawidłowe. Spróbuj ponownie.")
        # Zatrzymaj dalsze wykonywanie kodu, dopóki użytkownik się nie uwierzytelni
        st.stop()


# Sprawdzenie, czy użytkownik wpisał poprawne hasło
check_password()
