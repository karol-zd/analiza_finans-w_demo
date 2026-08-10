import streamlit as st
import plotly.express as px
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import json
from dotenv import load_dotenv
import openai
import os
from supabase import create_client, Client
from datetime import date, datetime

# 1. Ładowanie zmiennych z pliku .env
load_dotenv()

url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(url, key)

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
if is_logged_in == False:
    st.info("Zaloguj się na konto google które ma dostęp do tej aplikacji.")
    st.stop()

dummy_email = st.user.get("email")
response = supabase.table("users").select("email_google").eq("email_google", dummy_email).execute()
subscription =0
if dummy_email:
    subscription = supabase.table("users").select("subscription_until").eq("email_google", dummy_email).execute()

    if len(response.data) == 0:

        st.error("Nie masz dostępu do tej aplikacji")
        st.stop()

    # 1. Wyciągamy stringa z listy i słownika
    raw_date = subscription.data[0]['subscription_until']

    # 2. Zamieniamy string na obiekt daty (Python sam ogarnie format ISO)
    date_obj = datetime.fromisoformat(raw_date)

    # 3. Formatujemy na ładny polski zapis (Dzień.Miesiąc.Rok)
    formatted_date = date_obj.strftime("%d.%m.%Y")


if date_obj.date() < date.today():
    st.error("Twoja subskrypcja wygasła")
    st.stop()

#user_id dla danego maila
response = supabase.table("users").select("user_id").eq("email_google", dummy_email).execute()

if response.data:
    current_uuid = response.data[0]["user_id"]

def main():
    is_biuro = st.session_state.get("is_biuro", False)
    
    if is_biuro:
        if "active_company_id" not in st.session_state:
            st.warning("⚠️ Zanim zaczniesz analizę, przejdź na Stronę Startową i wybierz firmę z listy!")
            st.stop() # Zatrzymuje renderowanie reszty strony!

        # 2. PRZYPISANIE ID
        current_user_id = st.session_state.active_company_id

        # 3. KOSMETYKA W SIDEBARZE (Tylko informacja, żadnych zapytań do bazy)
        st.sidebar.info(f"🏢 Pracujesz na danych:\n**{st.session_state.get('active_company_name', 'Twoja Firma')}**")
    else:
        current_user_id = current_uuid
        
    df0 = None

    # Zabezpieczenie domyślnej metody i mapowanie tabel
    method = st.session_state.get('bilans_method', 'standardowy bilans')
    table_map = {
        'standardowy bilans': 'bilans_standardowy',
        'mały bilans': 'bilans_maly',
        'mikro bilans': 'bilans_mikro'
    }
    table_name = table_map.get(method, 'bilans_standardowy')

    # --- 1. PRÓBA POBRANIA DANYCH Z BAZY ---
    try:
        res = supabase.table(table_name).select("*").eq("user_id", current_user_id).execute()
        if res.data:
            df0 = pd.DataFrame(res.data)
            df0['rok'] = df0['rok'].astype(int)
            df0['miesiąc'] = df0['miesiąc'].astype(int)
            df0['time'] = pd.to_datetime(df0['rok'].astype(str) + '-' + df0['miesiąc'].astype(str), format='%Y-%m')
            df0 = df0.sort_values('time')
    except Exception as e:
        st.error(f"Błąd bazy: {e}")

    # --- 2. JEŚLI BRAK W BAZIE -> SZUKAJ W SESJI (Fallback z poprzednich wersji) ---
    if df0 is None:
        if 'concatenated_df' in st.session_state:
            df0 = st.session_state.concatenated_df.copy()
            df0['time'] = pd.to_datetime(df0['rok'].astype(str) + '-' + df0['miesiąc'].astype(str), format='%Y-%m')
            df0 = df0.sort_values('time')
        elif 'df_bilans' in st.session_state:
            df0 = st.session_state.df_bilans.copy()
            days_per_period = 30
            df0['time'] = pd.Timestamp.now() - pd.to_timedelta((df0['miesiąc'] - 1) * days_per_period, unit='D')
            df0 = df0.sort_values('time', ascending=False)

    if df0 is None or df0.empty:
        st.warning("Najpierw wczytaj dane z Bilansu")
        return

    # --- 3. WYBÓR OKRESÓW DO ANALIZY ---
    st.write("### 🎛️ Filtruj okresy")
    
    # Wyciągamy dostępne okresy do ładnej listy ['2023-12', '2023-11'...]
    unikalne_okresy = df0['time'].dt.strftime('%Y-%m').unique().tolist()
    
    # Multiselect domyślnie wybiera wszystko
    wybrane_okresy = st.multiselect(
        "Zaznacz okresy, które chcesz uwzględnić w analizie:",
        options=unikalne_okresy,
        default=unikalne_okresy
    )
    
    if not wybrane_okresy:
        st.warning("Musisz wybrać co najmniej jeden okres z listy, aby wyświetlić analizę.")
        st.stop()
        
    # Przycinamy główny DataFrame tylko do wybranych przez użytkownika dat
    df0 = df0[df0['time'].dt.strftime('%Y-%m').isin(wybrane_okresy)].copy()
    
    st.divider()

    # Wymuszamy float na wartościach dla pewności
    df0['Value'] = df0['Value'].astype(float)

    if method == 'standardowy bilans':
        
        def preprocess_df1(df):
            df['time'] = pd.to_datetime(
                df['rok'].astype(str) + '-' + df['miesiąc'].astype(str),
                format='%Y-%m'
            )
            return df.sort_values('time')
        
        df0 = preprocess_df1(df0)
        df0['miesiąc'] = df0['miesiąc'].astype(int)
        df0['Value'] = df0['Value'].astype(float)
        
        # --- BEZPIECZNA FUNKCJA POBIERANIA WARTOŚCI ---
        # 1. Gwarantuje, że nie będzie błędu 'Series to float' na serwerze (.sum())
        # 2. Zawsze zwraca liczbę (0.0), nawet jeśli w bazie nie ma danej pozycji dla tego miesiąca
        def get_safe_val(df_local, label, ap_filter=None):
            if df_local is None or df_local.empty:
                return 0.0
            if ap_filter:
                s = df_local[(df_local['Longest String'] == label) & (df_local['a/p'] == ap_filter)]['Value']
            else:
                s = df_local[df_local['Longest String'] == label]['Value']
            return float(s.sum()) if not s.empty else 0.0

        if 'time' in df0.columns:
            # Najnowszy okres do wskaźników końcowych
            latest_data = df0.loc[df0['time'].idxmax()]
            latest_dataframe = df0[df0['time'] == latest_data['time']]

        # -------------------------------------
        # WSKAŹNIKI OGÓLNE: ZYSK NETTO, KAPITAŁ WŁASNY, ROE, ROA, etc.
        zysk_netto = df0[df0['Longest String'] == 'Zysk (strata) netto'].copy()
        kapital_wlasny = df0[df0['Longest String'] == 'Kapitał (fundusz) własny'].copy()

        merged_df = pd.merge(
            zysk_netto[['time', 'Value']],
            kapital_wlasny[['time', 'Value']],
            on='time',
            suffixes=('_zysk', '_kapital')
        )
        merged_df['ROE'] = merged_df['Value_zysk'] / merged_df['Value_kapital'].replace(0, np.nan)

        aktywa_ogolem = df0[(df0['a/p'] == 'Aktywa') & (df0['Longest String'] == 'Suma')].copy()
        merged_roa = pd.merge(
            zysk_netto[['time','Value']],
            aktywa_ogolem[['time','Value']],
            on='time',
            suffixes=('_zysk','_aktywa')
        )
        merged_roa['ROA'] = merged_roa['Value_zysk'] / merged_roa['Value_aktywa'].replace(0, np.nan)

        # Layout Górny
        c0, c1 = st.columns([2,5])
        with c0:
            st.metric("Średni Wskaźnik ROE", f"{merged_df['ROE'].mean():.2f}")
            st.metric("Średni Wskaźnik ROA", f"{merged_roa['ROA'].mean():.2f}")

        with c1:
            filtered_df = df0[df0['Longest String'].isin(['Suma'])].copy()
            filtered_df['Abs_Value'] = filtered_df['Value'].abs()
            filtered_df['Is_Negative'] = filtered_df['Value'] < 0

            fig = px.bar(
                filtered_df, x='time', y='Value', color='a/p', barmode='group',
                title='Suma Aktywów i Pasywów na przestrzeni czasu',
                text=filtered_df['Value'].apply(lambda x: f"{x:.2f}" if x >=0 else f"-{abs(x):.2f}")
            )
            fig.update_layout(yaxis_title='Wartość', xaxis_title='Okres', legend_title='a/p')
            st.plotly_chart(fig)

        # Additional tabs
        tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
            "Bieżąca Płynność", "Kapitał Własny", "ROE", "Wskaźniki zyskowności",
            "Wskaźniki zadłużenia", "Wskaźniki płynności", "Struktura aktywów obrotowych"
        ])

        with tab2:
            kapital_filtered_df = df0[(df0['a/p'] == 'Pasywa') & (df0['Longest String'] == 'Kapitał (fundusz) własny')].copy()
            kapital_filtered_df['Abs_Value'] = kapital_filtered_df['Value'].abs()
            kapital_filtered_df['Is_Negative'] = kapital_filtered_df['Value'] < 0

            fig_1 = px.bar(
                kapital_filtered_df, x='time', y='Value', barmode='group',
                title='Kapitał własny na przestrzeni czasu', color='a/p',
                text=kapital_filtered_df['Value'].apply(lambda x: f"{x:.2f}" if x>=0 else f"-{abs(x):.2f}")
            )
            fig_1.update_layout(yaxis_title='Wartość', xaxis_title='Okres',showlegend=False)
            fig_1.update_traces(marker_color=kapital_filtered_df['Is_Negative'].map({True: 'red', False: '#89CFF0'}), textposition='outside')
            st.plotly_chart(fig_1)

        with tab1:
            aktywa_obrotowe = df0[df0['Longest String'] == 'Aktywa obrotowe'].copy()
            zobowiazania_krotko = df0[df0['Longest String'] == 'Zobowiązania krótkoterminowe'].copy()

            if not aktywa_obrotowe.empty and not zobowiazania_krotko.empty:
                merged_df2 = pd.merge(
                    aktywa_obrotowe[['time', 'Value']], zobowiazania_krotko[['time', 'Value']],
                    on='time', suffixes=('_aktywa', '_zobowiazania')
                )
                merged_df2['wskaznik_plynnosci'] = merged_df2['Value_aktywa'] / merged_df2['Value_zobowiazania'].replace(0, np.nan)

                fig = px.line(
                    merged_df2, x='time', y='wskaznik_plynnosci',
                    title='Wskaźnik Bieżącej Płynności Finansowej', markers=True,
                    line_shape='linear', color_discrete_sequence=['darkgreen']
                )
                fig.update_layout(yaxis_title='Wskaźnik Płynności', xaxis_title='Okres')
                st.plotly_chart(fig)
            else:
                st.info("Brak danych o Aktywach Obrotowych lub Zobowiązaniach krótkoterminowych.")

        with tab3:
            fig = px.line(
                merged_df, x='time', y='ROE', title='Wskaźnik ROE na przestrzeni miesięcy',
                markers=True, line_shape='linear', color_discrete_sequence=['darkgreen']
            )
            fig.update_layout(yaxis_tickformat='%',xaxis_title='Okres')
            st.plotly_chart(fig)

        # --- WSPÓLNA LISTA DAT DLA TABÓW (Chronologicznie i pełny Rok-Miesiąc, co naprawia nakładanie się lat!) ---
        dostepne_daty_tab = df0['time'].dt.strftime('%Y-%m').sort_values(ascending=False).unique().tolist()

        # --------------------- Tab 4: Wskaźniki zyskowności
        with tab4:
            chosen_date_4 = st.selectbox("Wybierz okres - zyskowność", dostepne_daty_tab, key="tab4_date")
            idx_4 = dostepne_daty_tab.index(chosen_date_4)
            prev_date_4 = dostepne_daty_tab[idx_4 + 1] if idx_4 + 1 < len(dostepne_daty_tab) else None
            
            def calculate_profitability_ratios(df_loc):
                if df_loc.empty: return None
                zysk_net = get_safe_val(df_loc, "Zysk (strata) netto")
                kapital = get_safe_val(df_loc, 'Kapitał (fundusz) własny')
                aktywa = get_safe_val(df_loc, "Suma", ap_filter='Aktywa')

                roe_mod = zysk_net / (kapital - zysk_net) if (kapital - zysk_net) != 0 else 0.0
                roa = zysk_net / aktywa if aktywa != 0 else 0.0
                roe = zysk_net / kapital if kapital != 0 else 0.0

                return {"roe_mod": roe_mod, "roa": roa, "roe": roe}

            wskaznik_df = df0[df0['time'].dt.strftime('%Y-%m') == chosen_date_4].copy()
            current_prof = calculate_profitability_ratios(wskaznik_df)

            prev_df_2 = df0[df0['time'].dt.strftime('%Y-%m') == prev_date_4].copy() if prev_date_4 else pd.DataFrame()
            previous_prof = calculate_profitability_ratios(prev_df_2)

            if current_prof:
                k0, k1, k2 = st.columns([2,2,2])
                def get_prof_delta(key): return current_prof[key] - previous_prof[key] if previous_prof else None

                with k0:
                    d = get_prof_delta("roe_mod")
                    st.metric("Zmodyfikowany Wskaźnik ROE", f"{current_prof['roe_mod']:.1%}", delta=f"{d:.1%}" if d is not None else None)
                    st.markdown(f"<font color='purple'>**Optymalna wartość:** 10%-20%</font>", unsafe_allow_html=True)
                with k1:
                    d = get_prof_delta("roa")
                    st.metric("Stopa zwrotu z aktywów (ROA)", f"{current_prof['roa']*100:.1f}%", delta=f"{d*100:.1f}%" if d is not None else None)
                    st.markdown(f"<font color='purple'>**Optymalna wartość:** 5% - 10%</font>", unsafe_allow_html=True)
                with k2:
                    d = get_prof_delta("roe")
                    st.metric("Stopa zwrotu z kapitału (ROE)", f"{current_prof['roe']*100:.1f}%", delta=f"{d*100:.1f}%" if d is not None else None)
                    st.markdown(f"<font color='purple'>**Optymalna wartość:** 10% - 20%</font>", unsafe_allow_html=True)
            else:
                st.warning("Brak danych do obliczenia wskaźników zyskowności.")

        # --------------------- Tab 5: Wskaźniki zadłużenia
        with tab5:
            chosen_date_5 = st.selectbox("Wybierz okres - zadłużenie", dostepne_daty_tab, key="tab5_date")
            idx_5 = dostepne_daty_tab.index(chosen_date_5)
            prev_date_5 = dostepne_daty_tab[idx_5 + 1] if idx_5 + 1 < len(dostepne_daty_tab) else None
            
            def calculate_debt_ratios(df_loc):
                if df_loc.empty: return None
                zob_i_rez = get_safe_val(df_loc, "Zobowiązania i rezerwy na zobowiązania")
                pasywa = get_safe_val(df_loc, "Suma", ap_filter='Pasywa')
                akt_trwale = get_safe_val(df_loc, "Aktywa trwałe")
                zysk_net = get_safe_val(df_loc, "Zysk (strata) netto")
                kapital = get_safe_val(df_loc, 'Kapitał (fundusz) własny')
                zob_dl = get_safe_val(df_loc, "Zobowiązania długoterminowe")
                zob_kr = get_safe_val(df_loc, "Zobowiązania krótkoterminowe")

                fatkw = akt_trwale / (kapital - zysk_net) if (kapital - zysk_net) != 0 else 0.0
                stopa_zadz = zob_i_rez / pasywa if pasywa != 0 else 0.0
                u_dl = zob_dl / pasywa if pasywa != 0 else 0.0
                u_kr = zob_kr / pasywa if pasywa != 0 else 0.0

                return {"fatkw": fatkw, "stopa_zadz": stopa_zadz, "u_dl": u_dl, "u_kr": u_kr}

            wskaznik_df = df0[df0['time'].dt.strftime('%Y-%m') == chosen_date_5].copy()
            current_debt = calculate_debt_ratios(wskaznik_df)

            prev_df_5 = df0[df0['time'].dt.strftime('%Y-%m') == prev_date_5].copy() if prev_date_5 else pd.DataFrame()
            previous_debt = calculate_debt_ratios(prev_df_5)

            if current_debt:
                k0, k1, k2, k3 = st.columns([2,2,2,2])
                def get_debt_delta(key): return current_debt[key] - previous_debt[key] if previous_debt else None

                with k0:
                    d = get_debt_delta("fatkw")
                    st.metric("Finansowanie aktywów trwałych kw", f"{current_debt['fatkw']:.2f}", delta=f"{d:.2f}" if d is not None else None)
                    st.markdown("<font color='purple'>**Optymalna wartość:** >1</font>", unsafe_allow_html=True)
                with k1:
                    d = get_debt_delta("stopa_zadz")
                    st.metric("Stopa Zadłużenia", f"{current_debt['stopa_zadz']*100:.2f}%", delta=f"{d*100:.2f}%" if d is not None else None, delta_color="inverse")
                    st.markdown("<font color='purple'>**Optymalna wartość:** 50%-70%</font>", unsafe_allow_html=True)
                with k2:
                    d = get_debt_delta("u_dl")
                    st.metric("Udział zob. długoterminowych", f"{current_debt['u_dl']*100:.2f}%", delta=f"{d*100:.2f}%" if d is not None else None, delta_color="inverse")
                    st.markdown("<font color='purple'>**Optymalna wartość:** 30%-50%</font>", unsafe_allow_html=True)
                with k3:
                    d = get_debt_delta("u_kr")
                    st.metric("Udział zob. krótkoterminowych", f"{current_debt['u_kr']*100:.2f}%", delta=f"{d*100:.2f}%" if d is not None else None, delta_color="inverse")
                    st.markdown("<font color='purple'>**Optymalna wartość:** 20%-40%</font>", unsafe_allow_html=True)
            else:
                st.warning("Brak danych do obliczenia wskaźników zadłużenia.")

        # --------------------- Tab 6: Wskaźniki płynności
        with tab6:
            chosen_date_6 = st.selectbox("Wybierz okres - płynność", dostepne_daty_tab, key="tab6_date")
            idx_6 = dostepne_daty_tab.index(chosen_date_6)
            prev_date_6 = dostepne_daty_tab[idx_6 + 1] if idx_6 + 1 < len(dostepne_daty_tab) else None
            
            def calculate_ratios(df_loc):
                if df_loc.empty: return None
                zob_kr = get_safe_val(df_loc, "Zobowiązania krótkoterminowe")
                akt_ob = get_safe_val(df_loc, "Aktywa obrotowe")
                krm_val = get_safe_val(df_loc, "Krótkoterminowe rozliczenia międzyokresowe")
                zap = get_safe_val(df_loc, "Zapasy")
                inw_kr = get_safe_val(df_loc, "Inwestycje krótkoterminowe")
                
                zob_dos = get_safe_val(df_loc, "z tytułu dostaw i usług, o okresie wymagalności:")
                nal_dos = get_safe_val(df_loc, "z tytułu dostaw i usług, o okresie spłaty:")
                
                r1 = akt_ob / zob_kr if zob_kr != 0 else 0.0
                r2 = (akt_ob - zap - krm_val) / zob_kr if zob_kr != 0 else 0.0
                r3 = inw_kr / zob_kr if zob_kr != 0 else 0.0
                r4 = nal_dos / zob_dos if zob_dos != 0 else 0.0
                
                return {"r1": r1, "r2": r2, "r3": r3, "r4": r4}

            wskaznik_df = df0[df0['time'].dt.strftime('%Y-%m') == chosen_date_6].copy()
            current_results = calculate_ratios(wskaznik_df)
            
            prev_df_6 = df0[df0['time'].dt.strftime('%Y-%m') == prev_date_6].copy() if prev_date_6 else pd.DataFrame()
            previous_results = calculate_ratios(prev_df_6)

            if current_results:
                z1, z2, z3, z4 = st.columns([2,2,2,2])
                def get_delta(key): return current_results[key] - previous_results[key] if previous_results else None

                with z1:
                    delta = get_delta("r1")
                    st.metric("Wskaźnik płynności bieżącej", f"{current_results['r1']:.2f}", delta=f"{delta:.2f}" if delta is not None else None)
                    st.markdown("<font color='purple'>**Optymalna wartość:** 1,5 - 2,5</font>", unsafe_allow_html=True)
                with z2:
                    delta = get_delta("r2")
                    st.metric("Wskaźnik płynności szybkiej", f"{current_results['r2']:.2f}", delta=f"{delta:.2f}" if delta is not None else None)
                    st.markdown("<font color='purple'>**Optymalna wartość:** 1,0 - 1,5</font>", unsafe_allow_html=True)
                with z3:
                    delta = get_delta("r3")
                    st.metric("Wskaźnik podwyższonej płynności", f"{current_results['r3']:.2f}", delta=f"{delta:.2f}" if delta is not None else None)
                    st.markdown("<font color='purple'>**Optymalna wartość:** >0,5</font>", unsafe_allow_html=True)
                with z4:
                    delta = get_delta("r4")
                    st.metric("Wskaźnik pokrycia zobowiązań należnościami", f"{current_results['r4']:.2f}", delta=f"{delta:.2f}" if delta is not None else None)
                    st.markdown("<font color='purple'>**Optymalna wartość:** 1,0 - 1,5</font>", unsafe_allow_html=True)
            else:
                st.warning("Brak wystarczających danych do obliczenia wskaźników dla tego miesiąca.")

        # --------------------- Tab 8: Struktura pozycji
        with tab7:
            month_donut = st.selectbox("Struktura aktywów obrotowych (okres)", dostepne_daty_tab, key="tab7_date")
            donut_df = df0[df0['time'].dt.strftime('%Y-%m') == month_donut].copy()
            struktura_filtered_df = donut_df[
                (donut_df['a/p'] == 'Aktywa') &
                (donut_df['Longest String'].isin([
                    'Zapasy', 'Należności krótkoterminowe',
                    'Inwestycje krótkoterminowe', 'Krótkoterminowe rozliczenia międzyokresowe'
                ]))
            ]
            if not struktura_filtered_df.empty:
                donut_fig = px.pie(
                    struktura_filtered_df, names='Longest String', values='Value',
                    hole=0.4, color_discrete_sequence=px.colors.sequential.RdBu,
                    title='Struktura Aktywów Obrotowych'
                )
                donut_fig.update_layout(legend=dict(orientation="h", yanchor="middle", y=-0.2, xanchor="center", x=0.5))
                st.plotly_chart(donut_fig)
            else:
                st.warning("Brak danych do wyświetlenia dla wybranego okresu.")

        # --- SEKACJA EKSPORTU DO JSON I PODSUMOWANIA ---
        metrics = {
            "średni_ROE": merged_df['ROE'].mean() if 'merged_df' in locals() and not merged_df.empty else None,
            "średni_ROA": merged_roa['ROA'].mean() if 'merged_roa' in locals() and not merged_roa.empty else None,
        }

        # Bezpieczne wyciąganie finalnych danych do eksportu i podsumowania z użyciem get_safe_val
        if 'latest_dataframe' in locals():
            ld = latest_dataframe
            
            AOB = get_safe_val(ld, "Aktywa obrotowe")
            ZKR = get_safe_val(ld, "Zobowiązania krótkoterminowe")
            ZAP = get_safe_val(ld, "Zapasy")
            KRM = get_safe_val(ld, "Krótkoterminowe rozliczenia międzyokresowe")
            INW = get_safe_val(ld, "Inwestycje krótkoterminowe")
            ZDO = get_safe_val(ld, "z tytułu dostaw i usług, o okresie wymagalności:")
            NDO = get_safe_val(ld, "z tytułu dostaw i usług, o okresie spłaty:")
            ZN = get_safe_val(ld, "Zysk (strata) netto")
            KW = get_safe_val(ld, "Kapitał (fundusz) własny")
            AK_TRW = get_safe_val(ld, "Aktywa trwałe")
            PASYWA_SUMA = get_safe_val(ld, "Suma", ap_filter="Pasywa")
            ZOB_DLUG = get_safe_val(ld, "Zobowiązania długoterminowe")

            metrics.update({
                # --- POPRAWIONA SEKCJA METRYK ---
            "płynność_bieżąca_ostatni_miesiąc": AOB / ZKR if ZKR else None,
            "płynność_szybka_ostatni_miesiąc": (AOB - ZAP - KRM) / ZKR if ZKR else None,
            "płynność_podwyższona_ostatni_miesiąc": INW / ZKR if ZKR else None,
            "wskaźnik_pokrycia_zobowiązań_należnościami": NDO / ZDO if ZDO else None,
            "zmodyfikowany_ROE_ostatni_miesiąc": ZN / (KW - ZN) if (KW - ZN) else None,
            
            # POPRAWKA ROA: Dzielimy przez PASYWA_SUMA (co równa się AKTYWA_SUMA), a nie tylko TRWAŁE
            "stopa_zwrotu_ze_aktywow_ostatni_miesiąc": ZN / PASYWA_SUMA if PASYWA_SUMA else None,
            
            "stopa_zwrotu_z_kapitału_ostatni_miesiąc": ZN / KW if KW else None,
            "wskaźnik_finansowania_aktywow_trw_kap_własnym": AK_TRW / (KW - ZN) if (KW - ZN) else None,
            
            # POPRAWKA ZADŁUŻENIA: Używamy całości zobowiązań, a nie tylko dostawców (ZDO)
            "stopa_zadłużenia_ostatni_miesiąc": (ZOB_DLUG + ZKR) / PASYWA_SUMA if PASYWA_SUMA else None,
            
            "udział_zobowiązań_długoterminowych_w_pasywach": ZOB_DLUG / PASYWA_SUMA if PASYWA_SUMA else None,
            "udział_zobowiązań_krótkoterminowych_w_pasywach": ZKR / PASYWA_SUMA if PASYWA_SUMA else None
            })

        filtered_sum = df0[df0['Longest String'] == 'Suma']
        charts = {
            "bar_suma_ap": {
                "periods": filtered_sum['time'].dt.strftime('%Y-%m').tolist(),
                "series": {
                    "Aktywa": filtered_sum[filtered_sum['a/p'] == 'Aktywa']['Value'].tolist(),
                    "Pasywa": filtered_sum[filtered_sum['a/p'] == 'Pasywa']['Value'].tolist()
                }
            },
            "bar_kapital_wlasny": {
                "periods": kapital_filtered_df['time'].dt.strftime('%Y-%m').tolist(),
                "values": kapital_filtered_df['Value'].tolist()
            },
            "line_plynnosc": {
                "periods": merged_df2['time'].dt.strftime('%Y-%m').tolist() if 'merged_df2' in locals() else [],
                "values": merged_df2['wskaznik_plynnosci'].tolist() if 'merged_df2' in locals() else []
            }
        }

        notes = 'a'
        if 'merged_df' in locals() and 'merged_roa' in locals():
            charts["timeseries_profitability"] = {
                "ROE": {"periods": merged_df['time'].dt.strftime('%Y-%m').tolist(), "values": merged_df['ROE'].tolist()},
                "ROA": {"periods": merged_roa['time'].dt.strftime('%Y-%m').tolist(), "values": merged_roa['ROA'].tolist()}
            }

        struktury = {}
        for m in sorted(df0['time'].unique()):
            sel = df0[(df0['time']==m) & (df0['a/p']=="Aktywa") & df0['Longest String'].isin(['Zapasy','Należności krótkoterminowe', 'Inwestycje krótkoterminowe', 'Krótkoterminowe rozliczenia międzyokresowe'])]
            struktury[pd.to_datetime(m).strftime("%Y-%m")] = {"labels": sel['Longest String'].tolist(), "values": sel['Value'].tolist()}
        charts["donut_struktura_aktywow_obrotowych"] = struktury

        st.subheader("Szybkie Porady Dyrektora Finansowego")

        cr = metrics.get("płynność_bieżąca_ostatni_miesiąc")
        if cr is not None and cr < 1.5:
            st.info(f"Wskaznik płynności bieżącej: ({cr:.2f}) Zagrożenie utratą wypłacalności. Musimy wydłużyć terminy płatności u dostawców (zobowiązania) i jednocześnie przyspieszyć spływ należności od klientów. Rozważ faktoring.")
        
        fin = metrics.get("wskaźnik_finansowania_aktywow_trw_kap_własnym")
        if fin is not None and fin < 1.0 and AK_TRW != 0:
            st.info(f"Wskaźnik finansowania aktywów trwałych kapitałem własnym: ({fin:.2f}) Złamanie złotej zasady bilansowej. Należy zrefinansować dług na kredyt inwestycyjny.")
        
        zwr_k = metrics.get("stopa_zwrotu_z_kapitału_ostatni_miesiąc")
        if zwr_k is not None and zwr_k < 0.1:
            st.info(f"Stopa zwrotu z kapitału: {zwr_k:.2%} Niska atrakcyjność dla właścicieli. Wymagany audyt kosztów stałych lub rozważenie bezpiecznej dźwigni finansowej.")
        
        quick = metrics.get("płynność_szybka_ostatni_miesiąc")
        if quick is not None and quick < 1.0:
            st.info(f"Płynność szybka ({quick:.2f}): Ryzyko utraty płynności płatniczej. Środki pieniężne i należności nie pokrywają zobowiązań krótkoterminowych; zaleca się faktoring, przyspieszenie windykacji lub uruchomienie linii kredytowej.")
        
        debt = metrics.get("stopa_zadłużenia_ostatni_miesiąc")
        if debt is not None and debt > 0.7:
            st.info(f"Stopa zadłużenia: {debt:.2%} - Przeciążenie długiem i ryzyko utraty kontroli na rzecz wierzycieli. Priorytetem jest zatrzymanie zysków lub dokapitalizowanie.")

        roa_val = metrics.get("stopa_zwrotu_ze_aktywow_ostatni_miesiąc")
        if roa_val is not None and roa_val < 0.05:
            st.warning(f"Niska rentowność aktywów ROA ({roa_val*100:.2f}%). Majątek firmy generuje zbyt mało zysku. Należy sprawdzić obecność zbędnych środków trwałych lub nieefektywnych zapasów.")

        cash_ratio = metrics.get("płynność_podwyższona_ostatni_miesiąc")
        if cash_ratio is not None and cash_ratio < 0.2:
            st.info(f"Wskaźnik podwyższonej płynności ({cash_ratio:.2f}) jest zbyt mało „żywej gotówki” i inwestycji krótkoterminowych; ryzyko problemów z natychmiastową spłatą nagłych zobowiązań.")

        cov_ratio = metrics.get("wskaźnik_pokrycia_zobowiązań_należnościami")
        if cov_ratio is not None:
            if cov_ratio < 1.0:
                st.warning(f"Wskaźnik pokrycia ({cov_ratio:.2f}) poniżej 1.0. To nasi dostawcy kredytują nas bardziej niż my naszych klientów. Może to pogorszyć relacje z kontrahentami.")
            elif cov_ratio > 1.5:
                st.info(f"Wskaźnik pokrycia ({cov_ratio:.2f}) powyżej 1.5. Zbyt optymistycznie kredytujemy klientów, co może mrozić nasz kapitał w ich fakturach.")

        ukr_val = metrics.get("udział_zobowiązań_krótkoterminowych_w_pasywach")
        if ukr_val is not None and ukr_val > 0.40:
            st.error(f"Nadmierny udział zobowiązań krótkoterminowych ({ukr_val*100:.2f}%). Struktura finansowania jest zbyt 'gorąca'. Zalecam próbę zamiany części długu krótkoterminowego na kredyt długoterminowy.")

        roe_m = metrics.get("zmodyfikowany_ROE_ostatni_miesiąc")
        if roe_m is not None and roe_m < 0.10:
            st.info(f"Zmodyfikowany ROE ({roe_m*100:.2f}%) poniżej progu 10%. Rentowność kapitału po wyłączeniu wpływu zdarzeń jednorazowych jest niesatysfakcjonująca dla inwestorów.")

        if debt is not None and debt < 0.5:
            st.info(f"Niska stopa zadłużenia ({debt*100:.2f}%).Sytuacja bardzo bezpieczna, ale firma prawdopodobnie nie wykorzystuje efektu dźwigni finansowej do szybszego wzrostu.")

        context_json = {
            "okresy": df0['time'].dt.strftime('%Y-%m').sort_values().unique().tolist(),
            "metrics": metrics,
            "charts": charts,
            "notes": notes
        }

        # JSON musi ignorować obiekty Datetime w Pandasie przy dumpie
        json_context = json.dumps(context_json, ensure_ascii=False, indent=2, default=lambda obj: obj.isoformat() if hasattr(obj, 'isoformat') else str(obj))
        st.session_state.json_bilans = json_context

    elif method == 'mikro bilans':
        df_source = df0.copy()

        # 1. Pobieramy unikalne daty malejąco (najnowsze na górze)
        dostępne_daty = df_source['time'].dt.strftime('%Y-%m').sort_values(ascending=False).unique().tolist()
        
        if not dostępne_daty:
            st.error("Brak dostępnych okresów.")
            st.stop()

        # UI: Wybór miesiąca
        chosen_friendly = st.selectbox("Wybierz okres do szczegółowej analizy:", dostępne_daty, key="mikro_okres")
        
        # Logika poprzedniego okresu do delty
        idx = dostępne_daty.index(chosen_friendly)
        prev_friendly = dostępne_daty[idx + 1] if idx + 1 < len(dostępne_daty) else None

        # Tworzymy lokalne DataFrames dla wybranego i poprzedniego okresu
        curr_df = df_source[df_source['time'].dt.strftime('%Y-%m') == chosen_friendly]
        prev_df = df_source[df_source['time'].dt.strftime('%Y-%m') == prev_friendly] if prev_friendly else None

        # Funkcja pomocnicza do bezpiecznego pobierania wartości
        def get_v(df_local, pos):
            if df_local is None or df_local.empty: return 0.0
            s = df_local[df_local['Longest String'] == pos]['Value']
            return float(s.sum()) if not s.empty else 0.0

        # --- 2. OBLICZENIA BIEŻĄCE ---
        akt_trwale = get_v(curr_df, 'Aktywa trwałe, w tym środki trwałe')
        akt_obrotowe = get_v(curr_df, 'Aktywa obrotowe, w tym:')
        zapasy = get_v(curr_df, '-zapasy')
        naleznosci = get_v(curr_df, '-należności krótkoterminowe')
        kapital_wlasny = get_v(curr_df, 'Kapitał (fundusz) własny, w tym:')
        zobowiazania = get_v(curr_df, 'Zobowiązania i rezerwy na zobowiązania, w tym:')
        akt_razem = get_v(curr_df, 'Aktywa razem')
        pas_razem = get_v(curr_df, 'Pasywa razem')

        # Wskaźniki bieżące
        current_ratio = akt_obrotowe / zobowiazania if zobowiazania != 0 else 0
        debt_to_equity = zobowiazania / kapital_wlasny if kapital_wlasny != 0 else 0
        equity_ratio = kapital_wlasny / akt_razem if akt_razem != 0 else 0
        inventory_ratio = zapasy / akt_obrotowe if akt_obrotowe != 0 else 0
        receivables_ratio = naleznosci / akt_obrotowe if akt_obrotowe != 0 else 0
        working_capital = akt_obrotowe - zobowiazania

        # --- 3. OBLICZENIA POPRZEDNIE (DO DELTY) ---
        prev_m = {}
        if prev_df is not None:
            p_akt_o = get_v(prev_df, 'Aktywa obrotowe, w tym:')
            p_zob = get_v(prev_df, 'Zobowiązania i rezerwy na zobowiązania, w tym:')
            p_kap = get_v(prev_df, 'Kapitał (fundusz) własny, w tym:')
            p_akt_r = get_v(prev_df, 'Aktywa razem')
            p_zap = get_v(prev_df, '-zapasy')
            p_nal = get_v(prev_df, '-należności krótkoterminowe')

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
        if len(dostępne_daty) > 1:
            st.write("---")
            st.subheader("Trendy Mikrobilansu")
            
            trend_metrics_defs = {
                'Bieżąca płynność': ('Aktywa obrotowe, w tym:', 'Zobowiązania i rezerwy na zobowiązania, w tym:'),
                'Dług do kapitału': ('Zobowiązania i rezerwy na zobowiązania, w tym:', 'Kapitał (fundusz) własny, w tym:'),
                'Udział kapitału': ('Kapitał (fundusz) własny, w tym:', 'Aktywa razem'),
            }

            fig_trend = go.Figure()
            for name, (n_lab, d_lab) in trend_metrics_defs.items():
                n_data = df_source[df_source['Longest String'] == n_lab][['time', 'Value']].rename(columns={'Value': 'num'})
                d_data = df_source[df_source['Longest String'] == d_lab][['time', 'Value']].rename(columns={'Value': 'den'})
                m_data = pd.merge(n_data, d_data, on='time')
                m_data['Value'] = m_data['num'] / m_data['den'].replace(0, np.nan)
                m_data['Okres_Etykieta'] = m_data['time'].dt.strftime('%Y-%m')
                m_data = m_data.sort_values('time')
                
                fig_trend.add_trace(go.Scatter(x=m_data['Okres_Etykieta'], y=m_data['Value'], mode='lines+markers', name=name))

            fig_trend.update_layout(xaxis_title='Okres', yaxis_title='Wartość', height=500)
            st.plotly_chart(fig_trend)
        
        st.subheader("Szybkie Porady Dyrektora Finansowego")

        if current_ratio < 1.2: st.info(f"Bieżąca płynność: ({current_ratio:.2f}). Sytuacja na ryzykowna (ryzyko braku środków na opłaty przy jednym zatorze). Priorytetem jest ściągnięcie gotówki od dłużników.")
        if equity_ratio < 0.2: st.info(f"Udział kapitału własnego: ({equity_ratio:.2%}). Działanie na zewnętrznym kapitale, ryzyko technicznego bankructwa. Sugerowane zwiększenie kapitału własnego.")
        if working_capital < 0: st.error(f"Kapitał pracujący: ({working_capital:,.2f} zł). Sytuacja krytyczna – długi krótkoterminowe są większe niż cały majątek obrotowy.")
        if inventory_ratio > 0.4: st.info(f"Zapasy w aktywach: ({inventory_ratio:.2%}). Wysoki stopień zamrożenia kapitału w zapasach. Istnieje ryzyko nadmiernego zatowarowania pozycjami wolnorotującymi. Wskazana pilna analiza rotacji i optymalizacja polityki zakupowej.")
        if debt_to_equity > 3.0: st.info(f"Dług do kapitału: ({debt_to_equity:.2f}). Przelewarowanie. Każda złotówka własna jest obciążona więcej niż trzema złotówkami długu.")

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
                "aktywa_razem": akt_razem, "pasywa_razem": pas_razem, "kapital_wlasny": kapital_wlasny, "zobowiazania": zobowiazania
            }
        }
        context = {"metoda": "Mikrobilans", "liczba_okresow": len(dostępne_daty), "dane_okresowe": export_metrics, "notatki": ""}
        st.session_state.json_bilans = json.dumps(context, ensure_ascii=False, indent=2)


    # ==============================================================
    # ANALIZA DLA: MAŁY BILANS
    # ==============================================================
    elif method == 'mały bilans':
        df_source = df0.copy()

        # 1. Pobieramy unikalne daty malejąco (najnowsze na górze)
        dostępne_daty = df_source['time'].dt.strftime('%Y-%m').sort_values(ascending=False).unique().tolist()
        
        if not dostępne_daty:
            st.error("Brak dostępnych okresów w wybranym zbiorze danych.")
            st.stop()
            
        # UI: Wybór miesiąca
        chosen_friendly = st.selectbox("Wybierz okres do szczegółowej analizy:", dostępne_daty, key="maly_okres")
        
        # Logika poprzedniego okresu do delty
        idx = dostępne_daty.index(chosen_friendly)
        prev_friendly = dostępne_daty[idx + 1] if idx + 1 < len(dostępne_daty) else None

        # Tworzymy lokalne DataFrames
        curr_df = df_source[df_source['time'].dt.strftime('%Y-%m') == chosen_friendly]
        prev_df = df_source[df_source['time'].dt.strftime('%Y-%m') == prev_friendly] if prev_friendly else None

        # Funkcja do bezpiecznego pobierania wartości
        def get_v(df_local, pos):
            if df_local is None or df_local.empty: return 0.0
            s = df_local[df_local['Longest String'] == pos]['Value']
            return float(s.sum()) if not s.empty else 0.0

        # --- 2. OBLICZENIA BIEŻĄCE ---
        akt_razem = get_v(curr_df, 'AKTYWA razem (suma poz. A i B i C i D)')
        pas_razem = get_v(curr_df, 'PASYWA razem (suma poz. A i B)')
        kapital = get_v(curr_df, 'Kapitał (fundusz) własny')
        zysk = get_v(curr_df, 'Zysk (strata) netto')
        akt_trw = get_v(curr_df, 'Aktywa trwałe')
        akt_obr = get_v(curr_df, 'Aktywa obrotowe')
        zob_kr = get_v(curr_df, 'Zobowiązania krótkoterminowe, w tym:')
        zob_dl = get_v(curr_df, 'Zobowiązania długoterminowe, w tym:')
        rez = get_v(curr_df, 'Rezerwy na zobowiązania, w tym:')
        zap = get_v(curr_df, 'Zapasy')
        pieniadze = get_v(curr_df, 'środki pieniężne w kasie i na rachunkach')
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
        if prev_df is not None:
            z_p = get_v(prev_df, 'Zysk (strata) netto')
            k_p = get_v(prev_df, 'Kapitał (fundusz) własny')
            ar_p = get_v(prev_df, 'AKTYWA razem (suma poz. A i B i C i D)')
            at_p = get_v(prev_df, 'Aktywa trwałe')
            ao_p = get_v(prev_df, 'Aktywa obrotowe')
            zk_p = get_v(prev_df, 'Zobowiązania krótkoterminowe, w tym:')
            zd_p = get_v(prev_df, 'Zobowiązania długoterminowe, w tym:')
            rz_p = get_v(prev_df, 'Rezerwy na zobowiązania, w tym:')
            zp_p = get_v(prev_df, 'Zapasy')
            sp_p = get_v(prev_df, 'środki pieniężne w kasie i na rachunkach')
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
                ref_val = prev_m.get('curr', 1.5) if prev_friendly else 1.5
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
        if len(dostępne_daty) > 1:
            st.write("---")
            st.subheader("Trendy wskaźników w czasie")
            
            trend_defs = {'ROE': ('Zysk (strata) netto', 'Kapitał (fundusz) własny'),
                        'ROA': ('Zysk (strata) netto', 'AKTYWA razem (suma poz. A i B i C i D)'),
                        'Płynność': ('Aktywa obrotowe', 'Zobowiązania krótkoterminowe, w tym:')}
            
            fig_trend = go.Figure()
            for name, (n_lab, d_lab) in trend_defs.items():
                n_data = df_source[df_source['Longest String'] == n_lab][['time', 'Value']].rename(columns={'Value': 'num'})
                d_data = df_source[df_source['Longest String'] == d_lab][['time', 'Value']].rename(columns={'Value': 'den'})
                m_data = pd.merge(n_data, d_data, on='time')
                m_data['Value'] = m_data['num'] / m_data['den'].replace(0, np.nan)
                m_data['Okres_Etykieta'] = m_data['time'].dt.strftime('%Y-%m')
                m_data = m_data.sort_values('time')
                
                fig_trend.add_trace(go.Scatter(x=m_data['Okres_Etykieta'], y=m_data['Value'], mode='lines+markers', name=name))
            
            fig_trend.update_layout(xaxis_title='Okres', yaxis_title='Wartość', height=500)
            st.plotly_chart(fig_trend)

        st.subheader("Szybkie Porady Dyrektora Finansowego")

        if curr_r < 1.5: st.info(f"Wskaźnik płynności bieżącej: ({curr_r:.2f}). Sytuacja ryzykowna. Pilna potrzeba wydłużenia terminów płatności u dostawców i skrócenia spływu należności.")
        if ROA < 0.05: st.info(f"ROA: ({ROA:.2%}). Majątek firmy nie zarabia na siebie. Czas zoptymalizować niewykorzystane aktywa.")
        if d_to_e > 2.0: st.info(f"Dług do kapitału: ({d_to_e:.2f}). Wierzyciele ryzykują więcej niż właściciele (na 1 PLN kapitału własnego przypadają 2 PLN długu); czas ograniczyć inwestycje finansowane długiem.")
        if quick_r < 1.0: st.info(f"Płynność szybka: ({quick_r:.2f}). Najbardziej płynne aktywa (gotówka i należności) nie pokrywają w pełni zobowiązań krótkoterminowych. Ryzyko utraty zdolności do natychmiastowego regulowania długów.")
        if l_term_s < 0.3: st.info(f"Struktura długu: ({l_term_s:.2%}). Zalecana próba konsolidacji krótkoterminowych pożyczek ")

        # --- 7. SERIALIZACJA DO JSON ---
        metrics_export = {
            "wybrany_okres": chosen_friendly,
            "wskaźniki": {"płynność_bieżąca": curr_r, "płynność_szybka": quick_r, "zadłużenie_ogólne": d_to_a, "ROE": ROE, "ROA": ROA},
            "surowe_wartosci": {"aktywa_razem": akt_razem, "pasywa_razem": pas_razem, "zysk_netto": zysk, "kapital_wlasny": kapital}
        }
        context = {"metoda": "Mały Bilans", "liczba_okresow_w_pliku": len(dostępne_daty), "analizowany_okres": metrics_export, "notatki": " "}
        st.session_state.json_bilans = json.dumps(context, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()

