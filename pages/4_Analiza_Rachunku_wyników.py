import streamlit as st
import plotly.express as px
import pandas as pd

import auth  # import modułu autoryzacji

# Sprawdzenie, czy użytkownik wpisał poprawne hasło
auth.check_password()
st.set_page_config(layout="wide")

st.logo("logo_klb.png")

def main():
    st.header("Analiza Rachunku Wyników")


    if 'rw_concatenated_df' not in st.session_state and 'rw_df' not in st.session_state:
        st.warning("Najpierw wczytaj dane z Rachunku Wyników.")
        return
    if 'rw_concatenated_df' in st.session_state:
        df = st.session_state.rw_concatenated_df

        df['miesiąc'] = df['miesiąc'].astype(int)

        # 1. Max year & month
        max_year = df['rok'].max()
        filtered_by_year = df[df['rok'] == max_year]
        max_month = filtered_by_year['miesiąc'].max()
        latest_dataframe = filtered_by_year[filtered_by_year['miesiąc'] == max_month]

        c0, c1 = st.columns([2,4])
        with c0:
            necessary_values = [
                'Przychody netto ze sprzedaży i zrównane z nimi, w tym:',
                'Zysk (strata) z działalności operacyjnej (C+D-E)',
                'Zysk (strata) netto (I-J-K)'
            ]
            df1 = df[df['Longest String'].isin(necessary_values)]
            merged_df = df1.pivot_table(index='miesiąc', columns='Longest String', values='Value', aggfunc='sum')

            # Wskaźniki marż
            if 'Przychody netto ze sprzedaży i zrównane z nimi, w tym:' in merged_df.columns:
                merged_df['EBIT_Margin'] = (
                    merged_df['Zysk (strata) z działalności operacyjnej (C+D-E)'] /
                    merged_df['Przychody netto ze sprzedaży i zrównane z nimi, w tym:']
                ) * 100

                merged_df['Net_Profit_Margin'] = (
                    merged_df['Zysk (strata) netto (I-J-K)'] /
                    merged_df['Przychody netto ze sprzedaży i zrównane z nimi, w tym:']
                ) * 100

                EBIT_Margin_avg = merged_df['EBIT_Margin'].mean()
                Net_Profit_Margin_avg = merged_df['Net_Profit_Margin'].mean()

                st.metric("#### Średni Wskaźnik Marży Operacyjnej", f"{EBIT_Margin_avg:.2f}%")
                st.metric("#### Średni Wskaźnik Marży Zysku Netto", f"{Net_Profit_Margin_avg:.2f}%")

        with c1:
            # Suma przychodów
            filtered_df = df[df['Longest String'] == 'Przychody netto ze sprzedaży i zrównane z nimi, w tym:']
            fig = px.bar(
                filtered_df,
                x='miesiąc',
                y='Value',
                title='Suma Przychodów netto ze sprzedaży (m-c)',
                color_discrete_sequence=['green']
            )
            st.plotly_chart(fig)

        # TABS
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "Zysk (strata) netto",
            "Koszty działalności operacyjnej",
            "Wskaźniki zyskowności",
            "Struktura kosztów",
            "Wskaźniki zadłużenia"
        ])

        # In-code variables
        zysk_ze_sprzedazy = latest_dataframe[latest_dataframe['Longest String'] == "Zysk (strata) ze sprzedaży (A-B)"]['Value'].values[0]
        przychody_ze_sprzedazy = latest_dataframe[latest_dataframe['Longest String'] == "Przychody netto ze sprzedaży i zrównane z nimi, w tym:"]['Value'].values[0]
        zysk_na_dzialalnosci_oper = latest_dataframe[latest_dataframe['Longest String'] == "Zysk (strata) z działalności operacyjnej (C+D-E)"]['Value'].values[0]
        zysk_brutto = latest_dataframe[latest_dataframe['Longest String'] == "Zysk (strata) brutto (F+G-H)"]['Value'].values[0]
        zysk_netto = latest_dataframe[latest_dataframe['Longest String'] == "Zysk (strata) netto (I-J-K)"]['Value'].values[0]
        podatek_dochodowy = latest_dataframe[latest_dataframe['Longest String'] == "Podatek dochodowy"]['Value'].values[0]
        amortyzacja = latest_dataframe[latest_dataframe['Longest String'] == "Amortyzacja"]['Value'].values[0]
        odsetki = latest_dataframe[latest_dataframe['Longest String'] == "Odsetki, w tym:"]['Value'].values[0]
        zuzycie_mat_ene = latest_dataframe[latest_dataframe['Longest String'] == "Zużycie materiałów i energii"]['Value'].values[0]
        uslugi_obce = latest_dataframe[latest_dataframe['Longest String'] == "Usługi obce"]['Value'].values[0]
        wynagrodzenia = latest_dataframe[latest_dataframe['Longest String'] == "Wynagrodzenia"]['Value'].values[0]
        ubezpieczenia = latest_dataframe[latest_dataframe['Longest String'] == "Ubezpieczenia społeczne i inne świadczenia w tym:"]['Value'].values[0]
        koszty_rodzajowe = latest_dataframe[latest_dataframe['Longest String'] == "Koszty działalności operacyjnej"]['Value'].values[0]
        pozostałe_koszty_rodzajowe = latest_dataframe[latest_dataframe['Longest String'] == "Pozostałe koszty rodzajowe"]['Value'].values[0]

        # Tab1: Zysk netto
        with tab1:
            filtered_df = df[df['Longest String'] == 'Zysk (strata) netto (I-J-K)']
            fig = px.bar(
                filtered_df,
                x='miesiąc',
                y='Value',
                color_discrete_sequence=['green'],
                title='Zysk (strata) netto na przestrzeni czasu'
            )
            st.plotly_chart(fig)

        # Tab2: Koszty działalności operacyjnej
        with tab2:
            filtered_df = df[df['Longest String'] == 'Koszty działalności operacyjnej']
            fig = px.bar(
                filtered_df,
                x='miesiąc',
                y='Value',
                color_discrete_sequence=['red'],
                title='Koszty działalności operacyjnej na przestrzeni czasu'
            )
            st.plotly_chart(fig)

        # Tab3: Wskaźniki zyskowności
        with tab3:
            z1, z2, z3, z4, z5 = st.columns([2,2,2,2,2])

            with z1:
                marza_sprzedazy = zysk_ze_sprzedazy / przychody_ze_sprzedazy if przychody_ze_sprzedazy != 0 else 0
                st.metric("#### Marża zysku ze sprzedaży", f"{marza_sprzedazy:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 10%-30%</font>", unsafe_allow_html=True)

            with z2:
                marza_oper = zysk_na_dzialalnosci_oper / przychody_ze_sprzedazy if przychody_ze_sprzedazy != 0 else 0
                st.metric("#### Marża zysku operacyjnego", f"{marza_oper:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 10% - 20%</font>", unsafe_allow_html=True)

            with z3:
                marza_brutto = zysk_brutto / przychody_ze_sprzedazy if przychody_ze_sprzedazy != 0 else 0
                st.metric("#### Marża zysku brutto", f"{marza_brutto:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 15%-25%</font>", unsafe_allow_html=True)

            with z4:
                marza_netto = zysk_netto / przychody_ze_sprzedazy if przychody_ze_sprzedazy != 0 else 0
                st.metric("#### Marża zysku netto", f"{marza_netto:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 5%-15%</font>", unsafe_allow_html=True)

            with z5:
                efektywna_stopa_podatkowa = podatek_dochodowy / zysk_brutto if zysk_brutto != 0 else 0
                st.metric("#### Efektywna stopa podatkowa", f"{efektywna_stopa_podatkowa:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 15%-25%</font>", unsafe_allow_html=True)

        # Tab4: Struktura kosztów
        with tab4:
            m1, m2, m3 = st.columns([2,2,2])

            with m1:
                udzial_mat_ene = zuzycie_mat_ene / przychody_ze_sprzedazy if przychody_ze_sprzedazy != 0 else 0
                st.metric("#### Udział zużycia materiałów i energii", f"{udzial_mat_ene:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 20%-40%</font>", unsafe_allow_html=True)

                udzial_wyn_ubez = (ubezpieczenia + wynagrodzenia) / przychody_ze_sprzedazy if przychody_ze_sprzedazy != 0 else 0
                st.metric("#### Udział wynagrodzeń i ubezpieczeń", f"{udzial_wyn_ubez:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 30%-40%</font>", unsafe_allow_html=True)

            with m2:
                udzial_uslugi_obce = uslugi_obce / przychody_ze_sprzedazy if przychody_ze_sprzedazy != 0 else 0
                st.metric("#### Udział usług obcych", f"{udzial_uslugi_obce:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 10%-20%</font>", unsafe_allow_html=True)

                udzial_pozostale = pozostałe_koszty_rodzajowe / przychody_ze_sprzedazy if przychody_ze_sprzedazy != 0 else 0
                st.metric("#### Udział pozostałych kosztów rodzajowych", f"{udzial_pozostale:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 10%-20%</font>", unsafe_allow_html=True)

            with m3:
                udzial_wynagrodzen = wynagrodzenia / przychody_ze_sprzedazy if przychody_ze_sprzedazy != 0 else 0
                st.metric("#### Udział wynagrodzeń w przychodach", f"{udzial_wynagrodzen:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 20%-30%</font>", unsafe_allow_html=True)

                udzial_kosztow_rodz = koszty_rodzajowe / przychody_ze_sprzedazy if przychody_ze_sprzedazy != 0 else 0
                st.metric("#### Udział kosztów rodzajowych w przychodach", f"{udzial_kosztow_rodz:.2f}")
                st.markdown("<font color='purple'>**Optymalna wartość:** 60%-80%</font>", unsafe_allow_html=True)

        # Tab5: Wskaźniki zadłużenia
        with tab5:
            # Wskaźnik obsługi zadłużenia (Zysk ze sprzedaży + Amortyzacja) / Odsetki
            if odsetki != 0:
                wskaznik_obslugi_zadluzenia = (zysk_ze_sprzedazy + amortyzacja) / odsetki
            else:
                wskaznik_obslugi_zadluzenia = 0

            st.metric("#### Wskaźnik obsługi zadłużenia", f"{wskaznik_obslugi_zadluzenia:.2f}")
            st.markdown("<font color='purple'>**Optymalna wartość:** >2</font>", unsafe_allow_html=True)

    if 'rw_df' in st.session_state:
        st.write('ez')

if __name__ == "__main__":
    main()
