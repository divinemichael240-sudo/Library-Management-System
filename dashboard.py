import sys
import sqlite3
from PyQt5.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout,
    QLineEdit, QComboBox, QFrame, QScrollArea, QTableWidget,
    QProgressBar, QTableWidgetItem, QStackedWidget, QMessageBox, QHeaderView,
    QSizePolicy, QButtonGroup, QGridLayout, QTextEdit
)
from PyQt5.QtGui import QFont, QPixmap, QIcon, QColor, QPalette
from PyQt5.QtCore import Qt, QSize, pyqtSignal, QTimer, QPropertyAnimation
from database import (init_books_table, seed_books, get_books, migrate_books_table, 
                     get_active_loans, mark_loan_returned, get_books_filtered, 
                     get_library_stats, get_borrowed_books_count, get_favourites,
                     get_user_borrowing_stats)
from book_card import BookCard
from book_details import BookDetails
from datetime import datetime

DB_PATH = "library.db"


class AutoScrollArea(QScrollArea):
    """Auto-scrolling horizontal scroll area for book carousels"""
    def __init__(self):
        super().__init__()
        self.scroll_timer = QTimer()
        self.scroll_timer.timeout.connect(self.auto_scroll)
        self.scroll_speed = 1
        self.is_hovering = False
        
    def auto_scroll(self):
        if not self.is_hovering:
            bar = self.horizontalScrollBar()
            if bar.value() >= bar.maximum():
                bar.setValue(0)
            else:
                bar.setValue(bar.value() + self.scroll_speed)
    
    def start_scrolling(self):
        self.scroll_timer.start(30)
    
    def stop_scrolling(self):
        self.scroll_timer.stop()
    
    def enterEvent(self, event):
        self.is_hovering = True
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        self.is_hovering = False
        super().leaveEvent(event)


class BooksCarousel(QWidget):
    def __init__(self, books):
        super().__init__()
        self.books = books
        self.init_ui()

    def init_ui(self):
        self.setMinimumHeight(280)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.scroll_area = AutoScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("border: none;")

        self.container = QWidget()
        self.h_layout = QHBoxLayout(self.container)
        self.h_layout.setContentsMargins(15, 0, 15, 0)
        self.h_layout.setSpacing(15)

        for book in self.books:
            card = QLabel(f"{book['title']}")
            card.setFixedSize(180, 240)
            card.setAlignment(Qt.AlignCenter)
            card.setStyleSheet("""
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 10px;
                font: 14pt "Segoe UI";
                color: white;
            """)
            self.h_layout.addWidget(card)

        self.scroll_area.setWidget(self.container)
        main_layout.addWidget(self.scroll_area)
        
        # Start auto-scrolling
        self.scroll_area.start_scrolling()

    def scroll(self, distance):
        bar = self.scroll_area.horizontalScrollBar()
        bar.setValue(bar.value() + distance)


class ReadingInsightsPanel(QWidget):
    def __init__(self, user_id):
        super().__init__()
        self.user_id = user_id
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        self.init_ui()
        self.apply_style()

        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)
        self.refresh()

    def get_library_stats(self):
        return get_library_stats(self.user_id)

    def get_borrowed_books_count(self):
        return get_borrowed_books_count(self.user_id)

    def refresh(self):
        borrowed = self.get_borrowed_books_count()
        self.progress_bar.setValue(borrowed)
        self.progress_bar.setFormat(f"{borrowed} / 50")

        stats = self.get_library_stats()
        self.available_label.setText(f"Available: {stats.get('available', 0)}")
        self.borrowed_label.setText(f"Borrowed: {stats.get('borrowed', 0)}")
        self.due_label.setText(f"Due Soon: {stats.get('due_soon', 0)}")
        
        # Update smart tip
        self.update_smart_tip()

    def update_smart_tip(self):
        """Update smart tip with real data"""
        user_stats = get_user_borrowing_stats(self.user_id)
        
        if user_stats['total_borrowed'] == 0:
            tip = "Start borrowing books to build your reading habit!"
        elif user_stats['overdue'] > 0:
            tip = f"You have {user_stats['overdue']} overdue book(s). Return them soon to avoid fees."
        elif user_stats['favorite_category'] != "No data yet":
            tip = f"You love {user_stats['favorite_category']} books! Try exploring new genres."
        else:
            tip = "Consistency beats speed. Keep reading!"
        
        self.tip_label.setText(tip)

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(15)

        progress_frame = QFrame()
        progress_layout = QVBoxLayout(progress_frame)
        progress_layout.setAlignment(Qt.AlignCenter)

        title = QLabel("Reading Progress")
        title.setFont(QFont("Segoe UI", 700, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        progress_layout.addWidget(title)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 50)
        self.progress_bar.setAlignment(Qt.AlignCenter)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setMinimumSize(150, 150)
        self.progress_bar.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        progress_layout.addWidget(self.progress_bar)
        main_layout.addWidget(progress_frame)

        # Stats section
        stats_frame = QFrame()
        stats_layout = QVBoxLayout(stats_frame)
        stats_layout.setSpacing(16)

        stats_title = QLabel("Library Status")
        stats_title.setFont(QFont("Segoe UI", 90, QFont.Bold))
        stats_layout.addWidget(stats_title)

        self.available_label = QLabel()
        self.borrowed_label = QLabel()
        self.due_label = QLabel()
        for lbl in (self.available_label, self.borrowed_label, self.due_label):
            lbl.setFont(QFont("Segoe UI", 90))
            lbl.setWordWrap(True)
            stats_layout.addWidget(lbl)

        main_layout.addWidget(stats_frame)

        # Tip section
        tip_frame = QFrame()
        tip_layout = QVBoxLayout(tip_frame)

        tip_title = QLabel("Smart Tip")
        tip_title.setFont(QFont("Segoe UI", 18, QFont.Bold))
        tip_layout.addWidget(tip_title)

        self.tip_label = QLabel("Consistency beats speed.")
        self.tip_label.setFont(QFont("Segoe UI", 15))
        self.tip_label.setWordWrap(True)
        tip_layout.addWidget(self.tip_label)

        main_layout.addWidget(tip_frame)
        main_layout.addStretch()

    def apply_style(self):
        self.setStyleSheet("""
            QWidget {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 12px;
            }
        """)
        for frame in self.findChildren(QFrame):
            frame.setStyleSheet("""
                QFrame {
                    background: #1e2130;
                    border: 1px solid #2a2d3a;
                    border-radius: 12px;
                    padding: 16px;
                }
            """)
        for label in self.findChildren(QLabel):
            label.setStyleSheet("color: #fff; background: transparent; border: none;")
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border-radius: 75px;
                background-color: #1a1d29;
                color: white;
                font-size: 20px;
                font-weight: bold;
                border: 2px solid #2a2d3a;
            }
            QProgressBar::chunk {
                border-radius: 75px;
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:1 #764ba2
                );
            }
        """)


class SideButton(QPushButton):
    def __init__(self, text, icon_path=None):
        super().__init__(text)
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(True)
        self.setMinimumHeight(56)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        if icon_path:
            self.setIcon(QIcon(icon_path))
            self.setIconSize(QSize(28, 28))
        self.setStyleSheet("""
            QPushButton {
                padding: 12px 10px;
                text-align: left;
                font-size: 32px;
                font-weight: 600;
                color: #8b92b0;
                border: none;
                border-radius: 8px;
                background: transparent;
            }
            QPushButton:hover {
                background: #252836;
                color: #fff;
            }
            QPushButton:checked {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:1 #764ba2
                );
                color: white;
            }
        """)


class HorizontalScrollArea(QScrollArea):
    def wheelEvent(self, event):
        self.horizontalScrollBar().setValue(
            self.horizontalScrollBar().value() - event.angleDelta().y()
        )


class LibraryDashboard(QWidget):
    def __init__(self, username, role=None, user_id=None):
        super().__init__()
        self.setWindowTitle("Library Management System")
        self.setWindowIcon(QIcon('assets/book_icon_1.png'))
        screen = QApplication.primaryScreen().geometry()
        self.resize(int(screen.width() * 0.8), int(screen.height() * 0.85))
        self.username = username
        self.user_id = user_id
        self.nav_buttons = []
        
        # Notification settings
        self.notifications_enabled = True
        self.reminders_enabled = True
        
        # Load real stats
        self.load_dashboard_stats()

        # Apply dark theme
        self.setStyleSheet("""
            QWidget {
                background: #1a1d29;
                color: #fff;
                font-size: 30px;
            }
            QScrollBar:vertical {
                background: #1a1d29;
                width: 14px;
                border-radius: 7px;
            }
            QScrollBar::handle:vertical {
                background: #667eea;
                border-radius: 7px;
                min-height: 30px;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar:horizontal {
                background: #1a1d29;
                height: 14px;
                border-radius: 7px;
            }
            QScrollBar::handle:horizontal {
                background: #667eea;
                border-radius: 7px;
                min-width: 30px;
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0px;
            }
        """)

        init_books_table()
        seed_books()
        migrate_books_table()

        self.init_ui()

    def load_dashboard_stats(self):
        """Load real statistics from database"""
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        
        # Total books
        cur.execute("SELECT SUM(quantity) FROM books")
        self.total_books = cur.fetchone()[0] or 0
        
        # Active members (count of registered users)
        cur.execute("SELECT COUNT(*) FROM users")
        self.active_members = cur.fetchone()[0] or 0
        
        # Books currently borrowed by this user
        cur.execute("SELECT COUNT(*) FROM loans WHERE returned = 0 AND user_id = ?", (self.user_id,))
        self.books_borrowed = cur.fetchone()[0] or 0
        
        # Overdue items for this user
        cur.execute("""
            SELECT COUNT(*) FROM loans 
            WHERE returned = 0 AND return_date < date('now') AND user_id = ?
        """, (self.user_id,))
        self.overdue_items = cur.fetchone()[0] or 0
        
        conn.close()

    def open_book_details(self, book):
        dialog = BookDetails(book, user_id=self.user_id)
        dialog.book_borrowed.connect(self.on_book_borrowed)
        dialog.exec_()

    def on_book_borrowed(self):
        self.reading_insights.refresh()
        self.refresh_dashboard_books()
        self.load_dashboard_stats()
        # Update stats cards in dashboard
        self.update_dashboard_stats()
        # Refresh borrowing page if it exists
        if hasattr(self, 'borrowing_table_container'):
            self.load_borrowing_table()
        # Refresh favourites table
        if hasattr(self, 'dashboard_widget'):
            self.refresh_dashboard_books()

    def refresh_dashboard_books(self):
        new_page = self.dashboard_page()
        self.pages.removeWidget(self.pages.widget(self.dashboard_index))
        self.pages.insertWidget(self.dashboard_index, new_page)
        self.pages.setCurrentIndex(self.dashboard_index)
        for btn in self.nav_buttons:
            btn.setChecked(False)
        self.nav_buttons[0].setChecked(True)
        
    def update_dashboard_stats(self):
        """Update the stats cards in the dashboard"""
        self.load_dashboard_stats()
        # Force refresh of the current page if we're on dashboard
        if self.pages.currentIndex() == self.dashboard_index:
            self.refresh_dashboard_books()

    def switch_page(self, index, clicked_button):
        self.pages.setCurrentIndex(index)
        for btn in self.nav_buttons:
            btn.setChecked(False)
        clicked_button.setChecked(True)

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Title bar
        title_bar = QFrame()
        title_bar.setFixedHeight(44)
        title_bar.setStyleSheet("""
            QFrame {
                background: #151820;
                border-bottom: 1px solid #2a2d3a;
            }
        """)
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(20, 0, 20, 0)

        title_label = QLabel("Library Management System")
        title_label.setFont(QFont("Segoe UI", 12, QFont.DemiBold))
        title_label.setStyleSheet("color: white; background: transparent;")
        title_layout.addWidget(title_label, alignment=Qt.AlignCenter)
        
        title_layout.addStretch()
        main_layout.addWidget(title_bar)

        # Content area
        content_container = QHBoxLayout()
        content_container.setContentsMargins(0, 0, 0, 0)
        content_container.setSpacing(0)

        # Sidebar
        sidebar = QFrame()
        sidebar.setMinimumWidth(240)
        sidebar.setMaximumWidth(300)
        sidebar.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        sidebar.setStyleSheet("""
            QFrame {
                background: #1e2130;
                border-right: 1px solid #2a2d3a;
            }
        """)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(16, 28, 16, 28)
        sidebar_layout.setSpacing(8)

        # Logo
        logo_layout = QHBoxLayout()

        logo_icon = QLabel()
        pixmap = QPixmap("assets/logo.png")

        # Scale nicely without distortion
        pixmap = pixmap.scaled(
            308, 308,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        logo_icon.setPixmap(pixmap)
        logo_icon.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        logo_icon.setStyleSheet("background: transparent;")

        logo_layout.addWidget(logo_icon)
        logo_layout.addStretch()

        sidebar_layout.addLayout(logo_layout)
        sidebar_layout.addSpacing(40)

        self.pages = QStackedWidget()
        self.nav_buttons = []

        nav_items = [
            ("Dashboard", " "),
            ("Books", " "),
            ("Borrowing", " "),
            ("Settings", " "),
        ]

        for index, (name, icon) in enumerate(nav_items):
            btn = SideButton(f"{icon}  {name}")
            btn.clicked.connect(lambda _, i=index, b=btn: self.switch_page(i, b))
            sidebar_layout.addWidget(btn)
            self.nav_buttons.append(btn)

        self.nav_buttons[0].setChecked(True)
        sidebar_layout.addStretch()

        logout = SideButton("Logout")
        logout.clicked.connect(self.logout)
        sidebar_layout.addWidget(logout)

        content_container.addWidget(sidebar)

        # Main content
        content = QFrame()
        content.setStyleSheet("QFrame { background: #1a1d29; border: none; }")
        content.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        content_layout = QVBoxLayout(content)
        margin = int(self.width() * 0.02)
        content_layout.setContentsMargins(margin, margin, margin, margin)
        content_layout.setSpacing(24)

        # Top bar with search
        top_bar = QHBoxLayout()
        
        header_label = QLabel("Dashboard")
        header_label.setFont(QFont("Segoe UI", 36, QFont.Bold))
        header_label.setStyleSheet("color: white; background: transparent;")
        top_bar.addWidget(header_label)
        top_bar.addStretch()

        search = QLineEdit()
        search.setPlaceholderText("Search books or members...")
        search.setMinimumWidth(300)
        search.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        search.setMaximumWidth(600)
        search.setStyleSheet("""
            QLineEdit {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 12px;
                padding: 0 20px;
                color: white;
                font-size: 30px;
            }
            QLineEdit:focus {
                border: 1px solid #667eea;
            }
        """)

        category = QComboBox()
        category.addItems(["All", "Fiction", "Science", "History"])
        category.setMinimumWidth(120)
        category.setStyleSheet("""
            QComboBox {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 12px;
                padding: 0 16px;
                color: white;
                font-size: 30px;
                min-width: 120px;
            }
            QComboBox:hover {
                border: 1px solid #667eea;
            }
            QComboBox::drop-down {
                border: none;
                width: 35px;
            }
            QComboBox::down-arrow {
                image: none;
                border: none;
            }
            QComboBox QAbstractItemView {
                background: #252836;
                color: white;
                selection-background-color: #667eea;
                border: 1px solid #2a2d3a;
                border-radius: 8px;
                font-size: 16px;
            }
        """)

        search_btn = QPushButton("Search")
        search_btn.setCursor(Qt.PointingHandCursor)
        search_btn.clicked.connect(
            lambda: self.apply_filter(search.text(), category.currentText())
        )
        search_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #667eea, stop:1 #764ba2
                );
                color: white;
                border: none;
                border-radius: 12px;
                padding: 0 32px;
                font-weight: bold;
                font-size: 30px;
            }
            QPushButton:hover {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #7688f0, stop:1 #8555b0
                );
            }
        """)
        for w in (search, category, search_btn):
            w.setMinimumHeight(56)

        top_bar.addWidget(search)
        top_bar.addWidget(category)
        top_bar.addWidget(search_btn)
        
        content_layout.addLayout(top_bar)

        # Pages
        self.dashboard_widget = self.dashboard_page()
        self.search_results_widget = QWidget()

        self.pages.addWidget(self.dashboard_widget)
        self.pages.addWidget(self.books_page())
        self.pages.addWidget(self.borrowing_page())
        self.pages.addWidget(self.settings_page())
        self.pages.addWidget(self.search_results_widget)
        
        self.dashboard_index = 0
        self.books_index = 1
        self.borrowing_index = 2
        self.settings_index = 3
        self.search_index = 4

        content_layout.addWidget(self.pages)

        content_container.addWidget(content, 1)
        main_layout.addLayout(content_container)
    def dashboard_page(self):
        page = QWidget()
        page.setStyleSheet("QWidget { background: transparent; }")
        page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(20)

        # Stats Grid
        stats_grid = QHBoxLayout()
        stats_grid.setSpacing(16)

        stats_data = [
            (str(self.total_books), "Total Books", "#667eea", "📚"),
            (str(self.active_members), "Active Members", "#030504", "👥"),
            (str(self.books_borrowed), "Books Borrowed", "#fb923c", "📦"),
            (str(self.overdue_items), "Overdue Items", "#a855f7", "⚠️")
        ]

        for value, label, color, icon in stats_data:
            stat_card = QFrame()
            stat_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            stat_card.setStyleSheet(f"""
                QFrame {{
                    background: #252836;
                    border: 1px solid #2a2d3a;
                    border-radius: 12px;
                    font-weight:bold;
                    padding: 16px;
                    border:none;
                }}
            """)
            stat_layout = QVBoxLayout(stat_card)
            stat_layout.setSpacing(8)

            icon_label = QLabel(icon)
            icon_label.setFont(QFont("Segoe UI", 28))
            icon_label.setStyleSheet(f"color: {color}; background: transparent;")
            stat_layout.addWidget(icon_label)

            value_label = QLabel(value)
            value_label.setFont(QFont("Segoe UI", 22, QFont.Bold))
            value_label.setStyleSheet("color: white; background: transparent;")
            stat_layout.addWidget(value_label)

            label_widget = QLabel(label)
            label_widget.setFont(QFont("Segoe UI", 13))
            label_widget.setStyleSheet("color: #8b92b0; background: transparent;")
            stat_layout.addWidget(label_widget)

            stats_grid.addWidget(stat_card)

        page_layout.addLayout(stats_grid)

        # Scrollable content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        content = QWidget()
        content.setStyleSheet("QWidget { background: transparent; }")
        content_layout = QHBoxLayout(content)
        content_layout.setSpacing(30)
        content_layout.setAlignment(Qt.AlignTop)

        # Left panel
        left_layout = QVBoxLayout()
        left_layout.setSpacing(8)  # Reduced spacing between sections

        trending_books = get_books(limit=30, randomize=True) or []
        new_books = get_books(limit=30, randomize=False) or []

        left_layout.addWidget(self.section("Recently Added Books", trending_books))
        left_layout.addWidget(self.section("Popular This Week", new_books))

        # Right panel
        right_layout = QVBoxLayout()
        right_layout.setSpacing(24)

        self.reading_insights = ReadingInsightsPanel(self.user_id)
        right_layout.addWidget(self.reading_insights)
        right_layout.addWidget(self.favourites_table())
        right_layout.addStretch()

        content_layout.addLayout(left_layout, 3)
        content_layout.addLayout(right_layout, 1)

        scroll.setWidget(content)
        page_layout.addWidget(scroll)

        return page
    
    def section(self, title, books):
        frame = QFrame()
        frame.setStyleSheet("QFrame { border: none; background: transparent; }")
        frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        layout = QVBoxLayout(frame)
        layout.setSpacing(16)
        layout.setContentsMargins(0, 8, 0, 8)

        # Header
        header = QLabel(title)
        header.setFont(QFont("Segoe UI", 20, QFont.DemiBold))
        header.setStyleSheet("color: white; background: transparent;")
        layout.addWidget(header)

        # Auto-Scroll Area
        scroll = AutoScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setMinimumHeight(320)
        scroll.setMaximumHeight(400)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        container = QFrame()
        container.setStyleSheet("QFrame { background: transparent; border: none; }")
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(20)

        for book in books:
            card = BookCard(book)
            card.clicked.connect(self.open_book_details)
            row.addWidget(card)

        row.addStretch()
        scroll.setWidget(container)
        layout.addWidget(scroll)
        
        # Start auto-scrolling
        scroll.start_scrolling()

        return frame

    def favourites_table(self):
        frame = QFrame()
        frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        frame.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 12px;
                padding: 20px;
            }
        """)
        layout = QVBoxLayout(frame)
        layout.setSpacing(16)
        
        title = QLabel("My Favourites")
        title.setFont(QFont("Segoe UI", 20, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")
        layout.addWidget(title)

        table = QTableWidget()
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels(["Book Title", "Author", "Date Added"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        table.setStyleSheet("""
            QTableWidget {
                background: transparent;
                border: none;
                color: white;
                gridline-color: #2a2d3a;
                font-size: 28px;
            }
            QHeaderView::section {
                background: #1e2130;
                color: white;
                padding: 12px;
                border: none;
                font-weight: bold;
                font-size: 15px;
                border-bottom: 2px solid #667eea;
            }
            QTableWidget::item {
                padding: 14px;
                border-bottom: 1px solid #2a2d3a;
            }
            QTableWidget::item:selected {
                background: rgba(102, 126, 234, 0.3);
            }
        """)
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.verticalHeader().setDefaultSectionSize(48)
        table.setMinimumHeight(200)

        # Get favourites from database
        favourites = get_favourites(self.user_id)
        table.setRowCount(len(favourites))
        for r, fav in enumerate(favourites):
            title_item = QTableWidgetItem(fav['title'])
            title_item.setTextAlignment(Qt.AlignCenter)
            table.setItem(r, 0, title_item)
            
            author_item = QTableWidgetItem(fav['author'])
            author_item.setTextAlignment(Qt.AlignCenter)
            table.setItem(r, 1, author_item)
            
            date_item = QTableWidgetItem(fav['added_date'])
            date_item.setTextAlignment(Qt.AlignCenter)
            table.setItem(r, 2, date_item)

        layout.addWidget(table)
        return frame

    def apply_filter(self, text, category):
        """Search and filter books"""
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()

        # Search for books or users
        if text:
            # Check if searching for users
            cur.execute("SELECT username FROM users WHERE username LIKE ?", (f"%{text}%",))
            users = cur.fetchall()
            
            if users:
                user_list = ", ".join([u[0] for u in users])
                if self.notifications_enabled:
                    QMessageBox.information(self, "Members Found", f"Found member(s): {user_list}")
                conn.close()
                return

        query = """
            SELECT 
                b.id,
                b.title,
                b.author,
                b.description,
                b.cover,
                b.category,
                b.quantity,
                b.content,
                (b.quantity - COUNT(l.id)) AS available
            FROM books b
            LEFT JOIN loans l ON b.id = l.book_id AND l.returned = 0
            WHERE 1=1
        """
        params = []

        if text:
            query += " AND (b.title LIKE ? OR b.author LIKE ?)"
            params.extend([f"%{text}%", f"%{text}%"])

        if category and category != "All":
            query += " AND b.category = ?"
            params.append(category)

        query += " GROUP BY b.id ORDER BY b.title LIMIT 100"

        cur.execute(query, params)
        rows = cur.fetchall()
        conn.close()

        books = []
        for r in rows:
            books.append({
                "id": r[0],
                "title": r[1],
                "author": r[2],
                "description": r[3],
                "cover": r[4],
                "category": r[5],
                "quantity": r[6],
                "content": r[7],
                "available": r[8] > 0
            })
        
        if self.notifications_enabled:
            QMessageBox.information(self, "Search", f"Found {len(books)} book(s) matching your criteria.")
        
        new_search_page = self.dashboard_page_filtered(books)
        self.pages.removeWidget(self.pages.widget(self.search_index))
        self.pages.insertWidget(self.search_index, new_search_page)
        self.pages.setCurrentIndex(self.search_index)

        for btn in self.nav_buttons:
            btn.setChecked(False)

    def dashboard_page_filtered(self, books):
        page = QWidget()
        page.setStyleSheet("QWidget { background: transparent; }")
        page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout = QVBoxLayout(page)
        layout.setSpacing(24)

        header = QHBoxLayout()

        title = QLabel("🔍 Search Results")
        title.setFont(QFont("Segoe UI", 28, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")

        back_btn = QPushButton("← Back to Dashboard")
        back_btn.setCursor(Qt.PointingHandCursor)
        back_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #667eea;
                font-weight: bold;
                font-size: 17px;
                border: none;
                padding: 10px 18px;
            }
            QPushButton:hover {
                color: #7688f0;
            }
        """)
        back_btn.clicked.connect(self.back_to_dashboard)

        header.addWidget(title)
        header.addStretch()
        header.addWidget(back_btn)

        layout.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        content = QWidget()
        content.setStyleSheet("QWidget { background: transparent; }")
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
        for btn in self.nav_buttons:
            btn.setChecked(False)
        self.nav_buttons[0].setChecked(True)

    def books_page(self):
        page = QWidget()
        page.setStyleSheet("QWidget { background: transparent; }")
        page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(24)

        # Header with filters
        header = QHBoxLayout()
        
        title = QLabel("All Books")
        title.setFont(QFont("Segoe UI", 28, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")
        header.addWidget(title)
        header.addStretch()

        # Filter by category
        self.books_category_filter = QComboBox()
        self.books_category_filter.addItems(["All Categories", "Fiction", "Science", "History", "Technology", "Arts"])
        self.books_category_filter.setMinimumWidth(180)
        self.books_category_filter.setMinimumHeight(48)
        self.books_category_filter.currentTextChanged.connect(self.filter_books_page)
        self.books_category_filter.setStyleSheet("""
            QComboBox {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 12px;
                padding: 0 16px;
                color: white;
                font-size: 15px;
            }
            QComboBox:hover {
                border: 1px solid #667eea;
            }
            QComboBox::drop-down {
                border: none;
                width: 30px;
            }
            QComboBox QAbstractItemView {
                background: #252836;
                color: white;
                selection-background-color: #667eea;
                border: 1px solid #2a2d3a;
                border-radius: 8px;
                font-size: 15px;
            }
        """)

        # Sort by
        self.books_sort_filter = QComboBox()
        self.books_sort_filter.addItems(["Sort by Title", "Sort by Author", "Sort by Availability"])
        self.books_sort_filter.setMinimumWidth(180)
        self.books_sort_filter.setMinimumHeight(48)
        self.books_sort_filter.currentTextChanged.connect(self.filter_books_page)
        self.books_sort_filter.setStyleSheet(self.books_category_filter.styleSheet())

        header.addWidget(self.books_category_filter)
        header.addWidget(self.books_sort_filter)
        
        page_layout.addLayout(header)

        # Stats row
        stats_row = QHBoxLayout()
        stats_row.setSpacing(24)

        # Load real stats
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM books")
        total_books = cur.fetchone()[0] or 0
        cur.execute("SELECT COUNT(*) FROM loans WHERE returned = 0")
        borrowed_count = cur.fetchone()[0] or 0
        available_books = total_books - borrowed_count
        conn.close()

        stats_info = [
            ("Total Books", str(total_books), "#667eea"),
            ("Available", str(available_books), "#22c55e"),
            ("Borrowed", str(borrowed_count), "#fb923c")
        ]

        for label, value, color in stats_info:
            stat_card = QFrame()
            stat_card.resize(280, 140)
            stat_card.setStyleSheet(f"""
                QFrame {{
                    background: #252836;
                    border: 1px solid #2a2d3a;
                    border-radius: 14px;
                    padding: 20px;
                }}
            """)
            stat_layout = QVBoxLayout(stat_card)
            stat_layout.setContentsMargins(12, 12, 12, 12)
            stat_layout.setSpacing(8)

            value_label = QLabel(value)
            value_label.setFont(QFont("Segoe UI", 28, QFont.Bold))
            value_label.setStyleSheet(f"color: {color}; background: transparent;")
            stat_layout.addWidget(value_label)

            label_widget = QLabel(label)
            label_widget.setFont(QFont("Segoe UI", 16))
            label_widget.setStyleSheet("color: #8b92b0; background: transparent;")
            stat_layout.addWidget(label_widget)

            stats_row.addWidget(stat_card)

        page_layout.addLayout(stats_row)

        # Books grid container
        self.books_grid_container = QWidget()
        container_layout = QVBoxLayout(self.books_grid_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        scroll.setWidget(self.books_grid_container)
        
        page_layout.addWidget(scroll)
        
        # Initial load
        self.load_books_grid()

        return page

    def filter_books_page(self):
        """Filter books based on category and sort"""
        self.load_books_grid()

    def load_books_grid(self):
        """Load books into grid with current filters"""
        # Clear existing grid
        if self.books_grid_container.layout():
            while self.books_grid_container.layout().count():
                child = self.books_grid_container.layout().takeAt(0)
                if child.widget():
                    child.widget().deleteLater()
        
        books_container = QWidget()
        books_container.setStyleSheet("QWidget { background: transparent; }")
        
        books_grid = QGridLayout(books_container)
        books_grid.setSpacing(20)
        books_grid.setContentsMargins(0, 0, 0, 0)

        # Get filter values
        category = self.books_category_filter.currentText()
        sort_by = self.books_sort_filter.currentText()
        
        # Get filtered books
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        
        query = "SELECT * FROM books"
        params = []
        
        if category != "All Categories":
            query += " WHERE category = ?"
            params.append(category)
        
        # Sort
        if "Title" in sort_by:
            query += " ORDER BY title"
        elif "Author" in sort_by:
            query += " ORDER BY author"
        elif "Year" in sort_by:
            query += " ORDER BY year DESC"
        elif "Availability" in sort_by:
            query += " ORDER BY quantity DESC"
        
        cur.execute(query, params)
        columns = [desc[0] for desc in cur.description]
        all_books = [dict(zip(columns, row)) for row in cur.fetchall()]
        conn.close()
        
        row, col = 0, 0
        max_cols = 3  # Reduced from 4 to 3 for larger cards

        for book in all_books:
            card = BookCard(book)
            card.clicked.connect(self.open_book_details)
            books_grid.addWidget(card, row, col)
            
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
        
        self.books_grid_container.layout().addWidget(books_container)

    def borrowing_page(self):
        page = QWidget()
        page.setStyleSheet("QWidget { background: transparent; }")
        page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(24)

        # Header
        header = QHBoxLayout()
        
        title = QLabel("My Borrowed Books")
        title.setFont(QFont("Segoe UI", 32, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")
        header.addWidget(title)
        header.addStretch()

        # Filter buttons
        self.filter_all_btn = QPushButton("All")
        self.filter_all_btn.setCheckable(True)
        self.filter_all_btn.setChecked(True)
        self.filter_all_btn.clicked.connect(lambda: self.filter_borrowing("all"))
        
        self.filter_active_btn = QPushButton("Active")
        self.filter_active_btn.setCheckable(True)
        self.filter_active_btn.clicked.connect(lambda: self.filter_borrowing("active"))
        
        self.filter_overdue_btn = QPushButton("Overdue")
        self.filter_overdue_btn.setCheckable(True)
        self.filter_overdue_btn.clicked.connect(lambda: self.filter_borrowing("overdue"))

        self.borrowing_filter_group = QButtonGroup(self)
        self.borrowing_filter_group.addButton(self.filter_all_btn)
        self.borrowing_filter_group.addButton(self.filter_active_btn)
        self.borrowing_filter_group.addButton(self.filter_overdue_btn)
        self.borrowing_filter_group.setExclusive(True)

        for btn in [self.filter_all_btn, self.filter_active_btn, self.filter_overdue_btn]:
            btn.setMinimumHeight(60)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setStyleSheet("""
                QPushButton {
                    background: #252836;
                    border: 1px solid #2a2d3a;
                    border-radius: 12px;
                    padding: 0 24px;
                    color: #8b92b0;
                    font-size: 22px;
                    font-weight: 600;
                }
                QPushButton:hover {
                    border: 1px solid #667eea;
                    color: white;
                }
                QPushButton:checked {
                    background: qlineargradient(
                        x1:0, y1:0, x2:1, y2:0,
                        stop:0 #667eea, stop:1 #764ba2
                    );
                    color: white;
                    border: none;
                }
            """)
            header.addWidget(btn)

        page_layout.addLayout(header)

        # Stats cards with real data
        stats_row = QHBoxLayout()
        stats_row.setSpacing(24)

        # Load real stats for current user
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        
        cur.execute("SELECT COUNT(*) FROM loans WHERE returned = 0 AND user_id = ?", (self.user_id,))
        currently_borrowed = cur.fetchone()[0] or 0
        
        cur.execute("""
            SELECT COUNT(*) FROM loans 
            WHERE returned = 0 AND return_date <= date('now', '+7 days') 
            AND return_date >= date('now') AND user_id = ?
        """, (self.user_id,))
        due_this_week = cur.fetchone()[0] or 0
        
        cur.execute("""
            SELECT COUNT(*) FROM loans 
            WHERE returned = 0 AND return_date < date('now') AND user_id = ?
        """, (self.user_id,))
        overdue = cur.fetchone()[0] or 0
        
        cur.execute("SELECT COUNT(*) FROM loans WHERE user_id = ?", (self.user_id,))
        total_borrowed = cur.fetchone()[0] or 0
        conn.close()

        stats_data = [
            ("Currently Borrowed", str(currently_borrowed), "#667eea", "📚"),
            ("Due This Week", str(due_this_week), "#fb923c", "⏰"),
            ("Overdue", str(overdue), "#dc2626", "⚠️"),
            ("Total Borrowed", str(total_borrowed), "#22c55e", "✅")
        ]

        for label, value, color, icon in stats_data:
            stat_card = QFrame()
            stat_card.resize(260, 160)
            stat_card.setStyleSheet(f"""
                QFrame {{
                    background: #252836;
                    border: 1px solid #2a2d3a;
                    border-radius: 14px;
                    padding: 20px;
                }}
            """)
            stat_layout = QVBoxLayout(stat_card)
            stat_layout.setContentsMargins(12, 12, 12, 12)
            stat_layout.setSpacing(10)

            icon_label = QLabel(icon)
            icon_label.setFont(QFont("Segoe UI Emoji", 32))
            icon_label.setStyleSheet(f"color: {color}; background: transparent;")
            
            value_label = QLabel(value)
            value_label.setFont(QFont("Segoe UI", 28, QFont.Bold))
            value_label.setStyleSheet("color: white; background: transparent;")
            
            label_widget = QLabel(label)
            label_widget.setFont(QFont("Segoe UI", 16))
            label_widget.setStyleSheet("color: #8b92b0; background: transparent;")

            stat_layout.addWidget(icon_label)
            stat_layout.addWidget(value_label)
            stat_layout.addWidget(label_widget)
            stats_row.addWidget(stat_card)

        page_layout.addLayout(stats_row)

        # Borrowed books table container
        self.borrowing_table_container = QWidget()
        container_layout = QVBoxLayout(self.borrowing_table_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.addWidget(self.borrowing_table_container)
        
        # Load initial table
        self.current_borrowing_filter = "all"
        self.load_borrowing_table()
            
        return page

    def filter_borrowing(self, filter_type):
        """Filter borrowing table by status"""
        self.current_borrowing_filter = filter_type
        self.load_borrowing_table()

    def load_borrowing_table(self):
        """Load borrowing table with current filter"""
        # Clear existing table
        if self.borrowing_table_container.layout():
            while self.borrowing_table_container.layout().count():
                child = self.borrowing_table_container.layout().takeAt(0)
                if child.widget():
                    child.widget().deleteLater()
        
        table_frame = QFrame()
        table_frame.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 12px;
                padding: 24px;
            }
        """)
        table_layout = QVBoxLayout(table_frame)
        table_layout.setSpacing(16)

        table_title = QLabel("Borrowing History")
        table_title.setFont(QFont("Segoe UI", 20, QFont.Bold))
        table_title.setStyleSheet("color: white; background: transparent;")
        table_layout.addWidget(table_title)

        table = QTableWidget()
        table.setColumnCount(6)
        table.setHorizontalHeaderLabels(["Book Title", "Author", "Borrowed Date", "Due Date", "Status", "Action"])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        table.setStyleSheet("""
            QTableWidget {
                background: transparent;
                border: none;
                color: white;
                gridline-color: #2a2d3a;
                font-size: 29px;
            }
            QHeaderView::section {
                background: #1e2130;
                color: white;
                padding: 14px;
                border: none;
                font-weight: bold;
                font-size: 15px;
                border-bottom: 2px solid #667eea;
            }
            QTableWidget::item {
                padding: 16px;
                border-bottom: 1px solid #2a2d3a;
            }
            QTableWidget::item:selected {
                background: rgba(102, 126, 234, 0.3);
            }
        """)
        table.horizontalHeader().setStretchLastSection(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.verticalHeader().setDefaultSectionSize(56)

        # Get real borrowed books data for current user
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        
        query = """
            SELECT loans.id, books.title, books.author, loans.issue_date, 
                   loans.return_date, loans.returned
            FROM loans
            JOIN books ON loans.book_id = books.id
            WHERE loans.user_id = ?
        """
        
        if self.current_borrowing_filter == "active":
            query += " AND loans.returned = 0 AND loans.return_date >= date('now')"
        elif self.current_borrowing_filter == "overdue":
            query += " AND loans.returned = 0 AND loans.return_date < date('now')"
        elif self.current_borrowing_filter == "all":
            query += " AND loans.returned = 0"
        
        query += " ORDER BY loans.return_date ASC"
        
        cur.execute(query, (self.user_id,))
        borrowed_books = cur.fetchall()
        conn.close()

        table.setRowCount(len(borrowed_books))
        for r, (loan_id, title, author, issue_date, due_date, returned) in enumerate(borrowed_books):
            title_item = QTableWidgetItem(title)
            title_item.setTextAlignment(Qt.AlignCenter)
            table.setItem(r, 0, title_item)
            
            author_item = QTableWidgetItem(author)
            author_item.setTextAlignment(Qt.AlignCenter)
            table.setItem(r, 1, author_item)
            
            borrow_item = QTableWidgetItem(issue_date)
            borrow_item.setTextAlignment(Qt.AlignCenter)
            table.setItem(r, 2, borrow_item)
            
            due_item = QTableWidgetItem(due_date)
            due_item.setTextAlignment(Qt.AlignCenter)
            table.setItem(r, 3, due_item)
            
            today = datetime.now().date()
            due_date_obj = datetime.strptime(due_date, "%Y-%m-%d").date()
            
            if returned == 1:
                status = "Returned"
                color = "#22c55e"
            elif due_date_obj < today:
                status = "Overdue"
                color = "#dc2626"
            elif (due_date_obj - today).days <= 3:
                status = "Due Soon"
                color = "#fb923c"
            else:
                status = "Active"
                color = "#22c55e"
            
            status_item = QTableWidgetItem(status)
            status_item.setTextAlignment(Qt.AlignCenter)
            status_item.setForeground(QColor(color))
            table.setItem(r, 4, status_item)
            
            if returned == 1:
                return_btn = QPushButton("✓ Returned")
                return_btn.setEnabled(False)
                return_btn.setStyleSheet("""
                    QPushButton {
                        background: #22c55e;
                        color: white;
                        border: none;
                        border-radius: 6px;
                        padding: 5px 16px;
                        font-weight: bold;
                        font-size: 14px;
                    }
                """)
            else:
                return_btn = QPushButton("Return Book")
                return_btn.setCursor(Qt.PointingHandCursor)
                return_btn.setStyleSheet("""
                    QPushButton {
                        background: qlineargradient(
                            x1:0, y1:0, x2:1, y2:0,
                            stop:0 #667eea, stop:1 #764ba2
                        );
                        color: white;
                        border: none;
                        border-radius: 6px;
                        padding: 50px 50px;
                        font-weight: bold;
                        font-size: 20px;
                    }
                    QPushButton:hover {
                        background: qlineargradient(
                            x1:0, y1:0, x2:1, y2:0,
                            stop:0 #7688f0, stop:1 #8555b0
                        );
                    }
                """)
                return_btn.clicked.connect(lambda checked, lid=loan_id, row=r: self.return_book(lid, row, table))
            
            table.setCellWidget(r, 5, return_btn)

        table_layout.addWidget(table)
        self.borrowing_table_container.layout().addWidget(table_frame)

    def return_book(self, loan_id, row, table):
        reply = QMessageBox.question(
            self,
            "Return Book",
            "Are you sure you want to return this book?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute("UPDATE loans SET returned = 1 WHERE id = ?", (loan_id,))
            conn.commit()
            conn.close()
            
            if self.notifications_enabled:
                QMessageBox.information(self, "Success", "Book returned successfully!")
            
            return_btn = table.cellWidget(row, 5)
            if return_btn:
                return_btn.setText("✓ Returned")
                return_btn.setEnabled(False)
                return_btn.setStyleSheet("""
                    QPushButton {
                        background: #22c55e;
                        color: white;
                        border: none;
                        border-radius: 6px;
                        padding: 8px 16px;
                        font-weight: bold;
                        font-size: 14px;
                    }
                """)
            
            status_item = table.item(row, 4)
            if status_item:
                status_item.setText("Returned")
                status_item.setForeground(QColor("#22c55e"))
            
            self.load_dashboard_stats()
            self.refresh_dashboard_books()
            # Reload the entire borrowing page to refresh stats
            new_borrowing_page = self.borrowing_page()
            self.pages.removeWidget(self.pages.widget(self.borrowing_index))
            self.pages.insertWidget(self.borrowing_index, new_borrowing_page)
            self.pages.setCurrentIndex(self.borrowing_index)
            # Re-select borrowing button
            for btn in self.nav_buttons:
                btn.setChecked(False)
            self.nav_buttons[2].setChecked(True)

    def settings_page(self):
        page = QWidget()
        page.setStyleSheet("QWidget { background: transparent; }")
        page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        main = QHBoxLayout(page)
        main.setSpacing(24)
        main.setContentsMargins(0, 0, 0, 0)

        menu = QFrame()
        menu.setMinimumWidth(400)
        menu.setMaximumWidth(280)
        menu.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 14px;
            }
        """)
        menu_layout = QVBoxLayout(menu)
        menu_layout.setSpacing(10)
        menu_layout.setContentsMargins(20, 30, 20, 30)
        menu_layout.addSpacing(50)

        title = QLabel("Settings")
        title.setFont(QFont("Segoe UI", 32, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")
        menu_layout.addWidget(title)
        menu_layout.addSpacing(20)

        self.settings_stack = QStackedWidget()

        def menu_btn(text, index):
            btn = QPushButton(text)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setCheckable(True)
            btn.setMinimumHeight(48)
            btn.setStyleSheet("""
                QPushButton {
                    text-align: left;
                    padding: 14px 16px;
                    border-radius: 8px;
                    background: transparent;
                    color: #8b92b0;
                    font-size: 29px;
                    font-weight: 600;
                    border: none;
                }
                QPushButton:hover {
                    background: #1e2130;
                    color: #fff;
                }
                QPushButton:checked {
                    background: qlineargradient(
                        x1:0, y1:0, x2:1, y2:0,
                        stop:0 #667eea, stop:1 #764ba2
                    );
                    color: white;
                }
            """)
            btn.clicked.connect(lambda: self.settings_stack.setCurrentIndex(index))
            return btn

        btn_group = QButtonGroup(self)
        btn_group.setExclusive(True)

        buttons = [
            menu_btn("Account", 0),
            menu_btn("Preferences", 1),
            menu_btn("Help", 2),
            menu_btn("About", 3),
        ]

        for i, btn in enumerate(buttons):
            btn_group.addButton(btn)
            menu_layout.addWidget(btn)
            if i == 0:
                btn.setChecked(True)

        menu_layout.addStretch()

        self.settings_stack.addWidget(self.account_settings())
        self.settings_stack.addWidget(self.preference_settings())
        self.settings_stack.addWidget(self.help_settings())
        self.settings_stack.addWidget(self.about_settings())

        main.addWidget(menu)
        main.addWidget(self.settings_stack, 1)

        return page

    def account_settings(self):
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 14px;
                padding: 30px;
                border:none;
            }
        """)
        layout = QVBoxLayout(card)
        layout.setSpacing(20)

        title = QLabel("Account")
        title.setFont(QFont("Segoe UI", 26, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")

        user_label = QLabel(f"Logged in as <b>{self.username}</b>")
        user_label.setFont(QFont("Segoe UI", 16))
        user_label.setStyleSheet("color: #8b92b0; background: transparent; border: none;")

        info_card = QFrame()
        info_card.setStyleSheet("""
            QFrame {
                background: #1e2130;
                border: 1px solid #2a2d3a;
                border-radius: 10px;
                padding: 20px;
                border:none;
            }
        """)
        info_layout = QVBoxLayout(info_card)
        info_layout.setSpacing(12)

        username_row = QHBoxLayout()
        username_label = QLabel("Username:")
        username_label.setFont(QFont("Segoe UI", 15))
        username_label.setStyleSheet("color: #8b92b0; background: transparent;")
        username_value = QLabel(self.username)
        username_value.setFont(QFont("Segoe UI", 15, QFont.Bold))
        username_value.setStyleSheet("color: white; background: transparent;")
        username_row.addWidget(username_label)
        username_row.addStretch()
        username_row.addWidget(username_value)
        info_layout.addLayout(username_row)

        role_row = QHBoxLayout()
        role_label = QLabel("Role:")
        role_label.setFont(QFont("Segoe UI", 15))
        role_label.setStyleSheet("color: #8b92b0; background: transparent;")
        role_value = QLabel("Librarian")
        role_value.setFont(QFont("Segoe UI", 15, QFont.Bold))
        role_value.setStyleSheet("color: white; background: transparent;")
        role_row.addWidget(role_label)
        role_row.addStretch()
        role_row.addWidget(role_value)
        info_layout.addLayout(role_row)

        logout = QPushButton("Log Out")
        logout.setMinimumHeight(52)
        logout.setCursor(Qt.PointingHandCursor)
        logout.setStyleSheet("""
            QPushButton {
                background: #dc2626;
                color: white;
                padding: 14px 28px;
                border-radius: 10px;
                font-size: 32px;
                font-weight: bold;
                border: none;
            }
            QPushButton:hover {
                background: #b91c1c;
            }
        """)
        logout.clicked.connect(self.logout)

        layout.addWidget(title)
        layout.addWidget(user_label)
        layout.addSpacing(10)
        layout.addWidget(info_card)
        layout.addStretch()
        layout.addWidget(logout, alignment=Qt.AlignLeft)

        return card

    def preference_settings(self):
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 14px;
                padding: 30px;
                border: none;
            }
        """)
        layout = QVBoxLayout(card)
        layout.setSpacing(20)

        title = QLabel("Preferences")
        title.setFont(QFont("Segoe UI", 26, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")
        layout.addWidget(title)

        notif_card = QFrame()
        notif_card.setStyleSheet("""
            QFrame {
                background: #1e2130;
                border: 1px solid #2a2d3a;
                border-radius: 10px;
                padding: 20px;
                border: none;
            }
        """)
        notif_layout = QHBoxLayout(notif_card)
        
        notif_text_layout = QVBoxLayout()
        notif_title = QLabel("Enable Notifications")
        notif_title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        notif_title.setStyleSheet("color: white; background: transparent;")
        notif_desc = QLabel("Get notified about due dates and new books")
        notif_desc.setFont(QFont("Segoe UI", 13))
        notif_desc.setStyleSheet("color: #8b92b0; background: transparent;")
        notif_text_layout.addWidget(notif_title)
        notif_text_layout.addWidget(notif_desc)
        
        self.notif_toggle = QPushButton()
        self.notif_toggle.setCheckable(True)
        self.notif_toggle.setChecked(self.notifications_enabled)
        self.notif_toggle.setFixedSize(60, 32)
        self.notif_toggle.setCursor(Qt.PointingHandCursor)
        self.notif_toggle.clicked.connect(self.toggle_notifications)
        self.notif_toggle.setStyleSheet("""
            QPushButton {
                background: #667eea;
                border-radius: 16px;
                border: none;
            }
            QPushButton:!checked {
                background: #4a4d5e;
            }
        """)
        
        notif_layout.addLayout(notif_text_layout)
        notif_layout.addStretch()
        notif_layout.addWidget(self.notif_toggle)
        
        layout.addWidget(notif_card)

        reminder_card = QFrame()
        reminder_card.setStyleSheet("""
            QFrame {
                background: #1e2130;
                border: 1px solid #2a2d3a;
                border-radius: 10px;
                padding: 20px;
                border: none;
            }
        """)
        reminder_layout = QHBoxLayout(reminder_card)
        
        reminder_text_layout = QVBoxLayout()
        reminder_title = QLabel("Auto Return Reminders")
        reminder_title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        reminder_title.setStyleSheet("color: white; background: transparent;")
        reminder_desc = QLabel("Send reminders 3 days before due date")
        reminder_desc.setFont(QFont("Segoe UI", 13))
        reminder_desc.setStyleSheet("color: #8b92b0; background: transparent;")
        reminder_text_layout.addWidget(reminder_title)
        reminder_text_layout.addWidget(reminder_desc)
        
        self.reminder_toggle = QPushButton()
        self.reminder_toggle.setCheckable(True)
        self.reminder_toggle.setChecked(self.reminders_enabled)
        self.reminder_toggle.setFixedSize(60, 32)
        self.reminder_toggle.setCursor(Qt.PointingHandCursor)
        self.reminder_toggle.clicked.connect(self.toggle_reminders)
        self.reminder_toggle.setStyleSheet("""
            QPushButton {
                background: #667eea;
                border-radius: 16px;
                border: none;
            }
            QPushButton:!checked {
                background: #4a4d5e;
            }
        """)
        
        reminder_layout.addLayout(reminder_text_layout)
        reminder_layout.addStretch()
        reminder_layout.addWidget(self.reminder_toggle)
        
        layout.addWidget(reminder_card)
        layout.addStretch()

        return card

    def help_settings(self):
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 14px;
                padding: 30px;
                border: none;
            }
        """)
        layout = QVBoxLayout(card)
        layout.setSpacing(20)

        title = QLabel("Help & FAQs")
        title.setFont(QFont("Segoe UI", 26, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent; border: none;")
        layout.addWidget(title)

        faq_container = QWidget()
        faq_container.setStyleSheet("QWidget { background: transparent; }")
        faq_layout = QVBoxLayout(faq_container)
        faq_layout.setSpacing(12)

        faqs = [
            ("How do I borrow a book?",
             "Click on any book card to view details, then click the 'Borrow Book' button."),
            ("How do I return a book?",
             "Go to the Borrowing page and click 'Return' next to the book you want to return."),
            ("What happens if I return a book late?",
             "Late fees may apply based on library policy. Check the Book Return Dates table."),
            ("How do I search for books?",
             "Use the search bar at the top and filter by category to find specific books."),
            ("Is my borrowing history saved?",
             "Yes, all borrowing records are stored in the local database.")
        ]

        for q, a in faqs:
            faq_item = QFrame()
            faq_item.setStyleSheet("""
                QFrame {
                    background: #1e2130;
                    border: 1px solid #2a2d3a;
                    border-radius: 10px;
                    padding: 18px;
                    border: none;
                }
            """)
            faq_item_layout = QVBoxLayout(faq_item)
            faq_item_layout.setSpacing(8)
            
            question = QLabel(f"Q: {q}")
            question.setFont(QFont("Segoe UI", 15, QFont.Bold))
            question.setStyleSheet("color: white; background: transparent;")
            question.setWordWrap(True)
            
            answer = QLabel(f"A: {a}")
            answer.setFont(QFont("Segoe UI", 14))
            answer.setStyleSheet("color: #8b92b0; background: transparent;")
            answer.setWordWrap(True)
            
            faq_item_layout.addWidget(question)
            faq_item_layout.addWidget(answer)
            
            faq_layout.addWidget(faq_item)

        faq_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(faq_container)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        layout.addWidget(scroll)
        return card

    def about_settings(self):
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background: #252836;
                border: 1px solid #2a2d3a;
                border-radius: 14px;
                padding: 30px;
                border: none;
            }
        """)
        layout = QVBoxLayout(card)
        layout.setSpacing(20)

        title = QLabel("About")
        title.setFont(QFont("Segoe UI", 26, QFont.Bold))
        title.setStyleSheet("color: white; background: transparent;")
        layout.addWidget(title)

        info_card = QFrame()
        info_card.setStyleSheet("""
            QFrame {
                background: #1e2130;
                border: 1px solid #2a2d3a;
                border-radius: 10px;
                padding: 24px;
                border: none;
            }
        """)
        info_layout = QVBoxLayout(info_card)
        info_layout.setSpacing(16)

        app_name = QLabel("Library Management System")
        app_name.setFont(QFont("Segoe UI", 20, QFont.Bold))
        app_name.setStyleSheet("color: white; background: transparent; border: none;")
        
        version = QLabel("Version 1.0.0")
        version.setFont(QFont("Segoe UI", 15))
        version.setStyleSheet("color: #8b92b0; background: transparent; border: none;")
        
        description = QLabel("Modern Library Management System\nBuilt with PyQt5 and SQLite")
        description.setFont(QFont("Segoe UI", 14))
        description.setStyleSheet("color: #8b92b0; background: transparent; border: none;")
        description.setWordWrap(True)
        
        developer = QLabel("Developers: Telecom's Team")
        developer.setFont(QFont("Segoe UI", 14))
        developer.setStyleSheet("color: #8b92b0; background: transparent; border: none;")

        info_layout.addWidget(app_name)
        info_layout.addWidget(version)
        info_layout.addSpacing(10)
        info_layout.addWidget(description)
        info_layout.addSpacing(10)
        info_layout.addWidget(developer)

        layout.addWidget(info_card)
        layout.addStretch()
        
        return card

    def toggle_notifications(self):
        self.notifications_enabled = self.notif_toggle.isChecked()
        status = "enabled" if self.notifications_enabled else "disabled"
        QMessageBox.information(self, "Notifications", f"Notifications have been {status}.")

    def toggle_reminders(self):
        self.reminders_enabled = self.reminder_toggle.isChecked()
        status = "enabled" if self.reminders_enabled else "disabled"
        QMessageBox.information(self, "Reminders", f"Auto return reminders have been {status}.")
        
        if self.reminders_enabled:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute("""
                SELECT COUNT(*) FROM loans 
                WHERE returned = 0 AND return_date <= date('now', '+3 days') AND user_id = ?
            """, (self.user_id,))
            due_soon = cur.fetchone()[0] or 0
            conn.close()
            
            if due_soon > 0:
                QMessageBox.warning(
                    self, 
                    "Reminder", 
                    f"You have {due_soon} book(s) due within 3 days!"
                )

    def logout(self):
        if QMessageBox.question(self, "Logout", "Are you sure you want to logout?",
                                QMessageBox.Yes | QMessageBox.No) == QMessageBox.Yes:
            QApplication.quit()


print('Dashboard window created successfully')

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = LibraryDashboard("Librarian", user_id=1)
    win.show()
    sys.exit(app.exec_())