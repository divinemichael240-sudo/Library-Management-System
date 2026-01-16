from PyQt5.QtWidgets import (
    QDialog, QLabel, QPushButton, QHBoxLayout, QVBoxLayout,
    QFrame, QDateEdit, QMessageBox, QTextEdit, QScrollArea
)
from PyQt5.QtGui import QPixmap, QFont
from PyQt5.QtCore import Qt, QDate, pyqtSignal
from database import borrow_book, add_to_favourites
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class BookReaderDialog(QDialog):
    """Book reader dialog with scrollable text"""
    def __init__(self, book, parent=None):
        super().__init__(parent)
        self.book = book
        self.setWindowTitle(f"Reading: {book['title']}")
        self.resize(3000, 3000)
        self.setStyleSheet("""
            QDialog {
                background: #1a1d29;
            }
        """)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(24)
        
        # Header
        header = QHBoxLayout()
        title = QLabel(self.book['title'])
        title.setFont(QFont("poppins", 24, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")
        
        close_btn = QPushButton("✕ Close")
        close_btn.setFixedHeight(90)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.close)
        close_btn.setStyleSheet("""
            QPushButton {
                background: #252836;
                color: #8b92b0;
                padding: 0 24px;
                border-radius: 10px;
                font-weight: bold;
                font-size: 16px;
                border: 1px solid #2a2d3a;
            }
            QPushButton:hover {
                background: #2a2d3a;
                color: white;
            }
        """)
        
        header.addWidget(title)
        header.addStretch()
        header.addWidget(close_btn)
        layout.addLayout(header)
        
        # Book cover (smaller)
        cover_container = QFrame()
        cover_container.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 12px;
                padding: 20px;
            }
        """)
        cover_layout = QHBoxLayout(cover_container)
        cover_layout.setAlignment(Qt.AlignCenter)
        
        cover = QLabel()
        cover.setFixedSize(200, 280)
        cover.setAlignment(Qt.AlignCenter)
        cover.setStyleSheet("border-radius: 8px; background: #1e2130;")
        
        cover_path = self.book.get("cover", "")
        abs_path = os.path.join(BASE_DIR, cover_path.replace("/", os.sep))
        if not os.path.exists(abs_path):
            abs_path = os.path.join(BASE_DIR, "assets/bell.jpg")
        
        pixmap = QPixmap(abs_path)
        cover.setPixmap(
            pixmap.scaled(
                cover.width(),
                cover.height(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )
        cover_layout.addWidget(cover)
        layout.addWidget(cover_container)
        
        # Book content (scrollable)
        content_frame = QFrame()
        content_frame.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 12px;
                padding: 30px;
            }
        """)
        content_layout = QVBoxLayout(content_frame)
        
        content_title = QLabel("Book Content")
        content_title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        content_title.setStyleSheet("color: white; background: transparent;")
        content_layout.addWidget(content_title)
        
        # Scrollable text area
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        book_content = self.book.get("content", "No content available for this book.")
        text_edit.setPlainText(book_content)
        text_edit.setStyleSheet("""
            QTextEdit {
                background: #1e2130;
                border: 1px solid #2a2d3a;
                border-radius: 10px;
                padding: 20px;
                color: white;
                font-size: 42px;
                font-family: "Georgia", serif;
                line-height: 1.6;
            }
            QScrollBar:vertical {
                background: #1e2130;
                width: 25px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background: #667eea;
                border-radius: 6px;
                min-height: 60px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        content_layout.addWidget(text_edit)
        layout.addWidget(content_frame)


class BookDetails(QDialog):
    book_borrowed = pyqtSignal()
    favourite_added = pyqtSignal()
    
    def __init__(self, book, card=None, user_id=1):
        super().__init__()
        self.book = book
        self.card = card
        self.user_id = user_id
        
        # Ensure 'available' key exists
        if 'available' not in self.book:
            # Check availability from database
            import sqlite3
            conn = sqlite3.connect("library.db")
            cur = conn.cursor()
            cur.execute("""
                SELECT (b.quantity - COUNT(l.id)) AS available
                FROM books b
                LEFT JOIN loans l ON b.id = l.book_id AND l.returned = 0
                WHERE b.id = ?
                GROUP BY b.id
            """, (self.book['id'],))
            result = cur.fetchone()
            conn.close()
            self.book['available'] = result[0] > 0 if result else True
        
        self.setWindowTitle("Book Details - LibraryOS")
        self.resize(1900, 900)
        self.setStyleSheet("""
            QDialog {
                background: #1a1d29;
            }
        """)
        self.init_ui()

    def init_ui(self):
        main = QHBoxLayout(self)
        main.setSpacing(48)
        main.setContentsMargins(48, 48, 48, 48)

        # LEFT: COVER IMAGE
        cover_container = QFrame()
        cover_container.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 12px;
                padding: 1px;
            }
        """)
        cover_layout = QVBoxLayout(cover_container)
        
        cover = QLabel()
        cover.setFixedSize(500, 650)
        cover.setAlignment(Qt.AlignCenter)
        cover.setStyleSheet("border-radius: 8px; background: #1e2130;")

        cover_path = self.book.get("cover", "")
        abs_path = os.path.join(BASE_DIR, cover_path.replace("/", os.sep))
        if not os.path.exists(abs_path):
            abs_path = os.path.join(BASE_DIR, "assets/bell.jpg")

        pixmap = QPixmap(abs_path)
        cover.setPixmap(
            pixmap.scaled(
                cover.width(),
                cover.height(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation
            )
        )
        cover_layout.addWidget(cover)
        main.addWidget(cover_container)

        # RIGHT: DETAILS
        right = QVBoxLayout()
        right.setSpacing(24)

        # Title
        title = QLabel(self.book["title"])
        title.setFont(QFont("Segoe UI", 32, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")
        title.setWordWrap(True)

        # Author
        author = QLabel(f"by {self.book['author']}")
        author.setFont(QFont("Segoe UI", 6))
        author.setStyleSheet("color: #8b92b0; background: transparent;")

        # Status Badge
        self.status_label = QLabel(
            "Available" if self.book["available"] else "Currently Borrowed"
        )
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setFixedWidth(200)
        self.status_label.setFixedHeight(44)
        self.update_status_style()

        # Description Frame
        desc_frame = QFrame()
        desc_frame.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-left: 4px solid #667eea;
                border-radius: 12px;
                padding: 24px;
            }
        """)
        desc_layout = QVBoxLayout(desc_frame)
        
        desc_title = QLabel("Description")
        desc_title.setFont(QFont("Segoe UI", 9, QFont.Bold))
        desc_title.setStyleSheet("color: white; background: transparent;")
        
        desc_label = QLabel(self.book.get("description", "No description available."))
        desc_label.setWordWrap(True)
        desc_label.setFont(QFont("Segoe UI", 14))
        desc_label.setStyleSheet("color: #8b92b0; background: transparent;")
        
        desc_layout.addWidget(desc_title)
        desc_layout.addWidget(desc_label)

        # Return Date Section
        date_frame = QFrame()
        date_frame.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 12px;
                padding: 20px;
            }
        """)
        date_layout = QVBoxLayout(date_frame)
        
        date_label = QLabel("Return Date")
        date_label.setFont(QFont("Segoe UI", 16, QFont.Bold))
        date_label.setStyleSheet("color: white; background: transparent;")
        
        self.return_date_edit = QDateEdit()
        self.return_date_edit.setDate(QDate.currentDate().addDays(14))
        self.return_date_edit.setCalendarPopup(True)
        self.return_date_edit.setFixedHeight(48)
        self.return_date_edit.setStyleSheet("""
            QDateEdit {
                background: #1e2130;
                border: 1px solid #2a2d3a;
                border-radius: 10px;
                padding: 0 16px;
                color: white;
                font-size: 24px;
            }
            QDateEdit:hover {
                border: 1px solid #667eea;
            }
            QDateEdit::drop-down {
                border: none;
                width: 30px;
            }
            QDateEdit::down-arrow {
                image: none;
                border: none;
            }
            QCalendarWidget {
                background: #252836;
                color: white;
            }
            QCalendarWidget QWidget {
                background: #252836;
                color: white;
            }
            QCalendarWidget QAbstractItemView {
                background: #1e2130;
                color: white;
                selection-background-color: #667eea;
                border: 1px solid #2a2d3a;
                border-radius: 8px;
            }
            QCalendarWidget QToolButton {
                background: #1e2130;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px;
            }
            QCalendarWidget QToolButton:hover {
                background: #667eea;
            }
            QCalendarWidget QMenu {
                background: #252836;
                color: white;
            }
            QCalendarWidget QSpinBox {
                background: #1e2130;
                color: white;
                border: 1px solid #2a2d3a;
                border-radius: 4px;
                padding: 4px;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background: #1e2130;
            }
        """)
        
        date_layout.addWidget(date_label)
        date_layout.addWidget(self.return_date_edit)

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(16)
        
        borrow_btn = QPushButton("Borrow Book")
        borrow_btn.setFixedHeight(52)
        borrow_btn.setCursor(Qt.PointingHandCursor)
        borrow_btn.setEnabled(self.book["available"])
        borrow_btn.clicked.connect(self.borrow_book)

        read_btn = QPushButton("📖 Read Book")
        read_btn.setFixedHeight(52)
        read_btn.setCursor(Qt.PointingHandCursor)
        read_btn.clicked.connect(self.read_book)

        favourite_btn = QPushButton("⭐ Add to Favorites")
        favourite_btn.setFixedHeight(52)
        favourite_btn.setCursor(Qt.PointingHandCursor)
        favourite_btn.clicked.connect(self.add_to_favourite)

        close_btn = QPushButton("✕ Close")
        close_btn.setFixedHeight(52)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.close)

        # Button Styles
        borrow_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:1 #764ba2
                );
                color: white;
                padding: 0 28px;
                border-radius: 10px;
                font-weight: bold;
                font-size: 27px;
                border: none;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #7688f0, stop:1 #8555b0
                );
            }
            QPushButton:disabled {
                background: #2a2d3a;
                color: #6b7280;
            }
        """)
        
        read_btn.setStyleSheet("""
            QPushButton {
                background: #252836;
                color: white;
                padding: 0 28px;
                border-radius: 10px;
                font-weight: bold;
                font-size: 27px;
                border: 2px solid #22c55e;
            }
            QPushButton:hover {
                background: #22c55e;
            }
        """)
        
        favourite_btn.setStyleSheet("""
            QPushButton {
                background: #252836;
                color: white;
                padding: 0 28px;
                border-radius: 10px;
                font-weight: bold;
                font-size: 27px;
                border: 2px solid #667eea;
            }
            QPushButton:hover {
                background: #667eea;
            }
        """)
        
        close_btn.setStyleSheet("""
            QPushButton {
                background: #252836;
                color: #8b92b0;
                padding: 0 28px;
                border-radius: 10px;
                font-weight: bold;
                font-size: 27px;
                border: 1px solid #2a2d3a;
            }
            QPushButton:hover {
                background: #2a2d3a;
                color: white;
            }
        """)

        btn_row.addWidget(borrow_btn)
        btn_row.addWidget(read_btn)
        btn_row.addWidget(favourite_btn)
        btn_row.addWidget(close_btn)

        # ADD TO RIGHT LAYOUT
        right.addWidget(title)
        right.addWidget(author)
        right.addWidget(self.status_label)
        right.addSpacing(12)
        right.addWidget(desc_frame)
        right.addWidget(date_frame)
        right.addSpacing(16)
        right.addLayout(btn_row)
        right.addStretch()

        main.addLayout(right, 1)

    def update_status_style(self):
        is_available = self.book["available"]
        bg_color = "rgba(34, 197, 94, 0.2)" if is_available else "rgba(251, 146, 60, 0.2)"
        text_color = "#22c55e" if is_available else "#fb923c"
        
        self.status_label.setStyleSheet(f"""
            QLabel {{
                padding: 12px 20px;
                border-radius: 12px;
                font-weight: bold;
                font-size: 19px;
                color: {text_color};
                background: {bg_color};
            }}
        """)

    def read_book(self):
        """Open book reader dialog"""
        reader = BookReaderDialog(self.book, self)
        reader.exec_()

    def borrow_book(self):
        from datetime import date
        
        selected_date = self.return_date_edit.date()
        return_date = date(selected_date.year(), selected_date.month(), selected_date.day()).isoformat()

        success = borrow_book(self.book["id"], self.user_id, return_date)
        if success:
            self.book["available"] = False
            self.book_borrowed.emit()
            self.update_status_style()

            if self.card:
                self.card.book["available"] = False
                self.card.update_availability_badge()

            msg = QMessageBox(self)
            msg.setWindowTitle("Success")
            msg.setText(f"✅ {self.book['title']} borrowed successfully!")
            msg.setInformativeText(f"Please return by {self.return_date_edit.date().toString('dd/MM/yyyy')}")
            msg.setIcon(QMessageBox.Information)
            msg.setStyleSheet("""
                QMessageBox {
                    background: #1a1d29;
                }
                QMessageBox QLabel {
                    color: white;
                    font-size: 27px;
                    background: transparent;
                }
                QMessageBox QPushButton {
                    background: qlineargradient(
                        x1:0, y1:0, x2:1, y2:0,
                        stop:0 #667eea, stop:1 #764ba2
                    );
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 10px 24px;
                    font-weight: bold;
                    font-size: 27px;
                    min-width: 90px;
                }
                QMessageBox QPushButton:hover {
                    background: qlineargradient(
                        x1:0, y1:0, x2:1, y2:0,
                        stop:0 #7688f0, stop:1 #8555b0
                    );
                }
            """)
            msg.exec_()
            # Don't close the dialog - let user close it manually
        else:
            msg = QMessageBox(self)
            msg.setWindowTitle("Unavailable")
            msg.setText("⚠️ This book is currently not available.")
            msg.setIcon(QMessageBox.Warning)
            msg.setStyleSheet("""
                QMessageBox {
                    background: #1a1d29;
                }
                QMessageBox QLabel {
                    color: white;
                    font-size: 27px;
                    background: transparent;
                }
                QMessageBox QPushButton {
                    background: #fb923c;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 10px 24px;
                    font-weight: bold;
                    font-size: 27px;
                    min-width: 90px;
                }
                QMessageBox QPushButton:hover {
                    background: #ff9f50;
                }
            """)
            msg.exec_()

    def add_to_favourite(self):
        success = add_to_favourites(self.user_id, self.book["id"])
        if success:
            msg = QMessageBox(self)
            msg.setWindowTitle("Favorites")
            msg.setText(f"⭐ {self.book['title']} added to your favorites!")
            msg.setIcon(QMessageBox.Information)
            # Emit signal to refresh favourites table
            self.favourite_added.emit()
        else:
            msg = QMessageBox(self)
            msg.setWindowTitle("Already Added")
            msg.setText(f"📚 {self.book['title']} is already in your favorites!")
            msg.setIcon(QMessageBox.Information)
        
        msg.setStyleSheet("""
            QMessageBox {
                background: #1a1d29;
            }
            QMessageBox QLabel {
                color: white;
                font-size: 27px;
                background: transparent;
            }
            QMessageBox QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:1 #764ba2
                );
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 24px;
                font-weight: bold;
                font-size: 27px;
                min-width: 90px;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #7688f0, stop:1 #8555b0
                );
            }
        """)
        msg.exec_()


print('Book details added successfully')