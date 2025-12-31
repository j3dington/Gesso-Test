from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt, QPoint

class CustomTitleBar(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent # This is the MainWindow
        self.setObjectName("TitleBar")
        self.setFixedHeight(40)
        self.setStyleSheet("background-color: #ffffff; color: #2D2D2D;") # Temporary styling
        
        self.drag_pos = QPoint()
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(15, 0, 5, 0)
        
        # Title text
        self.title_label = QLabel("GESSO")
        layout.addWidget(self.title_label)
        
        layout.addStretch()
        
        # Close Button
        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(30, 30)
        self.btn_close.clicked.connect(self.parent.close)
        layout.addWidget(self.btn_close)

    # --- Dragging Logic ---
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.parent.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            self.parent.move(event.globalPosition().toPoint() - self.drag_pos)
            event.accept()
        