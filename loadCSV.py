import psycopg2
import os

# Konfiguracja połączenia
DB_CONFIG = {
    "dbname": "ProjektHurtownieDanych",
    "user": "postgres",
    "password": "Lemonus",
    "host": "localhost",
    "port": "5432"
}

# KOLEJNOŚĆ MA ZNACZENIE
ordered_tables = [
    'region', 'kategoria', 'stanowisko', 'adres', 'data',
    'rodzaj', 'sklep', 'klient', 'pracownik', 'produkt',
    'stan_magazynowy', 'sprzedaz', 'szczegoly_sprzedazy',
    'zwrot', 'szczegoly_zwrotu'
]


def clear_database(cur, conn):
    """Czyści wszystkie tabele przed załadowaniem nowych danych"""
    print("Czyszczenie bazy danych...")
    # Odwracamy kolejność tabel przy usuwaniu, żeby nie naruszyć więzów spójności,
    # lub używamy CASCADE. Tu użyjemy listy tabel.
    tables_to_clear = ", ".join(ordered_tables)
    try:
        cur.execute(f"TRUNCATE TABLE {tables_to_clear} RESTART IDENTITY CASCADE;")
        conn.commit()
        print("Baza wyczyszczona pomyślnie.")
    except Exception as e:
        print(f"Błąd podczas czyszczenia: {e}")
        conn.rollback()


def load_all_data():
    conn = None
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        print("Połączono z bazą danych.")

        clear_database(cur, conn)

        for table in ordered_tables:
            file_path = f"{table}.csv"

            if os.path.exists(file_path):
                with open(file_path, 'r', encoding='utf-8') as f:
                    next(f)  # Pominięcie nagłówka
                    cur.copy_from(f, table, sep=',', null='')
                print(f"Pomyślnie załadowano: {table}")
            else:
                print(f"Błąd: Plik {file_path} nie istnieje!")

        conn.commit()
        print("-" * 30)
        print("Proces zakończony sukcesem.")

    except Exception as e:
        print(f"Wystąpił błąd: {e}")
        if conn:
            conn.rollback()
    finally:
        if conn:
            cur.close()
            conn.close()


if __name__ == "__main__":
    load_all_data()