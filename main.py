import customtkinter as ctk
import psycopg2
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import csv
from tkinter import filedialog

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class WarehouseApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("System BI - Zarządzanie Hurtownią v3.0 (OLAP/OLTP)")
        self.geometry("1300x900")

        self.db_config = {
            "dbname": "ProjektHurtownieDanych",
            "user": "postgres",
            "password": "Lemonus",
            "host": "localhost",
            "port": "5432"
        }

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Sidebar ---
        self.navigation_frame = ctk.CTkFrame(self, corner_radius=0)
        self.navigation_frame.grid(row=0, column=0, sticky="nsew")

        ctk.CTkLabel(self.navigation_frame, text="Hurtownia BI", font=("Arial", 22, "bold")).pack(pady=20)

        # Sekcja Transakcyjna (OLTP)
        ctk.CTkLabel(self.navigation_frame, text="OPERACJE OLTP", font=("Arial", 10, "bold"), text_color="gray").pack(
            pady=(10, 0))
        ctk.CTkButton(self.navigation_frame, text="Sprzedaż", command=self.show_sales).pack(pady=5, padx=20)
        ctk.CTkButton(self.navigation_frame, text="Magazyn", command=self.show_stock).pack(pady=5, padx=20)

        # Sekcja Analityczna (OLAP)
        ctk.CTkLabel(self.navigation_frame, text="ANALIZA OLAP", font=("Arial", 10, "bold"), text_color="gray").pack(
            pady=(20, 0))

        self.chart_selector = ctk.CTkOptionMenu(self.navigation_frame, values=[
            "Udział Miast (Obrót)", "Top 5 Produktów (Ilość)", "Ranking Pracowników", "Struktura Płatności"
        ])
        self.chart_selector.pack(pady=5, padx=20)

        ctk.CTkButton(self.navigation_frame, text="Dashboard Wykresów", fg_color="#1f538d",
                      command=self.refresh_dashboard).pack(pady=5, padx=20)

        # NOWOŚĆ: Pivot Table / Drill-down
        ctk.CTkButton(self.navigation_frame, text="Tabela Pivot (OLAP)", fg_color="green", hover_color="#006400",
                      command=self.show_olap_analysis).pack(pady=5, padx=20)

        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

    # --- DB CORE ---
    def fetch_db_data(self, query, params=None):
        try:
            with psycopg2.connect(**self.db_config) as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    return cur.fetchall()
        except Exception as e:
            messagebox.showerror("Błąd Bazy", str(e))
            return []

    def execute_db_query(self, query, params=None):
        try:
            with psycopg2.connect(**self.db_config) as conn:
                with conn.cursor() as cur:
                    cur.execute(query, params)
                    conn.commit()
            return True
        except Exception as e:
            messagebox.showerror("Błąd SQL", str(e))
            return False

    def clear_main_frame(self):
        for widget in self.main_frame.winfo_children(): widget.destroy()

    # --- OLAP: PIVOT TABLE & DRILL-DOWN ---
    def show_olap_analysis(self):
        self.clear_main_frame()
        param_frame = ctk.CTkFrame(self.main_frame)
        param_frame.pack(fill="x", pady=10)

        # Filtry Dat
        ctk.CTkLabel(param_frame, text="Od:").pack(side="left", padx=5)
        self.date_from = ctk.CTkEntry(param_frame, width=90)
        self.date_from.insert(0, "2024-01-01")
        self.date_from.pack(side="left", padx=5)

        ctk.CTkLabel(param_frame, text="Do:").pack(side="left", padx=5)
        self.date_to = ctk.CTkEntry(param_frame, width=90)
        self.date_to.insert(0, "2025-12-31")
        self.date_to.pack(side="left", padx=5)

        # Metoda
        ctk.CTkLabel(param_frame, text="Metoda:").pack(side="left", padx=10)
        self.olap_method = ctk.CTkOptionMenu(param_frame, values=["ROLLUP (Hierarchia)", "CUBE (Cross-Tab)"], width=150)
        self.olap_method.pack(side="left", padx=5)

        # Wymiary
        ctk.CTkLabel(param_frame, text="Wymiary:").pack(side="left", padx=10)
        self.group_by_var = ctk.CTkOptionMenu(param_frame, values=["Miasto > Region", "Produkt > Kategoria"])
        self.group_by_var.pack(side="left", padx=5)

        ctk.CTkButton(param_frame, text="Analizuj OLAP", command=self.run_olap_query).pack(side="left", padx=10)

        # Tabela OLAP
        tree_frame = ctk.CTkFrame(self.main_frame)
        tree_frame.pack(fill="both", expand=True)

        cols = ("Suma Sprzedaży", "Liczba Transakcji")
        self.olap_tree = ttk.Treeview(tree_frame, columns=cols, show='tree headings')

        # --- KLUCZOWA POPRAWKA: Ustawienie szerokości kolumny drzewa ---
        self.olap_tree.column("#0", width=300, minwidth=200)
        self.olap_tree.heading("#0", text="Wymiar (Drill-down / Pivot)")

        self.olap_tree.heading("Suma Sprzedaży", text="Suma Sprzedaży")
        self.olap_tree.heading("Liczba Transakcji", text="Transakcje")

        self.olap_tree.pack(fill="both", expand=True)

        # Tag dla podsumowania
        self.olap_tree.tag_configure('total', background='#1a1a1a', foreground='#ffcc00', font=('Arial', 10, 'bold'))

        self.olap_tree.bind("<Double-1>", self.on_double_click)

    def auto_expand(self, event):
        item = self.olap_tree.identify_row(event.y)
        if item:
            self.olap_tree.item(item, open=not self.olap_tree.item(item, 'open'))

    def on_double_click(self, event):
        # Identyfikujemy element pod kursorem myszy
        item = self.olap_tree.identify_row(event.y)
        if item:
            # Pobieramy obecny stan (czy jest otwarty)
            is_open = self.olap_tree.item(item, 'open')
            # Przełączamy na stan przeciwny
            self.olap_tree.item(item, open=not is_open)

    def run_olap_query(self):
        try:
            grouping = self.group_by_var.get()
            method = "ROLLUP" if "ROLLUP" in self.olap_method.get() else "CUBE"
            d_f, d_t = self.date_from.get(), self.date_to.get()

            if grouping == "Miasto > Region":
                # Teraz Miasto jest rodzicem (dim1), a Region dzieckiem (dim2)
                dim1, dim2 = "sk.miasto", "r.nazwa"
                joins = "JOIN sklep sk ON s.sklep_id = sk.id JOIN region r ON sk.region_id = r.id"
            else:
                dim1, dim2 = "rodz.nazwa", "p.nazwa"
                joins = "JOIN szczegoly_sprzedazy ss ON ss.sprzedaz_id = s.id JOIN produkt p ON ss.produkt_id = p.id JOIN rodzaj rodz ON p.rodzaj_id = rodz.id"

            # DODANO: GROUPING(dim) - to pozwala bezbłędnie odróżnić rodzica od dziecka
            query = f"""
            SELECT 
                {dim1} AS poziom1, 
                {dim2} AS poziom2, 
                SUM(s.suma_transakcji), 
                COUNT(s.id),
                GROUPING({dim1}) as g_top,
                GROUPING({dim2}) as g_sub
            FROM sprzedaz s 
            JOIN data d ON s.data_sprzedazy_id = d.uniqueid 
            {joins}
            WHERE d.data BETWEEN %s AND %s
            GROUP BY {method}({dim1}, {dim2})
            ORDER BY g_top DESC, g_sub DESC, poziom1, poziom2;
            """

            for i in self.olap_tree.get_children():
                self.olap_tree.delete(i)

            data = self.fetch_db_data(query, (d_f, d_t))
            parent_ids = {}

            for row in data:
                d1, d2, total, count = row[0], row[1], f"{row[2]:,.2f} PLN", row[3]
                g1, g2 = row[4], row[5] # Flagi grupowania

                # 1. WYNIK CAŁKOWITY (g1=1, g2=1)
                if g1 == 1 and g2 == 1:
                    self.olap_tree.insert("", "end", text="📊 WYNIK CAŁKOWITY", values=(total, count), tags=('total',))

                # 2. RODZIC (g1=0, g2=1)
                elif g1 == 0 and g2 == 1:
                    node_id = self.olap_tree.insert("", "end", text=f"📂 {d1}", values=(total, count), open=True)
                    parent_ids[d1] = node_id

                # 3. DZIECKO (g1=0, g2=0)
                elif g1 == 0 and g2 == 0:
                    parent_node = parent_ids.get(d1)
                    if parent_node:
                        self.olap_tree.insert(parent_node, "end", text=f"  📍 {d2}", values=(total, count))
                    else:
                        # Jeśli z jakiegoś powodu nie ma rodzica, dodaj jako główny element
                        self.olap_tree.insert("", "end", text=f"📍 {d2} (brak grupy)", values=(total, count))

        except Exception as e:
            messagebox.showerror("Błąd OLAP", f"Szczegóły: {e}")

    # --- POZOSTAŁE FUNKCJE (OLTP & CHARTS) ---
    def show_sales(self, search_query=None):
        self.clear_main_frame()
        top_bar = ctk.CTkFrame(self.main_frame)
        top_bar.pack(fill="x", pady=10)
        self.search_entry = ctk.CTkEntry(top_bar, placeholder_text="Szukaj (Imię Nazwisko, Miasto...)", width=400)
        self.search_entry.pack(side="left", padx=10)
        ctk.CTkButton(top_bar, text="Szukaj", command=self.apply_filter).pack(side="left")

        tree_frame = ctk.CTkFrame(self.main_frame)
        tree_frame.pack(fill="both", expand=True)
        cols = ("ID", "Klient", "Produkt", "Miasto", "Suma", "Data")
        self.tree = ttk.Treeview(tree_frame, columns=cols, show='headings')

        # --- MODYFIKACJA TUTAJ ---
        for col in cols:
            self.tree.heading(col, text=col, command=lambda c=col: self.sort_column(c, False))
        # -------------------------

        self.tree.pack(fill="both", expand=True)

        query = """SELECT s.id, k.imie || ' ' || k.nazwisko, p.nazwa, sk.miasto, s.suma_transakcji, d.data
                   FROM sprzedaz s \
                            JOIN klient k ON s.klient_id = k.id \
                            JOIN sklep sk ON s.sklep_id = sk.id \
                            JOIN data d ON s.data_sprzedazy_id = d.uniqueid \
                            JOIN szczegoly_sprzedazy ss ON ss.sprzedaz_id = s.id \
                            JOIN produkt p ON ss.produkt_id = p.id"""

        params = []
        if search_query:
            query += " WHERE sk.miasto ILIKE %s OR p.nazwa ILIKE %s OR (k.imie || ' ' || k.nazwisko) ILIKE %s"
            params = [f"%{search_query}%"] * 3

        for row in self.fetch_db_data(query + " ORDER BY d.data DESC LIMIT 50", params):
            self.tree.insert("", "end", values=row)

    def export_olap_to_csv(self):
        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if file_path:
            with open(file_path, mode='w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f, delimiter=';')
                writer.writerow(["Poziom 1", "Poziom 2", "Suma", "Ilość"])
                for r in self.olap_tree.get_children(): writer.writerow(self.olap_tree.item(r)['values'])
            messagebox.showinfo("OK", "Zapisano!")

    def apply_filter(self):
        self.show_sales(self.search_entry.get().strip())

    def show_stock(self):
        self.clear_main_frame()
        top_bar = ctk.CTkFrame(self.main_frame)
        top_bar.pack(fill="x", pady=10)
        ctk.CTkButton(top_bar, text="Dodaj/Dopisz Stan", fg_color="green", command=self.add_stock_pro).pack(side="left",
                                                                                                            padx=10)
        ctk.CTkButton(top_bar, text="Usuń", fg_color="red", command=self.delete_stock_pro).pack(side="left")

        self.stock_tree = ttk.Treeview(self.main_frame, columns=("ID", "Produkt", "Sklep", "Ilość", "Aktualizacja"),
                                       show='headings')
        for col in self.stock_tree["columns"]: self.stock_tree.heading(col, text=col)
        self.stock_tree.pack(fill="both", expand=True)
        self.refresh_stock_table()

    def refresh_stock_table(self):
        for i in self.stock_tree.get_children(): self.stock_tree.delete(i)
        query = "SELECT sm.id, p.nazwa, s.miasto, sm.ilosc_na_stanie, sm.data_ostatniej_aktualizacji FROM stan_magazynowy sm JOIN produkt p ON sm.produkt_id = p.id JOIN sklep s ON sm.sklep_id = s.id ORDER BY sm.id DESC"
        for row in self.fetch_db_data(query): self.stock_tree.insert("", "end", values=row)

    def add_stock_pro(self):
        prods = self.fetch_db_data("SELECT id, nazwa FROM produkt")
        sklepy = self.fetch_db_data("SELECT id, miasto FROM sklep")
        p_map = {r[1]: r[0] for r in prods};
        s_map = {r[1]: r[0] for r in sklepy}

        dialog = ctk.CTkToplevel(self);
        dialog.geometry("300x400");
        dialog.grab_set()
        ctk.CTkLabel(dialog, text="Produkt:").pack();
        p_combo = ctk.CTkComboBox(dialog, values=list(p_map.keys()));
        p_combo.pack()
        ctk.CTkLabel(dialog, text="Sklep:").pack();
        s_combo = ctk.CTkComboBox(dialog, values=list(s_map.keys()));
        s_combo.pack()
        ctk.CTkLabel(dialog, text="Ilość:").pack();
        qty_ent = ctk.CTkEntry(dialog);
        qty_ent.pack()

        # --- Fragment wewnątrz Twojej metody otwierającej okno (np. opendialog) ---

        def save():
            try:
                # 1. Pobranie danych
                product_name = p_combo.get().strip()
                store_name = s_combo.get()
                raw_qty = qty_ent.get().strip()

                if not product_name or not store_name or not raw_qty:
                    messagebox.showwarning("Brak danych", "Wypełnij wszystkie pola!")
                    return

                try:
                    q = int(raw_qty)
                except ValueError:
                    messagebox.showwarning("Błąd", "Ilość musi być liczbą!")
                    return

                # 2. Mapowanie Sklepu
                sid = s_map.get(store_name)

                # 3. Obsługa Produktu (Pobieranie lub Dodawanie)
                if product_name in p_map:
                    pid = p_map[product_name]
                else:
                    # Używamy fetch_db_data do INSERTU z klauzulą RETURNING,
                    # aby od razu dostać ID bez drugiego zapytania
                    res = self.fetch_db_data(
                        "INSERT INTO produkt (nazwa, rodzaj_id) VALUES (%s, 1) RETURNING id",
                        (product_name,)
                    )
                    if res:
                        pid = res[0][0]
                        p_map[product_name] = pid
                        # WAŻNE: Jeśli Twoja klasa ma metodę commit, wywołaj ją tutaj:
                        # self.conn.commit()
                    else:
                        messagebox.showerror("Błąd", "Baza nie zwróciła ID dla nowego produktu.")
                        return

                # 4. Logika UPSERT (Stan Magazynowy)
                exists = self.fetch_db_data(
                    "SELECT id FROM stan_magazynowy WHERE produkt_id=%s AND sklep_id=%s",
                    (pid, sid)
                )

                if exists:
                    # Jeśli produkt jest, zwiększamy ilość
                    success = self.execute_db_query(
                        "UPDATE stan_magazynowy SET ilosc_na_stanie = ilosc_na_stanie + %s, "
                        "data_ostatniej_aktualizacji = CURRENT_DATE WHERE id = %s",
                        (q, exists[0][0])
                    )
                else:
                    # Jeśli produktu nie ma, dodajemy rekord
                    success = self.execute_db_query(
                        "INSERT INTO stan_magazynowy (produkt_id, sklep_id, ilosc_na_stanie, data_ostatniej_aktualizacji) "
                        "VALUES (%s, %s, %s, CURRENT_DATE)",
                        (pid, sid, q)
                    )

                if success:
                    self.refresh_stock_table()
                    messagebox.showinfo("Sukces", f"Zapisano: {product_name}")
                    dialog.destroy()

            except Exception as e:
                messagebox.showerror("Błąd krytyczny", f"Szczegóły: {e}")

        # Przycisk Zapisz
        ctk.CTkButton(dialog, text="Zapisz", command=save).pack(pady=20)

    def sort_column(self, col, reverse):
        # Pobieramy dane z drzewa
        data = [(self.tree.set(child, col), child) for child in self.tree.get_children('')]

        # Próba inteligentnego sortowania (liczbowo vs tekstowo)
        try:
            # Próbujemy rzutować na float (usuwamy ewentualne jednostki jak ' PLN')
            data.sort(key=lambda x: float(x[0].split()[0].replace(',', '')), reverse=reverse)
        except (ValueError, IndexError):
            # Jeśli to tekst (np. Nazwisko lub Miasto), sortujemy standardowo
            data.sort(reverse=reverse)

        # Reorganizacja wierszy w widoku
        for index, (val, child) in enumerate(data):
            self.tree.move(child, '', index)

        # Odświeżenie nagłówka, aby następne kliknięcie sortowało w drugą stronę
        self.tree.heading(col, command=lambda: self.sort_column(col, not reverse))

    def delete_stock_pro(self):
        sel = self.stock_tree.selection()
        if sel:
            self.execute_db_query("DELETE FROM stan_magazynowy WHERE id=%s", (self.stock_tree.item(sel)['values'][0],))
            self.refresh_stock_table()

    def refresh_dashboard(self):
        self.clear_main_frame()
        v = self.chart_selector.get()

        # Zmieniamy konfigurację dla pierwszej opcji (Udział Miast)
        configs = {
            "Udział Miast (Obrót)": (
                "SELECT sk.miasto, SUM(s.suma_transakcji) FROM sprzedaz s JOIN sklep sk ON s.sklep_id = sk.id GROUP BY sk.miasto ORDER BY 2 DESC",
                "Obrót wg Miast", "bar"),
            "Top 5 Produktów (Ilość)": (
                "SELECT p.nazwa, SUM(ss.ilosc) FROM szczegoly_sprzedazy ss JOIN produkt p ON ss.produkt_id = p.id GROUP BY p.nazwa ORDER BY 2 DESC LIMIT 5",
                "Bestsellery", "barh"),
            "Ranking Pracowników": (
                "SELECT p.nazwisko, SUM(s.suma_transakcji) FROM sprzedaz s JOIN pracownik p ON s.pracownik_id = p.id GROUP BY p.nazwisko ORDER BY 2 DESC LIMIT 5",
                "Top Pracownicy", "bar"),
            "Struktura Płatności": ("SELECT sposob_platnosci, COUNT(*) FROM sprzedaz GROUP BY sposob_platnosci",
                                    "Metody Płatności", "pie")
        }

        if v in configs:
            q, t, tp = configs[v]
            data = self.fetch_db_data(q)
            if data:
                self.draw_chart(data, t, tp)

    def draw_chart(self, data, title, tp):
        fig, ax = plt.subplots(figsize=(9, 6));
        fig.patch.set_facecolor('#2b2b2b');
        ax.set_facecolor('#2b2b2b')
        labels, vals = [r[0] for r in data], [float(r[1]) for r in data]
        if tp == "bar":
            ax.bar(labels, vals, color="#3498db")
        elif tp == "barh":
            ax.barh(labels, vals, color="#2ecc71"); ax.invert_yaxis()
        elif tp == "pie":
            ax.pie(vals, labels=labels, autopct='%1.1f%%', textprops={'color': "w"})
        ax.set_title(title, color='w');
        ax.tick_params(colors='w')
        canvas = FigureCanvasTkAgg(fig, master=self.main_frame);
        canvas.draw();
        canvas.get_tk_widget().pack(fill="both", expand=True)


if __name__ == "__main__":
    WarehouseApp().mainloop()

