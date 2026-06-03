from src.db import db_conn
from src.importer import import_all
from src.ui_login import LoginWindow
from src.ui_main import MainWindow


def main():
    with db_conn() as conn:
        try:
            did_import, messages = import_all(conn)
            if messages:
                for msg in messages:
                    print(msg)
        except Exception as exc:
            print("[ОШИБКА импорта]", exc)

    def on_success(user):
        app = MainWindow(user)
        app.mainloop()

    root = LoginWindow(on_success=on_success)
    root.mainloop()


if __name__ == "__main__":
    main()
