import sys
from PyQt5.QtWidgets import (
    QWidget, QLabel, QLineEdit, QPushButton,
    QHBoxLayout, QVBoxLayout, QFrame
)
from PyQt5.QtGui import QFont, QPixmap, QIcon
from PyQt5.QtCore import Qt

from database import authenticate_user, register_user
from dashboard import LibraryDashboard


class AuthWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Library Management System")
        self.setWindowIcon(QIcon("assets/book_icon_1.png"))
        self.setFixedSize(1700, 900)
        self.is_login_mode = True

        self.setStyleSheet("""
            QWidget {
                background: #1a1d29;
                color: #fff;
            }
        """)

        self.init_ui()

    def init_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # LEFT PANEL — IMAGE ONLY
        self.left_panel = QLabel()
        self.left_panel.setPixmap(QPixmap("assets/lib.jpg"))
        self.left_panel.setScaledContents(True)
        self.left_panel.setMinimumWidth(700)
        self.left_panel.setSizePolicy(
            self.left_panel.sizePolicy().Expanding,
            self.left_panel.sizePolicy().Expanding
        )

        self.overlay = QFrame(self.left_panel)
        self.overlay.setStyleSheet("background: transparent;")
        self.overlay.setAttribute(Qt.WA_TransparentForMouseEvents)

        left_layout = QVBoxLayout(self.overlay)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)
        left_layout.addStretch()

        # RIGHT PANEL — AUTH FORM
        right_panel = QFrame()
        right_panel.setStyleSheet("""
            QFrame {
                background: #1e2130;
                border-left: 1px solid #2a2d3a;
            }
        """)

        form = QVBoxLayout(right_panel)
        form.setAlignment(Qt.AlignCenter)
        form.setSpacing(24)
        form.setContentsMargins(100, 0, 100, 0)

        welcome_frame = QFrame()
        welcome_frame.setStyleSheet("background: transparent;")
        welcome_layout = QVBoxLayout(welcome_frame)
        welcome_layout.setSpacing(8)

        self.header = QLabel("Welcome Back")
        self.header.setFont(QFont("Segoe UI", 32, QFont.Bold))
        self.header.setStyleSheet("color: white; background: transparent;")
        self.header.setAlignment(Qt.AlignCenter)

        self.subheader = QLabel("Login to access your library dashboard")
        self.subheader.setFont(QFont("Segoe UI", 8))
        self.subheader.setStyleSheet("color: #8b92b0; background: transparent;")
        self.subheader.setAlignment(Qt.AlignCenter)

        welcome_layout.addWidget(self.header)
        welcome_layout.addWidget(self.subheader)

        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")
        self.username.setFont(QFont("Segoe UI", 14))
        self.username.setMinimumHeight(56)
        self.username.setStyleSheet(self.input_style())

        # Password field with toggle eye icon
        password_container = QFrame()
        password_container.setStyleSheet("background: transparent;")
        password_layout = QHBoxLayout(password_container)
        password_layout.setContentsMargins(0, 0, 0, 0)
        password_layout.setSpacing(0)
        
        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(QLineEdit.Password)
        self.password.setMinimumHeight(56)
        self.password.setStyleSheet(self.input_style())
        
        self.toggle_password_btn = QPushButton("👁")
        self.toggle_password_btn.setFixedSize(50, 56)
        self.toggle_password_btn.setCursor(Qt.PointingHandCursor)
        self.toggle_password_btn.clicked.connect(self.toggle_password_visibility)
        self.toggle_password_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                font-size: 20px;
                color: #8b92b0;
            }
            QPushButton:hover {
                color: #667eea;
            }
        """)
        
        password_layout.addWidget(self.password)
        password_layout.addWidget(self.toggle_password_btn)

        self.submit_btn = QPushButton("Login")
        self.submit_btn.setMinimumHeight(56)
        self.submit_btn.setCursor(Qt.PointingHandCursor)
        self.submit_btn.setStyleSheet(self.button_style())
        self.submit_btn.clicked.connect(self.handle_submit)

        self.msg = QLabel("")
        self.msg.setAlignment(Qt.AlignCenter)
        self.msg.setFont(QFont("Segoe UI", 13))
        self.msg.setWordWrap(True)

        self.switch = QLabel("Don't have an account? <b>Register</b>")
        self.switch.setStyleSheet("color: #667eea; font-size: 29px; background: transparent;")
        self.switch.setAlignment(Qt.AlignCenter)
        self.switch.setCursor(Qt.PointingHandCursor)
        self.switch.mousePressEvent = self.toggle_mode

        self.footer = QLabel("GET 211 Assignment - Designed by TEE")
        self.footer.setAlignment(Qt.AlignCenter)
        self.footer.setStyleSheet("color: #6b7280; font-size: 22px; background: transparent;")

        form.addSpacing(60)
        form.addWidget(welcome_frame)
        form.addSpacing(40)
        form.addWidget(self.username)
        form.addWidget(password_container)
        form.addSpacing(10)
        form.addWidget(self.submit_btn)
        form.addWidget(self.msg)
        form.addSpacing(20)
        form.addWidget(self.switch)
        form.addStretch()
        form.addWidget(self.footer)
        form.addSpacing(40)

        main_layout.addWidget(self.left_panel, stretch=3)
        main_layout.addWidget(right_panel, stretch=2)

    def resizeEvent(self, event):
        self.overlay.setGeometry(self.left_panel.rect())
        super().resizeEvent(event)
    
    def toggle_password_visibility(self):
        """Toggle password visibility"""
        if self.password.echoMode() == QLineEdit.Password:
            self.password.setEchoMode(QLineEdit.Normal)
            self.toggle_password_btn.setText("🙈")
        else:
            self.password.setEchoMode(QLineEdit.Password)
            self.toggle_password_btn.setText("👁")

    def handle_submit(self):
        user = self.username.text().strip()
        pwd = self.password.text().strip()

        if not user or not pwd:
            self.msg.setText("⚠️ Please fill in all fields")
            self.msg.setStyleSheet("color: #f87171; font-size: 26px; background: transparent;")
            return

        if self.is_login_mode:
            result = authenticate_user(user, pwd)
            if result:
                user_id, role = result
                self.msg.setText("✓ Login successful! Loading dashboard...")
                self.msg.setStyleSheet("color: #22c55e; font-size: 26px; background: transparent;")
                self.open_dashboard(user, role, user_id)
            else:
                self.msg.setText("✗ Invalid username or password")
                self.msg.setStyleSheet("color: #f87171; font-size: 26px; background: transparent;")
        else:
            user_id = register_user(user, pwd)
            if user_id:
                self.toggle_mode(None)
                self.msg.setText("✓ Account created! You can login now.")
                self.msg.setStyleSheet("color: #22c55e; font-size: 26px; background: transparent;")
                self.username.setText(user)
                self.password.clear()
                self.username.setFocus()
            else:
                self.msg.setText("✗ Registration failed. Try a different username.")
                self.msg.setStyleSheet("color: #f87171; font-size: 26px; background: transparent;")

    def toggle_mode(self, event):
        self.is_login_mode = not self.is_login_mode

        if self.is_login_mode:
            self.header.setText("Welcome Back")
            self.subheader.setText("Login to access your library dashboard")
            self.submit_btn.setText("Login")
            self.switch.setText("Don't have an account? <b>Register</b>")
        else:
            self.header.setText("Create Account")
            self.subheader.setText("Register to start managing your library")
            self.submit_btn.setText("Register")
            self.switch.setText("Already have an account? <b>Login</b>")

        self.username.clear()
        self.password.clear()
        self.msg.clear()
        self.username.setFocus()

    def open_dashboard(self, username, role, user_id):
        self.dashboard = LibraryDashboard(username, role, user_id)
        self.dashboard.show()
        self.close()

    def input_style(self):
        return """
        QLineEdit {
            padding: 0 20px;
            border-radius: 12px;
            border: 1px solid #2a2d3a;
            background-color: #252836;
            color: white;
            font-size: 28px;
            font-family: "poppins";
        }
        QLineEdit:focus {
            border: 1px solid #667eea;
            background-color: #2a2f3f;
        }
        QLineEdit::placeholder {
            color: #6b7280;
        }
        """

    def button_style(self):
        return """
        QPushButton {
            padding: 16px;
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:0,
                stop:0 #667eea, stop:1 #764ba2
            );
            color: white;
            border-radius: 12px;
            font-size: 32px;
            font-weight: bold;
            font-family: "Segoe UI";
            border: none;
        }
        QPushButton:hover {
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:0,
                stop:0 #7688f0, stop:1 #8555b0
            );
        }
        QPushButton:pressed {
            background: qlineargradient(
                x1:0, y1:0, x2:1, y2:0,
                stop:0 #5570d8, stop:1 #6a3d98
            );
        }
        """


print("Login & Register window created successfully")