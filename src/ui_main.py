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
        self.catalog_inner.grid_columnconfigure(0, weight=1)

        self._selected_product_pid = None
        self._product_cards = {}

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

    def _select_product_card(self, pid: int):
        if self.user.get("role") != "admin":
            return
        self._selected_product_pid = pid
        for card_pid, card in self._product_cards.items():
            card.configure(highlightbackground=ACCENT_COLOR if card_pid == pid else ACCENT_BG)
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
        self._product_cards.clear()
        self._selected_product_pid = None

        sql, params = self._products_query()
        conn = get_connection()
        rows = conn.execute(sql, params).fetchall()
        conn.close()

        for idx, r in enumerate(rows):
            self._add_product_card(idx, r)

    def _show_product_details(self, product_row):
        pid, name, price, qty, sku, _image_file, discount, category, description = product_row
        discount = float(discount or 0)
        final_price = price * (1 - discount / 100) if discount else price

        win = tk.Toplevel(self)
        win.title(f"Товар — {name}")
        win.configure(bg=MAIN_BG)
        win.geometry("520x420")
        win.minsize(400, 320)
        set_window_icon(win)

        tk.Label(
            win,
            text=name,
            bg=MAIN_BG,
            font=(FONT_FAMILY, 14, "bold"),
            wraplength=480,
            justify="left",
        ).pack(anchor="w", padx=16, pady=(14, 8))

        text = tk.Text(win, wrap="word", font=(FONT_FAMILY, 11), height=14, padx=8, pady=8)
        text.pack(fill="both", expand=True, padx=16, pady=(0, 8))
        details = (
            f"Описание:\n{description or 'Описание отсутствует.'}\n\n"
            f"Артикул: {sku or '—'}\n"
            f"Категория: {category or '—'}\n"
            f"На складе: {qty}\n"
            f"Цена: {price:,.0f} ₽\n"
            f"Скидка: {discount:.0f}%\n"
            f"Цена со скидкой: {final_price:,.0f} ₽\n"
            f"ID: {pid}"
        )
        text.insert("1.0", details.replace(",", " "))
        text.configure(state="disabled")

        ttk.Button(win, text="Закрыть", command=win.destroy).pack(pady=(0, 12))

    def _add_product_card(self, row_i: int, product_row):
        pid, name, price, qty, sku, image_file, discount, category, description = product_row
        discount = float(discount or 0)
        card_bg = product_card_bg(discount)

        card = tk.Frame(
            self.catalog_inner,
            bg=card_bg,
            highlightbackground=ACCENT_BG,
            highlightthickness=2,
            padx=12,
            pady=12,
        )
        card.grid(row=row_i, column=0, padx=10, pady=8, sticky="ew")
        card.grid_columnconfigure(1, weight=1)
        self._product_cards[pid] = card

        if self.user.get("role") == "admin":
            card.configure(cursor="hand2")

        def _bind_select(widget, product_id=pid):
            if self.user.get("role") != "admin":
                return
            widget.bind("<Button-1>", lambda _e, p=product_id: self._select_product_card(p))
            widget.configure(cursor="hand2")

        left = tk.Frame(card, bg=card_bg)
        left.grid(row=0, column=0, padx=(0, 14), sticky="ns")

        photo = load_product_photo(left, image_file, size=(140, 105))
        if photo is not None:
            self._catalog_photos.append(photo)
            img_lbl = tk.Label(left, image=photo, bg=card_bg)
            img_lbl.pack()
            _bind_select(img_lbl)
        else:
            tk.Label(left, text="Нет фото", bg=card_bg, font=(FONT_FAMILY, 10), width=16, height=6).pack()

        middle = tk.Frame(card, bg=card_bg)
        middle.grid(row=0, column=1, sticky="nsew")

        tk.Label(
            middle,
            text=name,
            bg=card_bg,
            font=(FONT_FAMILY, 12, "bold"),
            anchor="w",
            justify="left",
        ).pack(anchor="w")

        desc_text = (description or "Описание отсутствует.").strip()
        tk.Label(
            middle,
            text=desc_text,
            bg=card_bg,
            font=(FONT_FAMILY, 11),
            anchor="w",
            justify="left",
            wraplength=520,
        ).pack(anchor="w", pady=(6, 4))

        final_price = price * (1 - discount / 100) if discount else price
        price_text = f"{final_price:,.0f} ₽".replace(",", " ")
        price_row = tk.Frame(middle, bg=card_bg)
        price_row.pack(anchor="w", pady=(4, 0))
        if discount > 0:
            old_text = f"{price:,.0f} ₽".replace(",", " ")
            tk.Label(price_row, text=old_text, bg=card_bg, font=(FONT_FAMILY, 10), fg="#666666").pack(side="left")
            tk.Label(price_row, text="  ", bg=card_bg).pack(side="left")
        tk.Label(price_row, text=price_text, bg=card_bg, font=(FONT_FAMILY, 13, "bold")).pack(side="left")

        tk.Label(
            middle,
            text=f"{category or '—'}  |  Артикул: {sku or '—'}  |  На складе: {qty}",
            bg=card_bg,
            font=(FONT_FAMILY, 10),
            anchor="w",
            justify="left",
        ).pack(anchor="w", pady=(6, 0))

        tk.Button(
            middle,
            text="Подробнее",
            bg=ACCENT_COLOR,
            activebackground=ACCENT_COLOR,
            font=(FONT_FAMILY, 10, "bold"),
            relief="raised",
            command=lambda r=product_row: self._show_product_details(r),
        ).pack(anchor="w", pady=(10, 0))

        right = tk.Frame(card, bg=card_bg)
        right.grid(row=0, column=2, padx=(16, 0), sticky="ne")

        if discount > 0:
            tk.Label(
                right,
                text=f"−{discount:.0f}%",
                bg=ACCENT_COLOR,
                fg="#000000",
                font=(FONT_FAMILY, 16, "bold"),
                padx=14,
                pady=10,
            ).pack(anchor="e")
        else:
            tk.Label(
                right,
                text="—",
                bg=card_bg,
                font=(FONT_FAMILY, 12),
                fg="#888888",
            ).pack(anchor="e")

        for w in (card, left, middle, right):
            _bind_select(w)
        for child in middle.winfo_children():
            if isinstance(child, tk.Frame):
                _bind_select(child)
                for sub in child.winfo_children():
                    _bind_select(sub)
            else:
                _bind_select(child)

    def _selected_product_id(self):
        return self._selected_product_pid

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
            messagebox.showwarning("Ошибка", "Выберите товар в каталоге (клик по плашке)")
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
            messagebox.showwarning("Ошибка", "Выберите товар в каталоге (клик по плашке)")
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
