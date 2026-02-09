import pandas as pd
from faker import Faker
import random
from datetime import datetime, timedelta

fake = Faker('pl_PL')

# --- KONFIGURACJA ---
NUM_KLIENCI = 100
NUM_PRACOWNICY = 20
NUM_PRODUKTY = 50
NUM_SPRZEDAZ = 500
NUM_SKLEPY = 10

# --- 1. WYMIARY PROSTE (SŁOWNIKI) ---
regiony = pd.DataFrame([
    {'id': i, 'nazwa': r, 'kierownik_regionalny': fake.name()}
    for i, r in enumerate(['Północ', 'Południe', 'Wschód', 'Zachód', 'Centralny'], 1)
])

kategoria = pd.DataFrame([
    {'id': 1, 'nazwa': 'Elektronika', 'opis': 'Sprzęt RTV i AGD'},
    {'id': 2, 'nazwa': 'Dom', 'opis': 'Artykuły domowe i meble'}
])

rodzaj = pd.DataFrame([
    {'id': 1, 'nazwa': 'Smartfony', 'opis': 'Telefony komórkowe', 'kategoria_id': 1},
    {'id': 2, 'nazwa': 'Laptopy', 'opis': 'Komputery przenośne', 'kategoria_id': 1},
    {'id': 3, 'nazwa': 'Meble', 'opis': 'Wyposażenie wnętrz', 'kategoria_id': 2}
])

stanowisko = pd.DataFrame([
    {'id': 1, 'nazwa': 'Sprzedawca', 'opis': 'Bezpośrednia obsługa klienta'},
    {'id': 2, 'nazwa': 'Kierownik', 'opis': 'Zarządzanie punktem sprzedaży'}
])

adres = pd.DataFrame([{
    'id': i, 'ulica': fake.street_name(), 'numer_domu': fake.building_number(),
    'miasto': fake.city(), 'kod_pocztowy': fake.postcode()
} for i in range(1, 201)])


# --- 2. WYMIAR CZASU ---
def gen_kalendarz(start_date, days):
    data_list = []
    for i in range(1, days + 1):
        dt = start_date + timedelta(days=i - 1)
        data_list.append({
            'uniqueid': i, 'data': dt.strftime('%Y-%m-%d'),
            'miesiac': dt.month, 'kwartal': (dt.month - 1) // 3 + 1,
            'rok': dt.year, 'dzien': dt.day
        })
    return pd.DataFrame(data_list)


data_tabela = gen_kalendarz(datetime(2023, 1, 1), 730)

# --- 3. LUDZIE I MIEJSCA (POPRAWIONE) ---
polskie_miasta = ["Rzeszów", "Kraków", "Warszawa", "Wrocław", "Poznań", "Gdańsk", "Lublin", "Katowice", "Łódź", "Szczecin"]

klient = pd.DataFrame([{
    'id': i, 'imie': fake.first_name(), 'nazwisko': fake.last_name(),
    'adres_id': random.randint(1, 100), 'nr_telefonu': fake.numerify('#########')
} for i in range(1, NUM_KLIENCI + 1)])

pracownik = pd.DataFrame([{
    'id': i, 'imie': fake.first_name(), 'nazwisko': fake.last_name(),
    'pesel': fake.pesel(), 'nr_telefonu': fake.numerify('#########'),
    'stanowisko_id': random.choice([1, 2]), 'adres_id': random.randint(101, 200)
} for i in range(1, NUM_PRACOWNICY + 1)])

sklep = pd.DataFrame([{
    'id': i, 'miasto': random.choice(polskie_miasta), 'region_id': random.choice(regiony['id']),
    'ulica': fake.street_name(), 'nr_lokalu': fake.building_number()
} for i in range(1, NUM_SKLEPY + 1)])

# --- 4. PRODUKTY (POPRAWIONE) ---
produkty_ele = ["iPhone 15", "Samsung S23", "MacBook Pro", "Dell Latitude", "Sony WH-1000XM5", "Monitor ASUS", "Logitech Mouse"]
produkty_dom = ["Sofa Skandynawska", "Stół Jadalny", "Lampa Loft", "Fotel Biurowy", "Zestaw Garnków", "Ekspres DeLonghi"]

prod_list = []
for i in range(1, NUM_PRODUKTY + 1):
    r_id = random.choice([1, 2, 3])
    nazwa_baza = random.choice(produkty_ele if r_id < 3 else produkty_dom)
    prod_list.append({
        'id': i, 'nazwa': f"{nazwa_baza} v.{random.randint(1, 9)}",
        'rodzaj_id': r_id, 'opis': "Produkt fabrycznie nowy",
        'cena': round(random.uniform(59.0, 4999.0), 2)
    })
produkt = pd.DataFrame(prod_list)

# --- 5. TRANSAKCJE ---
sprzedaz_data = []
szczegoly_sprzedazy_data = []
s_szczegoly_id = 1

for i in range(1, NUM_SPRZEDAZ + 1):
    suma = 0
    sklep_id = random.choice(sklep['id'])
    for _ in range(random.randint(1, 3)):
        p_idx = random.randint(0, NUM_PRODUKTY - 1)
        ilosc = random.randint(1, 2)
        cena = produkt.iloc[p_idx]['cena']
        suma += (cena * ilosc)
        szczegoly_sprzedazy_data.append({
            'id': s_szczegoly_id, 'produkt_id': int(produkt.iloc[p_idx]['id']),
            'ilosc': ilosc, 'cena_jednostkowa': cena, 'rabat': 0, 'sprzedaz_id': i
        })
        s_szczegoly_id += 1

    sprzedaz_data.append({
        'id': i, 'klient_id': random.randint(1, NUM_KLIENCI),
        'pracownik_id': random.randint(1, NUM_PRACOWNICY),
        'sklep_id': sklep_id, 'data_sprzedazy_id': random.randint(1, 700),
        'suma_transakcji': round(suma, 2), 'status_zamowienia': 'Zrealizowano', 'sposob_platnosci': 'Karta'
    })

sprzedaz = pd.DataFrame(sprzedaz_data)
szczegoly_sprzedazy = pd.DataFrame(szczegoly_sprzedazy_data)

# --- 6. MAGAZYN ---
stan_magazynowy = pd.DataFrame([{
    'id': i, 'sklep_id': random.randint(1, NUM_SKLEPY), 'produkt_id': random.randint(1, NUM_PRODUKTY),
    'ilosc_na_stanie': random.randint(5, 50), 'data_ostatniej_aktualizacji': '2024-01-20'
} for i in range(1, 151)])

# --- 7. ZWROTY ---
zwrot = pd.DataFrame([{
    'uniqueid': i, 'sprzedaz_id': i, 'klient_id': sprzedaz.iloc[i - 1]['klient_id'],
    'data_id': sprzedaz.iloc[i - 1]['data_sprzedazy_id'] + 1, 'suma_zwrotu': sprzedaz.iloc[i - 1]['suma_transakcji'],
    'powod': 'Wada fabryczna', 'pracownik_id': sprzedaz.iloc[i - 1]['pracownik_id']
} for i in range(1, 21)])  # 20 zwrotów

szczegoly_zwrotu = pd.DataFrame([{
    'id': i, 'zwrot_id': i, 'produkt_id': random.randint(1, NUM_PRODUKTY),
    'ilosc_zwrocona': 1, 'kwota_zwrocona': 100.00
} for i in range(1, 21)])

# --- ZAPIS I KONWERSJA TYPÓW ---
tables = {
    'region': regiony, 'kategoria': kategoria, 'rodzaj': rodzaj, 'stanowisko': stanowisko,
    'adres': adres, 'data': data_tabela, 'klient': klient, 'pracownik': pracownik,
    'sklep': sklep, 'produkt': produkt, 'stan_magazynowy': stan_magazynowy,
    'sprzedaz': sprzedaz, 'szczegoly_sprzedazy': szczegoly_sprzedazy,
    'zwrot': zwrot, 'szczegoly_zwrotu': szczegoly_zwrotu
}

for name, df in tables.items():
    for col in df.columns:
        if 'id' in col.lower() or 'ilosc' in col.lower() or 'miesiac' in col.lower():
            df[col] = df[col].astype(int)
    df.to_csv(f'{name}.csv', index=False)

print(f"Sukces! Wygenerowano {len(tables)} plików CSV z realistycznymi danymi.")