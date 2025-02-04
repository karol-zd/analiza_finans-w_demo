import streamlit as st
import pandas as pd
from utils import dataframe_manipulation
import auth  # import modułu autoryzacji

# Sprawdzenie, czy użytkownik wpisał poprawne hasło
auth.check_password()

st.logo("logo_klb.png")

def main():
    st.header("Wczytanie danych z Rachunku Wyników")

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

                # Update progress bar
                progress_percentage = int(((i + 1) / total_files) * 100)
                progress_bar.progress(progress_percentage)

            # 3. Concatenate final DataFrame
            if modified_dfs:
                rw_concatenated_df = pd.concat(modified_dfs, ignore_index=True)
                #st.write("Przetworzony i połączony DataFrame:")
                #st.dataframe(rw_concatenated_df)
                st.session_state.rw_concatenated_df = rw_concatenated_df

            st.success("Przetwarzanie zakończone! Możesz już przejść do Analizy :)")

if __name__ == "__main__":
    main()
