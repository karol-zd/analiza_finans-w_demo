import streamlit as st
import auth  # import modułu autoryzacji

# Sprawdzenie, czy użytkownik wpisał poprawne hasło
auth.check_password()

st.logo("logo_klb.png")


def main():
    st.header("Rachunek + Bilans")


    if 'rw_concatenated_df' in st.session_state and 'concatenated_df' in st.session_state:
        st.info("Oto wskaźniki z twojego bilansu i rachunku wyników:")

    c1,c2 = st.columns(2)
    with c1:
        if 'rw_concatenated_df' not in st.session_state:
            st.warning("Najpierw wczytaj dane z Rachunku Wyników i Bilansu")
            return

        df_rw = st.session_state.rw_concatenated_df
  
    with c2:
        if 'concatenated_df' not in st.session_state:
            st.warning("Najpierw wczytaj dane z Bilansu i Rachunku Wyników")
            return

        df = st.session_state.concatenated_df
    



# Wyciąganie danych z ostatniego miesiąca dla bilansu
    df['miesiąc'] = df['miesiąc'].astype(int)

    # 1. Find the maximum year
    max_year = df['rok'].max()
    df_filtered_by_year = df[df['rok'] == max_year]

    # 2. Find the maximum month
    df_max_month = df_filtered_by_year['miesiąc'].max()
    df = df_filtered_by_year[df_filtered_by_year['miesiąc'] == df_max_month]

# Wyciąganie danych z ostatniego miesiąca dla rzis
    df_rw['miesiąc'] = df_rw['miesiąc'].astype(int)

    # 1. Find the maximum year
    rw_max_year = df_rw['rok'].max()
    rw_filtered_by_year = df_rw[df_rw['rok'] == rw_max_year]

    # 2. Find the maximum month
    rw_max_month = rw_filtered_by_year['miesiąc'].max()
    df_rw = rw_filtered_by_year[rw_filtered_by_year['miesiąc'] == rw_max_month]






    #wczytanie zmiennych
    zobowiazania_dlugie = df[df['Longest String'] == "Zobowiązania długoterminowe"]['Value'].values[0]
    zobowiazania_krotkie = df[df['Longest String'] == "Zobowiązania krótkoterminowe"]['Value'].values[0]
    zobowiazania = zobowiazania_dlugie + zobowiazania_krotkie
    zysk_ze_sprzedazy = df_rw[df_rw['Longest String'] == "Zysk (strata) ze sprzedaży (A-B)"]['Value'].values[0]
    amortyzacja = df_rw[df_rw['Longest String'] == "Amortyzacja"]['Value'].values[0]
    przychody_ze_sprzedazy = df_rw[df_rw['Longest String'] == "Przychody netto ze sprzedaży i zrównane z nimi, w tym:"]['Value'].values[0]
    nal_dostawy = df[df['Longest String'] == "z tytułu dostaw i usług, o okresie spłaty:"]['Value'].sum()
    zapasy = df[df['Longest String'] == "Zapasy"]['Value'].values[0]
    zobowiazania_kr = df[df['Longest String'] == "Zobowiązania krótkoterminowe"]['Value'].values[0]
    aktywa_obrotowe = df[df['Longest String'] == "Aktywa obrotowe"]['Value'].values[0]
    aktywa_ogolem = df[(df['a/p'] == 'Aktywa') & (df['Longest String'] == 'Suma')]['Value'].values[0]

    #obliczenie wskaźników
    Wskaźnik_możliwości_spłaty_zadłużenia = zobowiazania / (zysk_ze_sprzedazy + amortyzacja)
    rotacja_należności = nal_dostawy * 365 / przychody_ze_sprzedazy
    rotacja_zapasów = zapasy * 365 / przychody_ze_sprzedazy
    rotacja_zob_bieżących = zobowiazania_krotkie * 365 / przychody_ze_sprzedazy
    rotacja_a_ogółem = przychody_ze_sprzedazy / aktywa_ogolem
    rotacja_a_obrotowych = przychody_ze_sprzedazy / aktywa_obrotowe

    #wyznaczenie optymalnych wartości
    optimal_spłata_zadłużenia = '<5'
    optimal_rot_nal = '30-90 dni'
    optimal_rot_zob_bież = '30-90 dni'
    optimal_rot_zapasów = '30-120 dni'
    optimal_rot_a_ogółem = '1-2 razy w ciągu roku'
    optimal_rot_a_obro = '2-4 razy w ciągu roku'

    col1,col2,col3 = st.columns([2,2,2])

    with col1:
       st.metric("#### Wskaźnik możliwości spłaty zadłużenia", f"{Wskaźnik_możliwości_spłaty_zadłużenia:.2f}")
       st.markdown(f"<font color='purple'>**Optymalna wartość:** {optimal_spłata_zadłużenia}</font>", unsafe_allow_html=True)


       st.metric("#### Rotacja należności w dniach", f"{rotacja_należności:.2f}")
       st.markdown(f"<font color='purple'>**Optymalna wartość:** {optimal_rot_nal}</font>", unsafe_allow_html=True)
      
    with col2:
        st.metric("#### Rotacja zapasów w dniach", f"{rotacja_zapasów:.2f}")
        st.markdown(f"<font color='purple'>**Optymalna wartość:** {optimal_rot_zapasów}</font>", unsafe_allow_html=True)

        st.metric("#### Rotacja zobowiązań bieżących w dniach", f"{rotacja_zob_bieżących:.2f}")
        st.markdown(f"<font color='purple'>**Optymalna wartość:** {optimal_rot_zob_bież}</font>", unsafe_allow_html=True)


    with col3:
        st.metric("#### Rotacja aktywów ogółem", f"{rotacja_a_ogółem:.2f}")
        st.markdown(f"<font color='purple'>**Optymalna wartość:** {optimal_rot_a_ogółem}</font>", unsafe_allow_html=True)

        st.metric("#### Rotacja aktywów obrotowych", f"{rotacja_a_obrotowych:.2f}")
        st.markdown(f"<font color='purple'>**Optymalna wartość:** {optimal_rot_a_obro}</font>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()
