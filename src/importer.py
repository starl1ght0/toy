import hashlib
import os
import re
import sqlite3
import sys
from typing import Dict, List, Optional, Tuple

from .xlsx_reader import excel_date_to_str, read_xlsx, rows_to_dicts, to_float, to_int

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
    IMPORT_DIR = os.path.join(sys._MEIPASS, "import")
else:
    module_import = os.path.join(BASE_DIR, "Модуль 1", "import")
    local_import = os.path.join(BASE_DIR, "import")
    if os.path.isdir(local_import):
        IMPORT_DIR = local_import
    elif os.path.isdir(module_import):
        IMPORT_DIR = module_import
    else:
        IMPORT_DIR = local_import


def _hash_password(pw: str) -> str:
    return hashlib.sha256(str(pw).encode("utf-8")).hexdigest()


def _norm_role(value: str) -> str:
    v = str(value).strip().lower()
    if "админ" in v:
        return "admin"
    if "менедж" in v:
        return "manager"
    if "клиент" in v or "авториз" in v:
        return "client"
    return "client"


def _maybe_already_imported(conn: sqlite3.Connection) -> bool:
    products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    return products > 0 or users > 0


def _resolve_product_image(
    photo_value,
    image_by_num: Dict[int, str],
    sku: Optional[str],
) -> Optional[str]:
    if photo_value is not None and str(photo_value).strip():
        raw = str(photo_value).strip()
        if not re.search(r"\.(jpg|jpeg|png)$", raw, re.IGNORECASE):
            if re.fullmatch(r"\d+", raw):
                raw = f"{raw}.jpg"
        for candidate in (raw, raw.lower(), raw.upper()):
            path = os.path.join(IMPORT_DIR, candidate)
            if os.path.isfile(path):
                return os.path.basename(path)
        m = re.search(r"(\d+)", raw)
        if m:
            found = image_by_num.get(int(m.group(1)))
            if found:
                return found

    if sku:
        m = re.search(r"(\d+)", str(sku))
        if m:
            found = image_by_num.get(int(m.group(1)))
            if found:
                return found
    return None


def _parse_order_articles(raw: str) -> List[Tuple[str, int]]:
    parts = [p.strip() for p in str(raw).split(",") if p.strip()]
    items: List[Tuple[str, int]] = []
    i = 0
    while i < len(parts):
        sku = parts[i]
        qty = to_int(parts[i + 1], 1) if i + 1 < len(parts) else 1
        items.append((sku, qty))
        i += 2
    return items


def import_all(conn: sqlite3.Connection) -> Tuple[bool, List[str]]:
    messages: List[str] = []
    if _maybe_already_imported(conn):
        messages.append("Импорт пропущен: данные уже загружены.")
        return False, messages

    # --- пользователи ---
    users_path = os.path.join(IMPORT_DIR, "user_import.xlsx")
    users = rows_to_dicts(read_xlsx(users_path))
    inserted_users = 0
    for row in users:
        login = str(row.get("Логин", "")).strip()
        if not login:
            continue
        pw = str(row.get("Пароль", "")).strip()
        if not pw:
            continue
        pw_hash = _hash_password(pw)
        role = _norm_role(row.get("Роль сотрудника", "client"))
        full_name = str(row.get("ФИО", "")).strip()
        conn.execute(
            """
            INSERT OR IGNORE INTO users(login, password_hash, full_name, role)
            VALUES (?,?,?,?)
            """,
            (login, pw_hash, full_name, role),
        )
        inserted_users += 1
    messages.append(f"Импортировано пользователей: {inserted_users}")

    # --- пункты выдачи ---
    pickup_path = os.path.join(IMPORT_DIR, "Пункты выдачи_import.xlsx")
    pickup_rows = read_xlsx(pickup_path)
    inserted_pp = 0
    for idx, row in enumerate(pickup_rows, start=1):
        address = str(row[0]).strip() if row else ""
        if not address:
            continue
        conn.execute(
            "INSERT INTO pickup_points(id, name, address) VALUES (?,?,?)",
            (idx, f"Пункт выдачи №{idx}", address),
        )
        inserted_pp += 1
    messages.append(f"Импортировано пунктов выдачи: {inserted_pp}")

    # --- товары ---
    products_path = os.path.join(IMPORT_DIR, "Tovar.xlsx")
    products = rows_to_dicts(read_xlsx(products_path))
    image_files = [
        f
        for f in os.listdir(IMPORT_DIR)
        if re.fullmatch(r"\d+\.(jpg|jpeg|png|JPG|JPEG|PNG)", f, flags=re.IGNORECASE)
    ]
    image_by_num = {int(re.findall(r"(\d+)", f)[0]): f for f in image_files}

    inserted_products = 0
    for row in products:
        name = str(row.get("Наименование товара", "")).strip()
        if not name:
            continue
        sku = str(row.get("Артикул", "")).strip() or None
        price = to_float(row.get("Цена", 0))
        qty = to_int(row.get("Кол-во на складе", 0))
        discount = to_float(row.get("Действующая скидка", 0))
        description = str(row.get("Описание товара", "")).strip() or None
        unit = str(row.get("Единица измерения", "")).strip() or None
        supplier = str(row.get("Поставщик", "")).strip() or None
        manufacturer = str(row.get("Производитель", "")).strip() or None
        category = str(row.get("Категория товара", "")).strip() or None
        image_file = _resolve_product_image(row.get("Фото"), image_by_num, sku)

        conn.execute(
            """
            INSERT INTO products(
                sku, name, description, unit, supplier, manufacturer, category,
                price, quantity, image_file, discount_percent
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(sku) DO UPDATE SET
                name=excluded.name,
                description=excluded.description,
                unit=excluded.unit,
                supplier=excluded.supplier,
                manufacturer=excluded.manufacturer,
                category=excluded.category,
                price=excluded.price,
                quantity=excluded.quantity,
                image_file=excluded.image_file,
                discount_percent=excluded.discount_percent
            """,
            (
                sku,
                name,
                description,
                unit,
                supplier,
                manufacturer,
                category,
                price,
                qty,
                image_file,
                discount,
            ),
        )
        inserted_products += 1
    messages.append(f"Импортировано товаров: {inserted_products}")

    # --- заказы ---
    orders_path = os.path.join(IMPORT_DIR, "Заказ_import.xlsx")
    orders = rows_to_dicts(read_xlsx(orders_path))

    user_by_name = {
        (full_name or "").strip(): uid
        for uid, full_name in conn.execute("SELECT id, full_name FROM users")
    }
    sku_to_id = {
        str(sku): pid for pid, sku in conn.execute("SELECT id, sku FROM products") if sku
    }
    sku_to_price = {
        str(sku): price for price, sku in conn.execute("SELECT price, sku FROM products") if sku
    }

    inserted_orders = 0
    for row in orders:
        oid = to_int(row.get("Номер заказа", 0))
        if oid <= 0:
            continue

        client_name = str(row.get("ФИО авторизированного клиента", "")).strip()
        user_id = user_by_name.get(client_name)
        pickup_idx = to_int(row.get("Адрес пункта выдачи", 0))
        pickup_id = pickup_idx if pickup_idx > 0 else None

        status_raw = str(row.get("Статус заказа", "Новый")).strip().lower()
        if "заверш" in status_raw:
            status = "completed"
        elif "нов" in status_raw:
            status = "new"
        else:
            status = status_raw or "new"

        order_date = excel_date_to_str(row.get("Дата заказа"))
        delivery_date = excel_date_to_str(row.get("Дата доставки"))
        pickup_code = str(row.get("Код для получения", "")).strip()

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
                order_date,
                delivery_date,
                pickup_code,
                client_name,
            ),
        )

        conn.execute("DELETE FROM order_items WHERE order_id=?", (oid,))
        for sku, qty in _parse_order_articles(row.get("Артикул заказа", "")):
            product_id = sku_to_id.get(sku)
            if not product_id:
                continue
            unit_price = sku_to_price.get(sku, 0.0)
            conn.execute(
                """
                INSERT INTO order_items(order_id, product_id, quantity, unit_price)
                VALUES (?,?,?,?)
                """,
                (oid, product_id, qty, unit_price),
            )

        inserted_orders += 1

    conn.commit()
    messages.append(f"Импортировано заказов: {inserted_orders}")
    return True, messages
