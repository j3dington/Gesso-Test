from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QDockWidget,
                            QToolButton, QFrame, QSizePolicy, QSpacerItem, QPushButton,
                            QSlider, QLabel, QColorDialog, QFileDialog, QMessageBox, QMenu,
                            QDialog, QSpinBox, QFormLayout, QDialogButtonBox, QMenuBar)
from PyQt6.QtGui import QAction, QActionGroup, QResizeEvent, QColor, QShortcut, QKeySequence
from PyQt6.QtCore import Qt, QSize, QPoint, QRect, QByteArray

# --- LOCAL IMPORTS ---
from canvas import Canvas
from enums import ToolType
from ui.layer_panel import LayerPanel
from draggable import DraggableFrame
from styles import get_stylesheet
from assets import get_qicon, get_custom_cursor, get_available_brushes, load_custom_fonts
from brush_settings import BrushSettingsPanel, BrushSettings
from diagnostics import DiagnosticsPanel
from reference_board_window import ReferenceBoardWindow
from drawing_engine import DrawingEngine
from ui.tools_panel import ToolsPanel
from ui.title_bar import CustomTitleBar

# --- DIALOGS ---
class NewCanvasDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("NEW PROJECT")
        self.setFixedSize(300, 200)
        self.setStyleSheet("""
            QDialog { background-color: #F5F0ED; border: 2px solid #FF6000; border-radius: 10px; }
            QLabel { font-weight: bold; color: #757575; }
            QSpinBox { padding: 5px; border: 1px solid #E0E0E0; border-radius: 4px; }
        """)
        layout = QFormLayout(self)
        self.width_input = QSpinBox()
        self.width_input.setRange(100, 8000)
        self.width_input.setValue(1920)
        self.height_input = QSpinBox()
        self.height_input.setRange(100, 8000)
        self.height_input.setValue(1080)
        layout.addRow("WIDTH (PX)", self.width_input)
        layout.addRow("HEIGHT (PX)", self.height_input)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

    def get_dimensions(self):
        return self.width_input.value(), self.height_input.value()

# --- MAIN WINDOW ---
class MainWindow(QMainWindow):
    def __init__(self, width, height):
        super().__init__()
        
        # --- 1. PRE-FLIGHT (Flags & Identity) ---
        self.setWindowTitle("Gesso")
        self.setWindowIcon(get_qicon("logo"))
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.resize(1400, 900)
        
        # --- 2. THE HARDWARE (The Logic Center) ---
        self.drawing_engine = DrawingEngine()
        self.canvas = Canvas(width, height)
        self.canvas.engine = self.drawing_engine
        self.reference_board_window = None

        # --- 3. THE CHASSIS (Basic UI Framework) ---
        self.title_bar = CustomTitleBar(self)
        self.root_container = QFrame()
        self.root_container.setObjectName("RootFrame")
        self.setCentralWidget(self.root_container)
        self.main_layout = QVBoxLayout(self.root_container)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)
        
        self.load_resources()

        # --- 4. PERIPHERALS (Creating the Panels) ---
        # We MUST create the frame objects here before setup_docking uses them
        self.bag_frame = QFrame()
        self.bag_frame.setObjectName("TheBag")
        
        self.layer_panel = LayerPanel(self.canvas)
        self.diagnostics = DiagnosticsPanel(self.canvas)
        self.diagnostics.setParent(self)
        self.diagnostics.hide()
        
        self.brush_studio = BrushSettingsPanel(self.canvas)
        self.brush_studio.setParent(self)
        self.brush_studio.hide()

        # --- 5. THE BOOT SEQUENCE (Crucial Order) ---
        # 1. First, populate the content logic
        self.setup_the_bag_content() 
        # 2. Then, build the Dock sleeves
        self.setup_docking() 
        # 3. Finally, assemble the vertical stack (Title -> Menu -> Canvas)
        self.setup_ui()
        
        # Signals & Slots
        self.setup_shortcuts()
        self.canvas.color_changed.connect(self.brush_studio.color_picker.set_color)
        self.canvas.tool_changed.connect(self.update_bag_ui)
        self.diagnostics.visibility_changed.connect(self.sync_diag_ui)
        
        self.apply_theme("#F5F0ED") # Light Beige Theme
        
    def load_resources(self):
        """The 'One Spot' for all Gesso brand assets."""
        load_custom_fonts(preferred_font="DM SANS")
        
        # We store these as 'Member Variables' (self.) so the whole 
        # class can access them later without re-loading from the disk.
        self.cursors = {
            "arrow": get_custom_cursor("cursor_arrow", hotspot=(0,0)),
            "hand": get_custom_cursor("cursor_hand_pointing", hotspot=(0,0)),
            "wait": get_custom_cursor("cursor_loading", hotspot=(16,16)),
            "cross": get_custom_cursor("cursor_crosshair", hotspot=(16,16))
        }
        
        # Set the initial 'Business Card' default
        self.setCursor(self.cursors["arrow"])

    # --- UI ASSEMBLY METHODS ---

    def setup_ui(self):
        """Assembles the Vertical Stack."""
        self.main_layout.addWidget(self.title_bar)
        self.setup_menus() # This method inserts the Menu at Index 1
        self.setup_tool_options_bar() # This inserts the Options at Index 2
        self.main_layout.addWidget(self.canvas, stretch=1)

    def setup_docking(self):
        """Krita-style workspace with modern business card aesthetics."""
        # Enable Nesting and Tabbed views
        self.setDockOptions(
            QMainWindow.DockOption.AllowNestedDocks | 
            QMainWindow.DockOption.AllowTabbedDocks |
            QMainWindow.DockOption.AnimatedDocks
        )

        # THE BAG DOCK
        self.bag_dock = QDockWidget(self)
        self.bag_dock.setObjectName("BagDock")
        self._apply_modern_dock_settings(self.bag_dock, self.bag_frame)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.bag_dock)

        # THE LAYERS DOCK
        self.layers_dock = QDockWidget(self)
        self.layers_dock.setObjectName("LayersDock")
        self._apply_modern_dock_settings(self.layers_dock, self.layer_panel)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.layers_dock)

    def _apply_modern_dock_settings(self, dock, widget):
        """Standardizes the 'Modern Business Card' look and behavior."""
        dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable | 
            QDockWidget.DockWidgetFeature.DockWidgetFloatable |
            QDockWidget.DockWidgetFeature.DockWidgetClosable
        )
        dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)

        # The Handle
        handle = QFrame()
        handle.setFixedHeight(15)
        handle.setStyleSheet("background-color: #2D2D2D; border: none;")
        dock.setTitleBarWidget(handle)

        # THE HOVER LOGIC: Switching cursors on entry
        # We set the cursor specifically for the Dock and its internal widget
        dock.setCursor(self.cursors["hand"])
        widget.setCursor(self.cursors["hand"])

        dock.setWidget(widget)
        dock.setStyleSheet("QDockWidget { border: 1px solid #2D2D2D; background-color: #E1E4E8; }")

    def setup_menus(self):
        self.menuBar().setVisible(False)
        self.custom_menubar = QMenuBar()
        view_menu = self.custom_menubar.addMenu("&View")
        
        self.diag_action = QAction("System Diagnostics", self)
        self.diag_action.setCheckable(True)
        self.diag_action.triggered.connect(self.toggle_diagnostics)
        
        self.ref_board_action = QAction("Reference Board", self)
        self.ref_board_action.triggered.connect(self.toggle_reference_board)
        
        view_menu.addAction(self.diag_action)
        view_menu.addSeparator()
        view_menu.addAction(self.ref_board_action)
        view_menu.addSeparator()
        view_menu.addAction(self.bag_dock.toggleViewAction())
        view_menu.addAction(self.layers_dock.toggleViewAction())
        
        self.main_layout.insertWidget(1, self.custom_menubar)

    def setup_tool_options_bar(self):
        """The Krita-style dynamic bar."""
        self.options_bar = QFrame()
        self.options_bar.setObjectName("OptionsBar")
        self.options_bar.setFixedHeight(45)
        self.options_layout = QHBoxLayout(self.options_bar)
        self.options_layout.setContentsMargins(15, 0, 15, 0)
        self.options_bar.setStyleSheet("""
            QFrame#OptionsBar { background-color: #2D2D2D; border-bottom: 1px solid #1A1A1A; }
            QLabel { color: #F5F0ED; font-weight: bold; font-size: 10px; }
        """)
        self.main_layout.insertWidget(2, self.options_bar)

    def setup_the_bag_content(self):
        """Populates the Bag. FIX: Explicit Layout assignment."""
        layout = QVBoxLayout(self.bag_frame)
        layout.setContentsMargins(12, 20, 12, 20)
        layout.setSpacing(15) 
        
        self.bag_frame.setMinimumWidth(125) # Prevent 'White Screen' collapsing
        self.bag_frame.setStyleSheet("background-color: #F5F0ED; border: none;")

        self.tool_group = QActionGroup(self)

        # Utility Row
        top_row = QHBoxLayout()
        self.btn_studio = self._create_modern_tool_btn("sliders", self.toggle_brush_studio)
        self.btn_diag = self._create_modern_tool_btn("gauge", self.toggle_diagnostics)
        self.btn_ref = self._create_modern_tool_btn("chalkboard", self.toggle_reference_board)
        top_row.addStretch(); top_row.addWidget(self.btn_studio); top_row.addWidget(self.btn_diag); top_row.addWidget(self.btn_ref); top_row.addStretch()
        layout.addLayout(top_row)

        layout.addWidget(self._create_minimal_divider())

        # Art Tools
        self.act_brush = self._add_modern_tool(layout, "brush", "B", ToolType.BRUSH)
        self.act_erase = self._add_modern_tool(layout, "eraser", "E", ToolType.ERASER)
        self.act_fill  = self._add_modern_tool(layout, "fill", "G", ToolType.FILL)
        self.act_eye   = self._add_modern_tool(layout, "eyedropper", "I", ToolType.EYEDROPPER)
        
        layout.addStretch()

        # Properties
        self.btn_color = QToolButton()
        self.btn_color.setFixedSize(36, 36)
        self.btn_color.setStyleSheet(f"background-color: {self.canvas.brush_color.name()}; border: 2px solid #2D2D2D; border-radius: 18px;")
        self.btn_color.clicked.connect(self.open_color_picker)
        color_row = QHBoxLayout(); color_row.addStretch(); color_row.addWidget(self.btn_color); color_row.addStretch()
        layout.addLayout(color_row)

        s_cont, self.slider_size = self.create_slider("SIZE", 1, 500, 20, self.canvas.set_brush_size)
        layout.addWidget(s_cont)

        # THE CRITICAL FIX: Ensure the frame accepts the layout
        self.bag_frame.setLayout(layout)

    # --- MODERN HELPERS ---

    def _create_modern_tool_btn(self, icon, callback):
        btn = QToolButton()
        btn.setIcon(get_qicon(icon))
        btn.setFixedSize(32, 32)
        btn.setCheckable(True)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.clicked.connect(callback)
        btn.setStyleSheet("""
            QToolButton { background: transparent; border: 1px solid #2D2D2D; border-radius: 4px; }
            QToolButton:checked { background-color: #2D2D2D; }
        """)
        return btn

    def _add_modern_tool(self, layout, icon, shortcut, ttype):
        action = QAction(self)
        action.setCheckable(True)
        action.setShortcut(shortcut)
        action.setIcon(get_qicon(icon))
        action.triggered.connect(lambda: self.canvas.set_tool(ttype))
        self.tool_group.addAction(action)
        btn = QToolButton()
        btn.setDefaultAction(action)
        btn.setFixedSize(40, 40)
        btn.setStyleSheet("QToolButton:checked { border: 1px solid #2D2D2D; background-color: white; }")
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)
        return action

    def _create_minimal_divider(self):
        line = QFrame(); line.setFrameShape(QFrame.Shape.HLine); line.setFixedHeight(1)
        line.setStyleSheet("background-color: #2D2D2D;"); return line

    # --- CORE LOGIC ---
    def resizeEvent(self, event):
        offset_y = self.title_bar.height() + self.custom_menubar.height() + self.options_bar.height()
        self.canvas.setGeometry(0, offset_y, self.root_container.width(), self.root_container.height() - offset_y)
        super().resizeEvent(event)

    def toggle_diagnostics(self):
        self.diagnostics.hide() if self.diagnostics.isVisible() else self.diagnostics.show()
        self.diagnostics.move(20, self.height() - 120)

    def toggle_brush_studio(self, checked):
        if checked:
            self.brush_studio.show(); self.brush_studio.raise_()
            self.brush_studio.move(self.width()//2 - 125, self.height()//2 - 200)
        else: self.brush_studio.hide()

    def update_brush_menu(self):
        menu = QMenu(self)
        brushes = get_available_brushes()
        if brushes:
            for b in brushes:
                action = QAction(b.split('.')[0].replace('_', ' ').title(), self)
                action.triggered.connect(lambda checked, f=b: self.set_brush_shape(f))
                menu.addAction(action)
        self.btn_brush_tip.setMenu(menu)

    def set_brush_shape(self, shape_name):
        self.canvas.set_brush_shape(shape_name)
        self.btn_brush_tip.setText(shape_name.upper()[:5])

    def setup_shortcuts(self):
        QShortcut(QKeySequence("["), self).activated.connect(self.decrease_brush_size)
        QShortcut(QKeySequence("]"), self).activated.connect(self.increase_brush_size)
        QShortcut(QKeySequence("Ctrl+0"), self).activated.connect(self.reset_view)

    def decrease_brush_size(self): self.slider_size.setValue(max(1, self.slider_size.value() - 10))
    def increase_brush_size(self): self.slider_size.setValue(min(500, self.slider_size.value() + 10))

    def open_color_picker(self):
        color = QColorDialog.getColor(self.canvas.brush_color, self, "Select Color")
        if color.isValid():
            self.canvas.set_brush_color(color)
            self.btn_color.setStyleSheet(f"background-color: {color.name()}; border: 2px solid #2D2D2D; border-radius: 18px;")

    def toggle_reference_board(self):
        if self.reference_board_window is None:
            self.reference_board_window = ReferenceBoardWindow()
            self.reference_board_window.show()
        else:
            self.reference_board_window.setVisible(not self.reference_board_window.isVisible())
        self.sync_ref_ui(self.reference_board_window.isVisible())

    def sync_diag_ui(self, is_open):
        self.btn_diag.setChecked(is_open)
        if hasattr(self, 'diag_action'): self.diag_action.setChecked(is_open)

    def sync_ref_ui(self, is_open):
        self.btn_ref.setChecked(is_open)
        if hasattr(self, 'ref_board_action'): self.ref_board_action.setChecked(is_open)

    def apply_theme(self, hex_color):
        css = get_stylesheet(base_color=hex_color)
        self.setStyleSheet(css)

    def create_slider(self, label_text, min_val, max_val, default_val, callback):
        container = QWidget(); layout = QVBoxLayout(container); layout.setContentsMargins(0,0,0,0)
        layout.addWidget(QLabel(label_text, alignment=Qt.AlignmentFlag.AlignCenter))
        slider = QSlider(Qt.Orientation.Horizontal); slider.setRange(min_val, max_val); slider.setValue(default_val)
        slider.valueChanged.connect(callback); layout.addWidget(slider)
        return container, slider

    def update_bag_ui(self, tool_type):
        mapping = {ToolType.BRUSH: self.act_brush, ToolType.ERASER: self.act_erase, 
                ToolType.FILL: self.act_fill, ToolType.EYEDROPPER: self.act_eye}
        if tool_type in mapping: mapping[tool_type].setChecked(True)

    def reset_view(self):
        win_w, win_h = self.root_container.width(), self.root_container.height()
        scale = min((win_w * 0.8) / self.canvas.canvas_width, (win_h * 0.8) / self.canvas.canvas_height, 1.0)
        self.canvas.view_scale = scale
        self.canvas.view_offset = QPoint(int((win_w - self.canvas.canvas_width * scale) / 2), 
                                        int((win_h - self.canvas.canvas_height * scale) / 2))
        self.canvas.update()