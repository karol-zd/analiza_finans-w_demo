import streamlit as st
import os
from dotenv import load_dotenv
from openai import OpenAI
import requests
from supabase import create_client, Client
import os
from datetime import datetime, date
import stripe


st.set_page_config(layout="wide",initial_sidebar_state="expanded")
st.logo("logo_klb.png")
# 2. Delikatny CSS ukrywający śmieci (ale nie psujący sidebara)
# 2. Zaawansowany CSS: Tło, ukrywanie śmieci i stylizacja przycisków/kontenerów
# 2. Zaawansowany CSS: Ciemny motyw z czerwonym, winietowym gradientem
# 2. Zaawansowany CSS: Tło z dolnym gradientem i białe czcionki
# 2. Zaawansowany CSS: Naprawiony tytuł i zablokowany sidebar
custom_css = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@48,700,0,0');
    /* Ukrywanie domyślnych elementów Streamlita */
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .block-container { padding-top: 3rem; padding-bottom: 2rem; }

    /* Magia Tła: Liniowy gradient wychodzący od dołu na całą szerokość */
    .stApp {
        background: linear-gradient(to top, #4a0b1b 0%, #0e1117 45%, #0e1117 100%) !important;
        background-attachment: fixed !important;
        color: #ffffff;
    }

    /* Wymuszenie jasnych kolorów dla tekstów domyślnych Streamlita */
    .stMarkdown p, .stMarkdown li {
        color: #cbd5e1 !important;
    }

    /* TWARDY ZAPIS DLA TYTUŁU - Streamlit tego nie nadpisze */
    .hero-title {
        text-align: center;
        color: #ffffff !important;
        font-size: 3.5rem;
        margin-bottom: 0;
    }
    .hero-title-highlight {
        color: #e11d48 !important;
    }

    .text-white-hard {
        color: #ffffff !important;
    }
    .text-red-hard {
        color: #e11d48 !important;
    }

    /* Ostylowanie kontenerów (kafelków) */
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: rgba(26, 28, 35, 0.7) !important;
        border-radius: 12px !important;
        box-shadow: 0 8px 16px rgba(0,0,0,0.4) !important;
        border: 1px solid rgba(225, 29, 72, 0.2) !important;
        backdrop-filter: blur(10px);
    }

    /* Stylizacja głównego przycisku na czerwień z efektem poświaty (glow) */
    button[kind="primary"] {
        font-weight: bold;
        height: 3.5rem;
        font-size: 1.1rem;
        background-color: #e11d48 !important; 
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        box-shadow: 0 0 15px rgba(225, 29, 72, 0.3) !important;
        transition: all 0.3s ease;
    }
    button[kind="primary"]:hover {
        background-color: #be123c !important;
        box-shadow: 0 0 25px rgba(225, 29, 72, 0.6) !important;
    }
</style>
"""
st.markdown(custom_css, unsafe_allow_html=True)


load_dotenv()

url: str = os.getenv("SUPABASE_URL")
key: str = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(url, key)
stripe_key: str = os.getenv("STRIPE_API_KEY")

stripe.api_key = stripe_key

if not st.user.get("is_logged_in"):
    # Używamy HTML do wyśrodkowania głównego tytułu, co wygląda o wiele lepiej w tym układzie
    st.markdown(
    """
    <div style="text-align: center; font-size: 3.5rem; font-weight: bold; margin-bottom: 1rem;">
        <span class="material-symbols-rounded text-white-hard" style="vertical-align: middle; font-size: 3.5rem; margin-right: 10px;">insights</span>
        <span class="text-white-hard" style="vertical-align: middle;">Analiza Finansów</span> 
        <span class="text-red-hard" style="vertical-align: middle;">Dzięki AI</span>
    </div>
    """, 
    unsafe_allow_html=True
    )
    st.markdown("<p style='text-align: center; font-size: 1.2rem; color: #555; margin-bottom: 2rem;'>Zyskaj pełną kontrolę nad swoim budżetem. Zaloguj się, aby uzyskać dostęp do spersonalizowanych raportów i inteligentnych rekomendacji.</p>", unsafe_allow_html=True)
    
    # Wyśrodkowany kontener logowania za pomocą pustych kolumn bocznych 
    # (Zapobiega to rozciągnięciu przycisku na 2 metry szerokości na monitorach)
    col_spacer_left, col_login, col_spacer_right = st.columns([1, 2, 1])
    
    with col_login:
        with st.container(border=True):
            st.markdown("<h3 style='text-align: center;'>Rozpocznij w kilka sekund</h3>", unsafe_allow_html=True)
            st.markdown("<p style='text-align: center; color: #666;'>Nie musisz wymyślać hasła. Użyj konta Google.</p>", unsafe_allow_html=True)
            st.write("<br>", unsafe_allow_html=True)
            
            if st.button("Kontynuuj z Google", type="primary", use_container_width=True):
                st.login("google")
                
            st.markdown("<p style='text-align: center; font-size: 0.8rem; color: #999; margin-top: 1rem;'>Logując się, akceptujesz Regulamin i Politykę Prywatności.</p>", unsafe_allow_html=True)
            
    st.write("<br><br>", unsafe_allow_html=True)
    
    # SEKCJA MARKETINGOWA: 3 kafelki na dole, rozciągnięte na pełną szerokość
    # SEKCJA MARKETINGOWA: 3 kafelki na dole
    # SEKCJA MARKETINGOWA: 3 kafelki na dole
    feat_1, feat_2, feat_3 = st.columns(3, gap="large")
    
    with feat_1:
        with st.container(border=True):
            st.markdown("#### :material/bolt: Analiza w 5 minut")
            st.write("Skończ z ręcznym przepisywaniem danych. AI błyskawicznie przeanalizuje Twój bilans i dostarczy gotowe wnioski o kondycji firmy.")
            
    with feat_2:
        with st.container(border=True):
            st.markdown("#### :material/query_stats: Optymalizacja Cashflow")
            st.write("Popraw płynność dzięki poradom z raportów AI. Analizuj trendy na wykresach, by precyzyjnie planować wydatki i nadwyżki.")
            
    with feat_3:
        with st.container(border=True):
            st.markdown("#### :material/gpp_maybe: Wczesne Ostrzeganie")
            st.write("Wyłapuj anomalie i zagrożenia, zanim staną się problemem. System automatycznie monitoruje kluczowe wskaźniki Twojego biznesu.")
            
    st.stop()


is_logged_in = st.user.get("is_logged_in")

def is_valid_image(url):
    try:
        response = requests.get(url, timeout=3)
        return response.status_code == 200 and 'image' in response.headers['Content-Type']
    except:
        return False

if is_logged_in == True and st.user.get("email_verified"):
    user_picture = st.user.picture
    fallback_image = "kb_logo_tsp.png" 

    
    avatar = user_picture if is_valid_image(user_picture) else fallback_image

    st.sidebar.write("")
    st.sidebar.write("")
    st.sidebar.write("")
    st.sidebar.write("")
    st.sidebar.write("")
    st.sidebar.divider()

    with st.sidebar:
        
        # Kontener dla profilu użytkownika
        with st.container(border=True):
            col_img, col_txt = st.columns([1, 3], vertical_alignment="center")
            
            with col_img:
                st.image(avatar, width=40)
                
            with col_txt:
                # Używamy Markdown, aby pionowa kreska i nazwa były w jednej linii bez marginesów nagłówka
                st.markdown(f"**| {st.user.name}**")

        if st.button("Wyloguj się", icon=":material/logout:", use_container_width=True):
            st.logout()
        

    emails_list = [
        "zdankowski.karol@gmail.com",
        'mpretki@fairpackaging.pl',
        'j.kalus@kancelaria-klb.pl',
        'a.wszolek@kancelaria-klb.pl',
        'rafal.rakoczy@youngmedia.pl',
    ]

    dummy_email = st.user.get("email")
    response = supabase.table("users").select("email_google").eq("email_google", dummy_email).execute()
    subscription = 0

    # Słownik z Twoimi produktami
    PRICES = {
        "trial": {"id": "price_1TOlpWH3d0Ij1tcSv8kuEKDS", "mode": "payment"},
        "basic": {"id": "price_1TOuWXH3d0Ij1tcSwfsj2q1k", "mode": "subscription"},
        "premium": {"id": "price_1TOuXKH3d0Ij1tcSoK92DhMZ", "mode": "subscription"}
    }
    # Sprawdzamy parametry w adresie URL
    params = st.query_params

    if "payment" in params:
        if params["payment"] == "success":
            st.success("🎉 Płatność zakończona sukcesem! Twój dostęp został odblokowany.")
            st.balloons() # Mały efekt wow od Streamlita
            # Czyścimy URL, żeby odświeżenie strony nie wywołało balonów ponownie
            st.query_params.clear()
            
        elif params["payment"] == "cancel":
            st.warning("Płatność została anulowana. Nic nie pobraliśmy z Twojego konta.")
            st.query_params.clear()

    def create_checkout_session(email, price_key, uuid=None):
        price_info = PRICES[price_key]
        try:
            # Wybieramy metody płatności: BLIK/P24 tylko dla płatności jednorazowych (payment)
            if price_info["mode"] == "subscription":
                methods = ['card']
            else:
                methods = ['card', 'blik', 'p24']

            session = stripe.checkout.Session.create(
                payment_method_types=methods, # Teraz argument występuje tylko raz
                line_items=[{
                    'price': price_info["id"], 
                    'quantity': 1
                }],
                mode=price_info["mode"], 
                customer_email=email,
                client_reference_id=uuid if uuid else "NEW_USER",
                tax_id_collection={"enabled": True},
                billing_address_collection="required",
                metadata={"price_id": price_info["id"]}, 
                success_url="https://finance-analyzer-cfo-klb-iptxw.ondigitalocean.app/?payment=success",
                cancel_url="https://finance-analyzer-cfo-klb-iptxw.ondigitalocean.app/?payment=cancel",
            )
            return session.url
        except Exception as e:
            st.error(f"Błąd Stripe: {e}")
            return None
        
    if dummy_email:
        subscription = supabase.table("users").select("subscription_until").eq("email_google", dummy_email).execute()

        try:
            # 1. Wyciągamy stringa z listy i słownika
            raw_date = subscription.data[0]['subscription_until']
            
        except:
            date_obj = datetime(2000, 1, 1) 
            raw_date = "2000-01-01T00:00:00"
            st.info("Nie znaleziono aktywnej subskrypcji. Wybierz plan poniżej, aby uzyskać dostęp.")
            
        # 2. Zamieniamy string na obiekt daty (Python sam ogarnie format ISO)
        date_obj = datetime.fromisoformat(raw_date)

        # 3. Formatujemy na ładny polski zapis (Dzień.Miesiąc.Rok)
        formatted_date = date_obj.strftime("%d.%m.%Y")

    # Pobieramy user_id oraz flagę biura rachunkowego
    response = supabase.table("users").select("user_id, biuro_rachunkowe").eq("email_google", dummy_email).execute()

    if dummy_email and (len(response.data) == 0 or date_obj.date() < date.today()):
        # Czy użytkownik istnieje w bazie, czy jest nowy?
        current_uuid = response.data[0]["user_id"] if response.data else None

        # Szeroki, centralny nagłówek SaaS
        st.markdown("<h1 style='text-align: center;'>Wybierz plan idealny dla Ciebie 🚀</h1>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; font-size: 18px; color: gray;'>Odblokuj pełną moc sztucznej inteligencji w analizie finansowej i podejmuj lepsze decyzje.</p>", unsafe_allow_html=True)
        st.write("<br><br>", unsafe_allow_html=True)

        # 4 Kolumny na cennik
        col1, col2, col3, col4 = st.columns(4, gap="medium")

        with col1:
            with st.container(border=True):
                st.markdown("### 🌱 Starter")
                st.markdown("<h2 style='margin-bottom: 0;'>30 PLN</h2>", unsafe_allow_html=True)
                st.markdown("<p style='color: gray; font-size: 14px;'>dostęp na 3 dni</p>", unsafe_allow_html=True)
                st.markdown("<ul><li>Pełny wgląd w system</li><li>1 firma do analizy</li><li>Raporty RZiS</li></ul>", unsafe_allow_html=True)
                url = create_checkout_session(dummy_email, "trial", current_uuid)
                if url: st.link_button("Wypróbuj teraz", url, use_container_width=True)

        with col2:
            with st.container(border=True):
                st.markdown("### 📊 Basic Plan")
                st.markdown("<h2 style='margin-bottom: 0;'>60 PLN</h2>", unsafe_allow_html=True)
                st.markdown("<p style='color: gray; font-size: 14px;'>miesięcznie</p>", unsafe_allow_html=True)
                st.markdown("<ul><li>Nielimitowane raporty</li><li>1 firma do analizy</li><li>Wsparcie mailowe</li></ul>", unsafe_allow_html=True)
                url = create_checkout_session(dummy_email, "basic", current_uuid)
                if url: st.link_button("Wybieram Basic", url, type="primary", use_container_width=True)

        with col3:
            with st.container(border=True):
                st.markdown("### 🏢 Premium Plan")
                st.markdown("<h2 style='margin-bottom: 0;'>90 PLN</h2>", unsafe_allow_html=True)
                st.markdown("<p style='color: gray; font-size: 14px;'>miesięcznie</p>", unsafe_allow_html=True)
                st.markdown("<ul><li><b>Panel Biura Rachunkowego</b></li><li>Możliwość analizy 10 firm</li><li>Priorytetowe wsparcie</li></ul>", unsafe_allow_html=True)
                url = create_checkout_session(dummy_email, "premium", current_uuid)
                if url: st.link_button("Wybieram Premium", url, type="primary", use_container_width=True)

        with col4:
            with st.container(border=True):
                st.markdown("### 💼 Enterprise")
                st.markdown("<h2 style='margin-bottom: 0;'>Wycena</h2>", unsafe_allow_html=True)
                st.markdown("<p style='color: gray; font-size: 14px;'>indywidualna</p>", unsafe_allow_html=True)
                st.markdown("<ul><li>Wszystko co w Premium</li><li>Możliwość dodania ponad 10 firm</li></ul>", unsafe_allow_html=True)
                st.link_button("Kontakt z działem", "mailto:a.wszolek@kancelaria-klb.pl", use_container_width=True)

        st.stop()

    if is_logged_in == True and st.user.get("email_verified") and dummy_email and len(response.data) == 0:

        #OpenAi config
        load_dotenv()

        openai_client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])



    if response.data:
        current_uuid = response.data[0]["user_id"]
        # get() używamy bezpiecznie, w razie gdyby kolumna miała null
        is_biuro = response.data[0].get("biuro_rachunkowe", False)

    if is_biuro:
        st.markdown("#### 🏢 Panel Biura Rachunkowego")
        if dummy_email and date_obj.date() >= date.today():
            st.info(f"Subskrypcja aktywna do: {formatted_date}")

        st.write("Wybierz klienta, na którym chcesz teraz pracować.")
        
        # Pobierasz z bazy TYLKO RAZ
        companies_res = supabase.table("companies").select("company_id, company_name").eq("owner_user_id", current_uuid).execute()
        
        comp_dict = {c['company_name']: c['company_id'] for c in companies_res.data}
        
        selected_name = st.selectbox("Wybierz firmę:", options=list(comp_dict.keys()))
        
        # Zapisujesz wybór do globalnej pamięci Streamlit
        st.session_state.active_company_id = comp_dict[selected_name]
        st.session_state.active_company_name = selected_name
        st.session_state.is_biuro = is_biuro
        
        st.success(f"Aktywna firma to teraz: **{selected_name}**. Możesz przejść do zakładek z analizami z menu po lewej.")

    else:
        # Zwykły user
        st.session_state.active_company_id = current_uuid

        # Nagłówek - czysty i konkretny
        st.title(":material/account_balance: Analiza Finansowa")

        st.write("Skorzystaj z menu bocznego, aby przejść przez kolejne etapy analizy.")
        st.divider()
        col1, col2 = st.columns(2)
        with col1:
            with st.container(border=True):
                
                st.write(":material/upload_file: **1. Bilans** – wczytaj dane aktywów i pasywów.")
                st.write(":material/upload_file: **2. RZiS** – wczytaj rachunek wyników.") 

                st.write(":material/analytics: **3. Analiza Bilansu** – struktura i dynamika.")
                st.write(":material/monitoring: **4. Analiza RZiS** – rentowność i koszty.")

                st.write(":material/smart_toy: **5. Raport AI** – automatyczna interpretacja.")
                st.write(":material/person_search: **6. Ekspert** – konsultacja wyników.")
                st.write(":material/bug_report: **7. Pomoc** – zgłaszanie problemów.")

        with col2:
            with st.container(border=True):
            # Przycisk wzorów - wyśrodkowany, ale bez zbędnych ozdobników

                st.markdown("##### :material/check_circle: Status Systemu")
                st.caption("Wszystkie moduły analizy AI są gotowe do pracy.")
            
                if dummy_email and date_obj.date() >= date.today():
                    st.info(f"Subskrypcja aktywna do: {formatted_date}", icon=":material/calendar_today:")

                # Dodatkowa sekcja "Statusu"

                st.write("") # Mały odstęp
                st.write("") # Mały odstęp
                
                st.text("Aplikacja działa najlepiej z dedykowanymi plikami Excel.")
                st.link_button(
                    "Pobierz rekomendowane wzory plików", 
                    url="https://drive.google.com/drive/folders/18LfngzIp5RM0tyzYUseywKhhTKvvN1fN?usp=sharing", 
                    use_container_width=True,
                    type="primary",
                    icon=":material/description:"
                )
        # Czysta stopka na dole strony
        st.write("")
        st.divider()
        
        footer_left, footer_right = st.columns([2, 1])
        with footer_left:
            st.caption(":material/info: Rekomendujemy pliki w formacie Excel (.xlsx) dla zachowania pełnej struktury danych.")
        with footer_right:
            st.markdown(
                """
                <div style="text-align: right; color: gray; font-size: 0.8rem; line-height: 1.2;">
                CFO Management KLB sp. z o.o.<br>
                Wersja 0.8 Beta
                </div>
                """, 
                unsafe_allow_html=True
            )