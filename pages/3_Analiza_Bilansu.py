import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
import auth  # import modułu autoryzacji

# Sprawdzenie, czy użytkownik wpisał poprawne hasło
auth.check_password()


st.logo("logo_klb.png")

def main():
    st.header("Analiza Bilansu")

    if 'concatenated_df' not in st.session_state:
        st.warning("Najpierw wczytaj dane z Bilansu")
        return

    df0 = st.session_state.concatenated_df

    # Ensure the 'miesiąc' column is integer
    df0['miesiąc'] = df0['miesiąc'].astype(int)

    # 1. Find the maximum year
    max_year = df0['rok'].max()
    filtered_by_year = df0[df0['rok'] == max_year]

    # 2. Find the maximum month
    max_month = filtered_by_year['miesiąc'].max()
    latest_dataframe = filtered_by_year[filtered_by_year['miesiąc'] == max_month]

    # Example metrics
    # -------------------------------------
    # WSKAŹNIKI: ZYSK NETTO, KAPITAŁ WŁASNY, ROE, ROA, etc.
    # Filtr for Zysk (strata) netto
    zysk_netto = df0[df0['Longest String'] == 'Zysk (strata) netto'].copy()
    kapital_wlasny = df0[df0['Longest String'] == 'Kapitał (fundusz) własny'].copy()

    merged_df = pd.merge(
        zysk_netto[['miesiąc', 'Value']],
        kapital_wlasny[['miesiąc', 'Value']],
        on='miesiąc',
        suffixes=('_zysk', '_kapital')
    )
    merged_df['ROE'] = merged_df['Value_zysk'] / merged_df['Value_kapital']

    # Filtr for Aktywa (Suma)
    aktywa_ogolem = df0[(df0['a/p'] == 'Aktywa') & (df0['Longest String'] == 'Suma')].copy()
    merged_roa = pd.merge(
        zysk_netto[['miesiąc','Value']],
        aktywa_ogolem[['miesiąc','Value']],
        on='miesiąc',
        suffixes=('_zysk','_aktywa')
    )
    merged_roa['ROA'] = merged_roa['Value_zysk'] / merged_roa['Value_aktywa']

    # Layout
    c0, c1 = st.columns([2,5])
    with c0:
        st.metric("#### Średni Wskaźnik ROE", f"{merged_df['ROE'].mean():.2f}")
        st.metric("#### Średni Wskaźnik ROA", f"{merged_roa['ROA'].mean():.2f}")

    with c1:
        # Show bar chart of Suma for a/p over time
        filtered_df = df0[df0['Longest String'].isin(['Suma'])].copy()
        filtered_df['Abs_Value'] = filtered_df['Value'].abs()
        filtered_df['Is_Negative'] = filtered_df['Value'] < 0

        fig = px.bar(
            filtered_df,
            x='miesiąc',
            y='Value',
            color='a/p',
            barmode='group',
            title='Suma Aktywów i Pasywów na przestrzeni czasu',
            text=filtered_df['Value'].apply(lambda x: f"{x:.2f}" if x >=0 else f"-{abs(x):.2f}")
        )
        fig.update_layout(yaxis_title='Wartość', xaxis_title='Miesiąc', legend_title='a/p')
        st.plotly_chart(fig)

    # Additional tabs
    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
        "Bieżąca Płynność",
        "Kapitał Własny",
        "ROE",
        "Wskaźniki zyskowności",
        "Wskaźniki zadłużenia",
        "Wskaźniki płynności",
        "Struktura aktywów obrotowych"
    ])

    # --------------------- Tab 2: Kapitał Własny
    with tab2:
        kapital_filtered_df = df0[
            (df0['a/p'] == 'Pasywa') &
            (df0['Longest String'] == 'Kapitał (fundusz) własny')
        ].copy()
        kapital_filtered_df['Abs_Value'] = kapital_filtered_df['Value'].abs()
        kapital_filtered_df['Is_Negative'] = kapital_filtered_df['Value'] < 0

        fig_1 = px.bar(
            kapital_filtered_df,
            x='miesiąc',
            y='Value',
            barmode='group',
            title='Kapitał własny na przestrzeni czasu',
            color='a/p',
            text=kapital_filtered_df['Value'].apply(lambda x: f"{x:.2f}" if x>=0 else f"-{abs(x):.2f}")
        )
        fig_1.update_layout(yaxis_title='Wartość', xaxis_title='Miesiąc')
        fig_1.update_traces(
            marker_color=kapital_filtered_df['Is_Negative'].map({True: 'red', False: '#89CFF0'}),
            textposition='outside'
        )
        st.plotly_chart(fig_1)

    # --------------------- Tab 1: Bieżąca Płynność Finansowa
    with tab1:
        aktywa_obrotowe = df0[df0['Longest String'] == 'Aktywa obrotowe'].copy()
        zobowiazania_krotko = df0[df0['Longest String'] == 'Zobowiązania krótkoterminowe'].copy()

        if not aktywa_obrotowe.empty and not zobowiazania_krotko.empty:
            merged_df2 = pd.merge(
                aktywa_obrotowe[['miesiąc', 'Value']],
                zobowiazania_krotko[['miesiąc', 'Value']],
                on='miesiąc',
                suffixes=('_aktywa', '_zobowiazania')
            )
            merged_df2['wskaznik_plynnosci'] = merged_df2['Value_aktywa'] / merged_df2['Value_zobowiazania']

            fig = px.line(
                merged_df2,
                x='miesiąc',
                y='wskaznik_plynnosci',
                title='Wskaźnik Bieżącej Płynności Finansowej',
                markers=True,
                line_shape='linear',
                color_discrete_sequence=['darkgreen']
            )
            fig.update_layout(yaxis_title='Wskaźnik Płynności', xaxis_title='Miesiąc')
            st.plotly_chart(fig)
        else:
            st.info("Brak danych o Aktywach Obrotowych lub Zobowiązaniach krótkoterminowych.")

    # --------------------- Tab 3: ROE
    with tab3:
        # Reuse merged_df from above
        fig = px.line(
            merged_df,
            x='miesiąc',
            y='ROE',
            title='Wskaźnik ROE na przestrzeni miesięcy',
            markers=True,
            line_shape='linear',
            color_discrete_sequence=['darkgreen']
        )
        fig.update_layout(yaxis_tickformat='%')
        st.plotly_chart(fig)

    # --------------------- Tab 4: Wskaźniki zyskowności
    with tab4:
        # Example from the code
        zysk_net_ROE_value = latest_dataframe[latest_dataframe['Longest String'] == "Zysk (strata) netto"]['Value'].values[0]
        kapitał_ROE_value = latest_dataframe[latest_dataframe['Longest String'] == 'Kapitał (fundusz) własny']['Value'].values[0]
        aktywa_value = latest_dataframe[(latest_dataframe['Longest String'] == "Suma") & (latest_dataframe['a/p'] == 'Aktywa')]['Value'].values[0]

        ROE_modified = zysk_net_ROE_value / (kapitał_ROE_value - zysk_net_ROE_value)

        st.write("Dane dla ostatniego miesiąca")
        k0,k1,k2 = st.columns([2,2,2])

        with k0:
            roe_optimal_value = "10%-20%"
            st.metric("#### Zmodyfikowany Wskaźnik ROE", f"{ROE_modified:.2f}")
            st.markdown(f"<font color='purple'>**Optymalna wartość:** {roe_optimal_value}</font>", unsafe_allow_html=True)

        with k1:
            Stopa_zwrotu_z_aktywów = zysk_net_ROE_value / aktywa_value
            stopa_aktywa_optimal = "5% - 10%"
            st.metric("#### Stopa zwrotu z aktywów", f"{Stopa_zwrotu_z_aktywów:.2f}")
            st.markdown(f"<font color='purple'>**Optymalna wartość:** {stopa_aktywa_optimal}</font>", unsafe_allow_html=True)

        with k2:
            Stopa_zwrotu_z_kapitału_własnego = zysk_net_ROE_value / kapitał_ROE_value
            stopa_kapitał_optimal = "10% - 20%"
            st.metric("#### Stopa zwrotu z kapitału", f"{Stopa_zwrotu_z_kapitału_własnego:.2f}")
            st.markdown(f"<font color='purple'>**Optymalna wartość:** {stopa_kapitał_optimal}</font>", unsafe_allow_html=True)

    # --------------------- Tab 5: Wskaźniki zadłużenia
    with tab5:
        zobowiazania_i_rezerwy = latest_dataframe[latest_dataframe['Longest String'] == "Zobowiązania i rezerwy na zobowiązania"]['Value'].values[0]
        pasywa_value = latest_dataframe[(latest_dataframe['Longest String'] == "Suma") & (latest_dataframe['a/p'] == 'Pasywa')]['Value'].values[0]
        aktywa_trwale_value = latest_dataframe[latest_dataframe['Longest String'] == "Aktywa trwałe"]['Value'].values[0]
        zysk_net_value = latest_dataframe[latest_dataframe['Longest String'] == "Zysk (strata) netto"]['Value'].values[0]
        kapitał_value = latest_dataframe[latest_dataframe['Longest String'] == 'Kapitał (fundusz) własny']['Value'].values[0]
        zobowiazania_dl = latest_dataframe[latest_dataframe['Longest String'] == "Zobowiązania długoterminowe"]['Value'].values[0]
        zobowiazania_kr = latest_dataframe[latest_dataframe['Longest String'] == "Zobowiązania krótkoterminowe"]['Value'].values[0]

        if (kapitał_value - zysk_net_value) != 0:
            finan_aktyw_kapit_włas = aktywa_trwale_value / (kapitał_value - zysk_net_value)
        else:
            finan_aktyw_kapit_włas = 0

        st.write('Dane dla ostatniego miesiąca')
        k0, k1, k2, k3 = st.columns([2,2,2,2])

        with k0:
            fatkw_optimal_value = ">1"
            st.metric("#### Wskaźnik finansowania aktywów trwałych kapitałem własnym", f"{finan_aktyw_kapit_włas:.2f}")
            st.markdown(f"<font color='purple'>**Optymalna wartość:** {fatkw_optimal_value}</font>", unsafe_allow_html=True)

        with k1:
            stopa_zadłużenia = zobowiazania_i_rezerwy / pasywa_value
            stopa_zadłużenia_optimal_value = "50%-70%"
            st.metric("#### Stopa Zadłużenia", f"{stopa_zadłużenia:.2f}")
            st.markdown(f"<font color='purple'>**Optymalna wartość:** {stopa_zadłużenia_optimal_value}</font>", unsafe_allow_html=True)

        with k2:
            udzial_dl = zobowiazania_dl / pasywa_value
            udzial_zobo_optimal = "30%-50%"
            st.metric("#### Udział zobowiązań długoterminowych w pasywach", f"{udzial_dl:.2f}")
            st.markdown(f"<font color='purple'>**Optymalna wartość:** {udzial_zobo_optimal}</font>", unsafe_allow_html=True)

        with k3:
            udzial_kr = zobowiazania_kr / pasywa_value
            udzial_zobo_k_optimal = "20%-40%"
            st.metric("#### Udział zobowiązań krótkoterminowych w pasywach", f"{udzial_kr:.2f}")
            st.markdown(f"<font color='purple'>**Optymalna wartość:** {udzial_zobo_k_optimal}</font>", unsafe_allow_html=True)

    # --------------------- Tab 6: Wskaźniki płynności
    with tab6:
        # Example from code
        # Just verifying these exist
        # etc ...
        zobowiazania_kr = latest_dataframe[latest_dataframe['Longest String'] == "Zobowiązania krótkoterminowe"]['Value'].values[0]
        aktywa_obrotowe_val = latest_dataframe[latest_dataframe['Longest String'] == "Aktywa obrotowe"]['Value'].values[0]
        krm = latest_dataframe[latest_dataframe['Longest String'] == "Krótkoterminowe rozliczenia międzyokresowe"]['Value'].values[0]
        zapasy = latest_dataframe[latest_dataframe['Longest String'] == "Zapasy"]['Value'].values[0]
        inwestycje_krotkie = latest_dataframe[latest_dataframe['Longest String'] == "Inwestycje krótkoterminowe"]['Value'].values[0]

        # Summation for "z tytułu dostaw i usług"
        zob_dostawy = latest_dataframe[latest_dataframe['Longest String'] == "z tytułu dostaw i usług, o okresie wymagalności:"]['Value'].sum()
        nal_dostawy = latest_dataframe[latest_dataframe['Longest String'] == "z tytułu dostaw i usług, o okresie spłaty:"]['Value'].sum()

        z1 , z2 , z3 ,z4 = st.columns([2,2,2,2])
        with z1:
            # potential formula:
            Wskaźnik_płynności_bieżącej = zobowiazania_kr / aktywa_obrotowe_val
            st.metric("#### Wskaźnik płynności bieżącej", f"{Wskaźnik_płynności_bieżącej:.2f}")
            st.markdown("<font color='purple'>**Optymalna wartość:** 1,5 - 2,5</font>", unsafe_allow_html=True)

        with z2:
            Wskaźnik_płynności_szybkiej = (aktywa_obrotowe_val - zapasy - krm) / zobowiazania_kr
            st.metric("#### Wskaźnik płynności szybkiej", f"{Wskaźnik_płynności_szybkiej:.2f}")
            st.markdown("<font color='purple'>**Optymalna wartość:** 1,0 - 1,5</font>", unsafe_allow_html=True)

        with z3:
            Wskaźnik_podwyższonej_płynności = inwestycje_krotkie / zobowiazania_kr
            st.metric("#### Wskaźnik podwyższonej płynności", f"{Wskaźnik_podwyższonej_płynności:.2f}")
            st.markdown("<font color='purple'>**Optymalna wartość:** >0,5</font>", unsafe_allow_html=True)

        with z4:
            if zob_dostawy != 0:
                wsk_pokrycia_zob_nal = nal_dostawy / zob_dostawy
            else:
                wsk_pokrycia_zob_nal = 0.0
            st.metric("#### Wskaźnik pokrycia zobowiązań należnościami", f"{wsk_pokrycia_zob_nal:.2f}")
            st.markdown("<font color='purple'>**Optymalna wartość:** 1,0 - 1,5</font>", unsafe_allow_html=True)



    # --------------------- Tab 8: Struktura pozycji
    with tab7:
        month_donut = st.selectbox("Struktura aktywów obrotowych (miesiąc)", df0["miesiąc"].unique())
        donut_df = df0[df0["miesiąc"] == month_donut].copy()
        struktura_filtered_df = donut_df[
            (donut_df['a/p'] == 'Aktywa') &
            (donut_df['Longest String'].isin([
                'Zapasy',
                'Należności krótkoterminowe',
                'Inwestycje krótkoterminowe',
                'Krótkoterminowe rozliczenia międzyokresowe'
            ]))
        ]
        if not struktura_filtered_df.empty:
            donut_fig = px.pie(
                struktura_filtered_df,
                names='Longest String',
                values='Value',
                hole=0.4,
                color_discrete_sequence=px.colors.sequential.RdBu,
                title='Struktura Aktywów Obrotowych'
            )
            donut_fig.update_layout(
                legend=dict(
                    orientation="h",
                    yanchor="middle",
                    y=-0.2,
                    xanchor="center",
                    x=0.5
                )
            )
            st.plotly_chart(donut_fig)
        else:
            st.warning("Brak danych do wyświetlenia dla wybranego miesiąca.")



    
if __name__ == "__main__":
    main()
