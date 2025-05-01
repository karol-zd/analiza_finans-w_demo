import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(layout="wide")

# Dane RZiS w st.session_state.df: kolumny 'Nazwa Pozycji', 'Kwota 1', ..., 'Kwota n'
df = st.session_state.get('rw_df')


if df is None:
    st.info("Proszę wgrać dane RZiS (DataFrame w st.session_state.df)")
    st.stop()



# Lista okresów na podstawie kolumn 'Kwota'
periods = [col for col in df.columns if col.startswith('Kwota')]
st.session_state.liczba_okresow = len(periods)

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
        name = positions[key]
        return get_value(name, period)

    # 3) Wyciągamy ostatni okres i wszystkie wartości
    latest = periods[-1]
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
    if st.session_state.liczba_okresow > 1:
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
            st.plotly_chart(fig_line)
        with tab2:
            fig_margin = px.line(df_m, x='Okres', y=['Marża netto (%)'], title="Marża netto w czasie", markers=True)
            st.plotly_chart(fig_margin)
    else:
        st.info(f"Dane tylko za jeden okres: {latest}")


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
    latest = periods[-1]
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
    if st.session_state.liczba_okresow > 1:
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
            st.plotly_chart(fig_margin)
    elif st.session_state.liczba_okresow == 1:
        # Jeden okres - informacja i powtórzenie wykresów
        st.info(f"Dane za pojedynczy okres: {latest}")
        # (fig_bar i fig_ind już narysowane powyżej)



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
    main_period = periods[-1]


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
    if st.session_state.liczba_okresow > 1:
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
            st.plotly_chart(fig, use_container_width=True)

        with tabs[1]:
            # Koszty operacyjne w czasie
            koszty_kategorie = ['Amortyzacja', 'Zużycie materiałów i energii', 'Usługi obce', 'Wynagrodzenia']
            koszt_df = pd.DataFrame({ "Okres": periods })
            for koszt in koszty_kategorie:
                koszt_df[koszt] = [get_value(koszt, p) for p in periods]

            fig2 = px.area(koszt_df, x="Okres", y=koszty_kategorie, title="Struktura kosztów operacyjnych w czasie")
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
            st.plotly_chart(fig3, use_container_width=True)




if st.session_state.rw_method == "Standardowy Kalkulacyjny":

    positions = {
        'revenue': 'Przychody netto ze sprzedaży produktów, towarów i materiałów',
        'cogs': 'Koszty sprzedanych produktów, towarów i materiałów',
        'selling': 'Koszty sprzedaży',
        'admin': 'Koszty ogólnego zarządu',
        'op_profit': 'Zysk (strata) ze sprzedaży (A - B - C - D)',
        'other_op_rev': 'Pozostałe przychody operacyjne, w tym:',
        'other_op_cost': 'Pozostałe koszty operacyjne, w tym:',
        'fin_rev': 'Przychody finansowe, w tym:',
        'dividends': 'Dywidendy i udziały w zyskach od jednostek, w których jednostka posiada zaangażowanie w kapitale, w tym:',
        'interest_rev': 'Odsetki, w tym:',
        'gain_fin': 'Zysk z tytułu rozchodu aktywów finansowych, w tym:',
        'fair_val_fin': 'Aktualizacja wartości aktywów finansowych',
        'fin_cost': 'Koszty finansowe, w tym:',
        'interest_cost': 'Odsetki, w tym:',
        'loss_fin': 'Strata z tytułu rozchodu aktywów finansowych, w tym:',
        'fair_val_loss': 'Aktualizacja wartości aktywów finansowych',
        'profit_brutto': 'Zysk (strata) brutto (E + F - G + H - I)',
        'tax': 'Podatek dochodowy',
        'profit_net': 'Zysk (strata) netto (J - K)'
    }

    def get_val(key, period):
        name = positions[key]
        return get_value(name, period)

    latest = periods[-1]
    vals = {k: get_val(k, latest) for k in positions}

    gross = vals['op_profit']
    rev = vals['revenue']
    net = vals['profit_net']

    k1, k2 = st.columns([4, 3])

    margins = {
        'Marża brutto': gross / rev * 100 if rev else 0,
        'Marża operacyjna': vals['op_profit'] / rev * 100 if rev else 0,
        'Marża netto': net / rev * 100 if rev else 0
    }

    with k1:
        fig_bar = px.bar(
            x=['Przychody', 'Koszty P+T+M', 'Koszty sprzedaży', 'Koszty ogólne', 'Zysk oper.'],
            y=[rev, -vals['cogs'], -vals['selling'], -vals['admin'], gross],
            title=f"Struktura RZiS za okres {latest}"
        )
        fig_bar.update_layout(yaxis_title='Kwota')
        fig_bar.update_traces(marker_color=['blue' if y >= 0 else 'red' for y in [rev, -vals['cogs'], -vals['selling'], -vals['admin'], gross]])
        st.plotly_chart(fig_bar)

    koszty = {
        'Koszty': [positions[k] for k in ['cogs', 'selling', 'admin', 'other_op_cost', 'fin_cost', 'interest_cost', 'loss_fin', 'fair_val_loss']],
        'Wartość': [vals[k] for k in ['cogs', 'selling', 'admin', 'other_op_cost', 'fin_cost', 'interest_cost', 'loss_fin', 'fair_val_loss']]
    }

    przychody = {
        'Przychody': [positions[k] for k in ['revenue', 'other_op_rev', 'fin_rev', 'dividends', 'interest_rev', 'gain_fin', 'fair_val_fin']],
        'Wartość': [vals[k] for k in ['revenue', 'other_op_rev', 'fin_rev', 'dividends', 'interest_rev', 'gain_fin', 'fair_val_fin']]
    }

    fig_koszty = px.pie(koszty, names='Koszty', values='Wartość')
    fig_przychody = px.pie(przychody, names='Przychody', values='Wartość')

    with k2:
        tab1, tab2 = st.tabs(["Struktura Kosztów", "Struktura Przychodów"])
        with tab1:
            fig_koszty.update_layout(showlegend=False, width=500, height=400)
            st.write("Struktura kosztów")
            st.plotly_chart(fig_koszty)
        with tab2:
            fig_przychody.update_layout(showlegend=False, width=500, height=400)
            st.write("Struktura przychodów")
            st.plotly_chart(fig_przychody)

    fig_ind = go.Figure()
    for i, (name, val) in enumerate(margins.items()):
        fig_ind.add_trace(go.Indicator(
            mode="number+delta",
            value=val,
            number={'suffix': "%"},
            title={'text': name},
            domain={'x': [i / 3, (i + 1) / 3], 'y': [0, 1]}
        ))
    fig_ind.update_layout(height=200)
    st.plotly_chart(fig_ind)

    if st.session_state.liczba_okresow > 1:
        tab1, tab2 = st.tabs(["Wartość RZiS", "Marże"])
        df_m = pd.DataFrame({
            'Okres': periods,
            'Przychody': [get_val('revenue', p) for p in periods],
            'Zysk operacyjny': [get_val('op_profit', p) for p in periods],
            'Zysk brutto': [get_val('profit_brutto', p) for p in periods],
            'Zysk netto': [get_val('profit_net', p) for p in periods]
        })

        with tab1:
            fig_line = px.line(
                df_m,
                x='Okres',
                y=['Przychody', 'Zysk operacyjny', 'Zysk netto'],
                title='Wartości RZiS w czasie'
            )
            st.plotly_chart(fig_line)

        with tab2:
            df_m['Marża operacyjna'] = df_m['Zysk operacyjny'] / df_m['Przychody'] * 100
            df_m['Marża netto'] = df_m['Zysk netto'] / df_m['Przychody'] * 100
            fig_margin = px.line(
                df_m,
                x='Okres',
                y=['Marża operacyjna', 'Marża netto'],
                title='Marże finansowe w czasie'
            )
            st.plotly_chart(fig_margin)
    elif st.session_state.liczba_okresow == 1:
        st.info(f"Dane za pojedynczy okres: {latest}")



