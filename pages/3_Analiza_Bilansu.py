import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import json
from dotenv import load_dotenv
import openai
import os

st.logo("logo_klb.png")
st.set_page_config(layout='wide')
st.title("Analiza Bilansu")

load_dotenv()
openai_client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])

emails_list = [
    "zdankowski.karol@gmail.com",
    'mpretki@fairpackaging.pl',
    'j.kalus@kancelaria-klb.pl',
    'a.wszolek@kancelaria-klb.pl',
]

is_logged_in = st.experimental_user.get("is_logged_in")
if is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") in emails_list:


    def main():
        if 'concatenated_df' not in st.session_state and 'modified_df' not in st.session_state and 'df_bilans' not in st.session_state :
            st.warning("Najpierw wczytaj dane z Bilansu")
            return

        if st.session_state.bilans_method =='standardowy bilans':
            if 'concatenated_df' in st.session_state:
                df0 = st.session_state.concatenated_df
                def preprocess_df1(df0):
                    df0['time'] = pd.to_datetime(
                        df0['rok'].astype(str) + '-' + df0['miesiąc'].astype(str),
                        format='%Y-%m'
                        )
                    return df0.sort_values('time')  # Ensure chronological order
                # Apply preprocessing
                df0 = preprocess_df1(df0.copy())
            else:
                df0 = st.session_state.df_bilans
                def preprocess_df2(df0):
                    """Convert reverse-indexed periods to datetime using day-based offsets."""
                    # Calculate day-based offsets (approximating 30 days/month)
                    days_per_period = 30  # Approximation
                    df0['time'] = pd.Timestamp.now() - pd.to_timedelta(
                        (df0['miesiąc'] - 1) * days_per_period,
                        unit='D'  # Using days instead of months
                    )
                    return df0.sort_values('time', ascending=False)
                df0 = preprocess_df2(df0.copy())
                st.dataframe(df0)

            # Ensure the 'miesiąc' column is integer
            df0['miesiąc'] = df0['miesiąc'].astype(int)
            df0['Value'] = df0['Value'].astype(float)
            if 'time' in df0.columns:
                    # Najnowszy okres
                    latest_data = df0.loc[df0['time'].idxmax()]
                    
                    # Dane tylko z najnowszego okresu
                    latest_dataframe = df0[df0['time'] == latest_data['time']]
        
            # -------------------------------------
            # WSKAŹNIKI: ZYSK NETTO, KAPITAŁ WŁASNY, ROE, ROA, etc.
            # Filtr for Zysk (strata) netto
            zysk_netto = df0[df0['Longest String'] == 'Zysk (strata) netto'].copy()
            kapital_wlasny = df0[df0['Longest String'] == 'Kapitał (fundusz) własny'].copy()

            merged_df = pd.merge(
                zysk_netto[['time', 'Value']],
                kapital_wlasny[['time', 'Value']],
                on='time',
                suffixes=('_zysk', '_kapital')
            )
            merged_df['ROE'] = merged_df['Value_zysk'] / merged_df['Value_kapital']

            # Filtr for Aktywa (Suma)
            aktywa_ogolem = df0[(df0['a/p'] == 'Aktywa') & (df0['Longest String'] == 'Suma')].copy()
            merged_roa = pd.merge(
                zysk_netto[['time','Value']],
                aktywa_ogolem[['time','Value']],
                on='time',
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
                    x='time',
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
                    x='time',
                    y='Value',
                    barmode='group',
                    title='Kapitał własny na przestrzeni czasu',
                    color='a/p',
                    text=kapital_filtered_df['Value'].apply(lambda x: f"{x:.2f}" if x>=0 else f"-{abs(x):.2f}")
                )
                fig_1.update_layout(yaxis_title='Wartość', xaxis_title='Miesiąc',showlegend=False)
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
                        aktywa_obrotowe[['time', 'Value']],
                        zobowiazania_krotko[['time', 'Value']],
                        on='time',
                        suffixes=('_aktywa', '_zobowiazania')
                    )
                    merged_df2['wskaznik_plynnosci'] = merged_df2['Value_aktywa'] / merged_df2['Value_zobowiazania']

                    fig = px.line(
                        merged_df2,
                        x='time',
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
                    x='time',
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
                month_donut = st.selectbox("Struktura aktywów obrotowych (miesiąc)", df0["time"].unique())
                donut_df = df0[df0["time"] == month_donut].copy()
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

            # 1) Obliczone wskaźniki (dla najnowszego okresu), klucze po polsku:
            # --- 1) METRYKI ZAKŁADKI TAB2 (Kapitał własny) i TAB3 (Płynność) oraz Tab1 średnie ROE/ROA
            metrics = {
                "średni_ROE": merged_df['ROE'].mean() if 'merged_df' in locals() else None,
                "średni_ROA": merged_roa['ROA'].mean() if 'merged_roa' in locals() else None,
                "płynność_bieżąca_ostatni_miesiąc": None,
                "płynność_szybka_ostatni_miesiąc": None,
                "płynność_podwyższona_ostatni_miesiąc": None,
                "wskaźnik_pokrycia_zobowiązań_należnościami": None,
                "zmodyfikowany_ROE_ostatni_miesiąc": None,
                "stopa_zwrotu_ze_aktywow_ostatni_miesiąc": None,
                "stopa_zwrotu_z_kapitału_ostatni_miesiąc": None,
                "wskaźnik_finansowania_aktywow_trw_kap_własnym": None,
                "stopa_zadłużenia_ostatni_miesiąc": None,
                "udział_zobowiązań_długoterminowych_w_pasywach": None,
                "udział_zobowiązań_krótkoterminowych_w_pasywach": None
            }

            # Zakładamy, że latest_dataframe istnieje i zawiera wiersze z ostatniego miesiąca
            if 'latest_dataframe' in locals():
                ld = latest_dataframe
                # płynności
                AOB = float(ld[ld['Longest String']=="Aktywa obrotowe"]['Value'])
                ZKR = float(ld[ld['Longest String']=="Zobowiązania krótkoterminowe"]['Value'])
                ZAP = float(ld[ld['Longest String']=="Zapasy"]['Value'])
                KRM = float(ld[ld['Longest String']=="Krótkoterminowe rozliczenia międzyokresowe"]['Value'])
                INW = float(ld[ld['Longest String']=="Inwestycje krótkoterminowe"]['Value'])
                ZDO = float(ld[ld['Longest String']=="z tytułu dostaw i usług, o okresie wymagalności:"]['Value'].sum())
                NDO = float(ld[ld['Longest String']=="z tytułu dostaw i usług, o okresie spłaty:"]['Value'].sum())
                # zyskowności
                ZN = float(ld[ld['Longest String']=="Zysk (strata) netto"]['Value'])
                KW = float(ld[ld['Longest String']=="Kapitał (fundusz) własny"]['Value'])
                AK_TRW = float(ld[ld['Longest String']=="Aktywa trwałe"]['Value'])
                # wskaźniki
                metrics.update({
                    "płynność_bieżąca_ostatni_miesiąc": AOB / ZKR if ZKR else None,
                    "płynność_szybka_ostatni_miesiąc": (AOB - ZAP - KRM) / ZKR if ZKR else None,
                    "płynność_podwyższona_ostatni_miesiąc": INW / ZKR if ZKR else None,
                    "wskaźnik_pokrycia_zobowiązań_należnościami": NDO / ZDO if ZDO else None,
                    "zmodyfikowany_ROE_ostatni_miesiąc": ZN / (KW - ZN) if (KW - ZN) else None,
                    "stopa_zwrotu_ze_aktywow_ostatni_miesiąc": ZN / AK_TRW if AK_TRW else None,
                    "stopa_zwrotu_z_kapitału_ostatni_miesiąc": ZN / KW if KW else None,
                    "wskaźnik_finansowania_aktywow_trw_kap_własnym": AK_TRW / (KW - ZN) if (KW - ZN) else None,
                    "stopa_zadłużenia_ostatni_miesiąc": ZDO / float(ld[(ld['Longest String']=="Suma") & (ld['a/p']=="Pasywa")]['Value']) if ZDO else None,
                    "udział_zobowiązań_długoterminowych_w_pasywach": float(ld[ld['Longest String']=="Zobowiązania długoterminowe"]['Value']) / float(ld[(ld['Longest String']=="Suma") & (ld['a/p']=="Pasywa")]['Value']) if ZDO else None,
                    "udział_zobowiązań_krótkoterminowych_w_pasywach": ZKR / float(ld[(ld['Longest String']=="Suma") & (ld['a/p']=="Pasywa")]['Value']) if ZKR else None
                })

            # 2) Surowe dane do wykresów:
            #   - suma aktywów/pasywów w czasie
            filtered_sum = df0[df0['Longest String'] == 'Suma']
            charts = {
                "bar_suma_ap": {
                    "periods": filtered_sum['time'].tolist(),
                    "series": {
                        "Aktywa": filtered_sum[filtered_sum['a/p'] == 'Aktywa']['Value'].tolist(),
                        "Pasywa": filtered_sum[filtered_sum['a/p'] == 'Pasywa']['Value'].tolist()
                    }
                },
                #   - kapitał własny w czasie
                "bar_kapital_wlasny": {
                    "periods": kapital_filtered_df['time'].tolist(),
                    "values": kapital_filtered_df['Value'].tolist()
                },
                #   - wskaźnik płynności bieżącej w czasie
                "line_plynnosc": {
                    "periods": merged_df2['time'].tolist() if 'merged_df2' in locals() else [],
                    "values": merged_df2['wskaznik_plynnosci'].tolist() if 'merged_df2' in locals() else []
                }
            }

            notes = 'a'
            # 3) Dane historyczne dla ROE/ROA (jeśli istnieją serie)
            if 'merged_df' in locals() and 'merged_roa' in locals():
                time_series = {
                    "ROE": {
                        "periods": merged_df['time'].tolist(),
                        "values": merged_df['ROE'].tolist()
                    },
                    "ROA": {
                        "periods": merged_roa['time'].tolist(),
                        "values": merged_roa['ROA'].tolist()
                    }
                }
                charts["timeseries_profitability"] = time_series

            # 4) Dodatkowe wskaźniki płynności w ostatnim miesiącu (jeśli są)
            if 'zobowiazania_kr' in locals():
                latest = latest_dataframe  # zakładamy, że jest defined
                płynność_bieżąca = latest[latest['Longest String'] == 'Aktywa obrotowe']['Value'].values[0] / latest[latest['Longest String'] == 'Zobowiązania krótkoterminowe']['Value'].values[0]
                płynność_szybka = (latest[latest['Longest String'] == 'Aktywa obrotowe']['Value'].values[0] - latest[latest['Longest String'] == 'Zapasy']['Value'].values[0] - latest[latest['Longest String'] == 'Krótkoterminowe rozliczenia międzyokresowe']['Value'].values[0]) / latest[latest['Longest String'] == 'Zobowiązania krótkoterminowe']['Value'].values[0]
                płynność_podwyższona = latest[latest['Longest String'] == 'Inwestycje krótkoterminowe']['Value'].values[0] / latest[latest['Longest String'] == 'Zobowiązania krótkoterminowe']['Value'].values[0]
                metrics.update({
                    "płynność_bieżąca_ostatni_okres": płynność_bieżąca,
                    "płynność_szybka_ostatni_okres": płynność_szybka,
                    "płynność_podwyższona_ostatni_okres": płynność_podwyższona
                })

            # 2.5 Donut: Struktura aktywów obrotowych — dla każdego miesiąca
            struktury = {}
            for m in sorted(df0['time'].unique()):
                sel = df0[
                    (df0['time']==m) &
                    (df0['a/p']=="Aktywa") &
                    df0['Longest String'].isin([
                        'Zapasy','Należności krótkoterminowe',
                        'Inwestycje krótkoterminowe',
                        'Krótkoterminowe rozliczenia międzyokresowe'
                    ])
                ]
                key = m.strftime("%Y-%m")
                struktury[key] = {                 # <- ogarniamy datetime zeby mogl byc w json
                    "labels": sel['Longest String'].tolist(),
                    "values": sel['Value'].tolist()
                }
            charts["donut_struktura_aktywow_obrotowych"] = struktury


            # 5) Budujemy finalny kontekst (bez company):
            context = {
                "okresy": df0['time'].sort_values().unique().tolist(),
                "metrics": metrics,
                "charts": charts,
                "notes": notes
            }

            # 6) Serializacja do JSON:
            json_context = json.dumps(context, ensure_ascii=False, indent=2, default=lambda obj: obj.isoformat())  # pandas.Timestamp has .isoformat())
            st.session_state.json_bilans = json_context



        if st.session_state.bilans_method == "mikro bilans":
            
            if st.session_state.df1 is None:
                df = st.session_state.modified_df

            if st.session_state.df1 is not None:
                df = st.session_state.df1


            if st.session_state.liczba_okresow is not None:
                def get_value(position):
                    if position in df['Nazwa pozycji'].values:
                        return df.loc[df['Nazwa pozycji'] == position, 'Kwota 1'].values[0]
                    return 0
            


                # Pobierz wartości z DataFrame
                aktywa_trwale = get_value('Aktywa trwałe, w tym środki trwałe')
                aktywa_obrotowe = get_value('Aktywa obrotowe, w tym:')
                zapasy = get_value('-zapasy')
                naleznosci = get_value('-należności krótkoterminowe')
                kapital_wlasny = get_value('Kapitał (fundusz) własny, w tym:')
                zobowiazania = get_value('Zobowiązania i rezerwy na zobowiązania, w tym:')
                aktywa_razem = get_value('Aktywa razem')
                pasywa_razem = get_value('Pasywa razem')

                # Oblicz wskaźniki
                current_ratio = aktywa_obrotowe / zobowiazania if zobowiazania != 0 else 0
                debt_to_equity = zobowiazania / kapital_wlasny if kapital_wlasny != 0 else 0
                equity_ratio = kapital_wlasny / aktywa_razem if aktywa_razem != 0 else 0
                inventory_ratio = zapasy / aktywa_obrotowe if aktywa_obrotowe != 0 else 0
                receivables_ratio = naleznosci / aktywa_obrotowe if aktywa_obrotowe != 0 else 0
                working_capital = aktywa_obrotowe - zobowiazania

                c1,c2 = st.columns([3,2])
                with c1:
                    fig2 = go.Figure(data=[
                        go.Bar(name='Aktywa', x=['Trwałe', 'Obrotowe'], y=[aktywa_trwale, aktywa_obrotowe]),
                        go.Bar(name='Finansowanie', x=['Kapitał własny', 'Zobowiązania'], y=[kapital_wlasny, zobowiazania])
                    ])
                    fig2.update_layout(barmode='group', title="Porównanie aktywów i źródeł finansowania")
                    st.plotly_chart(fig2)
                    
                with c2:
                    # Wykres 1 - Struktura aktywów obrotowych
                    components = {
                        "Składnik": ["Zapasy", "Należności", "Inne"],
                        "Wartość": [
                            zapasy,
                            naleznosci,
                            max(0, aktywa_obrotowe - zapasy - naleznosci)  # pozostałe składniki
                        ]
                    }
                    fig1 = px.pie(components, names="Składnik", values="Wartość", hole=0.4,title = "Struktura aktywów obrotowych")
                    st.plotly_chart(fig1)
            
                # Wyświetl wskaźniki
                st.header('Analiza mikrobilansu')
                col1, col2, col3 = st.columns(3)
                col1.metric("Bieżąca płynność", f"{current_ratio:.2f}", help="Aktywa obrotowe / Zobowiązania krótkoterminowe")
                col2.metric("Dług do kapitału", f"{debt_to_equity:.2f}", help="Zobowiązania / Kapitał własny")
                col3.metric("Udział kapitału", f"{equity_ratio:.2%}", help="Kapitał własny / Aktywa ogółem")

                col4, col5, col6 = st.columns(3)
                col4.metric("Zapasy w aktywach", f"{inventory_ratio:.2%}", help="Zapasy / Aktywa obrotowe")
                col5.metric("Należności w aktywach", f"{receivables_ratio:.2%}", help="Należności / Aktywa obrotowe")
                col6.metric("Kapitał pracujący", f"{working_capital:,.2f} zł", help="Aktywa obrotowe - Zobowiązania")

                if st.session_state.liczba_okresow > 1:
                    df_source = st.session_state.modified_df if st.session_state.df1 is None else st.session_state.df1

            
                    # Zakładamy, że kolumny Kwota 1, Kwota 2, ..., Kwota N odpowiadają kolejnym okresom
                    val_cols = [f"Kwota {i}"
                                for i in range(1, st.session_state.liczba_okresow + 1)]
                    long_df = df_source.melt(
                        id_vars=['Nazwa pozycji'],
                        value_vars=val_cols,
                        var_name='Okres',
                        value_name='Kwota'
                    )
                    # Period numbering to real labels
                    long_df['Okres'] = long_df['Okres'].str.replace('Kwota ', '').astype(int)

                    # Przykładowe wskaźniki do śledzenia w czasie
                    metrics = {
                        'Bieżąca płynność': ('Aktywa obrotowe, w tym:', 'Zobowiązania i rezerwy na zobowiązania, w tym:'),
                        'Dług do kapitału':    ('Zobowiązania i rezerwy na zobowiązania, w tym:', 'Kapitał (fundusz) własny, w tym:'),
                        'Udział kapitału':      ('Kapitał (fundusz) własny, w tym:', 'Aktywa razem'),
                    }

                    fig = go.Figure()
                    for name, (num, den) in metrics.items():
                        num_df = long_df[long_df['Nazwa pozycji'] == num]
                        den_df = long_df[long_df['Nazwa pozycji'] == den]
                        merged = pd.merge(num_df, den_df, on='Okres', suffixes=('_num', '_den'))
                        merged['Value'] = merged['Kwota_num'] / merged['Kwota_den']
                        fig.add_trace(go.Scatter(
                            x=merged['Okres'],
                            y=merged['Value'],
                            mode='lines+markers',
                            name=name
                        ))

                    fig.update_layout(
                        title='Wskaźniki finansowe w czasie (Mikrobilans)',
                        xaxis_title='Okres',
                        yaxis_title='Wartość wskaźnika',
                        legend_title='Wskaźniki'
                    )
                    fig.update_xaxes(autorange='reversed')
                    st.plotly_chart(fig)

                            
                # 1) Zbieramy obliczone metryki:
                metrics = {
                    "bieżąca_płynność": current_ratio,
                    "stosunek_długu_do_kapitału": debt_to_equity,
                    "udział_kapitału_w_aktywach": equity_ratio,
                    "udział_zapasów_w_aktywach": inventory_ratio,
                    "należności_w_aktywach": receivables_ratio,
                    "kapitał_pracujący": working_capital
                }

                # 2) Surowe dane do wykresów:
                charts = {
                    "Porównanie Aktywów i Źródeł Finansowania": {
                        "x": ["Trwałe", "Obrotowe"],
                        "series": {
                            "Aktywa": [aktywa_trwale, aktywa_obrotowe],
                            "Finansowanie": [kapital_wlasny, zobowiazania]
                        }
                    },
                    "Piechart przedstawiający strukture aktywów obrotowych": {
                        "labels": ["Zapasy", "Należności", "Inne"],
                        "values": [
                            zapasy,
                            naleznosci,
                            max(0, aktywa_obrotowe - zapasy - naleznosci)
                        ]
                    },
                }
                notes = 'detale potrzebne aby miał wiedze na temat ile dane wskaźnika to dobrze a ile źle'

                
                # 3) Przygotowanie danych do wykresów w czasie (jeśli jest więcej niż 1 okres)
                if st.session_state.liczba_okresow > 1:
                    df_source = st.session_state.modified_df if st.session_state.df1 is None else st.session_state.df1
                    val_cols = [f"Kwota {i}" for i in range(1, st.session_state.liczba_okresow + 1)]

                    long_df = df_source.melt(
                        id_vars=['Nazwa pozycji'],
                        value_vars=val_cols,
                        var_name='Okres',
                        value_name='Kwota'
                    )
                    long_df['Okres'] = long_df['Okres'].str.replace('Kwota ', '').astype(int)

                    metrics_defs = {
                        "bieżąca_płynność": (
                            "Aktywa obrotowe, w tym:",
                            "Zobowiązania i rezerwy na zobowiązania, w tym:"
                        ),
                        "dług_do_kapitału": (
                            "Zobowiązania i rezerwy na zobowiązania, w tym:",
                            "Kapitał (fundusz) własny, w tym:"
                        ),
                        "udział_kapitału_w_aktywach": (
                            "Kapitał (fundusz) własny, w tym:",
                            "Aktywa razem"
                        )
                    }

                    time_series = {}
                    for key, (num_label, den_label) in metrics_defs.items():
                        num_df = long_df[long_df['Nazwa pozycji'] == num_label][['Okres', 'Kwota']].rename(columns={'Kwota': 'num'})
                        den_df = long_df[long_df['Nazwa pozycji'] == den_label][['Okres', 'Kwota']].rename(columns={'Kwota': 'den'})
                        merged = pd.merge(num_df, den_df, on='Okres')
                        merged['value'] = merged['num'] / merged['den'].replace({0: pd.NA})
                        time_series[key] = {
                            "periods": merged['Okres'].tolist(),
                            "values": merged['value'].fillna(0).tolist()
                        }

                    charts["timeseries"] = time_series

                # 4) Budujemy finalny kontekst dla prompta:
                context = {
                    "periods": st.session_state.liczba_okresow,
                    "metrics": metrics,
                    "charts": charts,
                    "notes": notes
                }

                # 5) Serializujemy do JSON — to jedno źródło prawdy, które zobaczy LLM:
                json_context = json.dumps(context, ensure_ascii=False)
                st.session_state.json_bilans = json_context
                st.json(json_context)

        if st.session_state.bilans_method == "mały bilans":
            if 'modified_df' in st.session_state:
                df = st.session_state.modified_df
            if 'df_bilans' in st.session_state:
                df = st.session_state.df_bilans
            # Agregacja
            df_pivot = df.pivot_table(index='Nazwa pozycji', values='Kwota 1', aggfunc='sum')

            def get_value(position):
                return df_pivot.loc[position, 'Kwota 1'] if position in df_pivot.index else 0

            # Dane wejściowe
            aktywa_razem = get_value('AKTYWA razem (suma poz. A i B i C i D)')
            kapital_wlasny = get_value('Kapitał (fundusz) własny')
            zysk_netto = get_value('Zysk (strata) netto')
            aktywa_trwale = get_value('Aktywa trwałe')
            aktywa_obrotowe = get_value('Aktywa obrotowe')
            zobowiazania_krotk = get_value('Zobowiązania krótkoterminowe, w tym:')
            zobowiazania_dlugot = get_value('Zobowiązania długoterminowe, w tym:')
            rezerwy = get_value('Rezerwy na zobowiązania, w tym:')
            srodki_pieniezne = get_value('środki pieniężne w kasie i na rachunkach')
            zapasy = get_value('Zapasy')

            zobowiazania_ogolem = zobowiazania_krotk + zobowiazania_dlugot + rezerwy

            # Obliczenia
            ROE = zysk_netto / kapital_wlasny if kapital_wlasny else None
            ROA = zysk_netto / aktywa_razem if aktywa_razem else None
            rent_trwal = zysk_netto / aktywa_trwale if aktywa_trwale else None

            current_ratio = aktywa_obrotowe / zobowiazania_krotk if zobowiazania_krotk else None
            quick_ratio = (aktywa_obrotowe - zapasy) / zobowiazania_krotk if zobowiazania_krotk else None
            cash_ratio = srodki_pieniezne / zobowiazania_krotk if zobowiazania_krotk else None

            debt_to_assets = zobowiazania_ogolem / aktywa_razem if aktywa_razem else None
            debt_to_equity = zobowiazania_ogolem / kapital_wlasny if kapital_wlasny else None
            long_term_debt_share = zobowiazania_dlugot / zobowiazania_ogolem if zobowiazania_ogolem else None

            c0, c1 = st.columns([3,5])
            with c0:
                # filtruj dane
                df_filtered = df[df['Nazwa pozycji'].isin(['AKTYWA razem (suma poz. A i B i C i D)', 'PASYWA razem (suma poz. A i B)'])]
                nazwa_pozycji_map = {
                    'AKTYWA razem (suma poz. A i B i C i D)': 'Aktywa',
                    'PASYWA razem (suma poz. A i B)': 'Pasywa'
                }

                df_filtered['Nazwa pozycji'] = df_filtered['Nazwa pozycji'].map(nazwa_pozycji_map)

                # twórz wykres słupkowy
                fig = px.bar(df_filtered, x='Nazwa pozycji', y='Kwota 1',height=400)
                st.write('                  Aktywa vs Pasywa')
                # wyświetl wykres
                st.plotly_chart(fig)

                aktywa_value = df_filtered.loc[df_filtered['Nazwa pozycji'] == 'Aktywa', 'Kwota 1'].values[0]
                pasywa_value = df_filtered.loc[df_filtered['Nazwa pozycji'] == 'Pasywa', 'Kwota 1'].values[0]

                #if aktywa_value == pasywa_value:
                #    st.success("Aktywa i pasywa się zgadzają")
            # else:
                #   st.warning("Aktywa i pasywa się nie zgadzają")
            with c1:
                tab1, tab2, tab3= st.tabs([
                'Wskaźnik płynności bieżącej',
                "Struktura Aktywów",
                "Struktura Pasywów"
                ])
            
                aktywa_data = pd.DataFrame({
                    'Kategoria': ['Aktywa trwałe', 'Aktywa obrotowe'],
                    'Wartość': [aktywa_trwale, aktywa_obrotowe]
                })

                with tab1:
                    if current_ratio:
                        fig = go.Figure(go.Indicator(
                            mode = "gauge+number+delta",
                            value = current_ratio,
                            title = {'text': f'Wskaźnik bieżącej płynności: {current_ratio:.2f}'},
                            delta = {'reference': 1.5, 'increasing': {'color': "#2ecc71"}, 'decreasing': {'color': "#ff4d4d"}},
                            gauge = {
                                'axis': {'range': [0, 2], 'visible': True},
                                'bar': {'color': "#2ecc71" if current_ratio >= 1 else "#ff4d4d"},
                                'bgcolor': "white",
                                'borderwidth': 2,
                                'bordercolor': "gray",
                                'steps': [
                                    {'range': [0, 1.5], 'color': "#ff4d4d"},
                                    {'range': [1.5, 2], 'color': "#2ecc71"}],
                            }
                        ))
                        fig.update_layout(height=370)
                        st.plotly_chart(fig)
                    else:
                        st.write("Brak danych do wyliczenia wskaźnika płynności.")

                # Wykres donut aktywów
                with tab2:
                    fig_aktywa = px.pie(aktywa_data, names='Kategoria', values='Wartość', height=400, 
                                        color_discrete_sequence=["#7A288A", "#C7B8EA"])  # Kolorowy ciąg fioletowy
                    fig_aktywa.update_traces(hole=.4)  # Ustawienie otworu w środku donutu
                    st.plotly_chart(fig_aktywa)

                # Wykres donut pasywów
                with tab3:
                    pasywa_data = pd.DataFrame({
                        'Kategoria': ['Kapitał własny', 'Zobowiązania + rezerwy'],
                        'Wartość': [kapital_wlasny, zobowiazania_ogolem]
                    })
                    fig_pasywa = px.pie(pasywa_data, names='Kategoria', values='Wartość', height=400, 
                                        color_discrete_sequence=["#FF9900", "#FFC499"])  # Kolorowy ciąg pomarańczowy
                    fig_pasywa.update_traces(hole=.4)  # Ustawienie otworu w środku donutu
                    st.plotly_chart(fig_pasywa)
            # =====================
            # WYKRESY - PLOTLY
            # =====================

            tab1, tab2, tab3= st.tabs([
            "Wskaźniki Rentowności",
            "Wskaźniki zadłużenia",
            "Wskaźniki płynności",
            ])

            with tab1:
                col1, col2, col3 = st.columns(3)
                col1.metric("ROE", f"{ROE:.2%}" if ROE else "Brak danych")
                col2.metric("ROA", f"{ROA:.2%}" if ROA else "Brak danych")
                col3.metric("Rent. aktywów trwałych", f"{rent_trwal:.2%}" if rent_trwal else "Brak danych")
            with tab2:
                col4, col5, col6 = st.columns(3)
                col4.metric("Bieżąca płynność", f"{current_ratio:.2f}" if current_ratio else "Brak danych")
                col5.metric("Szybka płynność", f"{quick_ratio:.2f}" if quick_ratio else "Brak danych")
                col6.metric("Płynność gotówkowa", f"{cash_ratio:.2f}" if cash_ratio else "Brak danych")
            with tab3:
                col7, col8, col9 = st.columns(3)
                col7.metric("Zadłużenie ogólne", f"{debt_to_assets:.2%}" if debt_to_assets else "Brak danych")
                col8.metric("Zadł. do kapitału", f"{debt_to_equity:.2f}" if debt_to_equity else "Brak danych")
                col9.metric("Dług długoterm.", f"{long_term_debt_share:.2%}" if long_term_debt_share else "Brak danych")
            if st.session_state.liczba_okresow > 1:
                df_source = st.session_state.modified_df if 'modified_df' in st.session_state else st.session_state.df_bilans
                # Obsługa wielu okresów
            
                # Zakładamy kolumny Kwota 1..N
                val_cols = [f"Kwota {i}" for i in range(1, st.session_state.liczba_okresow + 1)]
                long_df = df_source.melt(
                    id_vars=['Nazwa pozycji'],
                    value_vars=val_cols,
                    var_name='Okres',
                    value_name='Kwota'
                )
                long_df['Okres'] = long_df['Okres'].str.replace('Kwota ', '').astype(int)

                # Obliczenie wskaźników w czasie
                metrics = {
                    'ROE': ('Zysk (strata) netto', 'Kapitał (fundusz) własny'),
                    'ROA': ('Zysk (strata) netto', 'AKTYWA razem (suma poz. A i B i C i D)'),
                    'Płynność bieżąca': ('Aktywa obrotowe', 'Zobowiązania krótkoterminowe, w tym:'),
                }
                fig = go.Figure()
                for name, (num, den) in metrics.items():
                    num_df = long_df[long_df['Nazwa pozycji'] == num]
                    den_df = long_df[long_df['Nazwa pozycji'] == den]
                    merged = pd.merge(num_df, den_df, on='Okres', suffixes=('_num','_den'))
                    merged['Value'] = merged['Kwota_num'] / merged['Kwota_den']
                    fig.add_trace(go.Scatter(
                        x=merged['Okres'],
                        y=merged['Value'],
                        mode='lines+markers',
                        name=name
                    ))

                fig.update_layout(
                    title='Wskaźniki finansowe w czasie (Mały bilans)',
                    xaxis_title='Okres',
                    yaxis_title='Wartość wskaźnika',
                    legend_title='Wskaźniki'
                )
                fig.update_xaxes(autorange='reversed')
                st.plotly_chart(fig)

            # 1) Obliczone wskaźniki (dla obecnego okresu), klucze po polsku:
            metrics = {
                "płynność_bieżąca": current_ratio,
                "płynność_szybka": quick_ratio,
                "płynność_gotówkowa": cash_ratio,
                "zadłużenie_ogólne": debt_to_assets,
                "zadłużenie_do_kapitału": debt_to_equity,
                "udział_długu_długoterminowego": long_term_debt_share,
                "rentowność_własnego_kapitału_ROE": ROE,
                "rentowność_aktywow_ROA": ROA,
                "rentowność_aktywow_trwałych": rent_trwal
            }

            # 2) Surowe dane do wykresów słupkowych i kołowych:
            charts = {
                "bar_aktywa_pasywa": {
                    "x": ["Aktywa", "Pasywa"],
                    "values": [aktywa_razem, pasywa_value]
                },
                "pie_struktura_aktywow": {
                    "labels": ["Aktywa trwałe", "Aktywa obrotowe"],
                    "values": [aktywa_trwale, aktywa_obrotowe]
                },
                "pie_struktura_pasywow": {
                    "labels": ["Kapitał własny", "Zobowiązania + rezerwy"],
                    "values": [kapital_wlasny, zobowiazania_ogolem]
                }
            }

            notes = ' '
            # 3) Dane historyczne (jeśli więcej niż 1 okres):
            if st.session_state.liczba_okresow > 1:
                df_source = st.session_state.modified_df if 'modified_df' in st.session_state else st.session_state.df_bilans
                val_cols = [f"Kwota {i}" for i in range(1, st.session_state.liczba_okresow + 1)]
                long_df = df_source.melt(
                    id_vars=['Nazwa pozycji'],
                    value_vars=val_cols,
                    var_name='Okres',
                    value_name='Kwota'
                )
                long_df['Okres'] = long_df['Okres'].str.replace('Kwota ', '').astype(int)

                # Definicje wskaźników do timeseries, etykiety po polsku:
                timeseries_defs = {
                    "rentowność_własnego_kapitału_ROE": (
                        "Zysk (strata) netto",
                        "Kapitał (fundusz) własny"
                    ),
                    "rentowność_aktywow_ROA": (
                        "Zysk (strata) netto",
                        "AKTYWA razem (suma poz. A i B i C i D)"
                    ),
                    "płynność_bieżąca": (
                        "Aktywa obrotowe",
                        "Zobowiązania krótkoterminowe, w tym:"
                    )
                }

                time_series = {}
                for key, (num_label, den_label) in timeseries_defs.items():
                    num_df = long_df[long_df['Nazwa pozycji'] == num_label][['Okres', 'Kwota']].rename(columns={'Kwota': 'num'})
                    den_df = long_df[long_df['Nazwa pozycji'] == den_label][['Okres', 'Kwota']].rename(columns={'Kwota': 'den'})
                    merged = pd.merge(num_df, den_df, on='Okres')
                    merged['value'] = merged['num'] / merged['den'].replace({0: pd.NA})
                    time_series[key] = {
                        "periods": merged['Okres'].tolist(),
                        "values": merged['value'].fillna(0).tolist()
                    }

                charts["timeseries"] = time_series

            # 4) Budujemy finalny kontekst (bez company):
            context = {
                "okresy": st.session_state.liczba_okresow,
                "mertrics": metrics,
                "charts": charts,
                "notes": notes
            }

            # 5) Serializacja do JSON:
            json_context = json.dumps(context, ensure_ascii=False, indent=2)
            st.session_state.json_bilans = json_context
            

    if __name__ == "__main__":
        main()
elif is_logged_in == True and st.experimental_user.get("email_verified") and st.experimental_user.get("email") not in emails_list:
        st.warning("Twoje konto nie ma dostępu do tej aplikacji :/")
else:
    st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")