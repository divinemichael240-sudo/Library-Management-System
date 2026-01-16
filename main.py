import sys
from PyQt5.QtWidgets import QApplication
from database import init_books_table
from auth_window import AuthWindow

if __name__ == "__main__":
    init_books_table()

    app = QApplication(sys.argv)
    window = AuthWindow()
    window.show()
    sys.exit(app.exec_())
