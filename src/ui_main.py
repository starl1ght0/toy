import tkinter as tk
from tkinter import messagebox, ttk

from .db import get_connection
from .ui_theme import (
    ACCENT_BG,
    ACCENT_COLOR,
    FONT_FAMILY,
    MAIN_BG,
    STORE_NAME,
    configure_ttk_style,
    load_product_photo,
    pack_accent_strip,
    pack_header,
    pack_store_banner,
    product_card_bg,
    set_window_icon,
)


class MainWindow(tk.Tk):
    def __init__(self, user):
        super().__init__()
        self.user = user
        role = user.get("role")
        self.title(f"{STORE_NAME} — информационная система")
        self.geometry("1150x740")
        self.minsize(920, 620)

        configure_ttk_style()
        self.configure(bg=MAIN_BG)
        set_window_icon(self)

        pack_header(self, f"{STORE_NAME} — каталог игрушек")
        pack_accent_strip(self, height=10, color=ACCENT_BG)
        pack_store_banner(
            self,
            STORE_NAME,
            "Магазин игрушек — широкий ассортимент для детей всех возрастов",
        )

        outer = tk.Frame(self, bg=ACCENT_BG)
        outer.pack(expand=True, fill="both", padx=12, pady=(4, 8))

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(expand=True, fill="both", padx=10, pady=10)

        self._catalog_photos = []
        self._products_tab()
        if role in ("manager", "admin"):
            self._orders_tab()

        status_frame = tk.Frame(self, bg=ACCENT_BG)
        status_frame.pack(side="bottom", fill="x")
        role_names = {
            "guest": "Гость",
            "client": "Авторизованный клиент",
            "manager": "Менеджер",
            "admin": "Администратор",
        }
        self.status_var = tk.StringVar(
            value=f"Пользователь: {self.user.get('full_name') or self.user.get('login')}  |  "
            f"Роль: {role_names.get(role, role)}"
        )
        tk.Label(
            status_frame,
            textvariable=self.status_var,
            anchor="w",
            bg=ACCENT_BG,
            fg="#000000",
            font=(FONT_FAMILY, 11),
            padx=12,
            pady=6,
        ).pack(fill="x")

        self._load_products()
        if role in ("manager", "admin"):
            self._load_orders()

    def _products_tab(self):
        frame = ttk.Frame(self.notebook, style="Accent.TFrame")
        self.notebook.add(frame, text="Товары")

        role = self.user.get("role")
        can_filter = role in ("manager", "admin")

        ctrl = tk.Frame(frame, bg=ACCENT_BG)
        ctrl.pack(fill="x", padx=10, pady=8)

        tk.Label(ctrl, text="Поиск:", bg=ACCENT_BG, font=(FONT_FAMILY, 12)).pack(side="left")
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(ctrl, textvariable=self.search_var, width=28)
        self.search_entry.pack(side="left", padx=(6, 12))
        if can_filter:
            self.search_var.trace_add("write", lambda *_: self._load_products())

        tk.Label(ctrl, text="Сортировка:", bg=ACCENT_BG, font=(FONT_FAMILY, 12)).pack(side="left")
        self.sort_var = tk.StringVar(value="name")
        self.sort_cb = ttk.Combobox(
            ctrl,
            textvariable=self.sort_var,
            width=16,
            values=["name", "price", "quantity", "discount", "category"],
            state="readonly",
        )
        self.sort_cb.pack(side="left", padx=(6, 12))
        if can_filter:
            self.sort_cb.bind("<<ComboboxSelected>>", lambda _e: self._load_products())
        else:
            self.search_entry.configure(state="disabled")
            self.sort_cb.configure(state="disabled")

        ttk.Button(ctrl, text="Обновить", style="Accent.TButton", command=self._load_products).pack(side="left", padx=4)

        catalog_wrap = tk.Frame(frame, bg=MAIN_BG)
        catalog_wrap.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        self.catalog_canvas = tk.Canvas(catalog_wrap, bg=MAIN_BG, highlightthickness=0)
        catalog_scroll = ttk.Scrollbar(catalog_wrap, orient="vertical", command=self.catalog_canvas.yview)
        self.catalog_inner = tk.Frame(self.catalog_canvas, bg=MAIN_BG)
        self.catalog_inner.bind(
            "<Configure>",
            lambda _e: self.catalog_canvas.configure(scrollregion=self.catalog_canvas.bbox("all")),
        )
        self._catalog_window = self.catalog_canvas.create_window((0, 0), window=self.catalog_inner, anchor="nw")
        self.catalog_canvas.configure(yscrollcommand=catalog_scroll.set)
        self.catalog_canvas.pack(side="left", fill="both", expand=True)
        catalog_scroll.pack(side="right", fill="y")
        self.catalog_canvas.bind(
            "<Configure>",
            lambda e: self.catalog_canvas.itemconfig(self._catalog_window, width=e.width),
        )

        tk.Label(frame, text="Список товаров", bg=ACCENT_BG, font=(FONT_FAMILY, 12, "bold")).pack(anchor="w", padx=12)

        cols = ("id", "name", "category", "price", "discount", "quantity", "sku")
        headings = {
            "id": "ID",
            "name": "Наименование",
            "category": "Категория",
            "price": "Цена",
            "discount": "Скидка %",
            "quantity": "На складе",
            "sku": "Артикул",
        }
        self.products_tree = ttk.Treeview(frame, columns=cols, show="headings", height=8)
        for c in cols:
            self.products_tree.heading(c, text=headings[c])
            self.products_tree.column(c, width=100)
        self.products_tree.column("name", width=280)
        self.products_tree.pack(fill="x", padx=10, pady=(4, 10))
        self.products_tree.bind("<<TreeviewSelect>>", self._on_product_select)

        if role == "admin":
            crud = ttk.Frame(frame)
            crud.pack(fill="x", padx=10, pady=(0, 6))
            ttk.Button(crud, text="Добавить", style="Accent.TButton", command=self._product_add).pack(side="left")
            ttk.Button(crud, text="Изменить", style="Accent.TButton", command=self._product_edit_selected).pack(
                side="left", padx=8
            )
            ttk.Button(crud, text="Удалить", command=self._product_delete_selected).pack(side="left")

            form = ttk.Frame(frame)
            form.pack(fill="x", padx=10, pady=(0, 10))
            self.p_name = tk.StringVar()
            self.p_sku = tk.StringVar()
            self.p_price = tk.StringVar()
            self.p_qty = tk.StringVar()
            self.p_discount = tk.StringVar()
            self.p_category = tk.StringVar()

            labels = [
                ("Название", self.p_name, 24),
                ("Артикул", self.p_sku, 12),
                ("Цена", self.p_price, 8),
                ("Скидка %", self.p_discount, 6),
                ("Кол-во", self.p_qty, 6),
                ("Категория", self.p_category, 14),
            ]
            for col, (text, var, width) in enumerate(labels):
                ttk.Label(form, text=text).grid(row=0, column=col * 2, sticky="w", padx=(0, 4))
                ttk.Entry(form, textvariable=var, width=width).grid(row=0, column=col * 2 + 1, sticky="w", padx=(0, 8))

    def _on_product_select(self, _event=None):
        if self.user.get("role") != "admin":
            return
        sel = self.products_tree.selection()
        if not sel:
            return
        vals = self.products_tree.item(sel[0])["values"]
        pid = vals[0]
        conn = get_connection()
        row = conn.execute(
            "SELECT name, sku, price, quantity, discount_percent, category FROM products WHERE id=?",
            (pid,),
        ).fetchone()
        conn.close()
        if not row:
            return
        name, sku, price, qty, discount, category = row
        self.p_name.set(name)
        self.p_sku.set(sku or "")
        self.p_price.set(str(price))
        self.p_qty.set(str(qty))
        self.p_discount.set(str(discount))
        self.p_category.set(category or "")

    def _products_query(self):
        role = self.user.get("role")
        search = self.search_var.get().strip() if role in ("manager", "admin") else ""
        sort = self.sort_var.get()

        sql = """
            SELECT id, name, price, quantity, sku, image_file, discount_percent, category, description
            FROM products
        """
        params = []
        if search:
            sql += " WHERE name LIKE ? OR sku LIKE ? OR category LIKE ?"
            params = [f"%{search}%", f"%{search}%", f"%{search}%"]

        order_map = {
            "name": " ORDER BY name COLLATE NOCASE",
            "price": " ORDER BY price",
            "quantity": " ORDER BY quantity",
            "discount": " ORDER BY discount_percent DESC",
            "category": " ORDER BY category COLLATE NOCASE",
        }
        if role in ("manager", "admin"):
            sql += order_map.get(sort, " ORDER BY name COLLATE NOCASE")
        else:
            sql += " ORDER BY id"

        return sql, params

    def _load_products(self):
        for w in self.catalog_inner.winfo_children():
            w.destroy()
        self._catalog_photos.clear()
        for i in self.products_tree.get_children():
            self.products_tree.delete(i)

        sql, params = self._products_query()
        conn = get_connection()
        rows = conn.execute(sql, params).fetchall()
        conn.close()

        cols_in_row = 3
        for idx, r in enumerate(rows):
            pid, name, price, qty, sku, image_file, discount, category, description = r
            self.products_tree.insert(
                "",
                "end",
                values=(pid, name, category or "", f"{price:.0f}", f"{discount:.0f}", qty, sku or ""),
            )
            row_i, col_i = divmod(idx, cols_in_row)
            self._add_product_card(row_i, col_i, r)

    def _add_product_card(self, row_i: int, col_i: int, product_row):
        pid, name, price, qty, sku, image_file, discount, category, description = product_row
        discount = float(discount or 0)
        card_bg = product_card_bg(discount)

        card = tk.Frame(
            self.catalog_inner,
            bg=card_bg,
            highlightbackground=ACCENT_BG,
            highlightthickness=2,
            padx=8,
            pady=8,
        )
        card.grid(row=row_i, column=col_i, padx=10, pady=10, sticky="n")

        photo = load_product_photo(card, image_file, size=(150, 110))
        if photo is not None:
            self._catalog_photos.append(photo)
            tk.Label(card, image=photo, bg=card_bg).pack()
        else:
            tk.Label(card, text="Нет фото", bg=card_bg, font=(FONT_FAMILY, 10), width=18, height=6).pack()

        tk.Label(
            card,
            text=name[:50] + ("…" if len(name) > 50 else ""),
            bg=card_bg,
            font=(FONT_FAMILY, 11, "bold"),
            wraplength=170,
            justify="left",
        ).pack(anchor="w", pady=(6, 2))

        final_price = price * (1 - discount / 100) if discount else price
        price_text = f"{final_price:,.0f} ₽".replace(",", " ")
        if discount > 0:
            old_text = f"{price:,.0f} ₽".replace(",", " ")
            tk.Label(card, text=old_text, bg=card_bg, font=(FONT_FAMILY, 10), fg="#666666").pack(anchor="w")
        tk.Label(card, text=price_text, bg=card_bg, font=(FONT_FAMILY, 13, "bold")).pack(anchor="w")

        if discount > 0:
            tk.Label(card, text=f"Скидка {discount:.0f}%", bg=card_bg, font=(FONT_FAMILY, 11)).pack(anchor="w")

        tk.Label(
            card,
            text=f"{category or '—'}  |  На складе: {qty}",
            bg=card_bg,
            font=(FONT_FAMILY, 10),
            wraplength=170,
            justify="left",
        ).pack(anchor="w", pady=(4, 0))

        tk.Button(
            card,
            text="Подробнее",
            bg=ACCENT_COLOR,
            activebackground=ACCENT_COLOR,
            font=(FONT_FAMILY, 10, "bold"),
            relief="raised",
            command=lambda: messagebox.showinfo(
                "Товар",
                f"{name}\n\n{description or 'Описание отсутствует.'}\n\n"
                f"Цена: {price:,.0f} ₽\nСкидка: {discount:.0f}%\n"
                f"Артикул: {sku or '—'}\nКатегория: {category or '—'}",
            ),
        ).pack(anchor="w", pady=(8, 0))

    def _selected_product_id(self):
        sel = self.products_tree.selection()
        if not sel:
            return None
        return self.products_tree.item(sel[0])["values"][0]

    def _product_add(self):
        if self.user.get("role") != "admin":
            return
        name = self.p_name.get().strip()
        sku = self.p_sku.get().strip() or None
        try:
            price = float(str(self.p_price.get()).replace(",", "."))
            qty = int(float(self.p_qty.get()))
            discount = float(str(self.p_discount.get() or "0").replace(",", "."))
        except ValueError:
            messagebox.showerror("Ошибка", "Цена, количество и скидка должны быть числами")
            return
        if not name:
            messagebox.showwarning("Ошибка", "Введите название")
            return

        conn = get_connection()
        conn.execute(
            """
            INSERT INTO products(sku, name, category, price, quantity, discount_percent)
            VALUES (?,?,?,?,?,?)
            """,
            (sku, name, self.p_category.get().strip() or None, price, qty, discount),
        )
        conn.commit()
        conn.close()
        self._load_products()

    def _product_edit_selected(self):
        pid = self._selected_product_id()
        if not pid:
            messagebox.showwarning("Ошибка", "Выберите товар в таблице")
            return
        try:
            price = float(str(self.p_price.get()).replace(",", "."))
            qty = int(float(self.p_qty.get()))
            discount = float(str(self.p_discount.get() or "0").replace(",", "."))
        except ValueError:
            messagebox.showerror("Ошибка", "Цена, количество и скидка должны быть числами")
            return

        conn = get_connection()
        conn.execute(
            """
            UPDATE products SET sku=?, name=?, category=?, price=?, quantity=?, discount_percent=?
            WHERE id=?
            """,
            (
                self.p_sku.get().strip() or None,
                self.p_name.get().strip(),
                self.p_category.get().strip() or None,
                price,
                qty,
                discount,
                pid,
            ),
        )
        conn.commit()
        conn.close()
        self._load_products()

    def _product_delete_selected(self):
        pid = self._selected_product_id()
        if not pid:
            messagebox.showwarning("Ошибка", "Выберите товар")
            return
        if not messagebox.askyesno("Подтверждение", "Удалить товар?"):
            return
        conn = get_connection()
        conn.execute("DELETE FROM products WHERE id=?", (pid,))
        conn.commit()
        conn.close()
        self._load_products()

    def _orders_tab(self):
        frame = ttk.Frame(self.notebook, style="Accent.TFrame")
        self.notebook.add(frame, text="Заказы")

        pack_header(frame, "Заказы", bg=ACCENT_BG)

        cols = ("id", "client", "status", "order_date", "delivery_date", "pickup", "code")
        headings = {
            "id": "№",
            "client": "Клиент",
            "status": "Статус",
            "order_date": "Дата заказа",
            "delivery_date": "Дата доставки",
            "pickup": "Пункт выдачи",
            "code": "Код",
        }
        self.orders_tree = ttk.Treeview(frame, columns=cols, show="headings", height=16)
        for c in cols:
            self.orders_tree.heading(c, text=headings[c])
            self.orders_tree.column(c, width=130)
        self.orders_tree.column("id", width=50)
        self.orders_tree.column("pickup", width=220)
        self.orders_tree.pack(fill="both", expand=True, padx=10, pady=10)
        self.orders_tree.bind("<<TreeviewSelect>>", self._on_order_select)

        role = self.user.get("role")
        if role == "admin":
            btns = ttk.Frame(frame)
            btns.pack(fill="x", padx=10, pady=(0, 4))
            ttk.Button(btns, text="Добавить", style="Accent.TButton", command=self._order_add).pack(side="left")
            ttk.Button(btns, text="Изменить", style="Accent.TButton", command=self._order_edit).pack(side="left", padx=8)
            ttk.Button(btns, text="Удалить", command=self._order_delete_selected).pack(side="left")

            form = ttk.Frame(frame)
            form.pack(fill="x", padx=10, pady=(0, 10))
            self.o_id = tk.StringVar()
            self.o_client = tk.StringVar()
            self.o_status = tk.StringVar(value="new")
            self.o_order_date = tk.StringVar()
            self.o_delivery_date = tk.StringVar()
            self.o_pickup = tk.StringVar()
            self.o_code = tk.StringVar()
            self.o_articles = tk.StringVar()

            fields = [
                ("№", self.o_id, 6),
                ("Клиент", self.o_client, 22),
                ("Статус", self.o_status, 10),
                ("Дата заказа", self.o_order_date, 12),
                ("Дата доставки", self.o_delivery_date, 12),
                ("Пункт (№)", self.o_pickup, 6),
                ("Код", self.o_code, 6),
            ]
            for col, (text, var, width) in enumerate(fields):
                ttk.Label(form, text=text).grid(row=0, column=col * 2, sticky="w", padx=(0, 4))
                ttk.Entry(form, textvariable=var, width=width).grid(row=0, column=col * 2 + 1, sticky="w", padx=(0, 6))

            ttk.Label(form, text="Артикулы (SKU, qty, ...)").grid(row=1, column=0, sticky="w", pady=(6, 0))
            ttk.Entry(form, textvariable=self.o_articles, width=80).grid(
                row=1, column=1, columnspan=13, sticky="w", pady=(6, 0)
            )

    def _load_orders(self):
        for i in self.orders_tree.get_children():
            self.orders_tree.delete(i)

        sql = """
            SELECT o.id,
                   COALESCE(o.client_name, u.full_name, u.login, ''),
                   o.status,
                   COALESCE(o.order_date, ''),
                   COALESCE(o.delivery_date, ''),
                   COALESCE(pp.address, ''),
                   COALESCE(o.pickup_code, '')
            FROM orders o
            LEFT JOIN users u ON u.id = o.user_id
            LEFT JOIN pickup_points pp ON pp.id = o.pickup_point_id
            ORDER BY o.id DESC
        """
        conn = get_connection()
        rows = conn.execute(sql).fetchall()
        conn.close()

        status_map = {"new": "Новый", "completed": "Завершён"}
        for r in rows:
            oid, client, status, od, dd, pickup, code = r
            self.orders_tree.insert(
                "",
                "end",
                values=(oid, client, status_map.get(status, status), od, dd, pickup, code),
            )

    def _on_order_select(self, _event=None):
        if self.user.get("role") != "admin":
            return
        sel = self.orders_tree.selection()
        if not sel:
            return
        oid = self.orders_tree.item(sel[0])["values"][0]
        conn = get_connection()
        order = conn.execute(
            """
            SELECT id, client_name, status, order_date, delivery_date, pickup_point_id, pickup_code
            FROM orders WHERE id=?
            """,
            (oid,),
        ).fetchone()
        items = conn.execute(
            """
            SELECT p.sku, oi.quantity FROM order_items oi
            JOIN products p ON p.id = oi.product_id
            WHERE oi.order_id=?
            """,
            (oid,),
        ).fetchall()
        conn.close()
        if not order:
            return
        oid, client, status, od, dd, pickup_id, code = order
        self.o_id.set(str(oid))
        self.o_client.set(client or "")
        self.o_status.set(status or "new")
        self.o_order_date.set(od or "")
        self.o_delivery_date.set(dd or "")
        self.o_pickup.set(str(pickup_id or ""))
        self.o_code.set(code or "")
        parts = []
        for sku, qty in items:
            parts.extend([sku, str(qty)])
        self.o_articles.set(", ".join(parts))

    def _order_add(self):
        try:
            oid = int(self.o_id.get().strip())
        except ValueError:
            messagebox.showerror("Ошибка", "Укажите номер заказа")
            return
        self._save_order(oid, is_new=True)

    def _order_edit(self):
        sel = self.orders_tree.selection()
        if not sel:
            messagebox.showwarning("Ошибка", "Выберите заказ")
            return
        oid = int(self.orders_tree.item(sel[0])["values"][0])
        self._save_order(oid, is_new=False)

    def _save_order(self, oid: int, is_new: bool):
        client = self.o_client.get().strip()
        status = self.o_status.get().strip() or "new"
        pickup_id = int(self.o_pickup.get()) if self.o_pickup.get().strip().isdigit() else None

        conn = get_connection()
        user_id = None
        if client:
            row = conn.execute("SELECT id FROM users WHERE full_name=?", (client,)).fetchone()
            if row:
                user_id = row[0]

        if is_new:
            exists = conn.execute("SELECT 1 FROM orders WHERE id=?", (oid,)).fetchone()
            if exists:
                messagebox.showerror("Ошибка", "Заказ с таким номером уже существует")
                conn.close()
                return

        conn.execute(
            """
            INSERT OR REPLACE INTO orders(
                id, user_id, pickup_point_id, status,
                order_date, delivery_date, pickup_code, client_name
            ) VALUES (?,?,?,?,?,?,?,?)
            """,
            (
                oid,
                user_id,
                pickup_id,
                status,
                self.o_order_date.get().strip(),
                self.o_delivery_date.get().strip(),
                self.o_code.get().strip(),
                client,
            ),
        )
        conn.execute("DELETE FROM order_items WHERE order_id=?", (oid,))

        from .importer import _parse_order_articles

        sku_to_id = {str(s): i for i, s in conn.execute("SELECT id, sku FROM products")}
        sku_to_price = {str(s): p for p, s in conn.execute("SELECT price, sku FROM products")}
        for sku, qty in _parse_order_articles(self.o_articles.get()):
            pid = sku_to_id.get(sku)
            if pid:
                conn.execute(
                    "INSERT INTO order_items(order_id, product_id, quantity, unit_price) VALUES (?,?,?,?)",
                    (oid, pid, qty, sku_to_price.get(sku, 0)),
                )

        conn.commit()
        conn.close()
        self._load_orders()

    def _order_delete_selected(self):
        sel = self.orders_tree.selection()
        if not sel:
            messagebox.showwarning("Ошибка", "Выберите заказ")
            return
        oid = self.orders_tree.item(sel[0])["values"][0]
        if not messagebox.askyesno("Подтверждение", "Удалить заказ?"):
            return
        conn = get_connection()
        conn.execute("DELETE FROM orders WHERE id=?", (oid,))
        conn.commit()
        conn.close()
        self._load_orders()
