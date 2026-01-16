import sys
import sqlite3
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QLineEdit, QComboBox, QFrame, QScrollArea, QTableWidget,
    QProgressBar, QTableWidgetItem, QStackedWidget, QMessageBox, QHeaderView
)
from PyQt5.QtGui import QFont, QPixmap, QIcon, QColor, QPalette
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QTimer

from database import init_books_table, seed_books,get_books, migrate_books_table, get_active_loans, mark_loan_returned, get_books_filtered, get_library_stats, get_borrowed_books_count
from book_card import BookCard
from book_details import BookDetails

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar,
    QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont, QIcon, QPixmap


from PyQt5.QtWidgets import QWidget, QVBoxLayout, QScrollArea, QHBoxLayout, QPushButton, QLabel
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap, QIcon

class BooksCarousel(QWidget):
    def __init__(self, books):
        super().__init__()
        self.books = books
        self.init_ui()

    def init_ui(self):
        self.setMinimumHeight(200)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Scroll Area
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("border: none;")

        # Container for books
        self.container = QWidget()
        self.h_layout = QHBoxLayout(self.container)
        self.h_layout.setContentsMargins(15, 0, 15, 0)
        self.h_layout.setSpacing(15)

        # Add book cards
        for book in self.books:
            card = QLabel(f"📖 {book['title']}")
            card.setFixedSize(120, 160)
            card.setAlignment(Qt.AlignCenter)
            card.setStyleSheet("""
                background: rgba(255, 255, 255, 0.85);
                border-radius: 10px;
                font: 11pt "Segoe UI";
            """)
            self.h_layout.addWidget(card)

        self.scroll_area.setWidget(self.container)
        main_layout.addWidget(self.scroll_area)

        # Arrow Buttons overlayed
        self.left_btn = QPushButton(self)
        self.left_btn.setIcon(self.load_icon("assets/arrow-left.png"))
        self.left_btn.setFixedSize(40, 140)
        self.left_btn.setStyleSheet("""
            background: rgba(255,255,255,0.3);
            border: none;
            border-radius: 20px;
        """)
        self.left_btn.clicked.connect(lambda: self.scroll(-200))
        self.left_btn.raise_()  # bring on top

        self.right_btn = QPushButton(self)
        self.right_btn.setIcon(self.load_icon("assets/down.png"))
        self.right_btn.setFixedSize(40, 140)
        self.right_btn.setStyleSheet("""
            background: rgba(255,255,255,0.3);
            border: none;
            border-radius: 20px;
        """)
        self.right_btn.clicked.connect(lambda: self.scroll(200))
        self.right_btn.raise_()  # bring on top

    def resizeEvent(self, event):
        """Position the arrows at the left/right edges on resize"""
        h = self.height()
        self.left_btn.move(0, (h - self.left_btn.height()) // 2)
        self.right_btn.move(self.width() - self.right_btn.width(), (h - self.right_btn.height()) // 2)
        super().resizeEvent(event)

    def scroll(self, distance):
        bar = self.scroll_area.horizontalScrollBar()
        bar.setValue(bar.value() + distance)

    @staticmethod
    def load_icon(path, size=(30, 30)):
        pix = QPixmap(path)
        if pix.isNull():
            print(f"Icon not found: {path}")
            pix = QPixmap(size[0], size[1])
            pix.fill(Qt.gray)
        return QIcon(pix.scaled(size[0], size[1], Qt.KeepAspectRatio, Qt.SmoothTransformation))

DB_PATH = "library.db"  # replace with your actual DB path

class ReadingInsightsPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.apply_style()

        # Auto-refresh every 1 second
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)
        self.refresh()

   #Database functions
    def get_library_stats(self):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()

        # Total books (sum of quantities)
        cur.execute("SELECT SUM(quantity) FROM books")
        total = cur.fetchone()[0] or 0

        # Borrowed books count (loans not returned)
        cur.execute("SELECT COUNT(*) FROM loans WHERE returned = 0")
        borrowed = cur.fetchone()[0] or 0

        # Available books (total - borrowed)
        available = total - borrowed

        # Books due within 3 days
        cur.execute("""
            SELECT COUNT(*) FROM loans
            WHERE return_date <= date('now', '+3 days')
            AND returned = 0
        """)
        due_soon = cur.fetchone()[0] or 0

        conn.close()

        return {
            "total": total,
            "available": available,
            "borrowed": borrowed,
            "due_soon": due_soon
        }


    def get_borrowed_books_count(self):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM loans WHERE returned = 0")
        count = cur.fetchone()[0] or 0
        conn.close()
        return count

    #  Refresh panel
    def refresh(self):
        borrowed = self.get_borrowed_books_count()
        self.progress_bar.setValue(borrowed)
        self.progress_bar.setFormat(f"{borrowed} / 50")

        stats = self.get_library_stats()
        self.available_label.setText(f"🟢 Available: {stats.get('available', 0)}")
        self.borrowed_label.setText(f"🔴 Borrowed: {stats.get('borrowed', 0)}")
        self.due_label.setText(f"🟡 Due Soon: {stats.get('due', 0)}")

    # UI setup
    def init_ui(self):
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(15)

        # Reading Progress
        progress_frame = QFrame()
        progress_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        progress_layout = QVBoxLayout(progress_frame)
        progress_layout.setAlignment(Qt.AlignCenter)

        title = QLabel("📚 Reading Progress")
        title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        progress_layout.addWidget(title)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 50)
        self.progress_bar.setAlignment(Qt.AlignCenter)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setMinimumSize(150, 150)
        self.progress_bar.setMaximumSize(250, 250)
        self.progress_bar.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        progress_layout.addWidget(self.progress_bar)
        main_layout.addWidget(progress_frame)

        # ===== Library Stats =====
        stats_frame = QFrame()
        stats_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        stats_layout = QVBoxLayout(stats_frame)
        stats_layout.setSpacing(12)

        stats_title = QLabel("📊 Library Status")
        stats_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        stats_layout.addWidget(stats_title)

        self.available_label = QLabel()
        self.borrowed_label = QLabel()
        self.due_label = QLabel()
        for lbl in (self.available_label, self.borrowed_label, self.due_label):
            lbl.setFont(QFont("Segoe UI", 11))
            lbl.setWordWrap(True)
            stats_layout.addWidget(lbl)

        main_layout.addWidget(stats_frame)

        # Smart Tip
        tip_frame = QFrame()
        tip_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        tip_layout = QVBoxLayout(tip_frame)

        tip_title = QLabel("💡 Smart Tip")
        tip_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        tip_layout.addWidget(tip_title)

        self.tip_label = QLabel("You borrow more books on weekends.\nConsistency beats speed.")
        self.tip_label.setFont(QFont("Segoe UI", 11))
        self.tip_label.setWordWrap(True)
        tip_layout.addWidget(self.tip_label)

        main_layout.addWidget(tip_frame)
        main_layout.addStretch()

    # Style
    def apply_style(self):
        # Keep your current style intact
        self.setStyleSheet("""
            QWidget {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 rgba(255, 250, 230, 230),
                    stop:1 rgba(255, 245, 180, 230)
                );
                border-radius: 20px;
            }
        """)
        for frame in self.findChildren(QFrame):
            frame.setStyleSheet("""
                QFrame {
                    background: rgba(255, 255, 255, 0.85);
                    border-radius: 15px;
                    padding: 12px;
                }
            """)
        for label in self.findChildren(QLabel):
            label.setStyleSheet("color: #333;")
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border-radius: 90px;
                background-color: rgba(255, 255, 255, 0.2);
                color: #444;
                font-size: 16px;
                font-weight: bold;
            }
            QProgressBar::chunk {
                border-radius: 90px;
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #ffd166, stop:1 #ff7a18
                );
            }
        """)


class SideButton(QPushButton):
    def __init__(self, text, icon_path=None, font_size=20):
        super().__init__(text)
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(True)
        self.setFixedHeight(52)
        font = QFont("Arial", font_size, QFont.Bold)
        if icon_path:
            self.setIcon(QIcon(icon_path))
            self.setIconSize(QSize(30, 30))
        self.setStyleSheet("""
            QPushButton {
                padding-left: 24px;
                text-align: left;
                font-size: 30px;
                font-weight: 700;
                color: #444;
                border: none;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #fff3e6;
                color: #ff7a18;
                font-weight: bold;
            }
            QPushButton:checked {
                background-color: #ff7a18;
                color: white;
            }
        """)

class HorizontalScrollArea(QScrollArea):
    def wheelEvent(self, event):
        self.horizontalScrollBar().setValue(
            self.horizontalScrollBar().value() - event.angleDelta().y()
        )

# Main Dashboard
class LibraryDashboard(QWidget):
    def __init__(self, username, role=None):
        super().__init__()
        self.setWindowTitle("LIBRARY MANAGEMENT SYSTEM")
        self.setWindowIcon(QIcon('assets/book_icon_1.png'))
        self.resize(1700, 900)
        self.username = username
        self.nav_buttons = []

        # Initialize DB & seed books
        init_books_table()
        seed_books()
        migrate_books_table()

        self.init_ui()

    def open_book_details(self, book):
        dialog = BookDetails(book)
        dialog.book_borrowed.connect(self.on_book_borrowed)
        dialog.exec_()

    def on_book_borrowed(self):
        self.reading_insights.refresh()
        self.refresh_dashboard_books()

    

    def refresh_dashboard_books(self):
        new_page = self.dashboard_page()
        self.pages.removeWidget(self.pages.widget(self.dashboard_index))
        self.pages.insertWidget(self.dashboard_index, new_page)
        self.pages.setCurrentIndex(self.dashboard_index)


    def switch_page(self, index, clicked_button):
        self.pages.setCurrentIndex(index)
        for btn in self.nav_buttons:
            btn.setChecked(False)
        clicked_button.setChecked(True)

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        # RIGHT PANEL – Reading Insights       
        main_layout.setContentsMargins(0, 0, 0, 0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setFixedWidth(500)
        sidebar.setStyleSheet("""
            QFrame {
                background: qlineargradient(spread:pad, x1:0, y1:0, x2:0, y2:1, stop:0 #667eea, stop:1 #7646a2);
                border-right: 2px solid #eee;
            }
        """)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setSpacing(70)

        logo_container = QLabel()
        logo_container.setFixedSize(300, 300)
        pixmap = QPixmap("assets/book_icon_1.png")
        if pixmap.isNull():
            pixmap = QPixmap(300, 300)
            pixmap.fill(Qt.gray)
        logo_container.setPixmap(pixmap.scaled(500, 500, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        sidebar_layout.addSpacing(70)
        sidebar_layout.addWidget(logo_container, alignment=Qt.AlignCenter)
        sidebar_layout.addSpacing(150)

        self.pages = QStackedWidget()
        self.nav_buttons = []

        nav_items = [
            ("Dashboard", "assets/home.png"),
           # ("Explore", "assets/icons/explore.png"),
            ("Go to Library", "assets/icons/library.png"),
          #  ("Recommendations", "assets/icons/recommend.png"),
         #   ("Reviews", "assets/report.png"),
            ("Favourites", "assets/icons/favourites.png"),
            ("Settings", "assets/settings.png"),
        ]

        for index, (name, icon) in enumerate(nav_items):
            btn = SideButton(name, icon)
            btn.clicked.connect(lambda _, i=index, b=btn: self.switch_page(i, b))
            sidebar_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        # Default active
        self.nav_buttons[0].setChecked(True)

        sidebar_layout.addStretch()

        logout = SideButton("Logout", "assets/icons/logout.png")
        logout.clicked.connect(self.logout)
        sidebar_layout.addWidget(logout)

        main_layout.addWidget(sidebar)

        # Main Content
        content = QFrame()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(20, 20, 20, 20)
        content_layout.setSpacing(20)

        # Top Bar
        top_bar = QHBoxLayout()
        search = QLineEdit()
        search.setPlaceholderText("Search using Title or Author")
        search.setFixedHeight(40)
        search.setStyleSheet("""
        QLineEdit {
            border-radius: 20px;
            padding-left: 15px;
            border: 1px solid #ddd;
        }
        QLineEdit:focus {
            border: 1px solid #ff7a18;
        }
    """)

        category = QComboBox()
        category.addItems(["Categories", "Fiction", "Science", "History"])
        category.setFixedHeight(40)
        category.setStyleSheet("""
            QComboBox {
                border-radius: 20px;
                padding-left: 10px;
                background: #fff;
                border: 1px solid #ddd;
            }
            QComboBox:hover {
                border: 1px solid #ff7a18;
            }
        """)
        search_btn = QPushButton("Search")
        search_btn.clicked.connect(
        lambda: self.apply_filter(
            search.text(),
            category.currentText()
    )
)

        search_btn.setStyleSheet(self.primary_button())
        search_btn.setStyleSheet("""
            QPushButton {
                background-color: #ff7a18;
                color: white;
                border-radius: 20px;
                padding: 10px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #e86a10;
            }
        """)
        top_bar.addWidget(search, 3)
        top_bar.addWidget(category, 1)
        top_bar.addWidget(search_btn)
        top_bar.addStretch()
        user = QLabel(f"? {self.username}")
        user.setFont(QFont("Arial", 12))
        top_bar.addWidget(user)

        content_layout.addLayout(top_bar)

        # Pages
        self.dashboard_widget = self.dashboard_page()
        self.search_results_widget = QWidget()

        self.pages.addWidget(self.dashboard_widget)      # index 0

        #self.pages.addWidget(QLabel("Explore Page"))
        self.pages.addWidget(QLabel("Library Page"))
        #self.pages.addWidget(QLabel("Recommendations Page"))
        #self.pages.addWidget(QLabel("Reviews Page"))
        self.pages.addWidget(QLabel("Favourites Page"))
        self.pages.addWidget(QLabel("Settings Page"))
        self.pages.addWidget(self.search_results_widget) # index 7
        self.dashboard_index = 0
        self.search_index = 7


        content_layout.addWidget(self.pages)
        main_layout.addWidget(content, 1)

    # Dashboard Page
    def dashboard_page(self):
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(20, 20, 20, 20)
        page_layout.setSpacing(20)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        content = QWidget()
        content_layout = QHBoxLayout(content)
        content_layout.setSpacing(40)
        content_layout.setAlignment(Qt.AlignTop)

        # LEFT PANEL
        left_layout = QVBoxLayout()
        left_layout.setSpacing(40)
        left_layout.setAlignment(Qt.AlignTop)

        trending_books = get_books(limit=8, randomize=True) or []
        new_books = get_books(limit=8, randomize=False) or []

        left_layout.addWidget(self.section("🔥 Trending Books", trending_books))
        left_layout.addWidget(self.section("🆕 Newly Added Books", new_books))

        # RIGHT PANEL
        right_layout = QVBoxLayout()
        right_layout.setSpacing(20)
        right_layout.setAlignment(Qt.AlignTop)

        self.reading_insights = ReadingInsightsPanel()
        right_layout.addWidget(self.reading_insights)
        right_layout.addWidget(self.return_table())
        right_layout.addStretch()

        #ASSEMBLE
        content_layout.addLayout(left_layout, 3)
        content_layout.addLayout(right_layout, 1)

        scroll.setWidget(content)
        page_layout.addWidget(scroll)

        return page


    def filter_books(self, text, category):
        self.apply_filter(text, category)


    def history_table(self):
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background:white;
                border-radius:12px;
                padding:12px;
            }
            QTableWidget {
                background:white;
                border:none;
                font-size:14px;
                gridline-color: #eee;
            }
            QHeaderView::section {
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #ff7a18, stop:1 #ffd6a0);
                color: white;
                padding: 6px;
                border: none;
                font-weight: bold;
                font-size: 14px;
                border-radius: 6px;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QTableWidget::item:selected {
                background-color: #fff3e6;
                color: #ff7a18;
            }
        """)
        layout = QVBoxLayout(frame)
        title = QLabel("📖 History of Books Visited")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)

        table = QTableWidget()
        table.setColumnCount(2)
        table.setHorizontalHeaderLabels(["Book Title", "Date Visited"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setAlternatingRowColors(True)
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.verticalHeader().setDefaultSectionSize(36)
        table.setFont(QFont("Arial", 12))
        table.setFixedHeight(220)

        data = [
            ("Harry Potter", "01/01/25"),
            ("Game of Thrones", "05/01/25"),
            ("Revenge Book 4", "08/01/25")
        ]

        table.setRowCount(len(data))
        for r, row in enumerate(data):
            for c, val in enumerate(row):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignCenter)
                table.setItem(r, c, item)

        layout.addWidget(table)
        return frame

    # Section Component
 
    def section(self, title, books):
        frame = QFrame()
        frame.setStyleSheet("QFrame { border: none; }")
        layout = QVBoxLayout(frame)
        layout.setSpacing(28)

        # Header
        header_bar = QFrame()
        header_bar.setStyleSheet("""
            QFrame {
                background: white;
                border-radius: 12px;
                padding: 14px 18px;
            }
        """)
        header = QLabel(title)
        header.setFont(QFont("Arial", 22, QFont.Bold))
        bar_layout = QHBoxLayout(header_bar)
        bar_layout.addWidget(header)
        layout.addWidget(header_bar)

        #Scroll Area
        scroll = HorizontalScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFixedHeight(420)  # matches card height

        container = QFrame()
        row = QHBoxLayout(container)
        row.setContentsMargins(10, 0, 10, 0)
        row.setSpacing(20)

        for book in books:
            card = BookCard(book)
            card.clicked.connect(self.open_book_details)
            row.addWidget(card)

        row.addStretch()
        scroll.setWidget(container)
        layout.addWidget(scroll)

        # Arrow Buttons
        left_btn = QPushButton(frame)
        left_btn.setIcon(QIcon("assets/down.png"))
        left_btn.setFixedSize(40, 160)
        left_btn.setStyleSheet("background: rgba(255,255,255,0.4); border-radius: 20px;")
        left_btn.clicked.connect(lambda: self.scroll_horizontal(scroll, -250))
        left_btn.raise_()

        right_btn = QPushButton(frame)
        right_btn.setIcon(QIcon("assets/down.png"))
        right_btn.setFixedSize(40, 160)
        right_btn.setStyleSheet("background: rgba(255,255,255,0.4); border-radius: 20px;")
        right_btn.clicked.connect(lambda: self.scroll_horizontal(scroll, 250))
        right_btn.raise_()

        # Position arrows on resize
        def position_arrows():
            h = scroll.height()
            left_btn.move(0, 430)
            right_btn.move(1760, 430)

        scroll.resizeEvent = lambda event: position_arrows()

        return frame

    #Helper function
    def scroll_horizontal(self, scroll_area, distance):
        bar = scroll_area.horizontalScrollBar()
        bar.setValue(bar.value() + distance)



    # Return Table

    def return_table(self):
        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background:white;
                border-radius:12px;
                padding:1px;
            }
            QTableWidget {
                background:white;
                border:none;
                font-size:14px;
                gridline-color: #eee;
            }
            QHeaderView::section {
                background-color: qlineargradient(spread:pad, x1:0, y1:0, x2:1, y2:0, stop:0 #ff7a18, stop:1 #ffd6a0);
                color: white;
                padding: 6px;
                border: none;
                font-weight: bold;
                font-size: 14px;
                border-radius: 6px;
            }
            QTableWidget::item {
                padding: 8px;
            }
            QTableWidget::item:selected {
                background-color: #fff3e6;
                color: #ff7a18;
            }
        """)
        layout = QVBoxLayout(frame)
        title = QLabel("📅 Book Return Dates")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)

        table = QTableWidget()
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels(["Book Title", "Due Date", "Late Fees"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setAlternatingRowColors(True)
        table.setStyleSheet(table.styleSheet() + """
            QTableWidget {
                alternate-background-color: #fff7f0;
            }
        """)
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setFixedHeight(220)  # increase height if needed

        data = [
            ("Harry Potter", "14/02/25", "$500"),
            ("Game of Thrones", "18/02/25", "$0"),
            ("Revenge Book 4", "20/02/25", "$300")
        ]

        table.setRowCount(len(data))
        for r, row in enumerate(data):
            for c, val in enumerate(row):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignCenter)
                table.setItem(r, c, item)

        layout.addWidget(table)
        return frame
    def apply_filter(self, text, category):
        books = get_books_filtered(text, category)

        new_search_page = self.dashboard_page_filtered(books)

        # Replace ONLY the search page
        self.pages.removeWidget(self.pages.widget(self.search_index))
        self.pages.insertWidget(self.search_index, new_search_page)

        self.pages.setCurrentIndex(self.search_index)

        # Update sidebar highlight
        for btn in self.nav_buttons:
            btn.setChecked(False)

    def dashboard_page_filtered(self, books):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(20)

        header = QHBoxLayout()

        title = QLabel("🔍 Search Results")
        title.setFont(QFont("Arial", 20, QFont.Bold))

        back_btn = QPushButton("← Back to Dashboard")
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #ff7a18;
                font-weight: bold;
                border: none;
            }
            QPushButton:hover {
                text-decoration: underline;
            }
        """)
        back_btn.clicked.connect(self.back_to_dashboard)

        header.addWidget(title)
        header.addStretch()
        header.addWidget(back_btn)

        layout.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setAlignment(Qt.AlignTop)

        content_layout.addWidget(
            self.section("Results", books)
        )

        scroll.setWidget(content)
        layout.addWidget(scroll)

        return page

    def back_to_dashboard(self):
        self.pages.setCurrentIndex(self.dashboard_index)

        # Restore sidebar highlight (Dashboard button)
        for btn in self.nav_buttons:
            btn.setChecked(False)

        self.nav_buttons[0].setChecked(True)

    # Logout
    def logout(self):
        if QMessageBox.question(self, "Logout", "Are you sure you want to logout?",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            QApplication.quit()

    # Button Style
    def primary_button(self):
        return """
        QPushButton {
            background-color: #ff7a18;
            color: white;
            padding: 10px 20px;
            border-radius: 20px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #e86a10;
        }
        """
print('Dashboard window created successfylly')

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = LibraryDashboard("Libarian")
    win.show()
    sys.exit(app.exec_())
