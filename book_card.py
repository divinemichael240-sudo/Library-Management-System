from PyQt5.QtWidgets import QFrame, QLabel, QVBoxLayout
from PyQt5.QtGui import QPixmap, QFont, QColor
from PyQt5.QtCore import Qt, pyqtSignal, QPropertyAnimation, QRect
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class BookCard(QFrame):
    clicked = pyqtSignal(dict)

    def __init__(self, book: dict):
        super().__init__()
        self.book = book
        self.setFixedSize(220, 340)  # Increased from previous size
        self.setCursor(Qt.PointingHandCursor)
        self.avail_badge = None
        self.anim = None
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet("""
            QFrame {
                background: #252836;
                border-radius: 12px;
                border: 1px solid #2a2d3a;
            }
            QFrame:hover {
                border: 1px solid #667eea;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # COVER IMAGE - Larger
        cover = QLabel()
        cover.setFixedSize(188, 240)  # Increased size
        cover.setAlignment(Qt.AlignCenter)
        cover.setStyleSheet("border-radius: 8px; background: #1e2130;")

        cover_path = self.book.get("cover", "")
        if cover_path:
            abs_path = cover_path if os.path.isabs(cover_path) else os.path.join(BASE_DIR, cover_path.replace("/", os.sep))
            if not os.path.exists(abs_path):
                abs_path = os.path.join(BASE_DIR, "assets/bell.jpg")
        else:
            abs_path = os.path.join(BASE_DIR, "assets/bell.jpg")

        pixmap = QPixmap(abs_path)
        cover.setPixmap(
            pixmap.scaled(
                cover.width(),
                cover.height(),
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation
            )
        )

        # AVAILABILITY BADGE
        self.avail_badge = QLabel(
            "Available" if self.book.get("available", True) else "Borrowed",
            cover
        )
        self.avail_badge.setAlignment(Qt.AlignCenter)
        self.avail_badge.setFixedWidth(85)
        self.update_availability_badge()
        self.avail_badge.move(cover.width() - 90, 8)

        # TEXT - Better sizing for title
        title = QLabel(self.book["title"])
        title.setFont(QFont("Segoe UI", 14, QFont.DemiBold))
        title.setWordWrap(True)
        title.setStyleSheet("color: white; background: transparent;")
        title.setMinimumHeight(40)  # Allow more space for title
        title.setMaximumHeight(60)

        author = QLabel(self.book["author"])
        author.setFont(QFont("Segoe UI", 12))
        author.setStyleSheet("color: #8b92b0; background: transparent;")

        layout.addWidget(cover, alignment=Qt.AlignCenter)
        layout.addWidget(title)
        layout.addWidget(author)
        layout.addStretch()

    def update_availability_badge(self):
        if not self.avail_badge:
            return
        is_available = self.book.get("available", True)
        self.avail_badge.setText("Available" if is_available else "Borrowed")
        bg_color = "rgba(34, 197, 94, 0.2)" if is_available else "rgba(251, 146, 60, 0.2)"
        text_color = "#22c55e" if is_available else "#fb923c"
        self.avail_badge.setStyleSheet(f"""
            QLabel {{
                color: {text_color};
                font-weight: 600;
                font-size: 11px;
                border-radius: 12px;
                padding: 4px 8px;
                background: {bg_color};
            }}
        """)

    def mousePressEvent(self, event):
        self.clicked.emit(self.book)

    def enterEvent(self, event):
        self.start_hover_animation(-4)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.start_hover_animation(4)
        super().leaveEvent(event)

    def start_hover_animation(self, delta_y):
        if self.anim:
            self.anim.stop()
        self.anim = QPropertyAnimation(self, b"geometry")
        self.anim.setDuration(150)
        start_rect = self.geometry()
        end_rect = QRect(start_rect.x(), start_rect.y() + delta_y, start_rect.width(), start_rect.height())
        self.anim.setStartValue(start_rect)
        self.anim.setEndValue(end_rect)
        self.anim.start()


print('Book cards created successfully')