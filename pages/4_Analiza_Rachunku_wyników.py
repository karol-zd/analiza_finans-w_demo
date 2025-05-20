import streamlit as st
import plotly.express as px
import pandas as pd
import plotly.graph_objects as go
import json

st.set_page_config(layout="wide")

st.logo("logo_klb.png")
st.title("Analiza Rachunku Wyników")

if 'rw_method' not in st.session_state:
    st.warning("Najpierw wczytaj dane z Rachunku Wyników.")
    st.stop()

emails_list = [
    "zdankowski.karol@gmail.com",
    'mpretki@fairpackaging.pl',
    'j.kalus@kancelaria-klb.pl',
    'a.wszolek@kancelaria-klb.pl',
]
is_logged_in = st.experimental_user.get("is_logged_in")
if is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") in emails_list:
    def main():
        if st.session_state.rw_method == "Standardowy Porównawczy":
            st.header("Analiza Rachunku Wyników")


            if 'rw_concatenated_df' not in st.session_state and 'rw_df' not in st.session_state:
                st.warning("Najpierw wczytaj dane z Rachunku Wyników.")
                return
            if 'rw_concatenated_df' in st.session_state:
                df = st.session_state.rw_concatenated_df
                df['miesiąc'] = df['miesiąc'].astype(int)
                def preprocess_df1(df):
                    df['time'] = pd.to_datetime(
                        df['rok'].astype(str) + '-' + df['miesiąc'].astype(str),
                        format='%Y-%m'
                        )
                    return df.sort_values('time')  # Ensure chronological order
                # Apply preprocessing
                df = preprocess_df1(df.copy())
            if 'rw_df' in st.session_state:
                
                df = st.session_state.rw_df
                def preprocess_df2(df):
                    """Convert reverse-indexed periods to datetime using day-based offsets."""
                    # Calculate day-based offsets (approximating 30 days/month)
                    days_per_period = 30  # Approximation
                    df['time'] = pd.Timestamp.now() - pd.to_timedelta(
                        (df['miesiąc'] - 1) * days_per_period,
                        unit='D'  # Using days instead of months
                    )
                    return df.sort_values('time', ascending=False)
                df = preprocess_df2(df.copy())

            df['Value'] = df['Value'].astype(float)

            
            if 'time' in df.columns:
                # Najnowszy okres
                latest_data = df.loc[df['time'].idxmax()]
                
                # Dane tylko z najnowszego okresu
                latest_dataframe = df[df['time'] == latest_data['time']]

          
                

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
                    x='time',
                    y='Value',
                    title='Suma Przychodów netto ze sprzedaży (m-c)',
                    color_discrete_sequence=['green']
                )
                # Hide x-axis labels but keep the grid structure
                fig.update_xaxes(
                    showticklabels=True,  # This hides the month labels
                    title_text=None  # Removes the x-axis title completely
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
                    x='time',
                    y='Value',
                    color_discrete_sequence=['green'],
                    title='Zysk (strata) netto na przestrzeni czasu'
                )
                        # Hide x-axis labels but keep the grid structure
                fig.update_xaxes(
                    showticklabels=False,  # This hides the month labels
                    title_text=None  # Removes the x-axis title completely
                )
                st.plotly_chart(fig)

            # Tab2: Koszty działalności operacyjnej
            with tab2:
                filtered_df = df[df['Longest String'] == 'Koszty działalności operacyjnej']
                fig = px.bar(
                    filtered_df,
                    x='time',
                    y='Value',
                    color_discrete_sequence=['red'],
                    title='Koszty działalności operacyjnej na przestrzeni czasu'
                )
                        # Hide x-axis labels but keep the grid structure
                fig.update_xaxes(
                    showticklabels=False,  # This hides the month labels
                    title_text=None  # Removes the x-axis title completely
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
             # --- Tworzenie struktury JSON ---
            # Określenie najnowszego okresu
            if 'time' in latest_dataframe.columns:
                latest_period = latest_dataframe['time'].iloc[0].strftime('%Y-%m')
            else:
                latest_period = "Brak danych"

            # Zbieranie wskaźników
            metrics = {
                "średnia_marża_operacyjna_%": EBIT_Margin_avg,
                "średnia_marża_netto_%": Net_Profit_Margin_avg,
                "marża_sprzedaży_%": marza_sprzedazy * 100 if przychody_ze_sprzedazy else None,
                "marża_operacyjna_%": marza_oper * 100 if przychody_ze_sprzedazy else None,
                "marża_brutto_%": marza_brutto * 100 if przychody_ze_sprzedazy else None,
                "marża_netto_%": marza_netto * 100 if przychody_ze_sprzedazy else None,
                "efektywna_stopa_podatkowa_%": efektywna_stopa_podatkowa * 100 if zysk_brutto else None,
                "udział_materiałów_%": udzial_mat_ene * 100 if przychody_ze_sprzedazy else None,
                "udział_wynagrodzeń_%": udzial_wyn_ubez * 100 if przychody_ze_sprzedazy else None,
                "udział_usług_%": udzial_uslugi_obce * 100 if przychody_ze_sprzedazy else None,
                "udział_pozostałych_kosztów_%": udzial_pozostale * 100 if przychody_ze_sprzedazy else None,
                "udział_wynagrodzeń_w_przychodach_%": udzial_wynagrodzen * 100 if przychody_ze_sprzedazy else None,
                "udział_kosztów_rodzajowych_%": udzial_kosztow_rodz * 100 if przychody_ze_sprzedazy else None,
                "wskaźnik_zadłużenia": wskaznik_obslugi_zadluzenia
            }

            # Funkcja pomocnicza dla wykresów
            def get_chart_data(longest_string):
                filtered = df[df['Longest String'] == longest_string]
                return {
                    "okresy": filtered['time'].dt.strftime('%Y-%m').tolist(),
                    "wartości": filtered['Value'].tolist()
                }

            # Zbieranie danych wykresów
            charts = {
                "przychody": get_chart_data('Przychody netto ze sprzedaży i zrównane z nimi, w tym:'),
                "zysk_netto": get_chart_data('Zysk (strata) netto (I-J-K)'),
                "koszty_operacyjne": get_chart_data('Koszty działalności operacyjnej')
            }

            # Budowanie finalnego JSON
            context = {
                "okres": latest_period,
                "wskaźniki": metrics,
                "wykresy": charts,
                "uwagi": ""
            }

           
            st.session_state.json_rw = json.loads(json.dumps(context))

        else:
            # Dane RZiS w st.session_state.df: kolumny 'Nazwa Pozycji', 'Kwota 1', ..., 'Kwota n'
            df = st.session_state.get('rw_df')


            if df is None:
                st.warning("Najpierw wczytaj dane z Rachunku Wyników.")
                st.stop()



            # Lista okresów na podstawie kolumn 'Kwota'
            periods = [col for col in df.columns if col.startswith('Kwota')]
            liczba_okresow_rzis = st.session_state.get('liczba_okresow_rzis', len(periods)) #mógłbym brac z session state od razu ale narusza to dalszą strukturę kodu


            # Funkcja zwraca wartość pozycji w danym okresie
            def get_value(position, period):
                if position in df['Nazwa Pozycji'].values:
                    return df.loc[df['Nazwa Pozycji'] == position, period].values[0]
                return 0


            if st.session_state.rw_method == "Mikro":

                st.title("Analiza mikro RZiS")

                # 1) Słownik nazw pozycji, których potrzebujemy
                positions = {
                    'rev':       "Przychody podstawowej działalności operacyjnej i zrównane z nimi, w tym:",
                    'cost':      "Koszty podstawowej działalności operacyjnej",
                    'oth_rev':   "Pozostałe przychody i zyski, w tym:",
                    'oth_cost':  "Pozostałe koszty i straty, w tym:",
                    'tax':       "Podatek dochodowy",
                    'net':       "Zysk/strata netto (A-B+C-D-E) (dla jednostek mikro, o których mowa w art.3 ust la pkt 1,2a,3, 4 i 5  oraz ust. 1b ustawy o rachunkowości)",
                    'net_tot':   "Wynik finansowy netto ogółem (A-B+C-D-E) (dla jednostek mikro, o których mowa w art.3 ust.1a pkt 2 ustawy o rachunkowości), w tym:"
                }

                # 2) Helper który pobiera wartość, zwraca 0 gdy brak

                def get_val(key, period):
                    return float(get_value(positions[key], period) or 0)

                # --- 2) Ostatni okres i wartości
                latest = str(periods[0])
                vals = {k: get_val(k, latest) for k in positions}

                # 4) Liczymy np. jakiekolwiek marginy (przykład)
                rev   = vals['rev']
                net   = vals['net']
                margins = {
                    'Marża netto (%)': net / rev * 100 if rev else 0,
                }

                # 5) Rozkładamy UI na dwie kolumny
                k1, k2 = st.columns([4, 3])

                with k1:
                    # — poziomy bar chart (zawsze widoczny)
                    labels = [
                        'Przychody', 'Koszty operacyjne', 'Pozostałe przychody',
                        'Pozostałe koszty', 'Podatek dochodowy', 'Zysk netto',
                        'Wynik finansowy netto ogółem'
                    ]
                    values = [
                        vals['rev'], vals['cost'], vals['oth_rev'],
                        vals['oth_cost'], vals['tax'], vals['net'], vals['net_tot']
                    ]

                    # Sortowanie danych
                    sorted_labels, sorted_values = zip(*sorted(zip(labels, values), key=lambda x: x[1]))

                    fig_bar = go.Figure(go.Bar(
                        x=sorted_values,
                        y=sorted_labels,
                        orientation='h',
                        marker_color=['green' if v >= 0 else 'red' for v in sorted_values]
                    ))
                    fig_bar.update_layout(
                        title=f"Pozycje RZiS – okres {latest}",
                        xaxis_title='Kwota (zł)', height=400, margin=dict(l=150)
                    )
                    st.plotly_chart(fig_bar)

                with k2:
                    # — dwa piecharty w zakładkach
                    koszty = {
                        'Koszty': [positions[k] for k in ['cost','oth_cost']],
                        'Wartość': [vals['cost'], vals['oth_cost']]
                    }
                    przychody = {
                        'Przychody': [positions[k] for k in ['rev','oth_rev','net_tot']],
                        'Wartość':   [vals['rev'], vals['oth_rev'], vals['net_tot']]
                    }

                    fig_koszty = px.pie(koszty, names='Koszty', values='Wartość', title="Struktura Kosztów", hole=0.4)
                    fig_przychody = px.pie(przychody, names='Przychody', values='Wartość', title="Struktura Przychodów", hole=0.4)

                    tab1, tab2 = st.tabs(["Koszty", "Przychody"])
                    with tab1:
                        fig_koszty.update_layout(showlegend=False, width=500, height=400)
                        st.plotly_chart(fig_koszty)
                    with tab2:
                        fig_przychody.update_layout(showlegend=False, width=500, height=400)
                        st.plotly_chart(fig_przychody)

                # 6) Metryki / wskaźniki jako liczby
                st.subheader("Kluczowe wskaźniki")
                m1,m2,m3,m4,m5 = st.columns(5)
                with m1:
                    for name, val in margins.items():
                        st.metric(name, f"{val:.2f}%")

                with m2:
                    st.metric(label="Marża brutto", value=f"{round((vals['rev'] - vals['cost']) / vals['rev'] * 100, 2)}%")
                with m3:
                    st.metric(label="Marża operacyjna", value=f"{round((vals['rev'] - vals['cost'] - vals['oth_cost']) / vals['rev'] * 100, 2)}%")
                with m4:  
                    st.metric(label="Rentowność netto", value=f"{round(vals['net'] / vals['rev'] * 100, 2)}%")
                with m5:  
                    st.metric(label="EBITDA", value=f"{round((vals['net'] + vals['tax'] + vals['oth_cost']) / vals['rev'] * 100, 2)}%")

                # 7) Dodatkowe wizualizacje, gdy jest więcej niż 1 okres
                if st.session_state.liczba_okresow_rzis > 1:
                    tab1, tab2 = st.tabs(["Wartość RZiS", "Marże"])
                    # budujemy df_m tak jak w przykładzie
                    df_m = pd.DataFrame({
                        'Okres': periods,
                        'Przychody':     [get_val('rev', p) for p in periods],
                        'Zysk netto':    [get_val('net', p) for p in periods]
                    })
                    df_m['Marża netto (%)'] = df_m['Zysk netto'] / df_m['Przychody'] * 100

                    with tab1:
                        fig_line = px.line(df_m, x='Okres', y=['Przychody','Zysk netto'], title="Wartości RZiS w czasie")
                        fig_line.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig_line)
                    with tab2:
                        fig_margin = px.line(df_m, x='Okres', y=['Marża netto (%)'], title="Marża netto w czasie", markers=True)
                        fig_margin.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig_margin)
                else:
                    st.info(f"Dane tylko za jeden okres: {latest}")

                
                
                # --- 3) Metryki (po polsku)
                metrics = {
                    "marża_netto_%": (vals['net'] / vals['rev'] * 100) if vals['rev'] else None,
                    "marża_brutto_%": ((vals['rev'] - vals['cost']) / vals['rev'] * 100) if vals['rev'] else None,
                    "marża_operacyjna_%": ((vals['rev'] - vals['cost'] - vals['oth_cost']) / vals['rev'] * 100) if vals['rev'] else None,
                    "rentowność_netto_%": (vals['net'] / vals['rev'] * 100) if vals['rev'] else None,
                    "EBITDA_%": ((vals['net'] + vals['tax'] + vals['oth_cost']) / vals['rev'] * 100) if vals['rev'] else None
                }

                # --- 4) Surowe dane do wykresów ---

                # 4.1 Bar poziomy
                bar_labels = [
                    'Przychody', 'Koszty operacyjne', 'Pozostałe przychody',
                    'Pozostałe koszty', 'Podatek dochodowy', 'Zysk netto',
                    'Wynik netto ogółem'
                ]
                bar_values = [
                    vals['rev'], vals['cost'], vals['oth_rev'],
                    vals['oth_cost'], vals['tax'], vals['net'], vals['net_tot']
                ]

                # Posortuj po wartości – bez kluczy liczbowych!
                sorted_pairs = sorted(zip(bar_labels, bar_values), key=lambda x: x[1])
                bar_labels_sorted = [label for label, _ in sorted_pairs]
                bar_values_sorted = [value for _, value in sorted_pairs]

                # 4.2 Donuty
                donut_koszty = {
                    "labels": ["Koszty operacyjne", "Pozostałe koszty"],
                    "values": [vals['cost'], vals['oth_cost']]
                }
                donut_przychody = {
                    "labels": ["Przychody operacyjne", "Pozostałe przychody", "Wynik netto ogółem"],
                    "values": [vals['rev'], vals['oth_rev'], vals['net_tot']]
                }

                # 4.3 Serie czasowe – bez int-key dictów!
                charts_timeseries = {}
                if st.session_state.liczba_okresow_rzis > 1:
                    ts_periods = [str(p) for p in periods]
                    ts_rev = [get_val('rev', p) for p in periods]
                    ts_net = [get_val('net', p) for p in periods]
                    ts_margin = [(n / r * 100 if r else None) for n, r in zip(ts_net, ts_rev)]
                    charts_timeseries = {
                        "periods": ts_periods,
                        "series": {
                            "Przychody": ts_rev,
                            "Zysk netto": ts_net,
                            "Marża netto %": ts_margin
                        }
                    }
                uwagi=''
                # --- 5) Budowanie finalnego context i zapis ---

                context = {
                    "okres": latest,
                    "wskaźniki": metrics,
                    "wykresy": {
                        "bar_poziomy_rzis": {
                            "labels": bar_labels_sorted,
                            "values": bar_values_sorted
                        },
                        "donut_koszty": donut_koszty,
                        "donut_przychody": donut_przychody,
                        **({"timeseries_rzis": charts_timeseries} if charts_timeseries else {})
                    },
                    "uwagi": uwagi
                }

                # Wyświetl i zapisz
                
                cleaned_json = json.loads(json.dumps(context))  # json-legal
                st.session_state.json_rw = cleaned_json

            #_____________________________________________________________________________________________________________________________

            if st.session_state.rw_method == "Mały Kalkulacyjny":
                positions = {
                    'revenue': "Przychody netto ze sprzedaży produktów, towarów i materialów",
                    'cogs': "Koszty sprzedanych produktów, towarów i materialów",
                    'selling': "Koszty sprzedaży",
                    'admin': "Koszty ogólnego zarządu",
                    'op_profit': "Zysk (strata) ze sprzedaży (A - B - C - D)",
                    'other_op_rev': "Pozostale przychody operacyjne, w tym:",
                    'other_op_cost': "Pozostale koszty operacyjne, w tym:",
                    'fin_rev': "Przychody finansowe, w tym:",
                    'dividends': "Dywidendy i udzialy w zyskach od jednostek, w których jednostka posiada zaangażowanie w kapitale, w tym:",
                    'interest_rev': "Odsetki, w tym:",
                    'gain_fin': "Zysk z tytulu rozchodu aktywów finansowych, w tym:",
                    'fair_val_fin': "Aktualizacja wartości aktywów finansowych",
                    'fin_cost': "Koszty finansowe, w tym:",
                    'interest_cost': "Odsetki, w tym:",
                    'loss_fin': "Strata z tytułu rozchodu aktywów finansowych, w tym:",
                    'fair_val_loss': "Aktualizacja wartości aktywów finansowych",
                    'profit_brutto': "Zysk (strata) brutto (E + F - G + H - I)",
                    'tax': "Podatek dochodowy",
                    'profit_net': "Zysk (strata) netto (J - K)"
                }

                # Funkcja do pobrania wartości dla każdej pozycji
                def get_val(key, period):
                    name = positions[key]
                    return get_value(name, period)

                # Wartości dla najnowszego okresu:
                latest = periods[0]
                vals = {k: get_val(k, latest) for k in positions}

                # Obliczenie marż
                gross = vals['op_profit']
                rev = vals['revenue']
                net = vals['profit_net']


                k1,k2 = st.columns([4,3])

                margins = {
                    'Marża brutto': gross / rev * 100 if rev else 0,
                    'Marża operacyjna': vals['op_profit'] / rev * 100 if rev else 0,
                    'Marża netto': net / rev * 100 if rev else 0
                }
                with k1:
                    # Wykres słupkowy - struktura kosztów dla ostatniego okresu
                    fig_bar = px.bar(
                        x=['Przychody', 'Koszty P+T+M', 'Koszty sprzedaży', 'Koszty ogólne', 'Zysk oper.'],
                        y=[rev, -vals['cogs'], -vals['selling'], -vals['admin'], gross],
                        title=f"Struktura RZiS za okres {latest}"
                    )
                    fig_bar.update_layout(yaxis_title='Kwota')
                    fig_bar.update_traces(marker_color=['blue' if y >= 0 else 'red' for y in [rev, -vals['cogs'], -vals['selling'], -vals['admin'], gross]])
                    st.plotly_chart(fig_bar)

                
                    # Dane dla piechartów
                koszty = {
                    'Koszty': [positions[k] for k in ['cogs', 'selling', 'admin', 'other_op_cost', 'fin_cost', 'interest_cost', 'loss_fin', 'fair_val_loss']],
                    'Wartość': [vals[k] for k in ['cogs', 'selling', 'admin', 'other_op_cost', 'fin_cost', 'interest_cost', 'loss_fin', 'fair_val_loss']]
                }

                przychody = {
                    'Przychody': [positions[k] for k in ['revenue', 'other_op_rev', 'fin_rev', 'dividends', 'interest_rev', 'gain_fin', 'fair_val_fin']],
                    'Wartość': [vals[k] for k in ['revenue', 'other_op_rev', 'fin_rev', 'dividends', 'interest_rev', 'gain_fin', 'fair_val_fin']]
                }

                # Tworzenie piechartów
                fig_koszty = px.pie(koszty, names='Koszty', values='Wartość')
                fig_przychody = px.pie(przychody, names='Przychody', values='Wartość')

                with k2:
                    tab1, tab2 = st.tabs(["Struktura Kosztów", "Struktura Przychodów"])
                    with tab1:
                    # Wyświetlanie piechartów w Streamlit
                        fig_koszty.update_layout(showlegend=False, width=500, height=400)
                        st.write("Struktura kosztów")
                        st.plotly_chart(fig_koszty)
                    with tab2:
                        fig_przychody.update_layout(showlegend=False, width=500, height=400)
                        st.write("Struktura przychodów")
                        st.plotly_chart(fig_przychody)


            # Wskaźniki - liczby w formie wykresu Indicator (Plotly Graph Objects)
                fig_ind = go.Figure()
                for i, (name, val) in enumerate(margins.items()):
                    fig_ind.add_trace(go.Indicator(
                        mode="number+delta",
                        value=val,
                        number={'suffix': "%"},
                        title={'text': name},
                        domain={'x': [i/3, (i+1)/3], 'y': [0, 1]}
                    ))
                fig_ind.update_layout(height=200)
                st.plotly_chart(fig_ind)



                # Dodatkowe wizualizacje przy wieloletnich danych
                if st.session_state.liczba_okresow_rzis > 1:
                    tab1, tab2 = st.tabs(["Wartość RZiS", "Marże"])
                    # DataFrame metryk w czasie
                    df_m = pd.DataFrame({
                        'Okres': periods,
                        'Przychody': [get_val('revenue', p) for p in periods],
                        'Zysk operacyjny': [get_val('op_profit', p) for p in periods],
                        'Zysk brutto': [get_val('profit_brutto', p) for p in periods],
                        'Zysk netto': [get_val('profit_net', p) for p in periods]
                    })
                    with tab1:
                    # Wykres linii wartości
                        fig_line = px.line(
                            df_m,
                            x='Okres',
                            y=['Przychody', 'Zysk operacyjny', 'Zysk netto'],
                            title='Wartości RZiS w czasie'
                        )
                        fig_line.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig_line)

                    with tab2:
                        # Wykres linii marż
                        df_m['Marża operacyjna'] = df_m['Zysk operacyjny'] / df_m['Przychody'] * 100
                        df_m['Marża netto'] = df_m['Zysk netto'] / df_m['Przychody'] * 100
                        fig_margin = px.line(
                            df_m,
                            x='Okres',
                            y=['Marża operacyjna', 'Marża netto'],
                            title='Marże finansowe w czasie'
                        )
                        fig_margin.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig_margin)
                elif st.session_state.liczba_okresow == 1:
                    # Jeden okres - informacja i powtórzenie wykresów
                    st.info(f"Dane za pojedynczy okres: {latest}")
                    # (fig_bar i fig_ind już narysowane powyżej)

                                # --- Budowanie JSON dla Małego Kalkulacyjnego ---

                # 1) Metryki (marże)
                metrics = {
                    "marża_brutto_%": gross / rev * 100 if rev else None,
                    "marża_operacyjna_%": margins['Marża operacyjna'],
                    "marża_netto_%": margins['Marża netto']
                }

                # 2) Surowe dane do wykresów

                # 2.1: bar (jak w fig_bar)
                bar_labels = ['Przychody', 'Koszty P+T+M', 'Koszty sprzedaży', 'Koszty ogólne', 'Zysk operacyjny']
                bar_values = [
                    rev,
                    -vals['cogs'],
                    -vals['selling'],
                    -vals['admin'],
                    gross
                ]
                # pakujemy bez sortowania
                bar_chart = {
                    "labels": bar_labels,
                    "values": bar_values
                }

                # 2.2: donuty
                donut_costs = {
                    "labels": ['Koszty P+T+M', 'Koszty sprzedaży', 'Koszty ogólnego zarządu',
                               'Pozostałe koszty operacyjne', 'Koszty finansowe', 'Odsetki kosztowe',
                               'Strata z rozchodu aktywów finansowych', 'Aktualizacja wartoci aktywów finansowych'],
                    "values": [
                        vals['cogs'], vals['selling'], vals['admin'], vals['other_op_cost'],
                        vals['fin_cost'], vals['interest_cost'], vals['loss_fin'], vals['fair_val_loss']
                    ]
                }
                donut_revenues = {
                    "labels": ['Przychody netto ze sprzedaży', 'Pozostałe przychody operacyjne',
                               'Przychody finansowe', 'Dywidendy i udziały', 'Odsetki przychodowe',
                               'Zysk z tytułu rozchodu aktywów', 'Aktualizacja wartoci aktywów finansowych'],
                    "values": [
                        vals['revenue'], vals['other_op_rev'], vals['fin_rev'], vals['dividends'],
                        vals['interest_rev'], vals['gain_fin'], vals['fair_val_fin']
                    ]
                }

                # 2.3: timeseries (gdy jest >1 okres)
                timeseries = {}
                if st.session_state.liczba_okresow_rzis > 1:
                    ts_periods = [str(p) for p in periods]
                    ts_rev     = [get_val('revenue', p) for p in periods]
                    ts_op      = [get_val('op_profit', p) for p in periods]
                    ts_net     = [get_val('profit_net', p) for p in periods]
                    ts_margin_op  = [(o / r * 100 if r else None) for o, r in zip(ts_op, ts_rev)]
                    ts_margin_net = [(n / r * 100 if r else None) for n, r in zip(ts_net, ts_rev)]

                    timeseries = {
                        "periods": ts_periods,
                        "series": {
                            "Przychody": ts_rev,
                            "Zysk operacyjny": ts_op,
                            "Zysk netto": ts_net,
                            "Marża operacyjna %": ts_margin_op,
                            "Marża netto %": ts_margin_net
                        }
                    }

                # 3) Końcowy kontekst JSON
                context = {
                    "okres": str(latest),
                    "wskaźniki": metrics,
                    "wykresy": {
                        "bar_struktura": bar_chart,
                        "donut_koszty": donut_costs,
                        "donut_przychody": donut_revenues,
                        **({"timeseries_rzis": timeseries} if timeseries else {})
                    }
                }

                # 4) Wyświetlenie i zapis
               
                st.session_state.json_rw = json.loads(json.dumps(context))


            if st.session_state.rw_method == "Mały Porównawczy":

                # -----------------------------------------
            # WIZUALIZACJE I WSKAŹNIKI RZiS
            # -----------------------------------------

                # Kluczowe pozycje finansowe
                positions = {
                    "przychody": 'Przychody netto ze sprzedaży i zrównane z nimi',
                    "koszty_operacyjne": 'Koszty działalności operacyjnej',
                    "zysk_sprzedaz": 'Zysk (strata) ze sprzedaży (A - B)',
                    "zysk_netto": 'Zysk (strata) netto (H - I)',
                    "amortyzacja": 'Amortyzacja',
                    "wynagrodzenia": 'Wynagrodzenia',
                    "uslugi_obce": 'Usługi obce',
                    "materialy_energia": 'Zużycie materiałów i energii',
                    
                }

                # Nazwa okresu głównego (ostatniego)
                main_period = periods[0]


                k1, k2 = st.columns([4, 3])

                with k1:
                    # Dane dla wykresu słupkowego
                    pozycje = ['Przychody netto ze sprzedaży', 'Koszty działalności operacyjnej', 'Zysk ze sprzedaży', 'Podatek dochodowy', 'Zysk netto']
                    wartosci = [get_value(pos, main_period) for pos in ['Przychody netto ze sprzedaży i zrównane z nimi', 'Koszty działalności operacyjnej', 'Zysk (strata) ze sprzedaży (A - B)', 'Podatek dochodowy', 'Zysk (strata) netto (H - I)']]


                    # Tworzenie wykresu słupkowego
                    fig_bar = px.bar(x=wartosci, y=pozycje, orientation='h',title = 'Pozycje z Rachunku Wyników')

                    fig_bar.update_layout(xaxis_title=None, yaxis_title=None)
                    # Wyświetlanie wykresu słupkowego
                    st.plotly_chart(fig_bar)
                    # Wykres słupkowy kosztów operacyjnych
                    koszty = ['Amortyzacja', 'Zużycie materiałów i energii', 'Usługi obce', 'Wynagrodzenia']
                    data_koszty = {
                        "Koszt": koszty,
                        "Wartość": [get_value(pos, main_period) for pos in koszty]
                    }
                    

                with k2:
                    tab1, tab2 , tab3 = st.tabs(["Struktura kosztów operacyjnych", "Struktura przychodów","Struktura kosztów"])

                    # Dane dla wykresów piechart
                    # Dane dla wykresów piechart
                    przychody = ['Przychody netto ze sprzedaży i zrównane z nimi', 'Pozostałe przychody operacyjne, w tym:', 'Przychody finansowe, w tym:']
                    przychody_data = {
                        "Kategoria": przychody,
                        "Wartość": [get_value(pos, main_period) for pos in przychody]
                    }

                    koszty = ['Koszt wytworzenia produktów na własne potrzeby jednostki', 'Koszty działalności operacyjnej', 'Amortyzacja', 'Zużycie materiałów i energii', 'Usługi obce', 'Wynagrodzenia', 'Ubezpieczenia społeczne i inne świadczenia, w tym:', 'Pozostałe koszty, w tym:']
                    koszty_data = {
                        "Kategoria": koszty,
                        "Wartość": [get_value(pos, main_period) for pos in koszty]
            }

                    # Tworzenie wykresów piechart
                    fig_przychody = px.pie(pd.DataFrame(przychody_data), names='Kategoria', values='Wartość')
                    fig_koszty = px.pie(pd.DataFrame(koszty_data), names='Kategoria', values='Wartość')


                
                    with tab1:
                        # Struktura kosztów operacyjnych - udział procentowy
                        total = sum(data_koszty["Wartość"])
                        fig_pie1 = px.pie(
                            data_koszty,
                            names="Koszt",
                            values="Wartość",
                            hole=0.3
                        )
                        fig_pie1.update_layout(showlegend=False, width=500, height=400)
                        st.plotly_chart(fig_pie1, use_container_width=True)

                    with tab2:
                        # Wyświetlanie wykresów piechart
                        fig_przychody.update_layout(showlegend=False, width=500, height=400)
                        st.plotly_chart(fig_przychody)

                    with tab3:
                        fig_koszty.update_layout(showlegend=False, width=500, height=400)
                        st.plotly_chart(fig_koszty)


                # WSKAŹNIKI (dla jednego okresu)
                st.subheader("📊 Kluczowe wskaźniki finansowe")
                przychody = get_value(positions["przychody"], main_period)
                zysk_netto = get_value(positions["zysk_netto"], main_period)
                zysk_sprzedaz = get_value(positions["zysk_sprzedaz"], main_period)
                koszty = get_value(positions["koszty_operacyjne"], main_period)

                c1,c2,c3 =  st.columns(3)
                with c1:
                    st.metric(label="Rentowność netto", value=f"{round((zysk_netto / przychody) * 100, 2)}%")
                with c2:
                    st.metric(label="Rentowność ze sprzedaży", value=f"{round((zysk_sprzedaz / przychody) * 100, 2)}%")
                with c3:
                    st.metric(label="Udział kosztów operacyjnych w przychodach", value=f"{round((koszty / przychody) * 100, 2)}%")

            # Wiele okresów
                if st.session_state.liczba_okresow_rzis > 1:
                    st.subheader("📈 Wykresy czasowe i przekrojowe")

                    # Wykres zmian przychodów i zysków
                    df_plot = pd.DataFrame({
                        "Okres": periods,
                        "Przychody": [get_value(positions["przychody"], p) for p in periods],
                        "Zysk netto": [get_value(positions["zysk_netto"], p) for p in periods],
                        "Zysk sprzedaż": [get_value(positions["zysk_sprzedaz"], p) for p in periods]
                    })

                    tabs = st.tabs(["📉 Przychody i zyski", "📊 Struktura kosztów", "🧮 Wskaźniki"])

                    with tabs[0]:
                        fig = go.Figure()
                        fig.add_trace(go.Scatter(x=df_plot["Okres"], y=df_plot["Przychody"], mode='lines+markers', name='Przychody'))
                        fig.add_trace(go.Scatter(x=df_plot["Okres"], y=df_plot["Zysk netto"], mode='lines+markers', name='Zysk netto'))
                        fig.add_trace(go.Scatter(x=df_plot["Okres"], y=df_plot["Zysk sprzedaż"], mode='lines+markers', name='Zysk ze sprzedaży'))
                        fig.update_layout(title="Zmiany przychodów i zysków w czasie")
                        fig.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig, use_container_width=True)

                    with tabs[1]:
                        # Koszty operacyjne w czasie
                        koszty_kategorie = ['Amortyzacja', 'Zużycie materiałów i energii', 'Usługi obce', 'Wynagrodzenia']
                        koszt_df = pd.DataFrame({ "Okres": periods })
                        for koszt in koszty_kategorie:
                            koszt_df[koszt] = [get_value(koszt, p) for p in periods]

                        fig2 = px.area(koszt_df, x="Okres", y=koszty_kategorie, title="Struktura kosztów operacyjnych w czasie")
                        fig2.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig2, use_container_width=True)

                    with tabs[2]:
                        # Wskaźniki w czasie
                        df_ratio = pd.DataFrame({"Okres": periods})
                        df_ratio["Rentowność netto (%)"] = [
                            (get_value(positions["zysk_netto"], p) / get_value(positions["przychody"], p)) * 100
                            for p in periods
                        ]
                        df_ratio["Rentowność sprzedaży (%)"] = [
                            (get_value(positions["zysk_sprzedaz"], p) / get_value(positions["przychody"], p)) * 100
                            for p in periods
                        ]
                        df_ratio["Koszty/Przychody (%)"] = [
                            (get_value(positions["koszty_operacyjne"], p) / get_value(positions["przychody"], p)) * 100
                            for p in periods
                        ]

                        fig3 = px.line(df_ratio, x="Okres", y=["Rentowność netto (%)", "Rentowność sprzedaży (%)", "Koszty/Przychody (%)"],
                                    title="Wskaźniki finansowe w czasie")
                        fig3.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig3, use_container_width=True)


                                    # --- Budowanie JSON dla Małego Porównawczego ---

                    # 1) Wyciągnięcie wartości z get_value dla głównego okresu
                    main = str(main_period)
                    vals = {key: get_value(name, main_period) or 0
                            for key, name in positions.items()}

                    # 2) Metryki (wskaźniki)
                    przychody = vals["przychody"]
                    koszty_op  = vals["koszty_operacyjne"]
                    zysk_sprz  = vals["zysk_sprzedaz"]
                    zysk_net   = vals["zysk_netto"]

                    metrics = {
                        "rentowność_netto_%":   (zysk_net   / przychody * 100) if przychody else None,
                        "rentowność_sprzedaży_%": (zysk_sprz  / przychody * 100) if przychody else None,
                        "udział_kosztów_op_w_przychodach_%": (koszty_op / przychody * 100) if przychody else None
                    }

                    # 3) Surowe dane do wykresów

                    # 3.1 Bar poziomy (tak jak fig_bar)
                    bar = {
                        "labels": [
                            "Przychody netto ze sprzedaży",
                            "Koszty działalności operacyjnej",
                            "Zysk ze sprzedaży",
                            "Podatek dochodowy",
                            "Zysk netto"
                        ],
                        "values": [
                            przychody,
                            koszty_op,
                            zysk_sprz,
                            get_value("Podatek dochodowy", main_period) or 0,
                            zysk_net
                        ]
                    }

                    # 3.2 Pie – koszty operacyjne (tab1)
                    cost_items = ["amortyzacja", "materialy_energia", "uslugi_obce", "wynagrodzenia"]
                    donut_cost_op = {
                        "labels": [positions[k] for k in cost_items],
                        "values": [vals[k] for k in cost_items]
                    }

                    # 3.3 Pie – przychody i pełne koszty operacyjne (tab2, tab3)
                    donut_revenues = {
                        "labels": [
                            "Przychody netto ze sprzedaży",
                            "Pozostałe przychody operacyjne",
                            "Przychody finansowe"
                        ],
                        "values": [
                            vals["przychody"],
                            get_value(positions["przychody"], main_period) or 0,  # ew. inny klucz
                            get_value(positions.get("wynagrodzenia"), main_period) or 0
                        ]
                    }
                    donut_all_costs = {
                        "labels": koszty_data["Kategoria"],
                        "values": koszty_data["Wartość"]
                    }

                    # 4) Serie czasowe, jeśli jest >1 okres
                    timeseries = {}
                    if st.session_state.liczba_okresow_rzis > 1:
                        ts = {"Okres": [str(p) for p in periods]}
                        ts["Przychody"] = [get_value(positions["przychody"], p) for p in periods]
                        ts["Zysk netto"]     = [get_value(positions["zysk_netto"], p) for p in periods]
                        ts["Zysk ze sprzedaży"] = [get_value(positions["zysk_sprzedaz"], p) for p in periods]
                        # Dodajemy wskaźniki w czasie:
                        ts["Rentowność netto (%)"] = [
                            (get_value(positions["zysk_netto"], p)
                            / get_value(positions["przychody"], p) * 100
                            if get_value(positions["przychody"], p) else None)
                            for p in periods
                        ]
                        ts["Rentowność ze sprzedaży (%)"] = [
                            (get_value(positions["zysk_sprzedaz"], p)
                            / get_value(positions["przychody"], p) * 100
                            if get_value(positions["przychody"], p) else None)
                            for p in periods
                        ]
                        ts["Koszty/Przychody (%)"] = [
                            (get_value(positions["koszty_operacyjne"], p)
                            / get_value(positions["przychody"], p) * 100
                            if get_value(positions["przychody"], p) else None)
                            for p in periods
                        ]
                        timeseries = {
                            "periods": ts["Okres"],
                            "series": {
                                "Przychody": ts["Przychody"],
                                "Zysk netto": ts["Zysk netto"],
                                "Zysk sprzedaży": ts["Zysk ze sprzedaży"],
                                "Rentowność netto (%)": ts["Rentowność netto (%)"],
                                "Rentowność sprzedaży (%)": ts["Rentowność ze sprzedaży (%)"],
                                "Koszty/Przychody (%)": ts["Koszty/Przychody (%)"]
                            }
                        }

                    # 5) Złożenie finalnego context i zapis
                    context = {
                        "okres": main,
                        "wskaźniki": metrics,
                        "wykresy": {
                            "bar_poziomy": bar,
                            "donut_koszty_operacyjne": donut_cost_op,
                            "donut_przychody": donut_revenues,
                            "donut_koszty_pelne": donut_all_costs,
                            **({"timeseries": timeseries} if timeseries else {})
                        }
                    }

                    
                    st.session_state.json_rw = json.loads(json.dumps(context))


            if st.session_state.rw_method == "Standardowy Kalkulacyjny":
                # Definicja pozycji rachunku wyników Standardowy Kalkulacyjny
                # Definicja pozycji rachunku wyników
            # Definicja pozycji rachunku wyników
                positions = {
                    'sales_total': 'Przychody netto ze sprzedaży produktów, towarów i materiałów, w tym:',
                    'sales_affiliated': '-  od jednostek powiązanych',
                    'sales_products': 'Przychody netto ze sprzedaży  produktów',
                    'sales_goods': 'Przychody netto ze sprzedaży towarów i materiałów',
                    'cogs_total': 'Koszty sprzedanych produktów, towarów i materiałów, w tym:',
                    'cogs_affiliated': '-  jednostkom powiązanym',
                    'cogs_prod': 'Koszt wytworzenia  sprzedanych produktów',
                    'cogs_goods': 'Wartość sprzedanych towarów i materiałów',
                    'gross_profit': 'Zysk (strata) brutto ze sprzedaży (A -  B)',
                    'selling': 'Koszty sprzedaży',
                    'admin': 'Koszty ogólnego zarządu',
                    'op_profit': 'Zysk (strata) ze sprzedaży (C -  D -  E)',
                    'other_op_rev': 'Pozostałe przychody operacyjne',
                    'other_op_cost': 'Pozostałe koszty operacyjne',
                    'operating_profit': 'Zysk (strata) z działalności operacyjnej (F + G -  H)',
                    'fin_rev': 'Przychody finansowe',
                    'dividends_total': 'Dywidendy  i udziały w zyskach, w tym:',
                    'interest_rev': 'Odsetki, w tym:',
                    'gain_fin_total': 'Zysk z tytułu rozchodu aktywów finansowych, w tym:',
                    'fv_fin_rev': 'Aktualizacja  wartości aktywów finansowych',
                    'fin_cost': 'Koszty finansowe',
                    'interest_cost': 'Odsetki, w tym:',
                    'loss_fin_total': 'Strata z tytułu rozchodu aktywów finansowych, w tym:',
                    'fv_fin_cost': 'Aktualizacja  wartości aktywów finansowych',
                    'profit_brutto': 'Zysk (strata) brutto (I+J-K)',
                    'tax': 'Podatek dochodowy',
                    'other_mandatory': 'Pozostałe obowiązkowe zmniejszenia zysku (zwiększenia straty)',
                    'profit_net': 'Zysk (strata) netto (L-M-N)'
                }

                # Pobranie wartości dla głównego okresu
                latest = periods[0]
                vals = {k: get_value(name, latest) for k, name in positions.items()}

                # Układ: kolumny bar + donut tabs
                c1, c2 = st.columns([3, 4])

                with c1:
                    data_bar = pd.DataFrame({
                        'Pozycja': ['Przychody', 'Koszt własny', 'Zysk brutto', 'Koszty sprzedaży', 'Koszty zarządu', 'Zysk oper.'],
                        'Wartość': [
                            vals['sales_total'], vals['cogs_total'], vals['gross_profit'],
                            vals['selling'], vals['admin'], vals['op_profit']
                        ]
                    })
                    # Sortowanie danych
                    data_bar = data_bar.sort_values(by='Wartość', ascending=True)
                    fig_hbar = px.bar(data_bar, x='Wartość', y='Pozycja', orientation='h',
                                    title=f"Struktura RZiS za okres {latest}")
                    fig_hbar.update_layout(xaxis_title='Kwota', margin=dict(l=100))
                    st.plotly_chart(fig_hbar, use_container_width=True)

                with c2:
                    tab1, tab2, tab3 = st.tabs(['Przychody', 'Koszt własny', 'Przychody finansowe'])
                    df1 = pd.DataFrame({
                        'Segment': ['Produkty', 'Towary i materiały', 'Od powiązanych'],
                        'Wartość': [vals['sales_products'], vals['sales_goods'], vals['sales_affiliated']]
                    })
                    df2 = pd.DataFrame({
                        'Składnik': ['Produkcja', 'Towary i materiały', 'Od powiązanych'],
                        'Wartość': [vals['cogs_prod'], vals['cogs_goods'], vals['cogs_affiliated']]
                    })
                    df3 = pd.DataFrame({
                        'Źródło': ['Dywidendy', 'Odsetki', 'Zyski ze zbycia', 'Aktualizacja FV'],
                        'Wartość': [vals['dividends_total'], vals['interest_rev'], vals['gain_fin_total'], vals['fv_fin_rev']]
                    })
                    for tab, df_seg, title in [(tab1, df1, 'Segmenty przychodów'), (tab2, df2, 'Składniki kosztu własnego'), (tab3, df3, 'Źródła przychodów finansowych')]:
                        with tab:
                            fig = px.pie(df_seg, names=df_seg.columns[0], values='Wartość', hole=0.4, title=title)
                            st.plotly_chart(fig, use_container_width=True)

                    # Wskaźniki finansowe
                st.markdown(f"### Wskaźniki finansowe za okres {latest}")
                rev = vals['sales_total'] or 1

                # Marże
                margines = {
                    'Marża brutto (%)': vals['gross_profit'] / rev * 100,
                    'Marża zysku ze sprzedaży (%)': vals['op_profit'] / rev * 100,
                    'Marża operacyjna (%)': vals['operating_profit'] / rev * 100,
                    'Marża netto (%)': vals['profit_net'] / rev * 100
                }
                # Udział kosztu własnego
                margines['Udział kosztu własnego w przychodach (%)'] = -vals['cogs_total'] / rev * 100
                # Efektywna stopa podatkowa
                margines['Efektywna stopa podatkowa (%)'] = vals['tax'] / vals['gross_profit'] * 100 if vals['gross_profit'] else None

                # Struktura tabów
                tabs = st.tabs([
                    "Marże",
                    "Pozostałe wskaźniki"
                ])

                # Marże
                with tabs[0]:
                    cols = st.columns(4)
                    for i, (nazwa, wartosc) in enumerate(margines.items()):
                        if nazwa.startswith("Marża"):
                            cols[i].metric(nazwa, f"{wartosc:.2f}%")

                # Pozostałe wskaźniki
                with tabs[1]:
                    pozostale = [nazwa for nazwa in margines.keys() if not nazwa.startswith("Marża")]
                    cols = st.columns(len(pozostale))
                    for i, nazwa in enumerate(pozostale):
                        cols[i].metric(nazwa, f"{margines[nazwa]:.2f}%")
                # Analiza w czasie
                if liczba_okresow_rzis > 1:
                    st.markdown("---")
                    st.markdown("## Analiza w czasie")
                    df_time = pd.DataFrame({
                        'Okres': periods,
                        'Przychody': [get_value(positions['sales_total'], p) for p in periods],
                        'Zysk operacyjny': [get_value(positions['operating_profit'], p) for p in periods],
                        'Zysk netto': [get_value(positions['profit_net'], p) for p in periods]
                    })
                    fig_time = px.line(df_time, x='Okres', y=['Przychody','Zysk operacyjny','Zysk netto'], title='Wartości RZiS w czasie')
                    fig_time.update_xaxes(autorange='reversed')
                    st.plotly_chart(fig_time, use_container_width=True)
                    df_time['Marża operacyjna (%)'] = df_time['Zysk operacyjny']/df_time['Przychody']*100
                    df_time['Marża netto (%)'] = df_time['Zysk netto']/df_time['Przychody']*100
                    fig_margin = px.line(df_time, x='Okres', y=['Marża operacyjna (%)','Marża netto (%)'], title='Marże w czasie')
                    fig_margin.update_xaxes(autorange='reversed')
                    st.plotly_chart(fig_margin, use_container_width=True)
                else:
                    st.info(f"Dane tylko za jeden okres: {latest}")
                # --- 2) METRYKI ZA OKRES latest
                
                metrics = {
                    "marża_brutto_%":               (vals['gross_profit']     / rev) * 100 if vals['gross_profit'] is not None else None,
                    "marża_zysku_ze_sprzedaży_%":   (vals['op_profit']        / rev) * 100 if vals['op_profit'] is not None else None,
                    "marża_operacyjna_%":           (vals['operating_profit'] / rev) * 100 if vals['operating_profit'] is not None else None,
                    "marża_netto_%":                (vals['profit_net']       / rev) * 100 if vals['profit_net'] is not None else None,
                    "udział_kosztu_własnego_%":     (-vals['cogs_total']      / rev) * 100 if vals['cogs_total'] is not None else None,
                    "efektywna_stopa_podatkowa_%":  (vals['tax']              / vals['gross_profit']) * 100 if vals['gross_profit'] else None
                }

                # --- 3) SUROWE DANE DO WYKRESÓW ---

                charts = {}

                # 3.1 Wykres słupkowy: struktura podstawowa RZiS
                charts["bar_rzis_podstawowy"] = {
                    "pozycje":  ["Przychody", "Koszt własny", "Zysk brutto", "Koszty sprzedaży", "Koszty zarządu", "Zysk operacyjny"],
                    "wartości": [
                        vals['sales_total'],
                        vals['cogs_total'],
                        vals['gross_profit'],
                        vals['selling'],
                        vals['admin'],
                        vals['op_profit']
                    ]
                }

                # 3.2 Donuty: Przychody, Koszt własny, Przychody finansowe
                charts["donut_przychody"] = {
                    "labels": ["Produkty", "Towary i materiały", "Od jednostek powiązanych"],
                    "values": [vals['sales_products'], vals['sales_goods'], vals['sales_affiliated']]
                }
                charts["donut_koszt_wlasny"] = {
                    "labels": ["Produkcja", "Towary i materiały", "Od jednostek powiązanych"],
                    "values": [vals['cogs_prod'], vals['cogs_goods'], vals['cogs_affiliated']]
                }
                charts["donut_przychody_finansowe"] = {
                    "labels": ["Dywidendy", "Odsetki", "Zyski ze zbycia", "Aktualizacja wartości FV"],
                    "values": [vals['dividends_total'], vals['interest_rev'], vals['gain_fin_total'], vals['fv_fin_rev']]
                }

                # --- 4) ANALIZA W CZASIE (jeśli więcej niż 1 okres) ---
                if liczba_okresow_rzis > 1:
                    # Przygotowanie DataFrame
                    df_time = pd.DataFrame({
                        "Okres":            [str(p) for p in periods],
                        "Przychody":        [float(get_value(positions['sales_total'], p) or 0) for p in periods],
                        "Zysk_operacyjny":  [float(get_value(positions['operating_profit'], p) or 0) for p in periods],
                        "Zysk_netto":       [float(get_value(positions['profit_net'], p) or 0) for p in periods]
                    })

                    # 4.1 serie wartości
                    charts["line_rzis_wartosci"] = {
                        "periods": df_time["Okres"].tolist(),
                        "series": {
                            "Przychody":       df_time["Przychody"].tolist(),
                            "Zysk operacyjny": df_time["Zysk_operacyjny"].tolist(),
                            "Zysk netto":      df_time["Zysk_netto"].tolist()
                        }
                    }

                    # 4.2 serie marż
                    df_time["Marża operacyjna %"] = df_time["Zysk_operacyjny"] / df_time["Przychody"].replace({0:1}) * 100
                    df_time["Marża netto %"]      = df_time["Zysk_netto"]      / df_time["Przychody"].replace({0:1}) * 100
                    charts["line_rzis_marze"] = {
                        "periods": df_time["Okres"].tolist(),
                        "series": {
                            "Marża operacyjna %": df_time["Marża operacyjna %"].tolist(),
                            "Marża netto %":      df_time["Marża netto %"].tolist()
                        }
                    }
                uwagi = ''
                # --- 5) BUDOWANIE KONTEKSTU I JSON ---

                context = {
                    "okres": latest,
                    "wskaźniki": metrics,
                    "wykresy": charts,
                    "uwagi": uwagi
                }

                json_context = json.dumps(context, ensure_ascii=False, indent=2)
                st.session_state.json_rw = json_context
    if __name__ == "__main__":
        main()
elif is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") not in emails_list:
        st.warning("Twoje konto nie ma dostępu do tej aplikacji :/")
else:
     st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")