from PyQt6.QtWidgets import QFrame, QVBoxLayout, QPushButton, QButtonGroup
from PyQt6.QtCore import pyqtSignal
from enums import ToolType

class ToolsPanel(QFrame):
    # This is our custom "Radio Signal" 
    # It tells the MainWindow which tool was picked
    tool_selected = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(60)
        self.setObjectName("ToolsPanel")
        
        # 1. Setup the Layout
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(5, 10, 5, 10)
        self.layout.setSpacing(8)

        # 2. Use a ButtonGroup to manage "Toggle" behavior
        # This makes buttons stay "pressed" like a real toolbar
        self.group = QButtonGroup(self)
        self.group.setExclusive(True) 

        # 3. Create the buttons
        self.add_tool_button("B", ToolType.BRUSH, "Brush (B)")
        self.add_tool_button("E", ToolType.ERASER, "Eraser (E)")
        self.add_tool_button("M", ToolType.MARQUEE, "Marquee (M)")
        self.add_tool_button("L", ToolType.LASSO, "Lasso (L)")

        self.layout.addStretch() # Pushes all buttons to the top

    def add_tool_button(self, text, tool_type, tooltip):
        btn = QPushButton(text)
        btn.setCheckable(True)
        btn.setToolTip(tooltip)
        btn.setFixedSize(40, 40)
        
        # Connect the click to our internal handler
        btn.clicked.connect(lambda: self.tool_selected.emit(tool_type))
        
        self.group.addButton(btn)
        self.layout.addWidget(btn)
        
        # Default the Brush to 'on'
        if tool_type == ToolType.BRUSH:
            btn.setChecked(True)