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

is_logged_in = st.user.get("is_logged_in")
if is_logged_in == True and st.user.get("email_verified") and st.user.get("email") in emails_list:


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
                fig.update_layout(yaxis_title='Wartość', xaxis_title='Okres', legend_title='a/p')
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
                fig_1.update_layout(yaxis_title='Wartość', xaxis_title='Okres',showlegend=False)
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
                    fig.update_layout(yaxis_title='Wskaźnik Płynności', xaxis_title='Okres')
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
                fig.update_layout(yaxis_tickformat='%',xaxis_title='Okres')
                st.plotly_chart(fig)

            # --------------------- Tab 4: Wskaźniki zyskowności
            # --------------------- Tab 4: Wskaźniki zyskowności
            with tab4:
                chosen_month_2 = st.selectbox("Wybierz okres - zyskowność", sorted(df0["miesiąc"].unique()))
                
                # --- FUNKCJA OBLICZENIOWA ---
                def calculate_profitability_ratios(df):
                    if df.empty:
                        return None
                    try:
                        zysk_net = df[df['Longest String'] == "Zysk (strata) netto"]['Value'].values[0]
                        kapital = df[df['Longest String'] == 'Kapitał (fundusz) własny']['Value'].values[0]
                        # Używamy sumy aktywów z odpowiednim oznaczeniem a/p
                        aktywa = df[(df['Longest String'] == "Suma") & (df['a/p'] == 'Aktywa')]['Value'].values[0]

                        # 1. Zmodyfikowany ROE
                        if (kapital - zysk_net) != 0:
                            roe_mod = zysk_net / (kapital - zysk_net)
                        else:
                            roe_mod = 0.0

                        # 2. ROA (Stopa zwrotu z aktywów)
                        roa = zysk_net / aktywa if aktywa != 0 else 0
                        
                        # 3. ROE (Stopa zwrotu z kapitału własnego)
                        roe = zysk_net / kapital if kapital != 0 else 0

                        return {"roe_mod": roe_mod, "roa": roa, "roe": roe}
                    except:
                        return None

                # --- POBIERANIE DANYCH ---
                wskaznik_df = df0[df0["miesiąc"] == chosen_month_2].copy()
                current_prof = calculate_profitability_ratios(wskaznik_df)

                prev_month_2 = chosen_month_2 - 1
                prev_df_2 = df0[df0["miesiąc"] == prev_month_2].copy()
                previous_prof = calculate_profitability_ratios(prev_df_2)

                if current_prof:
                    k0, k1, k2 = st.columns([2,2,2])

                    def get_prof_delta(key):
                        if previous_prof:
                            return current_prof[key] - previous_prof[key]
                        return None

                    with k0:
                        d = get_prof_delta("roe_mod")
                        # Wykorzystujemy formatowanie procentowe .1% bezpośrednio w metric
                        st.metric("#### Zmodyfikowany Wskaźnik ROE", 
                                f"{current_prof['roe_mod']:.1%}", 
                                delta=f"{d:.1%}" if d is not None else None)
                        st.markdown(f"<font color='purple'>**Optymalna wartość:** 10%-20%</font>", unsafe_allow_html=True)

                    with k1:
                        d = get_prof_delta("roa")
                        st.metric("#### Stopa zwrotu z aktywów (ROA)", 
                                f"{current_prof['roa']*100:.1f}%", 
                                delta=f"{d*100:.1f}%" if d is not None else None)
                        st.markdown(f"<font color='purple'>**Optymalna wartość:** 5% - 10%</font>", unsafe_allow_html=True)

                    with k2:
                        d = get_prof_delta("roe")
                        st.metric("#### Stopa zwrotu z kapitału (ROE)", 
                                f"{current_prof['roe']*100:.1f}%", 
                                delta=f"{d*100:.1f}%" if d is not None else None)
                        st.markdown(f"<font color='purple'>**Optymalna wartość:** 10% - 20%</font>", unsafe_allow_html=True)
                else:
                    st.warning("Brak danych do obliczenia wskaźników zyskowności.")
            # --------------------- Tab 5: Wskaźniki zadłużenia
            # --------------------- Tab 5: Wskaźniki zadłużenia
            with tab5:
                chosen_month_1 = st.selectbox("Wybierz okres - zadłużenie", sorted(df0["miesiąc"].unique()))
                
                # --- FUNKCJA OBLICZENIOWA ---
                def calculate_debt_ratios(df):
                    if df.empty:
                        return None
                    try:
                        zob_i_rez = df[df['Longest String'] == "Zobowiązania i rezerwy na zobowiązania"]['Value'].values[0]
                        pasywa = df[(df['Longest String'] == "Suma") & (df['a/p'] == 'Pasywa')]['Value'].values[0]
                        akt_trwale = df[df['Longest String'] == "Aktywa trwałe"]['Value'].values[0]
                        zysk_net = df[df['Longest String'] == "Zysk (strata) netto"]['Value'].values[0]
                        kapital = df[df['Longest String'] == 'Kapitał (fundusz) własny']['Value'].values[0]
                        zob_dl = df[df['Longest String'] == "Zobowiązania długoterminowe"]['Value'].values[0]
                        zob_kr = df[df['Longest String'] == "Zobowiązania krótkoterminowe"]['Value'].values[0]

                        # 1. Wskaźnik finansowania aktywów trwałych kapitałem własnym
                        if (kapital - zysk_net) != 0:
                            fatkw = akt_trwale / (kapital - zysk_net)
                        else:
                            fatkw = 0.0

                        # 2. Stopa zadłużenia
                        stopa_zadz = zob_i_rez / pasywa if pasywa != 0 else 0
                        
                        # 3. Udział zobowiązań długoterminowych
                        u_dl = zob_dl / pasywa if pasywa != 0 else 0
                        
                        # 4. Udział zobowiązań krótkoterminowych
                        u_kr = zob_kr / pasywa if pasywa != 0 else 0

                        return {"fatkw": fatkw, "stopa_zadz": stopa_zadz, "u_dl": u_dl, "u_kr": u_kr}
                    except:
                        return None

                # --- POBIERANIE DANYCH ---
                wskaznik_df = df0[df0["miesiąc"] == chosen_month_1].copy()
                current_debt = calculate_debt_ratios(wskaznik_df)

                prev_month_1 = chosen_month_1 - 1
                prev_df_1 = df0[df0["miesiąc"] == prev_month_1].copy()
                previous_debt = calculate_debt_ratios(prev_df_1)

                if current_debt:
                    k0, k1, k2, k3 = st.columns([2,2,2,2])

                    def get_debt_delta(key):
                        if previous_debt:
                            return current_debt[key] - previous_debt[key]
                        return None

                    with k0:
                        d = get_debt_delta("fatkw")
                        st.metric("#### Finansowanie aktywów trwałych kw", 
                                f"{current_debt['fatkw']:.2f}", 
                                delta=f"{d:.2f}" if d is not None else None)
                        st.markdown("<font color='purple'>**Optymalna wartość:** >1</font>", unsafe_allow_html=True)

                    with k1:
                        d = get_debt_delta("stopa_zadz")
                        # Tu używamy inverse, bo wzrost zadłużenia jest negatywny
                        st.metric("#### Stopa Zadłużenia", 
                                f"{current_debt['stopa_zadz']*100:.2f}%", 
                                delta=f"{d*100:.2f}%" if d is not None else None,
                                delta_color="inverse")
                        st.markdown("<font color='purple'>**Optymalna wartość:** 50%-70%</font>", unsafe_allow_html=True)

                    with k2:
                        d = get_debt_delta("u_dl")
                        st.metric("#### Udział zob. długoterminowych", 
                                f"{current_debt['u_dl']*100:.2f}%", 
                                delta=f"{d*100:.2f}%" if d is not None else None,
                                delta_color="inverse")
                        st.markdown("<font color='purple'>**Optymalna wartość:** 30%-50%</font>", unsafe_allow_html=True)

                    with k3:
                        d = get_debt_delta("u_kr")
                        st.metric("#### Udział zob. krótkoterminowych", 
                                f"{current_debt['u_kr']*100:.2f}%", 
                                delta=f"{d*100:.2f}%" if d is not None else None,
                                delta_color="inverse")
                        st.markdown("<font color='purple'>**Optymalna wartość:** 20%-40%</font>", unsafe_allow_html=True)
                else:
                    st.warning("Brak danych do obliczenia wskaźników zadłużenia.")
            # --------------------- Tab 6: Wskaźniki płynności
            with tab6:
                chosen_month = st.selectbox("Wybierz okres - płynność", sorted(df0["miesiąc"].unique()))
                
                # --- DANE DLA OBECNEGO MIESIĄCA ---
                wskaznik_df = df0[df0["miesiąc"] == chosen_month].copy()
                
                # Funkcja pomocnicza, aby nie powtarzać kodu dla każdego miesiąca
                def calculate_ratios(df):
                    if df.empty:
                        return None
                    try:
                        zob_kr = df[df['Longest String'] == "Zobowiązania krótkoterminowe"]['Value'].values[0]
                        akt_ob = df[df['Longest String'] == "Aktywa obrotowe"]['Value'].values[0]
                        krm_val = df[df['Longest String'] == "Krótkoterminowe rozliczenia międzyokresowe"]['Value'].values[0]
                        zap = df[df['Longest String'] == "Zapasy"]['Value'].values[0]
                        inw_kr = df[df['Longest String'] == "Inwestycje krótkoterminowe"]['Value'].values[0]
                        
                        zob_dos = df[df['Longest String'] == "z tytułu dostaw i usług, o okresie wymagalności:"]['Value'].sum()
                        nal_dos = df[df['Longest String'] == "z tytułu dostaw i usług, o okresie spłaty:"]['Value'].sum()
                        
                        # Obliczenia wskaźników
                        r1 = akt_ob / zob_kr if zob_kr != 0 else 0
                        r2 = (akt_ob - zap - krm_val) / zob_kr if zob_kr != 0 else 0
                        r3 = inw_kr / zob_kr if zob_kr != 0 else 0
                        r4 = nal_dos / zob_dos if zob_dos != 0 else 0
                        
                        return {"r1": r1, "r2": r2, "r3": r3, "r4": r4}
                    except:
                        return None

                # Obliczamy wyniki dla obecnego i poprzedniego miesiąca
                current_results = calculate_ratios(wskaznik_df)
                
                previous_month = chosen_month - 1
                wskaznik_df_prev = df0[df0["miesiąc"] == previous_month].copy()
                previous_results = calculate_ratios(wskaznik_df_prev)

                if current_results:
                    z1, z2, z3, z4 = st.columns([2,2,2,2])
                    
                    # Funkcja do generowania delty
                    def get_delta(key):
                        if previous_results:
                            return current_results[key] - previous_results[key]
                        return None

                    with z1:
                        delta = get_delta("r1")
                        st.metric("#### Wskaźnik płynności bieżącej", 
                                f"{current_results['r1']:.2f}", 
                                delta=f"{delta:.2f}" if delta is not None else None)
                        st.markdown("<font color='purple'>**Optymalna wartość:** 1,5 - 2,5</font>", unsafe_allow_html=True)

                    with z2:
                        delta = get_delta("r2")
                        st.metric("#### Wskaźnik płynności szybkiej", 
                                f"{current_results['r2']:.2f}", 
                                delta=f"{delta:.2f}" if delta is not None else None)
                        st.markdown("<font color='purple'>**Optymalna wartość:** 1,0 - 1,5</font>", unsafe_allow_html=True)

                    with z3:
                        delta = get_delta("r3")
                        st.metric("#### Wskaźnik podwyższonej płynności", 
                                f"{current_results['r3']:.2f}", 
                                delta=f"{delta:.2f}" if delta is not None else None)
                        st.markdown("<font color='purple'>**Optymalna wartość:** >0,5</font>", unsafe_allow_html=True)

                    with z4:
                        delta = get_delta("r4")
                        st.metric("#### Wskaźnik pokrycia zobowiązań należnościami", 
                                f"{current_results['r4']:.2f}", 
                                delta=f"{delta:.2f}" if delta is not None else None)
                        st.markdown("<font color='purple'>**Optymalna wartość:** 1,0 - 1,5</font>", unsafe_allow_html=True)
                else:
                    st.warning("Brak wystarczających danych do obliczenia wskaźników dla tego miesiąca.")



            # --------------------- Tab 8: Struktura pozycji
            with tab7:
                month_donut = st.selectbox("Struktura aktywów obrotowych (okres)", df0["time"].unique())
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
                    st.warning("Brak danych do wyświetlenia dla wybranego okresu.")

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
            st.subheader("Szybkie Porady Dyrektora Finansowego")

            # porady dyrektor finansowy
            cr = metrics["płynność_bieżąca_ostatni_miesiąc"]
            if cr < 1.5:
                st.info(f"Wskaznik płynności bieżącej: ({cr:.2f}) Zagrożenie utratą wypłacalności. Musimy wydłużyć terminy płatności u dostawców (zobowiązania) i jednocześnie przyspieszyć spływ należności od klientów. Rozważ faktoring.")
            
            fin = metrics["wskaźnik_finansowania_aktywow_trw_kap_własnym"]
            if fin < 1.0 and AK_TRW !=0 :
                st.info(f"Wskaźnik finansowania aktywów trwałych kapitałem własnym: ({fin:.2f}) Złamanie złotej zasady bilansowej. Finansujemy długoterminowe maszyny/budynki krótkoterminowymi kredytami. Należy zrefinansować dług krótkoterminowy na kredyt inwestycyjny (long-term).")
            
            zwr_k=metrics["stopa_zwrotu_z_kapitału_ostatni_miesiąc"]
            if zwr_k < 0.1:
                st.info(f"Stopa zwrotu z kapitału: {zwr_k:.2f} Niska atrakcyjność dla właścicieli. Kapitał pracuje zbyt wolno. Należy przeprowadzić audyt kosztów stałych lub rozważyć bezpieczną dźwignię finansową, jeśli koszt długu jest niższy niż ROA.")
            quick=metrics["płynność_szybka_ostatni_miesiąc"] 

            if quick < 1.0:
                st.info(f"Płynność szybka: Zbyt dużo kapitału zamrożonego w zapasach. Pieniądze leżą w magazynie, a nie na koncie. Zarządzam natychmiastową inwentaryzację i wyprzedaż leżaków magazynowych oraz optymalizację zamówień (JIT).")
            debt=metrics["stopa_zadłużenia_ostatni_miesiąc"]
            if debt > 0.7:
                st.info(f"Stopa zadłużenia: {debt:.2f} Przeciążenie długiem. Ryzyko utraty kontroli nad firmą na rzecz wierzycieli. Priorytetem jest zatrzymanie zysków w firmie (brak dywidendy) lub dokapitalizowanie przez udziałowców.")

            # 6. ROA - Stopa zwrotu z aktywów (Optymalna: 5% - 10%)
            roa_val = metrics["stopa_zwrotu_ze_aktywow_ostatni_miesiąc"]
            if roa_val is not None and roa_val < 0.05:
                st.warning(f"Niska rentowność aktywów ROA ({roa_val*100:.2f}%). Majątek firmy generuje zbyt mało zysku. Należy sprawdzić, czy nie posiadamy zbędnych środków trwałych lub nieefektywnych zapasów.")

            # 7. Płynność podwyższona / gotówkowa (Optymalna: > 0,5)
            cash_ratio = metrics["płynność_podwyższona_ostatni_miesiąc"]
            if cash_ratio is not None and cash_ratio < 0.5:
                st.info(f"Wskaźnik podwyższonej płynności ({cash_ratio:.2f}) jest poniżej 0.5. Mamy zbyt mało 'żywej gotówki' i inwestycji krótkoterminowych. Ryzyko problemów z natychmiastową spłatą nagłych zobowiązań.")

            # 8. Wskaźnik pokrycia zobowiązań należnościami (Optymalna: 1,0 - 1,5)
            cov_ratio = metrics["wskaźnik_pokrycia_zobowiązań_należnościami"]
            if cov_ratio is not None:
                if cov_ratio < 1.0:
                    st.warning(f"Wskaźnik pokrycia ({cov_ratio:.2f}) poniżej 1.0. To nasi dostawcy kredytują nas bardziej niż my naszych klientów. Może to pogorszyć relacje z kontrahentami.")
                elif cov_ratio > 1.5:
                    st.info(f"Wskaźnik pokrycia ({cov_ratio:.2f}) powyżej 1.5. Zbyt optymistycznie kredytujemy klientów, co mrozi nasz kapitał w ich fakturach.")

            # 9. Udział zobowiązań krótkoterminowych w pasywach (Optymalna: 20% - 40%)
            ukr_val = metrics["udział_zobowiązań_krótkoterminowych_w_pasywach"]
            if ukr_val is not None and ukr_val > 0.40:
                st.error(f"Nadmierny udział zobowiązań krótkoterminowych ({ukr_val*100:.2f}%). Struktura finansowania jest zbyt 'gorąca'. Zalecam próbę zamiany części długu krótkoterminowego na kredyt długoterminowy.")

            # 10. Zmodyfikowany ROE (Optymalna: 10% - 20%)
            roe_m = metrics["zmodyfikowany_ROE_ostatni_miesiąc"]
            if roe_m is not None and roe_m < 0.10:
                st.info(f"Zmodyfikowany ROE ({roe_m*100:.2f}%) poniżej progu 10%. Rentowność kapitału po wyłączeniu wpływu wyniku bieżącego jest niesatysfakcjonująca dla inwestorów.")

            # 11. Stopa zadłużenia (Dolna granica normy 50%)
            if debt is not None and debt < 0.5:
                st.info(f"Niska stopa zadłużenia ({debt*100:.2f}%). Firma jest bardzo bezpieczna, ale być może nie wykorzystuje efektu dźwigni finansowej do szybszego wzrostu.")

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
            # 1. Przygotowanie źródła danych
            df_source = st.session_state.df1 if st.session_state.df1 is not None else st.session_state.modified_df
            
            # Pobieramy techniczne nazwy kolumn (Kwota 1, Kwota 2...)
            kwota_cols = [c for c in df_source.columns if "Kwota" in c]
            
            # --- MAPOWANIE NA PRZYJAZNE NAZWY ---
            friendly_names = {}
            for i, col in enumerate(kwota_cols):
                if i == 0:
                    friendly_names[col] = "Aktualny miesiąc"
                elif i == 1:
                    friendly_names[col] = "Poprzedni miesiąc"
                else:
                    friendly_names[col] = f"{i} miesiące wcześniej"
            
            inv_friendly = {v: k for k, v in friendly_names.items()}

            # UI: Globalny Selectbox dla Mikrobilansu
            chosen_friendly = st.selectbox("Wybierz okres do analizy (Mikrobilans):", list(friendly_names.values()), index=0)
            chosen_col = inv_friendly[chosen_friendly]
            
            # Określenie okresu do delty (następny w liście kwota_cols)
            idx = kwota_cols.index(chosen_col)
            prev_col = kwota_cols[idx + 1] if idx + 1 < len(kwota_cols) else None

            # Funkcja pomocnicza do pobierania wartości
            def get_val(position, col_name):
                if position in df_source['Nazwa pozycji'].values:
                    val = df_source.loc[df_source['Nazwa pozycji'] == position, col_name].values[0]
                    return val if pd.notnull(val) else 0
                return 0

            # --- 2. OBLICZENIA DLA WYBRANEGO OKRESU ---
            akt_trwale = get_val('Aktywa trwałe, w tym środki trwałe', chosen_col)
            akt_obrotowe = get_val('Aktywa obrotowe, w tym:', chosen_col)
            zapasy = get_val('-zapasy', chosen_col)
            naleznosci = get_val('-należności krótkoterminowe', chosen_col)
            kapital_wlasny = get_val('Kapitał (fundusz) własny, w tym:', chosen_col)
            zobowiazania = get_val('Zobowiązania i rezerwy na zobowiązania, w tym:', chosen_col)
            akt_razem = get_val('Aktywa razem', chosen_col)
            pas_razem = get_val('Pasywa razem', chosen_col)

            # Wskaźniki bieżące
            current_ratio = akt_obrotowe / zobowiazania if zobowiazania != 0 else 0
            debt_to_equity = zobowiazania / kapital_wlasny if kapital_wlasny != 0 else 0
            equity_ratio = kapital_wlasny / akt_razem if akt_razem != 0 else 0
            inventory_ratio = zapasy / akt_obrotowe if akt_obrotowe != 0 else 0
            receivables_ratio = naleznosci / akt_obrotowe if akt_obrotowe != 0 else 0
            working_capital = akt_obrotowe - zobowiazania

            # --- 3. OBLICZENIA DLA POPRZEDNIEGO OKRESU (DO DELTY) ---
            prev_m = {}
            if prev_col:
                p_akt_o = get_val('Aktywa obrotowe, w tym:', prev_col)
                p_zob = get_val('Zobowiązania i rezerwy na zobowiązania, w tym:', prev_col)
                p_kap = get_val('Kapitał (fundusz) własny, w tym:', prev_col)
                p_akt_r = get_val('Aktywa razem', prev_col)
                p_zap = get_val('-zapasy', prev_col)
                p_nal = get_val('-należności krótkoterminowe', prev_col)

                prev_m['current'] = p_akt_o / p_zob if p_zob != 0 else 0
                prev_m['debt_eq'] = p_zob / p_kap if p_kap != 0 else 0
                prev_m['eq_ratio'] = p_kap / p_akt_r if p_akt_r != 0 else 0
                prev_m['inv_ratio'] = p_zap / p_akt_o if p_akt_o != 0 else 0
                prev_m['rec_ratio'] = p_nal / p_akt_o if p_akt_o != 0 else 0
                prev_m['work_cap'] = p_akt_o - p_zob

            def get_d(current_val, key):
                if key in prev_m and current_val is not None:
                    diff = current_val - prev_m[key]
                    return diff if abs(diff) > 1e-6 else None
                return None

            # --- 4. WIZUALIZACJA ---
            st.header(f'Analiza mikrobilansu: {chosen_friendly}')
            
            c1, c2 = st.columns([3, 2])
            with c1:
                fig_comp = go.Figure(data=[
                    go.Bar(name='Aktywa', x=['Trwałe', 'Obrotowe'], y=[akt_trwale, akt_obrotowe], marker_color='#7A288A'),
                    go.Bar(name='Finansowanie', x=['Kapitał własny', 'Zobowiązania'], y=[kapital_wlasny, zobowiazania], marker_color='#FF9900')
                ])
                fig_comp.update_layout(barmode='group', title="Aktywa vs Źródła finansowania")
                st.plotly_chart(fig_comp)
                
            with c2:
                other_assets = max(0, akt_obrotowe - zapasy - naleznosci)
                fig_pie = px.pie(names=["Zapasy", "Należności", "Inne"], values=[zapasy, naleznosci, other_assets], 
                                hole=0.4, title="Struktura aktywów obrotowych",
                                color_discrete_sequence=px.colors.qualitative.Pastel)
                st.plotly_chart(fig_pie)

            # --- 5. METRYKI Z DELTAMI ---
            col1, col2, col3 = st.columns(3)
            d = get_d(current_ratio, 'current'); col1.metric("Bieżąca płynność", f"{current_ratio:.2f}", delta=f"{d:.2f}" if d else None)
            d = get_d(debt_to_equity, 'debt_eq'); col2.metric("Dług do kapitału", f"{debt_to_equity:.2f}", delta=f"{d:.2f}" if d else None, delta_color="inverse")
            d = get_d(equity_ratio, 'eq_ratio'); col3.metric("Udział kapitału", f"{equity_ratio:.2%}", delta=f"{d:.2%}" if d else None)

            col4, col5, col6 = st.columns(3)
            d = get_d(inventory_ratio, 'inv_ratio'); col4.metric("Zapasy w aktywach", f"{inventory_ratio:.2%}", delta=f"{d:.2%}" if d else None, delta_color="inverse")
            d = get_d(receivables_ratio, 'rec_ratio'); col5.metric("Należności w aktywach", f"{receivables_ratio:.2%}", delta=f"{d:.2%}" if d else None)
            d = get_d(working_capital, 'work_cap'); col6.metric("Kapitał pracujący", f"{working_capital:,.2f} zł", delta=f"{d:,.2f}" if d else None)

            # --- 6. WYKRES TRENDU ---
            if st.session_state.liczba_okresow > 1:
                st.write("---")
                long_df = df_source.melt(id_vars=['Nazwa pozycji'], value_vars=kwota_cols, var_name='Okres', value_name='Kwota')
                
                trend_metrics_defs = {
                    'Bieżąca płynność': ('Aktywa obrotowe, w tym:', 'Zobowiązania i rezerwy na zobowiązania, w tym:'),
                    'Dług do kapitału': ('Zobowiązania i rezerwy na zobowiązania, w tym:', 'Kapitał (fundusz) własny, w tym:'),
                    'Udział kapitału': ('Kapitał (fundusz) własny, w tym:', 'Aktywa razem'),
                }

                fig_trend = go.Figure()
                for name, (num, den) in trend_metrics_defs.items():
                    n_df = long_df[long_df['Nazwa pozycji'] == num][['Okres', 'Kwota']].rename(columns={'Kwota': 'num'})
                    d_df = long_df[long_df['Nazwa pozycji'] == den][['Okres', 'Kwota']].rename(columns={'Kwota': 'den'})
                    m_df = pd.merge(n_df, d_df, on='Okres')
                    m_df['Value'] = m_df['num'] / m_df['den']
                    m_df['Okres_Etykieta'] = m_df['Okres'].map(friendly_names)
                    
                    fig_trend.add_trace(go.Scatter(x=m_df['Okres_Etykieta'], y=m_df['Value'], mode='lines+markers', name=name))

                fig_trend.update_layout(title='Trendy Mikrobilansu', xaxis_title='Okres', yaxis_title='Wartość', height=500)
                fig_trend.update_xaxes(autorange='reversed')
                st.plotly_chart(fig_trend)
           
            st.subheader("Szybkie Porady Dyrektora Finansowego")

            # 1. Płynność bieżąca
            if current_ratio < 1.2:
                st.info(f"Bieżąca płynność: ({current_ratio:.2f}). Jesteśmy na krawędzi. Jeden zator płatniczy i nie mamy na ZUS. Priorytet to ściągnięcie gotówki od dłużników.")

            # 2. Udział kapitału własnego
            if equity_ratio < 0.2:
                st.info(f"Udział kapitału własnego: ({equity_ratio:.2%}). Firma jedzie na pożyczonym. Ryzykujemy techniczne bankructwo. Sugeruję dopłatę do kapitału lub wstrzymanie wypłat prywatnych.")

            # 3. Kapitał pracujący
            if working_capital < 0:
                st.error(f"Kapitał pracujący: ({working_capital:,.2f} zł). Sytuacja krytyczna – nasze długi krótkoterminowe są większe niż cały majątek obrotowy. Natychmiastowe cięcie kosztów!")

            # 4. Zapasy w aktywach
            if inventory_ratio > 0.4:
                st.info(f"Zapasy w aktywach: ({inventory_ratio:.2%}). Skupiliśmy towar, który nie schodzi. W mikrofirmie gotówka jest królem, a u nas leży na półkach. Stopujmy zamówienia.")

            # 5. Dług do kapitału
            if debt_to_equity > 3.0:
                st.info(f"Dług do kapitału: ({debt_to_equity:.2f}). Przelewarowanie. Każda złotówka własna jest obciążona trzema złotówkami długu. To bardzo niebezpieczny taniec na linie.")
            # --- 7. SERIALIZACJA DO JSON ---
            export_metrics = {
                "okres_analizy": chosen_friendly,
                "wskaźniki": {
                    "bieżąca_płynność": current_ratio,
                    "dług_do_kapitału": debt_to_equity,
                    "udział_kapitału_w_aktywach": equity_ratio,
                    "udział_zapasów_w_aktywach": inventory_ratio,
                    "należności_w_aktywach": receivables_ratio,
                    "kapitał_pracujący": working_capital
                },
                "wartosci_bazowe": {
                    "aktywa_razem": akt_razem,
                    "pasywa_razem": pas_razem,
                    "kapital_wlasny": kapital_wlasny,
                    "zobowiazania": zobowiazania
                }
            }

            context = {
                "metoda": "Mikrobilans",
                "liczba_okresow": st.session_state.liczba_okresow,
                "dane_okresowe": export_metrics,
                "notatki": ""
            }

            st.session_state.json_bilans = json.dumps(context, ensure_ascii=False, indent=2)

        if st.session_state.bilans_method == "mały bilans":
            # 1. Pobranie źródła danych
            df_source = st.session_state.modified_df if 'modified_df' in st.session_state else st.session_state.df_bilans
            
            # Pobieramy kolumny techniczne (Kwota 1, Kwota 2...)
            kwota_cols = [c for c in df_source.columns if "Kwota" in c]
            
            # --- MAPOWANIE NA PRZYJAZNE NAZWY ---
            friendly_names = {}
            for i, col in enumerate(kwota_cols):
                if i == 0:
                    friendly_names[col] = "Aktualny Miesiąc"
                elif i == 1:
                    friendly_names[col] = "Miesiąc Poprzedni"
                else:
                    friendly_names[col] = f"{i} miesiące wcześniej"
            
            # Odwrócony słownik do wyszukiwania technicznego
            inv_friendly = {v: k for k, v in friendly_names.items()}

            # UI: Wybór miesiąca (przyjazne nazwy)
            chosen_friendly = st.selectbox("Wybierz okres do analizy:", list(friendly_names.values()), index=0)
            chosen_col = inv_friendly[chosen_friendly]
            
            # Logika poprzedniego okresu do delty
            idx = kwota_cols.index(chosen_col)
            prev_col = kwota_cols[idx + 1] if idx + 1 < len(kwota_cols) else None

            # Agregacja danych
            cols_to_pivot = [chosen_col]
            if prev_col: cols_to_pivot.append(prev_col)
            df_pivot = df_source.pivot_table(index='Nazwa pozycji', values=cols_to_pivot, aggfunc='sum')

            # Funkcje bezpiecznego pobierania wartości
            def get_v(pos, col_name):
                return df_pivot.loc[pos, col_name] if col_name and pos in df_pivot.index else 0

            # --- 2. OBLICZENIA BIEŻĄCE ---
            akt_razem = get_v('AKTYWA razem (suma poz. A i B i C i D)', chosen_col)
            pas_razem = get_v('PASYWA razem (suma poz. A i B)', chosen_col)
            kapital = get_v('Kapitał (fundusz) własny', chosen_col)
            zysk = get_v('Zysk (strata) netto', chosen_col)
            akt_trw = get_v('Aktywa trwałe', chosen_col)
            akt_obr = get_v('Aktywa obrotowe', chosen_col)
            zob_kr = get_v('Zobowiązania krótkoterminowe, w tym:', chosen_col)
            zob_dl = get_v('Zobowiązania długoterminowe, w tym:', chosen_col)
            rez = get_v('Rezerwy na zobowiązania, w tym:', chosen_col)
            zap = get_v('Zapasy', chosen_col)
            pieniadze = get_v('środki pieniężne w kasie i na rachunkach', chosen_col)
            zob_ogolem = zob_kr + zob_dl + rez

            # Wskaźniki bieżące
            ROE = zysk / kapital if kapital != 0 else 0
            ROA = zysk / akt_razem if akt_razem != 0 else 0
            rent_t = zysk / akt_trw if akt_trw != 0 else 0
            curr_r = akt_obr / zob_kr if zob_kr != 0 else 0
            quick_r = (akt_obr - zap) / zob_kr if zob_kr != 0 else 0
            cash_r = pieniadze / zob_kr if zob_kr != 0 else 0
            d_to_a = zob_ogolem / akt_razem if akt_razem != 0 else 0
            d_to_e = zob_ogolem / kapital if kapital != 0 else 0
            l_term_s = zob_dl / zob_ogolem if zob_ogolem != 0 else 0

            # --- 3. OBLICZENIA POPRZEDNIE (DO DELTY) ---
            prev_m = {}
            if prev_col:
                z_p = get_v('Zysk (strata) netto', prev_col)
                k_p = get_v('Kapitał (fundusz) własny', prev_col)
                ar_p = get_v('AKTYWA razem (suma poz. A i B i C i D)', prev_col)
                at_p = get_v('Aktywa trwałe', prev_col)
                ao_p = get_v('Aktywa obrotowe', prev_col)
                zk_p = get_v('Zobowiązania krótkoterminowe, w tym:', prev_col)
                zd_p = get_v('Zobowiązania długoterminowe, w tym:', prev_col)
                rz_p = get_v('Rezerwy na zobowiązania, w tym:', prev_col)
                zp_p = get_v('Zapasy', prev_col)
                sp_p = get_v('środki pieniężne w kasie i na rachunkach', prev_col)
                zo_p = zk_p + zd_p + rz_p

                prev_m['ROE'] = z_p / k_p if k_p != 0 else 0
                prev_m['ROA'] = z_p / ar_p if ar_p != 0 else 0
                prev_m['rent_t'] = z_p / at_p if at_p != 0 else 0
                prev_m['curr'] = ao_p / zk_p if zk_p != 0 else 0
                prev_m['quick'] = (ao_p - zp_p) / zk_p if zk_p != 0 else 0
                prev_m['cash'] = sp_p / zk_p if zk_p != 0 else 0
                prev_m['d_to_a'] = zo_p / ar_p if ar_p != 0 else 0
                prev_m['d_to_e'] = zo_p / k_p if k_p != 0 else 0
                prev_m['l_term'] = zd_p / zo_p if zo_p != 0 else 0

            def get_delta(curr_val, key):
                if key in prev_m and curr_val is not None:
                    diff = curr_val - prev_m[key]
                    return diff if abs(diff) > 1e-6 else None
                return None

            # --- 4. WIZUALIZACJA GÓRNA ---
            c0, c1 = st.columns([3,5])
            with c0:
                fig_bar = px.bar(x=['Aktywa', 'Pasywa'], y=[akt_razem, pas_razem], height=400, 
                                labels={'x': 'Kategoria', 'y': 'Wartość'},
                                color=['Aktywa', 'Pasywa'], color_discrete_map={'Aktywa': '#7A288A', 'Pasywa': '#FF9900'})
                st.write(f'Bilans: {chosen_friendly}')
                st.plotly_chart(fig_bar)

            with c1:
                tab_g1, tab_g2, tab_g3 = st.tabs(['Wskaźnik płynności', "Struktura Aktywów", "Struktura Pasywów"])
                with tab_g1:
                    # FIX: Delta w zegarze bierze wartość z poprzedniego miesiąca jako referencję
                    ref_val = prev_m.get('curr', 1.5) if prev_col else 1.5
                    fig_gauge = go.Figure(go.Indicator(
                        mode = "gauge+number+delta", value = curr_r,
                        delta = {'reference': ref_val, 'increasing': {'color': "#2ecc71"}, 'decreasing': {'color': "#ff4d4d"}},
                        title = {'text': f"Płynność: {chosen_friendly}"},
                        gauge = {'axis': {'range': [0, 5]}, 'bar': {'color': "black"},
                                'steps': [{'range': [0, 1.5], 'color': "#ff4d4d"}, {'range': [1.5, 5], 'color': "#2ecc71"}]}
                    ))
                    fig_gauge.update_layout(height=370)
                    st.plotly_chart(fig_gauge)
                with tab_g2:
                    fig_akt = px.pie(names=['Trwałe', 'Obrotowe'], values=[akt_trw, akt_obr], hole=.4, height=400, color_discrete_sequence=["#7A288A", "#C7B8EA"])
                    st.plotly_chart(fig_akt)
                with tab_g3:
                    fig_pas = px.pie(names=['Kapitał własny', 'Zobowiązania'], values=[kapital, zob_ogolem], hole=.4, height=400, color_discrete_sequence=["#FF9900", "#FFC499"])
                    st.plotly_chart(fig_pas)

            # --- 5. METRYKI ---
            st.write("---")
            t1, t2, t3 = st.tabs(["Zyskowność", "Zadłużenie", "Płynność"])
            with t1:
                cl1, cl2, cl3 = st.columns(3)
                d = get_delta(ROE, 'ROE'); cl1.metric("ROE", f"{ROE:.2%}", delta=f"{d:.2%}" if d else None)
                d = get_delta(ROA, 'ROA'); cl2.metric("ROA", f"{ROA:.2%}", delta=f"{d:.2%}" if d else None)
                d = get_delta(rent_t, 'rent_t'); cl3.metric("Rent. akt. trwałych", f"{rent_t:.2%}", delta=f"{d:.2%}" if d else None)
            with t2:
                cl1, cl2, cl3 = st.columns(3)
                d = get_delta(d_to_a, 'd_to_a'); cl1.metric("Zadłużenie ogólne", f"{d_to_a:.2%}", delta=f"{d:.2%}" if d else None, delta_color="inverse")
                d = get_delta(d_to_e, 'd_to_e'); cl2.metric("Zadł. do kapitału", f"{d_to_e:.2f}", delta=f"{d:.2f}" if d else None, delta_color="inverse")
                d = get_delta(l_term_s, 'l_term'); cl3.metric("Dług długoterm.", f"{l_term_s:.2%}", delta=f"{d:.2%}" if d else None, delta_color="inverse")
            with t3:
                cl1, cl2, cl3 = st.columns(3)
                d = get_delta(curr_r, 'curr'); cl1.metric("Bieżąca płynność", f"{curr_r:.2f}", delta=f"{d:.2f}" if d else None)
                d = get_delta(quick_r, 'quick'); cl2.metric("Szybka płynność", f"{quick_r:.2f}", delta=f"{d:.2f}" if d else None)
                d = get_delta(cash_r, 'cash'); cl3.metric("Płynność gotówkowa", f"{cash_r:.2f}", delta=f"{d:.2f}" if d else None)

            # --- 6. WYKRES TRENDU ---
            if st.session_state.liczba_okresow > 1:
                st.write("---")
                st.subheader("Trendy wskaźników w czasie")
                # Przekształcenie do formatu długiego i użycie przyjaznych nazw na osi X
                long_df = df_source.melt(id_vars=['Nazwa pozycji'], value_vars=kwota_cols, var_name='Okres', value_name='Kwota')
                long_df['Okres_Etykieta'] = long_df['Okres'].map(friendly_names)
                
                trend_defs = {'ROE': ('Zysk (strata) netto', 'Kapitał (fundusz) własny'),
                            'ROA': ('Zysk (strata) netto', 'AKTYWA razem (suma poz. A i B i C i D)'),
                            'Płynność': ('Aktywa obrotowe', 'Zobowiązania krótkoterminowe, w tym:')}
                
                fig_trend = go.Figure()
                for name, (n_lab, d_lab) in trend_defs.items():
                    n_data = long_df[long_df['Nazwa pozycji'] == n_lab][['Okres', 'Kwota']].rename(columns={'Kwota': 'num'})
                    d_data = long_df[long_df['Nazwa pozycji'] == d_lab][['Okres', 'Kwota']].rename(columns={'Kwota': 'den'})
                    m_data = pd.merge(n_data, d_data, on='Okres')
                    m_data['Value'] = m_data['num'] / m_data['den']
                    # Mapowanie osi X na przyjazne nazwy
                    m_data['X_friendly'] = m_data['Okres'].map(friendly_names)
                    fig_trend.add_trace(go.Scatter(x=m_data['X_friendly'], y=m_data['Value'], mode='lines+markers', name=name))
                
                fig_trend.update_layout(xaxis_title='Okres', yaxis_title='Wartość', height=500)
                # Odwrócenie osi X, aby "Aktualny Miesiąc" był po prawej (koniec osi czasu)
                fig_trend.update_xaxes(autorange="reversed")
                st.plotly_chart(fig_trend)

            st.subheader("Szybkie Porady Dyrektora Finansowego")

            # 1. Płynność bieżąca
            if curr_r < 1.5:
                st.info(f"Wskaźnik płynności bieżącej: ({curr_r:.2f}). Zarządzanie płynnością leży. Musimy pilnie wydłużyć terminy płatności u dostawców i skrócić spływ należności (faktoring to opcja).")

            # 2. ROA - Rentowność aktywów
            if ROA < 0.05:
                st.info(f"ROA: ({ROA:.2%}). Majątek firmy nie zarabia na siebie. Mamy zbyt dużo martwych aktywów – czas sprzedać niewykorzystane maszyny lub wynająć wolne powierzchnie.")

            # 3. Zadłużenie do kapitału (D/E)
            if d_to_e > 2.0:
                st.info(f"Dług do kapitału: ({d_to_e:.2f}). Wierzyciele ryzykują więcej niż my. Banki zaraz zaczną stawiać trudne warunki. Czas ograniczyć inwestycje z długu.")

            # 4. Płynność szybka
            if quick_r < 1.0:
                st.info(f"Płynność szybka: ({quick_r:.2f}). Zbyt dużo kapitału zamrożonego w zapasach. Pieniądze kurzą się w magazynie. Zarządzam inwentaryzację i wyprzedaż 'leżaków'.")

            # 5. Udział długu długoterminowego
            if l_term_s < 0.3:
                st.info(f"Struktura długu: ({l_term_s:.2%}). Opieramy się na drogich kredytach obrotowych. Trzeba skonsolidować to w jeden tani kredyt inwestycyjny, by odciążyć bieżący cash-flow.")



            # --- 7. SERIALIZACJA DO JSON (DLA KONTEKSTU AI/RAPORTÓW) ---
            # Przygotowujemy słownik z aktualnie wybranymi danymi
            metrics_export = {
                "wybrany_okres": chosen_friendly,
                "wskaźniki": {
                    "płynność_bieżąca": curr_r,
                    "płynność_szybka": quick_r,
                    "płynność_gotówkowa": cash_r,
                    "zadłużenie_ogólne": d_to_a,
                    "zadłużenie_do_kapitału": d_to_e,
                    "udział_długu_długoterminowego": l_term_s,
                    "rentowność_własnego_kapitału_ROE": ROE,
                    "rentowność_aktywow_ROA": ROA,
                    "rentowność_aktywow_trwałych": rent_t
                },
                "surowe_wartosci": {
                    "aktywa_razem": akt_razem,
                    "pasywa_razem": pas_razem,
                    "zysk_netto": zysk,
                    "kapital_wlasny": kapital,
                    "zobowiazania_ogolem": zob_ogolem
                }
            }

            # Budujemy finalny kontekst
            context = {
                "metoda": "Mały Bilans",
                "liczba_okresow_w_pliku": st.session_state.liczba_okresow,
                "analizowany_okres": metrics_export,
                "notatki": " "
            }

            # Zapis do session_state
            st.session_state.json_bilans = json.dumps(context, ensure_ascii=False, indent=2)
    if __name__ == "__main__":
        main()
elif is_logged_in == True and st.user.get("email_verified") and st.user.get("email") not in emails_list:
        st.warning("Twoje konto nie ma dostępu do tej aplikacji :/")
else:
    st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")