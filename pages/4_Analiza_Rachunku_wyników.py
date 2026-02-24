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
is_logged_in = st.user.get("is_logged_in")
if is_logged_in == True and st.user.get("email_verified") and st.user.get("email") in emails_list:
    def main():
        if st.session_state.rw_method == "Standardowy Porównawczy":
            # --- 1. Przygotowanie danych ---
            if 'rw_concatenated_df' not in st.session_state and 'rw_df' not in st.session_state:
                st.warning("Najpierw wczytaj dane z Rachunku Wyników.")
                return

            if 'rw_concatenated_df' in st.session_state:
                df = st.session_state.rw_concatenated_df.copy()
                df['miesiąc'] = df['miesiąc'].astype(int)
                def preprocess_df1(df):
                    df['time'] = pd.to_datetime(df['rok'].astype(str) + '-' + df['miesiąc'].astype(str), format='%Y-%m')
                    return df.sort_values('time', ascending=False)
                df = preprocess_df1(df)
            else:
                df = st.session_state.rw_df.copy()
                def preprocess_df2(df):
                    days_per_period = 30
                    df['time'] = pd.Timestamp.now() - pd.to_timedelta((df['miesiąc'] - 1) * days_per_period, unit='D')
                    return df.sort_values('time', ascending=False)
                df = preprocess_df2(df)

            df['Value'] = df['Value'].astype(float)

    
            
            # Pobieramy unikalne okresy i tworzymy mapowanie na przyjazne nazwy
            available_periods = df['time'].unique()
            period_options = {p: p.strftime('%Y-%m') for p in available_periods}
            
            # Tworzymy listę do selectboxa (np. "2024-12")
            chosen_period_str = st.selectbox(
                "Wybierz okres do wyświetlenia wskaźników (porównanie z okresem poprzednim):",
                options=list(period_options.values()),
                key="rw_period_selector"
            )

            # Identyfikacja wybranego i poprzedniego okresu
            chosen_time = [t for t, s in period_options.items() if s == chosen_period_str][0]
            idx = list(available_periods).index(chosen_time)
            prev_time = available_periods[idx + 1] if idx + 1 < len(available_periods) else None

            # Filtrowanie danych dla wybranego i poprzedniego okresu
            current_df = df[df['time'] == chosen_time]
            previous_df = df[df['time'] == prev_time] if prev_time is not None else pd.DataFrame()

            # Funkcja pomocnicza do pobierania wartości
            def get_v(dataframe, label):
                res = dataframe[dataframe['Longest String'] == label]['Value']
                return res.values[0] if not res.empty else 0

            # Pobieranie danych bieżących
            p_netto = get_v(current_df, 'Przychody netto ze sprzedaży i zrównane z nimi, w tym:')
            z_sprzedazy = get_v(current_df, 'Zysk (strata) ze sprzedaży (A-B)')
            z_operacyjny = get_v(current_df, 'Zysk (strata) z działalności operacyjnej (C+D-E)')
            z_brutto = get_v(current_df, 'Zysk (strata) brutto (F+G-H)')
            z_netto = get_v(current_df, 'Zysk (strata) netto (I-J-K)')
            podatek = get_v(current_df, 'Podatek dochodowy')
            amort = get_v(current_df, 'Amortyzacja')
            ods = get_v(current_df, 'Odsetki, w tym:')
            mat_ene = get_v(current_df, 'Zużycie materiałów i energii')
            usl_obce = get_v(current_df, 'Usługi obce')
            wynagrodzenia = get_v(current_df, 'Wynagrodzenia')
            ubezpieczenia = get_v(current_df, 'Ubezpieczenia społeczne i inne świadczenia w tym:')
            k_operacyjne = get_v(current_df, 'Koszty działalności operacyjnej')
            pozostale_k = get_v(current_df, 'Pozostałe koszty rodzajowe')

            # --- 3. Obliczenia wskaźników i delt ---
            def calc_metrics(c_df):
                if c_df.empty: return None
                p = get_v(c_df, 'Przychody netto ze sprzedaży i zrównane z nimi, w tym:')
                zb = get_v(c_df, 'Zysk (strata) brutto (F+G-H)')
                if p == 0: return None
                return {
                    "m_sprzedazy": get_v(c_df, 'Zysk (strata) ze sprzedaży (A-B)') / p,
                    "m_oper": get_v(c_df, 'Zysk (strata) z działalności operacyjnej (C+D-E)') / p,
                    "m_brutto": zb / p,
                    "m_netto": get_v(c_df, 'Zysk (strata) netto (I-J-K)') / p,
                    "esp": get_v(c_df, 'Podatek dochodowy') / zb if zb != 0 else 0,
                    "u_mat": get_v(c_df, 'Zużycie materiałów i energii') / p,
                    "u_uslugi": get_v(c_df, 'Usługi obce') / p,
                    "u_wyn": (get_v(c_df, 'Wynagrodzenia') + get_v(c_df, 'Ubezpieczenia społeczne i inne świadczenia w tym:')) / p,
                    "u_k_rodz": get_v(c_df, 'Koszty działalności operacyjnej') / p,
                    "u_pozostale": get_v(c_df, 'Pozostałe koszty rodzajowe') / p,
                    "zadluzenie": (get_v(c_df, 'Zysk (strata) ze sprzedaży (A-B)') + get_v(c_df, 'Amortyzacja')) / get_v(c_df, 'Odsetki, w tym:') if get_v(c_df, 'Odsetki, w tym:') != 0 else 0
                }

            curr_m = calc_metrics(current_df)
            prev_m = calc_metrics(previous_df)

            def get_delta(key):
                if curr_m and prev_m and key in curr_m and key in prev_m:
                    return curr_m[key] - prev_m[key]
                return None

            # --- 4. Wyświetlanie górnych wykresów ---
            c0, c1 = st.columns([2,4])
            with c0:
                # Pozostawiamy średnie bez zmian (dla całego okresu)
                necessary_values = ['Przychody netto ze sprzedaży i zrównane z nimi, w tym:', 'Zysk (strata) z działalności operacyjnej (C+D-E)', 'Zysk (strata) netto (I-J-K)']
                df_pivot = df[df['Longest String'].isin(necessary_values)].pivot_table(index='time', columns='Longest String', values='Value', aggfunc='sum')
                
                m_ebit = (df_pivot['Zysk (strata) z działalności operacyjnej (C+D-E)'] / df_pivot['Przychody netto ze sprzedaży i zrównane z nimi, w tym:']).mean() * 100
                m_netto_avg = (df_pivot['Zysk (strata) netto (I-J-K)'] / df_pivot['Przychody netto ze sprzedaży i zrównane z nimi, w tym:']).mean() * 100
                
                st.metric("#### Średni EBIT Margin", f"{m_ebit:.2f}%")
                st.metric("#### Średni Net Margin", f"{m_netto_avg:.2f}%")

            with c1:
                st.plotly_chart(px.bar(df[df['Longest String'] == 'Przychody netto ze sprzedaży i zrównane z nimi, w tym:'], x='time', y='Value', title='Przychody netto ze sprzedaży (historia)'))

            # --- 5. TABS ze wskaźnikami i deltami ---
            tab1, tab2, tab3, tab4, tab5 = st.tabs(["Zysk netto", "Koszty operacyjne", "Wskaźniki zyskowności", "Struktura kosztów", "Wskaźniki zadłużenia"])

            with tab1:
                st.plotly_chart(px.line(df[df['Longest String'] == 'Zysk (strata) netto (I-J-K)'], x='time', y='Value', color_discrete_sequence=['green'], title='Trend Zysku Netto'))

            with tab2:
                st.plotly_chart(px.line(df[df['Longest String'] == 'Koszty działalności operacyjnej'], x='time', y='Value', color_discrete_sequence=['red'], title='Trend Kosztów'))

            with tab3:
                z1, z2, z3, z4, z5 = st.columns(5)
                def show_metric(col, label, key, is_pct=True):
                    val = curr_m[key] * 100 if is_pct else curr_m[key]
                    d = get_delta(key)
                    d_val = d * 100 if d is not None and is_pct else d
                    col.metric(label, f"{val:.2f}{'%' if is_pct else ''}", delta=f"{d_val:.2f}{'%' if is_pct else ''}" if d is not None else None)

                show_metric(z1, "Marża sprzedaży", "m_sprzedazy")
                z1.markdown("<font color='purple'>**Optymalna wartość:** >30%</font>", unsafe_allow_html=True)
                show_metric(z2, "Marża operacyjna", "m_oper")
                z2.markdown("<font color='purple'>**Optymalna wartość:** >20%</font>", unsafe_allow_html=True)
                show_metric(z3, "Marża brutto", "m_brutto")
                z3.markdown("<font color='purple'>**Optymalna wartość:** >30%</font>", unsafe_allow_html=True)
                show_metric(z4, "Marża netto", "m_netto")
                z4.markdown("<font color='purple'>**Optymalna wartość:** >12%</font>", unsafe_allow_html=True)
                show_metric(z5, "Efekt. stopa pod.", "esp")
                z5.markdown("<font color='purple'>**Optymalna wartość:** <19%</font>", unsafe_allow_html=True)

            with tab4:
                m1, m2, m3 = st.columns(3)
                show_metric(m1, "Udz. mat. i energii", "u_mat")
                m1.markdown("<font color='purple'>**Optymalna wartość:** <35%</font>", unsafe_allow_html=True)
                show_metric(m1, "Udz. wynagr. i ubezp.", "u_wyn")
                m1.markdown("<font color='purple'>**Optymalna wartość:** <40%</font>", unsafe_allow_html=True)
                show_metric(m2, "Udz. usług obcych", "u_uslugi")
                m2.markdown("<font color='purple'>**Optymalna wartość:** 10-20%</font>", unsafe_allow_html=True)
                show_metric(m2, "Pozostałe koszty", "u_pozostale")
                m2.markdown("<font color='purple'>**Optymalna wartość:** 2-5%</font>", unsafe_allow_html=True)
                show_metric(m3, "Koszty rodzajowe", "u_k_rodz")
                m3.markdown("<font color='purple'>**Optymalna wartość:** 70-85%</font>", unsafe_allow_html=True)

            with tab5:
                d_zadl = get_delta("zadluzenie")
                st.metric("#### Wskaźnik obsługi zadłużenia", f"{curr_m['zadluzenie']:.2f}", delta=f"{d_zadl:.2f}" if d_zadl is not None else None)
                st.markdown("<font color='purple'>**Optymalna wartość:** >2</font>", unsafe_allow_html=True)

            st.subheader("Szybkie Porady Dyrektora Finansowego")
            if curr_m:
                # 1. Marża Netto
                mn = curr_m['m_netto']
                if mn < 0.05:
                    st.info(f"Niska marża netto ({mn*100:.2f}%). Każda złotówka przychodu generuje zbyt mało czystego zysku. Musimy przeanalizować koszty finansowe lub podatkowe.")
                
                # 2. Udział wynagrodzeń
                uw = curr_m['u_wyn']
                if uw > 0.30:
                    st.info(f"Wysoki udział wynagrodzeń ({uw*100:.2f}%). Koszty pracy mocno obciążają przychody. Rekomenduję audyt produktywności lub wstrzymanie nowych rekrutacji.")
                
                # 3. Marża Operacyjna (EBIT)
                mo = curr_m['m_oper']
                if mo < 0.10:
                    st.info(f"Słaba marża operacyjna ({mo*100:.2f}%). Podstawowa działalność jest mało rentowna. Trzeba podnieść ceny lub wynegocjować lepsze stawki u dostawców materiałów.")
                
                # 4. Obsługa zadłużenia
                zadl = curr_m['zadluzenie']
                if zadl < 2.0 and zadl != 0:
                    st.error(f"Wskaźnik obsługi zadłużenia ({zadl:.2f}) jest niepokojący. Zysk operacyjny z amortyzacją ledwo pokrywa odsetki. Ryzyko utraty zaufania banku.")

                # 5. Koszty usług obcych
                uo = curr_m['u_uslugi']
                if uo > 0.15:
                    st.info(f"Wysokie koszty usług obcych ({uo*100:.2f}%). Sprawdźmy, czy nie taniej byłoby wykonywać niektóre procesy wewnątrz firmy (insourcing).")

                if curr_m['m_sprzedazy'] < 0.30:
                    st.warning(f"Marża sprzedaży ({curr_m['m_sprzedazy']*100:.2f}%) poniżej celu 30%. Należy zweryfikować politykę cenową lub bezpośrednie koszty wytworzenia.")

                # 7. Marża Brutto (Optymalna > 30%)
                if curr_m['m_brutto'] < 0.30:
                    st.warning(f"Marża brutto ({curr_m['m_brutto']*100:.2f}%) jest niższa niż zakładane 30%. Rentowność po uwzględnieniu całokształtu działalności operacyjnej i finansowej jest zagrożona.")

                # 8. Efektywna Stopa Podatkowa (Optymalna < 19%)
                if curr_m['esp'] > 0.19:
                    st.info(f"Efektywna stopa podatkowa ({curr_m['esp']*100:.2f}%) przekracza 19%. Warto skonsultować z działem księgowym możliwość optymalizacji podatkowej lub ulg (np. IP Box, ulga B+R).")

                # 9. Udział Materiałów i Energii (Optymalna < 35%)
                if curr_m['u_mat'] > 0.35:
                    st.error(f"Zużycie materiałów i energii ({curr_m['u_mat']*100:.2f}%) przekracza normę 35%. Ryzyko marnotrawstwa lub wzrostu cen u dostawców.")

                # 10. Udział Wynagrodzeń (Norma rozszerzona < 40% wg HTML)
                if curr_m['u_wyn'] > 0.40:
                    st.warning(f"Udział wynagrodzeń przekroczył górną granicę 40%. Koszty personelu są zbyt wysokie w relacji do generowanych przychodów.")

                # 11. Udział Usług Obcych (Norma 10-20%)
                if curr_m['u_uslugi'] < 0.10:
                    st.info(f"Niski udział usług obcych ({curr_m['u_uslugi']*100:.2f}%). Być może zbyt wiele procesów robimy wewnątrz, co zwiększa koszty stałe?")
                elif curr_m['u_uslugi'] > 0.20:
                    st.warning(f"Udział usług obcych przekracza 20%. Uzależnienie od podwykonawców może obniżać ogólną rentowność.")

                # 12. Pozostałe Koszty Rodzajowe (Norma 2-5%)
                if curr_m['u_pozostale'] > 0.05:
                    st.info(f"Pozostałe koszty rodzajowe ({curr_m['u_pozostale']*100:.2f}%) przekraczają 5%. Wymagana szczegółowa analityka konta 'Pozostałe'.")

                # 13. Łączne Koszty Rodzajowe (Norma 70-85%)
                if curr_m['u_k_rodz'] > 0.85:
                    st.error(f"Koszty rodzajowe pochłaniają ponad 85% przychodów. Firma działa na bardzo niskim marginesie bezpieczeństwa.")
                elif curr_m['u_k_rodz'] < 0.70:
                    st.success(f"Bardzo niska baza kosztowa ({curr_m['u_k_rodz']*100:.2f}%). Doskonała sytuacja do agresywnego skalowania sprzedaży.")


            # --- 6. JSON Dumps (Aktualizacja kontekstu) ---
            context = {
                "okres_analizy": chosen_period_str,
                "wskaźniki_bieżące": {k: round(v * 100, 2) if k != 'zadluzenie' else round(v, 2) for k, v in curr_m.items()},
                "zmiana_wzgledem_poprzedniego_okresu": {k: round(v * 100, 2) if k != 'zadluzenie' else round(v, 2) for k, v in (curr_m.items() if prev_m else {})}
            }
            st.session_state.json_rw = context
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
                st.write('')

                # 1. Przygotowanie przyjaznych nazw dla okresów
                # periods to lista techniczna ['Kwota 1', 'Kwota 2', ...]
                friendly_names = {}
                for i, p in enumerate(periods):
                    if i == 0:
                        friendly_names[p] = "Aktualny miesiąc"
                    elif i == 1:
                        friendly_names[p] = "Poprzedni miesiąc"
                    else:
                        friendly_names[p] = f"{i} miesiące wcześniej"
                
                inv_friendly = {v: k for k, v in friendly_names.items()}

                # Globalny Selectbox dla RZiS Mikro
                chosen_friendly = st.selectbox(
                    "Wybierz okres do analizy:", 
                    options=list(friendly_names.values()), 
                    index=0,
                    key="rw_mikro_period_selector"
                )
                
                # Wybrany okres i okres poprzedni do delty
                chosen_col = inv_friendly[chosen_friendly]
                idx = periods.index(chosen_col)
                prev_col = periods[idx + 1] if idx + 1 < len(periods) else None

                # 2. Słownik nazw pozycji
                positions = {
                    'rev':      "Przychody podstawowej działalności operacyjnej",
                    'cost':      "Koszty podstawowej działalności operacyjnej",
                    'oth_rev':   "Pozostałe przychody i zyski, w tym:",
                    'oth_cost':  "Pozostałe koszty i straty, w tym:",
                    'tax':       "Podatek dochodowy",
                    'net':       "Zysk/strata netto (A-B+C-D-E) (dla jednostek mikro, o których mowa w art.3 ust la pkt 1,2a,3, 4 i 5  oraz ust. 1b ustawy o rachunkowości)",
                    'net_tot':   "Wynik finansowy netto ogółem"
                }

                # Helper pobierający wartość
                def get_val_raw(key, period):
                    return float(get_value(positions[key], period) or 0)

                # Wartości dla wybranego okresu i poprzedniego
                vals = {k: get_val_raw(k, chosen_col) for k in positions}
                vals_p = {k: get_val_raw(k, prev_col) for k in positions} if prev_col else None

                # Funkcja do obliczania wskaźników
                def calc_rw_metrics(v_dict):
                    r = v_dict['rev']
                    n = v_dict['net']
                    c = v_dict['cost']
                    oc = v_dict['oth_cost']
                    t = v_dict['tax']
                    return {
                        'net_margin': (n / r * 100) if r else 0,
                        'gross_margin': ((r - c) / r * 100) if r else 0,
                        'oper_margin': ((r - c - oc) / r * 100) if r else 0,
                        'ebitda_margin': ((n + t + oc) / r * 100) if r else 0
                    }

                m_curr = calc_rw_metrics(vals)
                m_prev = calc_rw_metrics(vals_p) if vals_p else None

                def get_d(key):
                    if m_curr and m_prev:
                        return m_curr[key] - m_prev[key]
                    return None

                # --- 3) UI: Wykresy ---
                k1, k2 = st.columns([3, 3])

                with k1:
                    labels = ['Przychody', 'Koszty oper.', 'Pozost. przych.', 'Pozost. koszty', 'Podatek', 'Zysk netto', 'Wynik ogółem']
                    values = [vals['rev'], vals['cost'], vals['oth_rev'], vals['oth_cost'], vals['tax'], vals['net'], vals['net_tot']]
                    
                    sorted_labels, sorted_values = zip(*sorted(zip(labels, values), key=lambda x: x[1]))

                    fig_bar = go.Figure(go.Bar(
                        x=sorted_values, y=sorted_labels, orientation='h',
                        marker_color=['green' if v >= 0 else 'red' for v in sorted_values]
                    ))
                    fig_bar.update_layout(title=f"Pozycje RZiS – {chosen_friendly}", xaxis_title='Kwota (zł)', height=500)
                    st.plotly_chart(fig_bar)

                with k2:
                    tab_k, tab_p = st.tabs(["Struktura Kosztów", "Struktura Przychodów"])
                    with tab_k:
                        fig_k = px.pie(names=['Operacyjne', 'Pozostałe'], values=[vals['cost'], vals['oth_cost']], hole=0.4)
                        st.plotly_chart(fig_k)
                    with tab_p:
                        fig_p = px.pie(names=['Operacyjne', 'Pozostałe', 'Wynik ogółem'], values=[vals['rev'], vals['oth_rev'], vals['net_tot']], hole=0.4)
                        st.plotly_chart(fig_p)

                # --- 4) Metryki z Deltami ---
                st.subheader(f"Kluczowe wskaźniki - {chosen_friendly}")
                m_cols = st.columns(4)
                
                m_labels = [
                    ("Marża netto", 'net_margin'),
                    ("Marża brutto", 'gross_margin'),
                    ("Marża operacyjna", 'oper_margin'),
                    ("EBITDA (%)", 'ebitda_margin')
                ]

                for col, (label, key) in zip(m_cols, m_labels):
                    val = m_curr[key]
                    delta = get_d(key)
                    col.metric(label, f"{val:.2f}%", delta=f"{delta:.2f}%" if delta is not None else None)

                # --- 5) Trendy (jeśli > 1 okres) ---
                if st.session_state.liczba_okresow_rzis > 1:
                    st.write("---")
                    df_trend = pd.DataFrame({
                        'Okres': [friendly_names[p] for p in periods],
                        'Przychody': [get_val_raw('rev', p) for p in periods],
                        'Zysk netto': [get_val_raw('net', p) for p in periods]
                    })
                    df_trend['Marża netto (%)'] = (df_trend['Zysk netto'] / df_trend['Przychody'] * 100).fillna(0)

                    t1, t2 = st.tabs(["Trendy wartości", "Trendy marż"])
                    with t1:
                        fig_l = px.line(df_trend, x='Okres', y=['Przychody', 'Zysk netto'], title="Wartości w czasie", markers=True)
                        fig_l.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig_l)
                    with t2:
                        fig_m = px.line(df_trend, x='Okres', y='Marża netto (%)', title="Marża netto w czasie", markers=True)
                        fig_m.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig_m)

                st.subheader("Szybkie Porady Dyrektora Finansowego")
                # 1. Marża Netto
                if m_curr['net_margin'] < 3:
                    st.info(f"Marża netto mikro-jednostki ({m_curr['net_margin']:.2f}%) jest zbyt niska. Margines błędu jest minimalny. Każdy wzrost kosztów energii nas pogrąży.")
                
                # 2. Koszty operacyjne vs Przychody
                if vals['cost'] > vals['rev'] * 0.8:
                    st.info(f"Koszty operacyjne zjadają ponad 80% Twoich przychodów. Przy tej skali działalności musisz agresywnie szukać oszczędności w kosztach stałych.")
                
                # 3. Pozostałe koszty
                if vals['oth_cost'] > vals['net'] * 0.5 and vals['net'] > 0:
                    st.warning(f"Pozostałe koszty i straty są bardzo wysokie względem zysku. Wygląda na to, że masz dużo zdarzeń losowych lub kar. Trzeba to uszczelnić.")
                
                # 4. EBITDA
                if m_curr['ebitda_margin'] < 8:
                    st.info(f"Niska marża EBITDA ({m_curr['ebitda_margin']:.2f}%). Firma generuje mało gotówki operacyjnej na inwestycje i rozwój.")

                # 5. Wynik ogółem vs Netto
                if vals['net_tot'] < vals['net']:
                    st.info("Wynik netto ogółem jest niższy niż zysk z działalności. Coś poza podstawowym biznesem generuje straty – sprawdź operacje finansowe.")

                # --- 6) Budowanie JSON ---
                context = {
                    "okres": chosen_friendly,
                    "wskaźniki": {
                        "marża_netto_%": round(m_curr['net_margin'], 2),
                        "marża_brutto_%": round(m_curr['gross_margin'], 2),
                        "marża_operacyjna_%": round(m_curr['oper_margin'], 2),
                        "ebitda_%": round(m_curr['ebitda_margin'], 2)
                    },
                    "wartosci_wybranego_okresu": vals,
                    "zmiana_vs_poprzedni": {k: round(get_d(k), 2) for k in m_curr if get_d(k) is not None}
                }
                st.session_state.json_rw = json.loads(json.dumps(context, ensure_ascii=False))
            #_____________________________________________________________________________________________________________________________

            if st.session_state.rw_method == "Mały Kalkulacyjny":
                # 1. Mapowanie nazw na przyjazne dla użytkownika
                friendly_names = {}
                for i, p in enumerate(periods):
                    if i == 0:
                        friendly_names[p] = "Aktualny miesiąc"
                    elif i == 1:
                        friendly_names[p] = "Poprzedni miesiąc"
                    else:
                        friendly_names[p] = f"{i} miesiące wcześniej"
                
                inv_friendly = {v: k for k, v in friendly_names.items()}

                # Lokalny Selectbox dla wyboru okresu
                chosen_friendly = st.selectbox(
                    "Wybierz okres do analizy (Mały Kalkulacyjny):", 
                    options=list(friendly_names.values()), 
                    index=0,
                    key="rw_maly_kalk_selector"
                )
                
                # Wybrany okres i okres poprzedni do delty
                chosen_col = inv_friendly[chosen_friendly]
                idx = periods.index(chosen_col)
                prev_col = periods[idx + 1] if idx + 1 < len(periods) else None

                # 2. Słownik nazw pozycji (pozostawiony bez zmian)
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

                # Helper pobierający wartość
                def get_val_raw(key, period):
                    name = positions[key]
                    return float(get_value(name, period) or 0)

                # Wartości dla wybranego okresu i poprzedniego
                vals = {k: get_val_raw(k, chosen_col) for k in positions}
                vals_p = {k: get_val_raw(k, prev_col) for k in positions} if prev_col else None

                # Funkcja do obliczania wskaźników (marż)
                def calc_kalk_metrics(v_dict):
                    rev = v_dict['revenue']
                    if not rev: return {'brutto': 0, 'oper': 0, 'netto': 0}
                    return {
                        'brutto': v_dict['op_profit'] / rev * 100,
                        'oper': v_dict['op_profit'] / rev * 100, # W małym kalk. zysk ze sprzedaży to często punkt wyjścia
                        'netto': v_dict['profit_net'] / rev * 100
                    }

                m_curr = calc_kalk_metrics(vals)
                m_prev = calc_kalk_metrics(vals_p) if vals_p else None

                def get_d(key):
                    if m_curr and m_prev:
                        diff = m_curr[key] - m_prev[key]
                        return diff if abs(diff) > 1e-6 else None
                    return None

                # --- 3. UI: Wykresy i Wskaźniki ---
                k1, k2 = st.columns([2, 5])

                with k1:
                    # Wskaźniki Indicator z deltami
                    fig_ind = go.Figure()
                    m_display = [('Marża brutto', 'brutto'), ('Marża operacyjna', 'oper'), ('Marża netto', 'netto')]
                    
                    for i, (name, key) in enumerate(m_display):
                        delta_val = get_d(key)
                        fig_ind.add_trace(go.Indicator(
                            mode="number+delta",
                            value=m_curr[key],
                            number={'suffix': "%", 'valueformat': ".2f"},
                            delta={'reference': m_prev[key] if m_prev else m_curr[key], 'position': "bottom", 'valueformat': ".2f"},
                            title={'text': name, 'font': {'size': 16}},
                            domain={'x': [0, 1], 'y': [i/3, (i+0.8)/3]}
                        ))
                    fig_ind.update_layout(height=500, margin=dict(t=50, b=50, l=20, r=20))
                    st.plotly_chart(fig_ind)

                with k2:
                    # Wykres słupkowy struktury kosztów
                    rev = vals['revenue']
                    fig_bar = px.bar(
                        x=['Przychody', 'Koszty P+T+M', 'Koszty sprzedaży', 'Koszty ogólne', 'Zysk oper.'],
                        y=[rev, -vals['cogs'], -vals['selling'], -vals['admin'], vals['op_profit']],
                        title=f"Struktura RZiS – {chosen_friendly}",
                        color=['P', 'K', 'K', 'K', 'Z'],
                        color_discrete_map={'P': 'blue', 'K': 'red', 'Z': 'green'}
                    )
                    fig_bar.update_layout(yaxis_title='Kwota (zł)', showlegend=False)
                    st.plotly_chart(fig_bar)

                # --- 4. Struktury (Piecharts) ---
                tab1, tab2 = st.tabs(["Struktura Kosztów", "Struktura Przychodów"])
                with tab1:
                    koszty_data = {
                        'Koszty': [positions[k] for k in ['cogs', 'selling', 'admin', 'other_op_cost', 'fin_cost']],
                        'Wartość': [vals[k] for k in ['cogs', 'selling', 'admin', 'other_op_cost', 'fin_cost']]
                    }
                    st.plotly_chart(px.pie(koszty_data, names='Koszty', values='Wartość', hole=0.4, title="Podział kosztów"))
                
                with tab2:
                    przychody_data = {
                        'Przychody': [positions[k] for k in ['revenue', 'other_op_rev', 'fin_rev']],
                        'Wartość': [vals[k] for k in ['revenue', 'other_op_rev', 'fin_rev']]
                    }
                    st.plotly_chart(px.pie(przychody_data, names='Przychody', values='Wartość', hole=0.4, title="Podział przychodów"))

                # --- 5. Trendy w czasie ---
                if st.session_state.liczba_okresow_rzis > 1:
                    st.write("---")
                    df_trend = pd.DataFrame({
                        'Okres': [friendly_names[p] for p in periods],
                        'Przychody': [get_val_raw('revenue', p) for p in periods],
                        'Zysk operacyjny': [get_val_raw('op_profit', p) for p in periods],
                        'Zysk netto': [get_val_raw('profit_net', p) for p in periods]
                    })
                    
                    t1, t2 = st.tabs(["Trendy wartości", "Trendy marż"])
                    with t1:
                        fig_l = px.line(df_trend, x='Okres', y=['Przychody', 'Zysk netto'], markers=True)
                        fig_l.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig_l)
                    with t2:
                        df_trend['Marża netto %'] = (df_trend['Zysk netto'] / df_trend['Przychody'] * 100).fillna(0)
                        fig_m = px.line(df_trend, x='Okres', y='Marża netto %', markers=True)
                        fig_m.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig_m)

                st.subheader("Szybkie Porady Dyrektora Finansowego")
                # 1. Marża Brutto ze sprzedaży
                if m_curr['brutto'] < 15:
                    st.info(f"Marża brutto ({m_curr['brutto']:.2f}%) jest niska. Koszt wytworzenia produktów lub zakupu towarów (COGS) jest zbyt wysoki w relacji do ceny sprzedaży.")
                
                # 2. Koszty Zarządu
                if vals['admin'] > vals['revenue'] * 0.1:
                    st.info(f"Koszty ogólnego zarządu ({vals['admin']:,.2f} zł) przekraczają 10% przychodów. Administracja staje się zbyt droga dla tej skali firmy.")
                
                # 3. Koszty Sprzedaży
                if vals['selling'] > vals['revenue'] * 0.05:
                    st.info("Koszty sprzedaży są wysokie. Czy marketing i logistyka przekładają się na odpowiedni wzrost wolumenu? Warto sprawdzić ROI z kampanii.")
                
                # 4. Rentowność Netto
                if m_curr['netto'] < 5:
                    st.info(f"Końcowa rentowność netto ({m_curr['netto']:.2f}%) nie pozwala na szybki samofinansujący się rozwój. Inwestorzy mogą być niezadowoleni.")

                # 5. Podatek dochodowy
                if vals['tax'] > vals['profit_brutto'] * 0.25 and vals['profit_brutto'] > 0:
                    st.info("Efektywna stawka podatkowa wydaje się wysoka. Warto skonsultować z doradcą podatkowym ulgi (np. B+R lub IP Box).")

                # --- 6. JSON Dumps (Eksport danych) ---
                export_context = {
                    "okres": chosen_friendly,
                    "wskaźniki": {
                        "marża_brutto_%": round(m_curr['brutto'], 2),
                        "marża_operacyjna_%": round(m_curr['oper'], 2),
                        "marża_netto_%": round(m_curr['netto'], 2)
                    },
                    "surowe_wartosci": vals,
                    "delta_vs_poprzedni": {k: round(get_d(k), 2) for k in m_curr if get_d(k) is not None}
                }
                st.session_state.json_rw = json.loads(json.dumps(export_context, ensure_ascii=False, indent=2))

            if st.session_state.rw_method == "Mały Porównawczy":
                # ---------------------------------------------------------
                # 1. MAPOWANIE NAZW I WYBÓR OKRESU
                # ---------------------------------------------------------
                # periods to lista techniczna ['Kwota 1', 'Kwota 2', ...]
                friendly_names = {}
                for i, p in enumerate(periods):
                    if i == 0:
                        friendly_names[p] = "Aktualny miesiąc"
                    elif i == 1:
                        friendly_names[p] = "Poprzedni miesiąc"
                    else:
                        friendly_names[p] = f"{i} miesiące wcześniej"

                inv_friendly = {v: k for k, v in friendly_names.items()}

                # Lokalny wybór okresu
                chosen_friendly = st.selectbox(
                    "Wybierz okres do analizy (Mały Porównawczy):", 
                    options=list(friendly_names.values()), 
                    index=0,
                    key="rw_maly_porownawczy_selector"
                )

                main_period = inv_friendly[chosen_friendly]

                # Określenie okresu do delty
                idx = periods.index(main_period)
                prev_period = periods[idx + 1] if idx + 1 < len(periods) else None

                # Kluczowe pozycje finansowe
                positions = {
                    "przychody": 'Przychody netto ze sprzedaży i zrównane z nimi',
                    "koszty_operacyjne": 'Koszty działalności operacyjnej',
                    "zysk_sprzedaz": 'Zysk (strata) ze sprzedaży (A - B)',
                    "zysk_netto": 'Zysk (strata) netto (H - I)',
                    "podatek": 'Podatek dochodowy',
                    "amortyzacja": 'Amortyzacja',
                    "wynagrodzenia": 'Wynagrodzenia',
                    "uslugi_obce": 'Usługi obce',
                    "materialy_energia": 'Zużycie materiałów i energii',
                }

                # Funkcja pomocnicza do pobierania wartości
                def get_v(pos_label, period):
                    val = get_value(pos_label, period)
                    return float(val) if val is not None else 0.0

                # ---------------------------------------------------------
                # 2. OBLICZENIA WSKAŹNIKÓW I DELT
                # ---------------------------------------------------------
                def calc_metrics(period):
                    if not period: return None
                    p = get_v(positions["przychody"], period)
                    if p == 0: return None
                    return {
                        "net_rel": (get_v(positions["zysk_netto"], period) / p) * 100,
                        "sale_rel": (get_v(positions["zysk_sprzedaz"], period) / p) * 100,
                        "op_cost_share": (get_v(positions["koszty_operacyjne"], period) / p) * 100
                    }

                curr_m = calc_metrics(main_period)
                prev_m = calc_metrics(prev_period) if prev_period else None

                def get_d(key):
                    if curr_m and prev_m:
                        diff = curr_m[key] - prev_m[key]
                        return diff if abs(diff) > 1e-6 else None
                    return None

                # ---------------------------------------------------------
                # 3. WIZUALIZACJE GÓRNE
                # ---------------------------------------------------------
                k1, k2 = st.columns([2, 5])

                with k2:
                    # Wykres słupkowy głównych pozycji
                    labels_bar = ['Przychody netto', 'Koszty oper.', 'Zysk sprzedaż', 'Podatek', 'Zysk netto']
                    vals_bar = [
                        get_v(positions['przychody'], main_period),
                        get_v(positions['koszty_operacyjne'], main_period),
                        get_v(positions['zysk_sprzedaz'], main_period),
                        get_v(positions['podatek'], main_period),
                        get_v(positions['zysk_netto'], main_period)
                    ]
                    
                    fig_bar = px.bar(x=labels_bar, y=vals_bar, title=f'Główne pozycje RZiS: {chosen_friendly}')
                    fig_bar.update_layout(xaxis_title=None, yaxis_title="PLN")
                    st.plotly_chart(fig_bar, use_container_width=True)

                with k1:
                    # WSKAŹNIKI Z DELTAMI
                    st.write("### Wskaźniki")
                    if curr_m:
                        # Rentowność netto
                        d = get_delta = get_d("net_rel")
                        st.metric(label="Rentowność netto", value=f"{curr_m['net_rel']:.2f}%", 
                                delta=f"{d:.2f}%" if d is not None else None)
                        
                        # Rentowność ze sprzedaży
                        d = get_d("sale_rel")
                        st.metric(label="Rentowność ze sprzedaży", value=f"{curr_m['sale_rel']:.2f}%", 
                                delta=f"{d:.2f}%" if d is not None else None)
                        
                        # Udział kosztów (Inverse - wzrost kosztów to zjawisko negatywne)
                        d = get_d("op_cost_share")
                        st.metric(label="Udział kosztów operacyjnych", value=f"{curr_m['op_cost_share']:.2f}%", 
                                delta=f"{d:.2f}%" if d is not None else None, delta_color="inverse")
                    else:
                        st.warning("Brak danych przychodowych dla tego okresu.")

                # ---------------------------------------------------------
                # 4. STRUKTURA (PIE CHARTS)
                # ---------------------------------------------------------
                tab1, tab2, tab3 = st.tabs(["Struktura kosztów operacyjnych", "Struktura przychodów", "Struktura kosztów pełna"])

                # Przygotowanie danych do piechartów
                przychody_lista = ['Przychody netto ze sprzedaży i zrównane z nimi', 'Pozostałe przychody operacyjne, w tym:', 'Przychody finansowe, w tym:']
                przychody_data = pd.DataFrame({
                    "Kategoria": przychody_lista,
                    "Wartość": [get_v(pos, main_period) for pos in przychody_lista]
                })

                koszty_lista = ['Koszt wytworzenia produktów na własne potrzeby jednostki', 'Koszty działalności operacyjnej', 'Amortyzacja', 'Zużycie materiałów i energii', 'Usługi obce', 'Wynagrodzenia', 'Ubezpieczenia społeczne i inne świadczenia, w tym:', 'Pozostałe koszty, w tym:']
                koszty_data = pd.DataFrame({
                    "Kategoria": koszty_lista,
                    "Wartość": [get_v(pos, main_period) for pos in koszty_lista]
                })

                op_koszty_lista = ['Amortyzacja', 'Zużycie materiałów i energii', 'Usługi obce', 'Wynagrodzenia']
                op_koszty_data = pd.DataFrame({
                    "Koszt": op_koszty_lista,
                    "Wartość": [get_v(pos, main_period) for pos in op_koszty_lista]
                })

                with tab1:
                    fig_pie1 = px.pie(op_koszty_data, names="Koszt", values="Wartość", hole=0.3, title="Podział kosztów operacyjnych")
                    fig_pie1.update_layout(height=450, legend=dict(orientation="h", y=-0.1))
                    st.plotly_chart(fig_pie1, use_container_width=True)

                with tab2:
                    fig_przychody = px.pie(przychody_data, names='Kategoria', values='Wartość', hole=0.3, title="Skąd pochodzą przychody")
                    fig_przychody.update_layout(height=450, legend=dict(orientation="h", y=-0.1))
                    st.plotly_chart(fig_przychody, use_container_width=True)

                with tab3:
                    fig_koszty = px.pie(koszty_data, names='Kategoria', values='Wartość', hole=0.3, title="Pełna struktura kosztów")
                    fig_koszty.update_layout(height=450, legend=dict(orientation="h", y=-0.1))
                    st.plotly_chart(fig_koszty, use_container_width=True)

                # ---------------------------------------------------------
                # 5. WYKRESY CZASOWE (TRENDY)
                # ---------------------------------------------------------
                if st.session_state.liczba_okresow_rzis > 1:
                    st.write("---")
                    st.subheader("📈 Wykresy czasowe")

                    df_plot = pd.DataFrame({
                        "Okres": [friendly_names[p] for p in periods],
                        "Przychody": [get_v(positions["przychody"], p) for p in periods],
                        "Zysk netto": [get_v(positions["zysk_netto"], p) for p in periods],
                        "Zysk sprzedaż": [get_v(positions["zysk_sprzedaz"], p) for p in periods]
                    })

                    t_trend1, t_trend2 = st.tabs(["📉 Przychody i zyski", "🧮 Wskaźniki rentowności"])

                    with t_trend1:
                        fig_trend = go.Figure()
                        fig_trend.add_trace(go.Scatter(x=df_plot["Okres"], y=df_plot["Przychody"], mode='lines+markers', name='Przychody'))
                        fig_trend.add_trace(go.Scatter(x=df_plot["Okres"], y=df_plot["Zysk netto"], mode='lines+markers', name='Zysk netto'))
                        fig_trend.add_trace(go.Scatter(x=df_plot["Okres"], y=df_plot["Zysk sprzedaż"], mode='lines+markers', name='Zysk ze sprzedaży'))
                        fig_trend.update_layout(title="Trendy wyników finansowych", height=450)
                        fig_trend.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig_trend, use_container_width=True)

                    with t_trend2:
                        df_ratio_ts = pd.DataFrame({"Okres": [friendly_names[p] for p in periods]})
                        df_ratio_ts["Rentowność netto (%)"] = [
                            (get_v(positions["zysk_netto"], p) / get_v(positions["przychody"], p)) * 100 if get_v(positions["przychody"], p) != 0 else 0
                            for p in periods
                        ]
                        fig_rat = px.line(df_ratio_ts, x="Okres", y="Rentowność netto (%)", title="Zmiana rentowności netto w czasie", markers=True)
                        fig_rat.update_xaxes(autorange='reversed')
                        st.plotly_chart(fig_rat, use_container_width=True)

                st.subheader("Szybkie Porady Dyrektora Finansowego")
                if curr_m:
                    # 1. Rentowność sprzedaży
                    if curr_m['sale_rel'] < 7:
                        st.info(f"Rentowność sprzedaży ({curr_m['sale_rel']:.2f}%) jest poniżej bezpiecznego poziomu. Powinniśmy dążyć do min. 10-12% w naszej branży.")
                    
                    # 2. Udział kosztów operacyjnych
                    if curr_m['op_cost_share'] > 90:
                        st.error(f"Koszty operacyjne stanowią {curr_m['op_cost_share']:.2f}% przychodów. To pozostawia tylko minimalny margines na zysk. Każdy spadek sprzedaży oznacza stratę.")
                    
                    # 3. Amortyzacja (Inwestycje)
                    amo = get_v(positions["amortyzacja"], main_period)
                    if amo == 0:
                        st.warning("Brak amortyzacji w kosztach. Czy firma inwestuje w ogóle w majątek trwały? Brak inwestycji to ryzyko technologiczne w przyszłości.")
                    
                    # 4. Usługi obce
                    usl = get_v(positions["uslugi_obce"], main_period)
                    if usl > get_v(positions["wynagrodzenia"], main_period):
                        st.info("Koszty usług obcych są wyższe niż wynagrodzenia. Firma opiera się na outsourcingu. To dobre dla elastyczności, ale zazwyczaj droższe w długim terminie.")

                    # 5. Materiały i energia
                    mat = get_v(positions["materialy_energia"], main_period)
                    if mat > get_v(positions["przychody"], main_period) * 0.5:
                        st.info("Zużycie materiałów i energii to połowa Twoich przychodów. Jesteś bardzo wrażliwy na ceny surowców. Rozważ kontrakty terminowe na energię.")

                # ---------------------------------------------------------
                # 6. JSON DUMPS (KONTEKST DLA AI)
                # ---------------------------------------------------------
                raw_vals = {key: get_v(name, main_period) for key, name in positions.items()}

                context = {
                    "okres_analizy": chosen_friendly,
                    "wskaźniki": {
                        "rentowność_netto_%": round(curr_m["net_rel"], 2) if curr_m else None,
                        "rentowność_sprzedaży_%": round(curr_m["sale_rel"], 2) if curr_m else None,
                        "udział_kosztów_op_%": round(curr_m["op_cost_share"], 2) if curr_m else None
                    },
                    "surowe_wartosci": raw_vals,
                    "delta_vs_poprzedni": {
                        "rentowność_netto": round(get_d("net_rel"), 2) if get_d("net_rel") is not None else None,
                        "rentowność_sprzedaży": round(get_d("sale_rel"), 2) if get_d("sale_rel") is not None else None
                    }
                }

                st.session_state.json_rw = json.loads(json.dumps(context, ensure_ascii=False, indent=2))


            if st.session_state.rw_method == "Standardowy Kalkulacyjny":
                # 1. Mapowanie okresów na przyjazne nazwy (Aktualny, Poprzedni, itd.)
                friendly_names = {}
                for i, p in enumerate(periods):
                    if i == 0:
                        friendly_names[p] = "Aktualny miesiąc"
                    elif i == 1:
                        friendly_names[p] = "Poprzedni miesiąc"
                    else:
                        friendly_names[p] = f"{i} miesiące wcześniej"
                
                inv_friendly = {v: k for k, v in friendly_names.items()}

                # Globalny Selectbox dla wyboru okresu analizy
                chosen_friendly = st.selectbox(
                    "Wybierz okres do analizy (Standardowy Kalkulacyjny):", 
                    options=list(friendly_names.values()), 
                    index=0,
                    key="rw_std_kalk_selector"
                )
                
                main_period = inv_friendly[chosen_friendly]
                
                # Wyznaczenie okresu poprzedniego do wyliczenia delty
                idx = periods.index(main_period)
                prev_period = periods[idx + 1] if idx + 1 < len(periods) else None

                # Definicja pozycji (pozostawiona bez zmian)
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

                # Funkcja pobierania wartości
                def get_v(key, period):
                    name = positions[key]
                    val = get_value(name, period)
                    return float(val) if val is not None else 0.0

                # Pobranie wartości dla okresu bieżącego i poprzedniego
                vals = {k: get_v(k, main_period) for k in positions}
                vals_p = {k: get_v(k, prev_period) for k in positions} if prev_period else None

                # Obliczenie wskaźników (marż)
                def calc_margins(v):
                    rev = v['sales_total'] or 1
                    return {
                        'm_brutto': v['gross_profit'] / rev * 100,
                        'm_sprzedaz': v['op_profit'] / rev * 100,
                        'm_operacyjna': v['operating_profit'] / rev * 100,
                        'm_netto': v['profit_net'] / rev * 100,
                        'u_cogs': -v['cogs_total'] / rev * 100,
                        'tax_rate': v['tax'] / v['gross_profit'] * 100 if v['gross_profit'] else 0
                    }

                m_curr = calc_margins(vals)
                m_prev = calc_margins(vals_p) if vals_p else None

                def get_d(key):
                    if m_curr and m_prev:
                        diff = m_curr[key] - m_prev[key]
                        return diff if abs(diff) > 1e-6 else None
                    return None

                # --- WIZUALIZACJE GÓRNE ---
                c1, c2 = st.columns([3, 4])

                with c1:
                    data_bar = pd.DataFrame({
                        'Pozycja': ['Przychody', 'Koszt własny', 'Zysk brutto', 'Koszty sprzedaży', 'Koszty zarządu', 'Zysk oper.'],
                        'Wartość': [vals['sales_total'], vals['cogs_total'], vals['gross_profit'], vals['selling'], vals['admin'], vals['op_profit']]
                    }).sort_values(by='Wartość', ascending=True)
                    
                    fig_hbar = px.bar(data_bar, x='Wartość', y='Pozycja', orientation='h', title=f"Struktura RZiS: {chosen_friendly}")
                    st.plotly_chart(fig_hbar, use_container_width=True)

                with c2:
                    tab1, tab2, tab3 = st.tabs(['Przychody', 'Koszt własny', 'Przychody finansowe'])
                    with tab1:
                        st.plotly_chart(px.pie(names=['Produkty', 'Towary i materiały', 'Od powiązanych'], 
                                            values=[vals['sales_products'], vals['sales_goods'], vals['sales_affiliated']], hole=0.4, title='Segmenty przychodów'))
                    with tab2:
                        st.plotly_chart(px.pie(names=['Produkcja', 'Towary i materiały', 'Od powiązanych'], 
                                            values=[vals['cogs_prod'], vals['cogs_goods'], vals['cogs_affiliated']], hole=0.4, title='Składniki kosztu własnego'))
                    with tab3:
                        st.plotly_chart(px.pie(names=['Dywidendy', 'Odsetki', 'Zyski ze zbycia', 'Aktualizacja FV'], 
                                            values=[vals['dividends_total'], vals['interest_rev'], vals['gain_fin_total'], vals['fv_fin_rev']], hole=0.4, title='Źródła przychodów finansowych'))

                # --- WSKAŹNIKI Z DELTAMI ---
                st.markdown(f"### Wskaźniki finansowe: {chosen_friendly}")
                t_marze, t_pozostale = st.tabs(["Marże", "Pozostałe wskaźniki"])

                with t_marze:
                    cols = st.columns(4)
                    m_list = [("Marża brutto", 'm_brutto'), ("Marża sprzedaży", 'm_sprzedaz'), ("Marża operacyjna", 'm_operacyjna'), ("Marża netto", 'm_netto')]
                    for i, (label, key) in enumerate(m_list):
                        d = get_d(key)
                        cols[i].metric(label, f"{m_curr[key]:.2f}%", delta=f"{d:.2f}%" if d is not None else None)

                with t_pozostale:
                    cols = st.columns(2)
                    d_cogs = get_d('u_cogs')
                    # Inverse dla COGS (wzrost udziału kosztów to zjawisko negatywne)
                    cols[0].metric("Udział kosztu własnego", f"{m_curr['u_cogs']:.2f}%", delta=f"{d_cogs:.2f}%" if d_cogs is not None else None, delta_color="inverse")
                    d_tax = get_d('tax_rate')
                    cols[1].metric("Efektywna stopa podatkowa", f"{m_curr['tax_rate']:.2f}%", delta=f"{d_tax:.2f}%" if d_tax is not None else None)

                # --- ANALIZA W CZASIE (TRENDY) ---
                if liczba_okresow_rzis > 1:
                    st.markdown("---")
                    st.markdown("## Analiza trendów")
                    df_time = pd.DataFrame({
                        'Okres': [friendly_names[p] for p in periods],
                        'Przychody': [get_v('sales_total', p) for p in periods],
                        'Zysk operacyjny': [get_v('operating_profit', p) for p in periods],
                        'Zysk netto': [get_v('profit_net', p) for p in periods]
                    })
                    
                    fig_time = px.line(df_time, x='Okres', y=['Przychody', 'Zysk operacyjny', 'Zysk netto'], title='Wartości RZiS w czasie')
                    fig_time.update_xaxes(autorange='reversed')
                    st.plotly_chart(fig_time, use_container_width=True)
                    
                    df_time['Marża operacyjna (%)'] = df_time['Zysk operacyjny'] / df_time['Przychody'].replace({0:1}) * 100
                    df_time['Marża netto (%)'] = df_time['Zysk netto'] / df_time['Przychody'].replace({0:1}) * 100
                    fig_margin = px.line(df_time, x='Okres', y=['Marża operacyjna (%)','Marża netto (%)'], title='Trendy rentowności')
                    fig_margin.update_xaxes(autorange='reversed')
                    st.plotly_chart(fig_margin, use_container_width=True)

                st.subheader("Szybkie Porady Dyrektora Finansowego")
                # 1. Udział kosztu własnego (COGS)
                if m_curr['u_cogs'] > 75:
                    st.info(f"Koszt własny sprzedaży (COGS) to aż {m_curr['u_cogs']:.2f}% przychodów. Masz bardzo niską marżę na samym produkcie. Trzeba renegocjować ceny z dostawcami.")
                
                # 2. Marża operacyjna
                if m_curr['m_operacyjna'] < 8:
                    st.info(f"Twoja marża operacyjna ({m_curr['m_operacyjna']:.2f}%) jest niska. Koszty sprzedaży i zarządu zbytnio obciążają wynik po marży brutto.")
                
                # 3. Segmenty przychodów
                if vals['sales_products'] < vals['sales_goods'] * 0.5:
                    st.info("Firma staje się bardziej handlową (towary) niż produkcyjną (produkty). Pamiętaj, że na handlu marże są zazwyczaj niższe.")
                
                # 4. Koszty Finansowe
                if vals['fin_cost'] > vals['op_profit'] * 0.3 and vals['op_profit'] > 0:
                    st.warning("Koszty finansowe (odsetki) zjadają 30% zysku ze sprzedaży. Jesteśmy mocno zlewarowani – trzeba poszukać tańszego finansowania.")

                # 5. Przychody finansowe
                if vals['fin_rev'] > vals['sales_total'] * 0.1:
                    st.info("Znaczna część wyniku pochodzi z operacji finansowych, a nie ze sprzedaży. To zysk 'nieoperacyjny', który może się nie powtórzyć w przyszłym roku.")

                # --- SERIALIZACJA DO JSON (DLA AI) ---
                context = {
                    "okres_analizy": chosen_friendly,
                    "metoda": "Standardowy Kalkulacyjny",
                    "wskaźniki": {k: round(v, 2) for k, v in m_curr.items()},
                    "surowe_wartosci": vals,
                    "delty_vs_poprzedni": {k: round(get_d(k), 2) for k in m_curr if get_d(k) is not None}
                }
                st.session_state.json_rw = json.loads(json.dumps(context, ensure_ascii=False, indent=2))
    if __name__ == "__main__":
        main()
elif is_logged_in == True and st.user.get("email_verified") and st.user.get("email") not in emails_list:
        st.warning("Twoje konto nie ma dostępu do tej aplikacji :/")
else:
     st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")