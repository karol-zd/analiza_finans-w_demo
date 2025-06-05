import streamlit as st

st.logo("logo_klb.png")


def main():

    
    st.title("Masz pytania? Daj nam znać 👩‍💼")

    st.info("Żadna aplikacja nie zastąpi porady od eksperta")


    st.write('')
    st.write('')
    st.write('')


    c1,c2 = st.columns([1,4])
    with c1:
        st.image('IMG_2611 _121224.jpg')
    with c2:
        st.markdown(
            """
            W razie pytań i porad proszę pisać na adres a.wszolek@kancelaria-klb.pl
            
            """
        )
        st.write('')
        st.write('')
            
        st.markdown('Jeżeli potrzebujesz bardziej szczegółowej analizy, kliknij w link do calendly: https://calendly.com/a-wszolek-kancelaria-klb/30min , aby umówić rozmowę z naszym ekspertem od finansów.')

        st.write('')
        st.write('')

        st.markdown('Jeśli chcesz wejść na naszą stronę, kliknij tu : https://kancelaria-klb.pl/cfo/')
            

           

    st.write('')
    st.write('')
    




    st.markdown(
        """
        ---
        **Autor:** *CFO Management KLB sp. z o.o.*  
        **Wersja Beta:** 0.8
        """
    )


if __name__ == "__main__":
    main()
