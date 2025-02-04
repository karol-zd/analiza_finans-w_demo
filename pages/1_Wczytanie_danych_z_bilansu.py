import streamlit as st
import pandas as pd
from utils import dataframe_manipulation
from openai import OpenAI

import auth  # import modułu autoryzacji

# Sprawdzenie, czy użytkownik wpisał poprawne hasło
auth.check_password()

st.logo("logo_klb.png")

def main():
    st.header("Wczytanie danych z Bilansu")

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
                    st.error(f"Błąd w pliku {uploaded_file.name}: {e}")

                # Update progress bar
                progress_percentage = int(((i + 1) / total_files) * 100)
                progress_bar.progress(progress_percentage)

            # 3. Concatenate all dataframes if everything went well
            if modified_dfs:
                concatenated_df = pd.concat(modified_dfs, ignore_index=True)
                #st.write("Przetworzony i połączony DataFrame:")
                #st.dataframe(concatenated_df)
                st.session_state.concatenated_df = concatenated_df

            # Optionally, a success message
            st.success("Przetwarzanie zakończone! Możesz już przejść do następnego etapu.")

if __name__ == "__main__":
    main()
