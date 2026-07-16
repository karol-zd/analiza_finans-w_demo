import pandas as pd
import re
import json
import numpy as np
from openai import OpenAI
from collections import Counter
import os
from dotenv import load_dotenv
from langfuse import openai


#OpenAi config
load_dotenv()

openai_client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])

def transform_rw(df):
    # Zmiana nazwy kolumny
    df = df.rename(columns={'Nazwa Pozycji': 'Longest String'})
    
    # Wyodrębnienie kolumn z kwotami i posortowanie ich według numeru okresu
    kwota_cols = [col for col in df.columns if col.startswith('Kwota ')]
    def extract_number(col_name):
        return int(col_name.split()[-1])
    kwota_cols_sorted = sorted(kwota_cols, key=extract_number)
    
    # Przebudowa danych z wykorzystaniem melt
    melted_df = pd.melt(
        df,
        id_vars=['Longest String'],
        value_vars=kwota_cols_sorted,
        var_name='period',
        value_name='Value'
    )
    
     # Poprawne odwołanie do kolumny 'period' zamiast 'variable'
    melted_df['miesiąc'] = melted_df['period'].str.extract('(\d+)').astype(int)
    melted_df['rok'] = 2025
    
    # Usunięcie tymczasowej kolumny 'period'
    final_df = melted_df.drop(columns=['period'])
    
     # Sort by month in ascending order
    final_df = final_df.sort_values('miesiąc', ascending=False)

    return final_df[['Longest String', 'Value', 'rok', 'miesiąc']]


def transform_large_bilans(df1):
    # Zmiana nazw kolumn i przygotowanie danych
    df = df1.rename(columns={'Nazwa pozycji': 'Longest String'})
    kwota_columns = [col for col in df.columns if col.startswith('Kwota ')]
    
    # Dodanie kolejności oryginalnej
    df['original_order'] = df.index
    
    # Roztopienie dataframe
    melted_df = pd.melt(
        df,
        id_vars=['Longest String', 'original_order'],
        value_vars=kwota_columns,
        var_name='period',
        value_name='Value'
    )
    
    # Ekstrakcja miesiąca i roku
    melted_df['miesiąc'] = melted_df['period'].str.extract(r'(\d+)$').astype(int)
    melted_df['rok'] = 2025
    
    # Sortowanie dla poprawnej kolejności
    melted_df = melted_df.sort_values(['miesiąc', 'original_order'])
    
    # Poprawiona logika generowania 'a/p' z resetem pomiędzy miesiącami
    ap_column = []
    current_month = None
    found_suma = False

    for idx, row in melted_df.iterrows():
        if row['miesiąc'] != current_month:
            current_month = row['miesiąc']
            found_suma = False  # Reset flagi dla nowego miesiąca
            
        if row['Longest String'] == "Suma" and not found_suma:
            ap_column.append("Aktywa")
            found_suma = True
        elif found_suma:
            ap_column.append("Pasywa")
        else:
            ap_column.append("Aktywa")
    
    melted_df['a/p'] = ap_column
    
    # Usuwanie pomocniczych kolumn
    return melted_df.drop(columns=['period', 'original_order'])

def mikro_bilans_conversion(df):
    df.columns = ['wiersz', 'Nazwa pozycji','Kwota 1','kwota2']
    df = df.iloc[:, 1:]  # usuń pierwszą kolumnę
    df = df.iloc[1:, :]  # usuń pierwszy wiersz
    df = df.drop('kwota2', axis=1)
    return df



def mały_bilans_conversion(df):
    df = df.iloc[1:, :]  # usuń pierwszy wiersz
    df1 = df.iloc[:, [ 1,2 ]]
    df2 = df.iloc[:, [ 5,6 ]]
    df1 = df1.dropna(subset=['AKTYWA'])
    df2 = df2.dropna(subset=['PASYWA'])
    df1.columns = ['Nazwa pozycji', 'Kwota 1']
    df2.columns = ['Nazwa pozycji', 'Kwota 1']
    df1 = df1.assign(Typ='AKTYWA')
    df2 = df2.assign(Typ='PASYWA')
    dfm = pd.concat([df1, df2])
    return dfm






##############################################################################
# Below is the core function that manipulates the DataFrame (bilans/rachunek)
##############################################################################


def dataframe_manipulation(df , page):

    #funkcje
    def set_headers_prompt(df):
        # Convert the first 10 rows of DataFrame to a dictionary
        data_dict = df.head(10).to_dict(orient="records")

        # Convert the dictionary to a readable string format
        df_preview = "\n".join([str(row) for row in data_dict])

        prompt = f"""
        Here you have a Python dictionary as a readable string:

        {df_preview}

        Search for one particular row. This row should have a value similar to "Nazwa pozycji". The exact wording can vary, so focus on the meaning (e.g., "nazwa Pozycji", "NAZWA POZYCJI", "typ pozycji", "pozycja"). When you find it, provide the index of this row as the output (remember that indexes start from 0).

        **Provide only the index as an integer. Do not add any additional text.**
        """
        return prompt

    def identify_columns_to_remove_prompt(df):
    # Convert the first 10 rows of the DataFrame to a dictionary
        data_dict = df.head(10).to_dict(orient="records")

        # Convert the dictionary to a readable string format
        df_preview = "\n".join([str(row) for row in data_dict])

        prompt = f"""
    Here is a preview of the DataFrame data as a Python dictionary:

    {df_preview}

    Identify the names of columns that contain older dates or things that mean: Difference compared to the last year etc, all that additional dates from the past stuff is deleted. Dates may be written in various formats, such as "za ubiegły rok", "2021", "2022", "kwota 21.12.2024", "różnica z tamtym rokiem" , "w porównaniu do tamtego roku" etc.

    and remember dont delete the newest date.

    Also, remember if there is anything that regards a date but doesnt have numeric strings in its name that stand for a year or a month for example 'W tym roku' or 'W tym miesiącu' - those columns are also ought to be removed

    **Return a comma-separated list of column names that should be removed due to older dates. Do not include any additional text. Ensure that column names do not contain newline characters or other special characters. Example format: kwota 21.12.2024, kwota 21.12.2023**
    """
        return prompt
    

    def prompt_float_column(df):
        # Convert the first 10 rows of the DataFrame to a dictionary
        data_dict = df.head(10).to_dict(orient="records")

        # Convert the dictionary to a readable string format
        df_preview = "\n".join([str(row) for row in data_dict])

        prompt = f"""
    Here is a preview of the DataFrame data as a Python dictionary:

    {df_preview}

    Find a column which has a date in the name of the column, date can be in any format, 12.2023, 24.12.2021 , 11-12-2025 , 01/11/2020

    **Return just a column name as a string object. Do not include any additional text.Example format: kwota 21.12.2024, kwota 21.12.2023**

    IF YOU DON'T SEE ANYTHING TO REMOVE, RETURN AN EMPTY STRING
        
    """
        return prompt
    def finding_float(df, openai_client):
        # Generate the prompt
        prompt_float = prompt_float_column(df)

        response_identify_columns = openai_client.chat.completions.create(
            model="gpt-4o-mini",   # Corrected model name
            temperature=0,
            messages=[
                {"role": "user", "content": prompt_float}
            ]
        )
        

        # Extract the float column name from the response
        float_column_name = response_identify_columns.choices[0].message.content.strip()
        print("float column:", float_column_name)
        
        # Validate the extracted column name
        if not float_column_name:
            raise ValueError("The OpenAI API returned an empty response for the float column name.")
        
        # Save it as a float_column variable
        afloat_column = float_column_name
        
        # Print the float column name
        print(f"Identified Float Column: {afloat_column}")
        
        return afloat_column
    def set_headers(df, openai_client):
        prompt_set_headers = set_headers_prompt(df)

        response_set_headers = openai_client.chat.completions.create(
            model="gpt-4o",  # Ensure this is the correct model name
            temperature=0,
            messages=[
                {"role": "user", "content": prompt_set_headers}
            ]
        )

        # Read the response content
        header_row_index_str = response_set_headers.choices[0].message.content.strip()
        print("Header Row Index Response:", header_row_index_str)  # Debug

        # Attempt to convert the response to an integer
        try:
            header_row_index = int(header_row_index_str)
        except ValueError:
            raise ValueError(f"Expected a row number, but received: '{header_row_index_str}'")

        # Set the identified row as column headers and remove previous rows including the header row
        df.columns = df.iloc[header_row_index]
        df = df.drop(range(0, header_row_index + 1))  # Remove all rows up to and including the header row
        df.reset_index(drop=True, inplace=True)

        # Sanitize column names by removing unwanted characters (e.g., newlines)
        df.columns = df.columns.str.replace(r'[\n\r]', ' ', regex=True).str.strip().str.replace(r'\s+', ' ', regex=True)

    

        return df

    def identify_columns_to_remove(df, openai_client):
        prompt_identify_columns = identify_columns_to_remove_prompt(df)

        response_identify_columns = openai_client.chat.completions.create(
            model="gpt-4o-mini",  # Ensure this is the correct model name
            temperature=0,
            messages=[
                {"role": "user", "content": prompt_identify_columns}
            ]
        )

        # Read the response content
        columns_to_remove_str = response_identify_columns.choices[0].message.content.strip()
        print("Columns to Remove Response:", columns_to_remove_str)  # Debug

        # Sanitize the AI response by removing newline and carriage return characters
        columns_to_remove_str = re.sub(r'[\n\r]', '', columns_to_remove_str)


        # Parse the comma-separated list
        columns_to_remove = [col.strip() for col in columns_to_remove_str.split(",") if col.strip()]

        # Validate that the columns exist in the DataFrame
        invalid_columns = [col for col in columns_to_remove if col not in df.columns]
        if invalid_columns:
            raise ValueError(f"The following columns were not found in the DataFrame: {invalid_columns}")

        return columns_to_remove

    def clean_dataframe(df):

        # Step 1: Set Headers
        df = set_headers(df, openai_client)

        # Step 2: Identify Columns to Remove
        columns_to_remove = identify_columns_to_remove(df, openai_client)

        # Step 3: Remove Identified Columns
        df = df.drop(columns=columns_to_remove)

        return df

    try:
        df = clean_dataframe(df)
        print("DataFrame has been successfully cleaned.")
    except Exception as e:
        print(f"An error occurred while cleaning the DataFrame: {e}")


    column_name = finding_float(df, openai_client)

    def convert_column_to_float(df, column_name):
 
        if column_name not in df.columns:
            raise ValueError(f"Column '{column_name}' does not exist in the DataFrame.")

        # Display data types before conversion (optional)
        print(f"Before conversion, data type of '{column_name}': {df[column_name].dtype}")

        # Convert the column to numeric (float), coercing errors to NaN
        df[column_name] = pd.to_numeric(df[column_name], errors='coerce')

        # Replace NaN values with 0.0
        df[column_name] = df[column_name].fillna(0.0)

        # Ensure the column is of float type
        df[column_name] = df[column_name].astype(float)

        # Display data types after conversion (optional)
        print(f"After conversion, data type of '{column_name}': {df[column_name].dtype}")

        return df
    df = convert_column_to_float(df, column_name)

    def create_longest_string_dict(df, float_column):

        # Check if the specified float column exists
        if float_column not in df.columns:
            raise ValueError(f"Column '{float_column}' does not exist in the DataFrame.")
        
        # Identify string columns (excluding the float column if it's of object type)
        string_columns = df.select_dtypes(include=['object', 'string']).columns.tolist()
        
        # If the float column is of object type (e.g., strings representing floats), exclude it from string_columns
        if float_column in string_columns:
            string_columns.remove(float_column)
        
        result = []

        # Iterate through each row in the DataFrame
        for index, row in df.iterrows():
            # Extract all string values from the identified string columns
            string_values = row[string_columns].dropna().tolist()
            
            # Find the longest string
            if string_values:
                longest_string = max(string_values, key=len)
            else:
                longest_string = None  # No strings in this row

            # Get the float value from the float column
            float_value = row[float_column]
            if pd.isna(float_value):
                float_value = 0.0  # Replace NaN with 0.0

            # Append to the result list if there's a longest string
            if longest_string is not None:
                result.append((longest_string, float_value))
            else:
                # Optionally handle rows without any string values
                # For example, you can skip or assign a default string
                pass  # Here, we're choosing to skip such rows

        return result

    result = create_longest_string_dict(df, column_name)

    def verify_and_correct_strings(result, expected_strings):
 
        # Ekstrakcja listy ciągów znaków z wyników
        result_strings = [item[0] for item in result]
        
        # Utworzenie liczników dla obu list
        expected_counter = Counter(expected_strings)
        result_counter = Counter(result_strings)
        
        # Porównanie liczników
        difference = result_counter - expected_counter
        
        if not difference:
            print("dane się zgadzają")
            # Tworzenie DataFrame
            df_final = pd.DataFrame(result, columns=['Longest String', 'Value'])
        else:
            print("Znaleziono niezgodności. Rozpoczynanie korekty danych...")
            
            # Unikalne błędne ciągi znaków
            mismatching_strings = list(difference.elements())
            mismatching_strings_unique = list(set(mismatching_strings))
            
            # Słownik do mapowania błędnych ciągów na poprawione
            corrections = {}
            
            for incorrect in mismatching_strings_unique:
                try:
                    # Przygotowanie promptu do OpenAI
                    prompt = f"Popraw poniższy ciąg znaków, usuwając dodatkowe spacje, myślniki i poprawiając wielkość liter, przykładowo aktywa trwale = Aktywa trwałe. NIE DODAWAJ DODATKOWEGO TEKSTU TYPU 'OTO POPRAWIONA WERSJA:'  '' , zwracasz sam poprawiony ciąg znaków, nic więcej: '{incorrect}'"
                    
                    # Wywołanie API OpenAI
                    response = openai_client.chat.completions.create(
                        model="gpt-4o-mini",  # Use a valid model name
                        messages=[
                            {"role": "system", "content": "You are a helpful assistant."},
                            {"role": "user", "content": prompt}
                        ],
                        max_tokens=160,
                        temperature=0.0
                    )
                    
                    # Ekstrakcja poprawionego ciągu
                    corrected = response.choices[0].message.content.strip()
                    
                    
                    corrections[incorrect] = corrected
                except Exception as e:
                    print(f"Błąd podczas korekty ciągu '{incorrect}': {e}")
                    corrections[incorrect] = incorrect  # Zachowanie oryginału w razie błędu
            
            # Aktualizacja wyników z poprawionymi ciągami
            corrected_result = []
            for string, value in result:
                if string in corrections:
                    corrected_string = corrections[string]
                    corrected_result.append((corrected_string, value))
                else:
                    corrected_result.append((string, value))
            
            print("trzeba było przetworzyc dane")
            # Tworzenie DataFrame z poprawionymi danymi
            df_final = pd.DataFrame(corrected_result, columns=['Longest String', 'Value'])
        
        return df_final
    
    # Definicja oczekiwanych ciągów znaków
    expected_strings_1 = [
        'Aktywa trwałe',
        'Wartości niematerialne i prawne',
        'Koszty zakończonych prac rozwojowych',
        'Wartość firmy',
        'Inne wartości niematerialne i prawne',
        'Zaliczki na wartości niematerialne i prawne',
        'Rzeczowe aktywa trwałe',
        'Środki trwałe',
        'grunty (w tym prawo użytkowania wieczystego gruntu)',
        'budynki, lokale, prawa do lokali i obiekty inżynierii lądowej i wodnej',
        'urządzenia techniczne i maszyny',
        'środki transportu',
        'inne środki trwałe',
        'Środki trwałe w budowie',
        'Zaliczki na środki trwałe w budowie',
        'Należności długoterminowe',
        'Od jednostek powiązanych',
        'Od pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale',
        'Od pozostałych jednostek',
        'Inwestycje długoterminowe',
        'Nieruchomości',
        'Wartości niematerialne i prawne',
        'Długoterminowe aktywa finansowe',
        'w jednostkach powiązanych',
        'udziały lub akcje',
        'inne papiery wartościowe',
        'udzielone pożyczki',
        'inne długoterminowe aktywa finansowe',
        'w pozostałych jednostkach, w których jednostka posiada zaangażowanie w kapitale',
        'udziały lub akcje',
        'inne papiery wartościowe',
        'udzielone pożyczki',
        'inne długoterminowe aktywa finansowe',
        'w pozostałych jednostkach',
        'udziały lub akcje',
        'inne papiery wartościowe',
        'udzielone pożyczki',
        'inne długoterminowe aktywa finansowe',
        'Inne inwestycje długoterminowe',
        'Długoterminowe rozliczenia międzyokresowe',
        'Aktywa z tytułu odroczonego podatku dochodowego',
        'Inne rozliczenia międzyokresowe',
        'Aktywa obrotowe',
        'Zapasy',
        'Materiały',
        'Półprodukty i produkty w toku',
        'Produkty gotowe',
        'Towary',
        'Zaliczki na dostawy i usługi',
        'Należności krótkoterminowe',
        'Należności od jednostek powiązanych',
        'z tytułu dostaw i usług, o okresie spłaty:',
        'do 12 miesięcy',
        'powyżej 12 miesięcy',
        'inne',
        'Należności od pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale',
        'z tytułu dostaw i usług, o okresie spłaty:',
        'do 12 miesięcy',
        'powyżej 12 miesięcy',
        'inne',
        'Należności od pozostałych jednostek',
        'z tytułu dostaw i usług, o okresie spłaty:',
        'do 12 miesięcy',
        'powyżej 12 miesięcy',
        'z tytułu podatków, dotacji, ceł, ubezpieczeń społecznych i zdrowotnych oraz innych tytułów publicznoprawnych',
        'inne',
        'dochodzone na drodze sądowej',
        'Inwestycje krótkoterminowe',
        'Krótkoterminowe aktywa finansowe',
        'w jednostkach powiązanych',
        'udziały lub akcje',
        'inne papiery wartościowe',
        'udzielone pożyczki',
        'inne krótkoterminowe aktywa finansowe',
        'w pozostałych jednostkach',
        'udziały lub akcje',
        'inne papiery wartościowe',
        'udzielone pożyczki',
        'inne krótkoterminowe aktywa finansowe',
        'środki pieniężne i inne aktywa pieniężne',
        'środki pieniężne w kasie i na rachunkach',
        'inne środki pieniężne',
        'inne aktywa pieniężne',
        'Inne inwestycje krótkoterminowe',
        'Krótkoterminowe rozliczenia międzyokresowe',
        'Należne wpłaty na kapitał (fundusz) podstawowy',
        'Udziały (akcje) własne',
        'Suma',
        'PASYWA',
        'Nazwa pozycji',
        'Kapitał (fundusz) własny',
        'Kapitał (fundusz) podstawowy',
        'Kapitał (fundusz) zapasowy, w tym:',
        'nadwyżka wartości sprzedaży (wartości emisyjnej) nad wartością nominalną udziałów (akcji)',
        'Kapitał (fundusz) z aktualizacji wyceny, w tym:',
        'z tytułu aktualizacji wartości godziwej',
        'Pozostałe kapitały (fundusze) rezerwowe, w tym:',
        'tworzone zgodnie z umową (statutem) spółki',
        'na udziały (akcje) własne',
        'Zysk (strata) z lat ubiegłych',
        'Zysk (strata) netto',
        'Odpisy z zysku netto w ciągu roku obrotowego (wielkość ujemna)',
        'Zobowiązania i rezerwy na zobowiązania',
        'Rezerwy na zobowiązania',
        'Rezerwa z tytułu odroczonego podatku dochodowego',
        'Rezerwa na świadczenia emerytalne i podobne',
        'długoterminowa',
        'krótkoterminowa',
        'Pozostałe rezerwy',
        'długoterminowe',
        'krótkoterminowe',
        'Zobowiązania długoterminowe',
        'Wobec jednostek powiązanych',
        'Wobec pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale',
        'Wobec pozostałych jednostek',
        'kredyty i pożyczki',
        'z tytułu emisji dłużnych papierów wartościowych',
        'inne zobowiązania finansowe',
        'zobowiązania wekslowe',
        'inne',
        'Zobowiązania krótkoterminowe',
        'Zobowiązania wobec jednostek powiązanych',
        'z tytułu dostaw i usług, o okresie wymagalności:',
        'do 12 miesięcy',
        'powyżej 12 miesięcy',
        'inne',
        'Zobowiązania wobec pozostałych jednostek, w których jednostka posiada zaangażowanie w kapitale',
        'z tytułu dostaw i usług, w okresie wymagalności:',
        'do 12 miesięcy',
        'powyżej 12 miesięcy',
        'inne',
        'Zobowiązania wobec pozostałych jednostek',
        'kredyty i pożyczki',
        'z tytułu emisji dłużnych papierów wartościowych',
        'inne zobowiązania finansowe',
        'z tytułu dostaw i usług, o okresie wymagalności:',
        'do 12 miesięcy',
        'powyżej 12 miesięcy',
        'zaliczki otrzymane na dostawy i usługi',
        'zobowiązania wekslowe',
        'z tytułu podatków, ceł, ubezpieczeń społecznych i zdrowotnych oraz innych tytułów publicznoprawnych',
        'z tytułu wynagrodzeń',
        'inne',
        'Fundusze specjalne',
        'Rozliczenia międzyokresowe',
        'Ujemna wartość firmy',
        'Inne rozliczenia międzyokresowe',
        'długoterminowe',
        'krótkoterminowe',
        'Suma',
    ]

    expected_strings_2 = [
        'Przychody netto ze sprzedaży i zrównane z nimi, w tym:',  
        'od jednostek powiązanych',  
        'Przychody netto ze sprzedaży produktów',  
        'Zmiana stanu produktów (zwiększenie - wartość dodatnia, zmniejszenie - wartość ujemna)',  
        'Koszt wytworzenia produktów na własne potrzeby jednostki',  
        'Przychody netto ze sprzedaży towarów i materiałów',  
        'Koszty działalności operacyjnej',  
        'Amortyzacja',  
        'Zużycie materiałów i energii',  
        'Usługi obce',  
        'Podatki i opłaty, w tym:',  
        'podatek akcyzowy',  
        'Wynagrodzenia',  
        'Ubezpieczenia społeczne i inne świadczenia w tym:',  
        'emerytalne',  
        'Pozostałe koszty rodzajowe',  
        'Wartość sprzedanych towarów i materiałów',  
        'Zysk (strata) ze sprzedaży (A-B)',  
        'Pozostałe przychody operacyjne',  
        'Zysk z tytułu rozchodu niefinansowych aktywów trwałych',  
        'Dotacje',  
        'Aktualizacja wartości aktywów niefinansowych',  
        'Inne przychody operacyjne',  
        'Pozostałe koszty operacyjne',  
        'Strata z tytułu rozchodu niefinansowych aktywów trwałych',  
        'Aktualizacja wartości aktywów niefinansowych',  
        'Inne koszty operacyjne',  
        'Zysk (strata) z działalności operacyjnej (C+D-E)',  
        'Przychody finansowe',  
        'Dywidendy i udziały w zyskach, w tym:',  
        'od jednostek powiązanych, w tym:',  
        'w których jednostka posiada zaangażowanie w kapitale',  
        'od jednostek pozostałych, w tym:',  
        'w których jednostka posiada zaangażowanie w kapitale',  
        'Odsetki, w tym:',  
        'od jednostek powiązanych',  
        'Zysk z tytułu rozchodu aktywów finansowych, w tym:',  
        'w jednostkach powiązanych',  
        'Aktualizacja wartości aktywów finansowych',  
        'Inne',  
        'Koszty finansowe',  
        'Odsetki, w tym:',  
        'dla jednostek powiązanych',  
        'Strata z tytułu rozchodu aktywów finansowych, w tym:',  
        'w jednostkach powiązanych',  
        'Aktualizacja wartości aktywów finansowych',  
        'Inne',  
        'Zysk (strata) brutto (F+G-H)',  
        'Podatek dochodowy',  
        'Pozostałe obowiązkowe zmniejszenia zysku (zwiększenia straty)',  
        'Zysk (strata) netto (I-J-K)'
    ]

    # Wybór odpowiednich oczekiwanych ciągów na podstawie aktualnej zakładki
    if page == "Wczytanie danych z bilansu":
        expected_strings = expected_strings_1
    elif page == "Wczytanie danych z rachunku wyników":
        expected_strings = expected_strings_2
    else:
        raise ValueError(f"Nieznana zakładka: {page}")



    final_df = verify_and_correct_strings(result, expected_strings)

    def ustawianie_roku_miesiąca(df_dates, column_name):
        # Przygotowanie promptu do OpenAI
        prompt = (
        f"Wyciągnij z nazwy tej kolumny {column_name} rok i miesiąc, "
        f"koniecznie w formacie JSON. Twój output to poprawny JSON, przykładowo: "
        f"{{\"rok\": \"2021\", \"miesiąc\": \"12\"}}. "
        f"Użyj dokładnie takiego formatu z cudzysłowami (\" \") dla kluczy i wartości. "
        f"Dla miesięcy jednocyfrowych nie dodawaj zera, zapisuj je '1', '2' itp."
    )


        # Wywołanie API OpenAI
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",  # Use a valid model name
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=160,
            temperature=0.0
        )

        # Logowanie odpowiedzi z API
        raw_response = response.choices[0].message.content.strip()
        print("Odpowiedź z API:", raw_response)  # Dodano logowanie

        # Parsowanie odpowiedzi
        try:
            date_dictionary = json.loads(raw_response)
        except json.JSONDecodeError as e:
            raise ValueError(f"Nie udało się sparsować odpowiedzi API do formatu JSON: {e}. Otrzymano: {raw_response}")

        # Dodanie nowych kolumn do DataFrame
        rok = date_dictionary.get('rok')
        miesiac = date_dictionary.get('miesiąc')

        if rok is None or miesiac is None:
            raise ValueError("Brak wymaganych kluczy 'rok' lub 'miesiąc' w odpowiedzi API.")

        df_dates['rok'] = rok
        df_dates['miesiąc'] = miesiac

        return df_dates

    df_dates = ustawianie_roku_miesiąca(final_df, column_name)

    # Add 'a/p' column and fill with default value
    if page == "Wczytanie danych z bilansu":
        ap_column = []
        found_suma = False

        for value in df_dates["Longest String"]:
            if value == "Suma" and not found_suma:
                ap_column.append("Aktywa")
                found_suma = True
            elif found_suma:
                ap_column.append("Pasywa")
            else:
                ap_column.append("Aktywa")

        df_dates['a/p'] = ap_column

    df = df_dates

    return df
# Mikro i Mały bilans i pozostałe Rzis aktualne rozwiązanie:
def process_balance_sheet(uploaded_file):
        # 1. Wczytanie pliku
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
        
        df.columns = df.columns.str.strip()
        
        # === POPRAWKA NA SCALONE KOMÓRKI / PRZESUNIĘTE DATY ===
        # Pobieramy pierwszy wiersz, w którym znajdują się faktyczne daty
        first_row = df.iloc[0]
        new_columns = list(df.columns)
        
        # Podmieniamy nazwy kolumn od indeksu 2 (tam zaczynają się daty) na wartości z pierwszego wiersza
        for i in range(2, len(df.columns)):
            val = first_row.iloc[i]
            if pd.notna(val) and str(val).strip() != '':
                new_columns[i] = str(val).strip()
                
        df.columns = new_columns
        # Usuwamy pierwszy wiersz, bo zawierał tylko daty nagłówkowe
        df = df.iloc[1:].reset_index(drop=True)
        # ======================================================
        
        # Dynamiczne odnalezienie kolumn z datami sprawozdawczymi
        technical_cols = ['Wiersz', 'Wyszczególnienie']
        # Teraz daty są już poprawnymi nazwami kolumn (np. '2026-07-01', '2026-06-01')
        date_cols = [col for col in df.columns if col not in technical_cols and not str(col).startswith('Unnamed')]
        
        # Przefiltrowanie wierszy i czyszczenie kolumny 'Wyszczególnienie'
        df = df[df['Wyszczególnienie'].notna()]
        df['Wyszczególnienie'] = df['Wyszczególnienie'].str.strip()
        df = df[df['Wyszczególnienie'].str.upper() != 'AKTYWA']
        df = df[df['Wyszczególnienie'].str.upper() != 'PASYWA']
        
        # Przekształcenie tabeli (unpivot / melt)
        melted_df = df.melt(
            id_vars=['Wyszczególnienie'], 
            value_vars=date_cols, 
            var_name='Date_Raw', 
            value_name='Value'
        )
        
        melted_df = melted_df.rename(columns={'Wyszczególnienie': 'Longest String'})
        
        # Elastyczna konwersja różnych formatów dat
        def parse_year_month(date_str):
            date_str = str(date_str).strip()
            dot_format = re.match(r'(\d{1,2})\.(\d{1,2})\.(\d{4})', date_str)
            if dot_format:
                return int(dot_format.group(3)), int(dot_format.group(2))
            
            try:
                parsed_date = pd.to_datetime(date_str)
                return parsed_date.year, parsed_date.month
            except:
                return None, None

        years_months = melted_df['Date_Raw'].apply(parse_year_month)
        melted_df['rok'] = [ym[0] for ym in years_months]
        melted_df['miesiąc'] = [ym[1] for ym in years_months]
        
        melted_df = melted_df.drop(columns=['Date_Raw'])
        final_df = melted_df[['Longest String', 'Value', 'rok', 'miesiąc']]
        
        return final_df


