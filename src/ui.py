from copy import deepcopy
from io import BytesIO
from json import dump as json_dump, load as json_load
from PIL import Image
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction, QIcon, QFontDatabase, QFont
from PySide6.QtWidgets import (QMainWindow, QGroupBox, QFileDialog, QMenuBar, QMenu, QFormLayout,
                                QPushButton, QSizePolicy, QGridLayout, QDialog, QDialogButtonBox,
                                QSpinBox, QCheckBox, QLabel, QMessageBox, QToolBar, QLineEdit,
                                QHBoxLayout, QWidget, QScrollArea, QVBoxLayout, QTabWidget, QComboBox,
                                QRadioButton)
from os import path as os_path
from re import compile as re_compile, match as re_match
from urllib import request

from bingo import Bingo

class App(QMainWindow):
    def __init__(self):
        super().__init__()

        self.importSettings()
        self.bingo = Bingo(0, False, False)
        self.prev_bingo = deepcopy(self.bingo)
        self.save_file = ""
        self.replaceMode = False

        self.initUI()

    def initUI(self):
        """
        Creates the UI at start-up.
        """
        # Window parameters
        self.setWindowIcon(QIcon("resources/icon.ico"))
        self.setWindowTitle("Bearathon 5")
        self.central_widget = QGroupBox()
        self.bingo_layout = QGridLayout()
        self.bingo_layout.setSpacing(0)
        self.central_widget.setLayout(self.bingo_layout)
        self.setCentralWidget(self.central_widget)
        self.createMenuBar()
        self.createToolBar()
        self.showMaximized()

    ###########
    # Menubar #
    ###########

    def createMenuBar(self):
        """
        Menubar builder.
        """
        menuBar = QMenuBar(self)
        
        # Create menus
        fileMenu = QMenu("&File", self)
        editMenu = QMenu("&Edit", self)
        settingsMenu = QMenu("&Settings", self)
        
        # Add menus to menubar
        menuBar.addMenu(fileMenu)
        menuBar.addMenu(editMenu)
        menuBar.addMenu(settingsMenu)

        # Create actions
        fileNew = QAction("&New", self)
        fileNew.triggered.connect(self.fileNew)
        fileOpen = QAction("&Open", self)
        fileOpen.triggered.connect(self.fileOpen)
        fileExport = QAction("&Export Objectives List", self)
        fileExport.triggered.connect(self.fileExportList)
        editUndo = QAction("&Undo", self)
        editUndo.triggered.connect(self.editUndo)
        editManageList = QAction("&Manage Objectives List", self)
        editManageList.triggered.connect(self.editManageList)
        settingsAppearance = QAction("&Appearance", self)
        settingsAppearance.triggered.connect(self.settingsAppearance)

        # Add actions to menus
        fileMenu.addActions([fileNew,
                             fileOpen,
                             fileExport])
        editMenu.addActions([editUndo,
                             editManageList])
        settingsMenu.addActions([settingsAppearance])

        self.setMenuBar(menuBar)

    def fileNew(self):
        """
        Opens a new bingo from a csv file of items.
        """
        dlg = newBingoSetupDialog()
        if dlg.exec():
            output = dlg.output()
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setWindowTitle("Warning")
            msg.setWindowIcon(QIcon("resources/icon.ico"))
            if not output["list_file"]:
                msg.setText("Objectives List File missing!")
                msg.exec()
            elif not output["save_file"]:
                msg.setText("Save File missing!")
                msg.exec()
            elif output["pokemon"] and output["size"] % 2 == 0:
                msg.setText("Pokemon in middle square cannot be checked while size is even!")
                msg.exec()
            else:
                self.save_file = output["save_file"]
                self.bingo = Bingo(output["size"], output["pokemon"], active=True, new=True, list_file=output["list_file"])
                self.prev_bingo = deepcopy(self.bingo)
                self.save()
                self.updateBingoUI()

    def fileOpen(self):
        """
        Opens a bingo from a save file.
        """
        fileName, _ = QFileDialog.getOpenFileName(self, "Open File", "","JSON File (*.json);;All Files (*)")
        if fileName:
            with open(fileName, 'r') as f:
                data = json_load(f)
            try:
                size = int(data["size"])
                pokemon = data["pokemon"]
                grid = data["grid"]
                obj_list = data["list"]
                current_pokemon = data["current_pokemon"]
                pokemon_status = data["pokemon_status"]
                self.bingo = Bingo.fromSave(size, pokemon, grid, obj_list, current_pokemon, pokemon_status)
                self.save_file = fileName
                self.prev_bingo = deepcopy(self.bingo)
                self.updateBingoUI()
            except Exception as e:
                msg = QMessageBox()
                msg.setIcon(QMessageBox.Icon.Warning)
                msg.setWindowTitle("Couldn't read file.")
                msg.setWindowIcon(QIcon("resources/icon.ico"))
                msg.setText(str(e))
                msg.exec()
    
    def fileExportList(self):
        """
        Opens a file dialog to save the objectives list file.
        """
        fileName, _ = QFileDialog.getSaveFileName(self, "Save File", "","CSV File (*.csv)")
        if fileName:
            self.bingo.export_list(fileName)

    def editUndo(self):
        """
        Reverts to the previous bingo state. (Only 1 previous state gets saved!)
        """
        if self.prev_bingo.active:
            self.bingo = deepcopy(self.prev_bingo)
            self.save()
            self.updateBingoUI()
    
    def editManageList(self):
        """
        Opens a dialog to manage the objectives list.
        """
        if self.bingo.active:
            dlg = manageListDialog(self.bingo.list)
            if dlg.exec():
                self.bingo.list = dlg.output()
                self.updateBingoUI()

    def settingsAppearance(self):
        """
        Opens a dialog to change and save appearance settings.
        """
        dlg = appearanceDialog(self.settings)
        if dlg.exec():
            self.settings["appearance"] = dlg.output()
            self.saveSettings()
            self.updateBingoUI()

    ###########
    # Toolbar #
    ###########

    def createToolBar(self):
        """
        Toolbar Builder.
        """
        toolBar = QToolBar()

        # Create actions
        shuffle = QAction("&Shuffle", self)
        shuffle.triggered.connect(self.toolShuffle)
        replace = QAction("&Replace", self)
        replace.triggered.connect(self.toolReplace)
        new_poke = QAction("&New Pokemon", self)
        new_poke.triggered.connect(self.toolNewPoke)
        wipe = QAction("&Wipe the board", self)
        wipe.triggered.connect(self.toolWipe)
        reset = QAction("&Reset", self)
        reset.triggered.connect(self.toolReset)

        # Add actions to toolbar
        toolBar.addActions([shuffle,
                            replace,
                            new_poke,
                            wipe,
                            reset])

        self.addToolBar(toolBar)
    
    def toolShuffle(self):
        if self.bingo.active:
            self.prev_bingo = deepcopy(self.bingo)
            self.bingo.shuffle()
            self.save()
            self.updateBingoUI()

    def toolReplace(self):
        if self.bingo.active:
            if self.replaceMode:
                self.replaceMode = False
                # visual cue that mode changed
                self.updateBingoUI()
            else:
                self.replaceMode = True
                # visual cue that mode changed
                for row in self.bingo_squares:
                    for square in row:
                        square.setStyleSheet("background-color: " + self.settings["appearance"]["replace_color"])
                self.bingo_layout.update()

    def toolNewPoke(self):
        if self.bingo.active and self.bingo.pokemon_bool:
            dlg = replacePokeDialog(self.bingo.pokemon_list)
            if dlg.exec():
                self.prev_bingo = deepcopy(self.bingo)
                random, new_poke = dlg.output()
                self.bingo.replace(int(self.bingo.size/2), int(self.bingo.size/2), random, new_poke)
                self.save()
                self.updateBingoUI()

    def toolWipe(self):
        if self.bingo.active:
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setWindowTitle("Warning")
            msg.setText("Are you sure you want to wipe the board?")
            msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if msg.exec() == QMessageBox.StandardButton.Yes:
                self.prev_bingo = deepcopy(self.bingo)
                self.bingo.populate()
                self.save()
                self.updateBingoUI()

    def toolReset(self):
        if self.bingo.active:
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setWindowTitle("Warning")
            msg.setWindowIcon(QIcon("resources/icon.ico"))
            msg.setText("Are you sure you want to reset?\nYou will lose all objective progress.")
            msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if msg.exec() == QMessageBox.StandardButton.Yes:
                self.prev_bingo = deepcopy(self.bingo)
                self.bingo.reset()
                self.save()
                self.updateBingoUI()

    ########
    # Misc #
    ########
                
    def save(self):
        """
        Saves the current file.
        """
        if self.bingo.active:
            bingo_dict = self.bingo.toDict()
            with open(self.save_file, "w") as f:
                json_dump(bingo_dict, f, indent=1)

    def updateBingoUI(self):
        for i in reversed(range(self.bingo_layout.count())):
            item = self.bingo_layout.itemAt(i)
            if item is not None:
                item.widget().setParent(None)
        self.bingo_squares = []
        for i in range(self.bingo.size):
            row = []
            for j in range(self.bingo.size):
                square = self.createSquare(i, j)
                self.bingo_layout.addWidget(square, i, j)
                row.append(square)
            self.bingo_squares.append(row)
        self.bingo_layout.update()

    def createSquare(self, i: int, j: int) -> QPushButton:
        font = QFont(self.settings["appearance"]["font"], self.settings["appearance"]["text_size"])
        font.setBold(self.settings["appearance"]["text_bold"])
        square = QPushButton()
        square.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Minimum)
        square.clicked.connect(self.squarePress)
        if not (self.bingo.pokemon_bool and i == j and i == int(self.bingo.size/2)):
            label = QLabel(self.bingo.grid[i][j], square)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setWordWrap(True)
            label.setFont(font)
            label.setStyleSheet("color: " + self.settings["appearance"]["text_color"])
            squareLayout = QHBoxLayout(square)
            squareLayout.addWidget(label)
            if self.bingo.list[self.bingo.grid[i][j]] == 1:
                square.setStyleSheet("background-color: " + self.settings["appearance"]["complete_color"])
            else:
                square.setStyleSheet("")
        else:
            if self.settings["appearance"]["pokemon_sprite"]:
                try:
                    square.setIcon(self.getPokemonSprite(self.bingo.grid[i][j]))
                    square.setIconSize(square.size())
                    square.setMaximumSize(QSize(int(self.central_widget.size().width()/self.bingo.size)-10, int(self.central_widget.size().height()/self.bingo.size)-10))
                except Exception as e:
                    label = QLabel(self.bingo.grid[i][j]+"\n"+str(e)+"\n"+self.url, square)
                    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    label.setWordWrap(True)
                    label.setFont(font)
                    label.setStyleSheet("color: " + self.settings["appearance"]["text_color"])
                    squareLayout = QHBoxLayout(square)
                    squareLayout.addWidget(label)
            else:
                label = QLabel(self.bingo.grid[i][j], square)
                label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                label.setWordWrap(True)
                label.setFont(font)
                label.setStyleSheet("color: " + self.settings["appearance"]["text_color"])
                squareLayout = QHBoxLayout(square)
                squareLayout.addWidget(label)
            if self.bingo.pokemon_status == 1:
                square.setStyleSheet("background-color: " + self.settings["appearance"]["complete_color"])
            else:
                square.setStyleSheet("")
        return square

    def squarePress(self):
        sender = self.sender()
        for i, row in enumerate(self.bingo_squares):
            for j, square in enumerate(row):
                if sender == square:
                    if self.replaceMode:
                        if not (self.bingo.pokemon_bool and i == j and i == int(self.bingo.size/2)):
                            dlg = replaceSquareDialog(self.bingo.list, self.bingo.grid)
                            if dlg.exec():
                                self.prev_bingo = deepcopy(self.bingo)
                                random, newGoal = dlg.output()
                                self.bingo.replace(i, j, random, newGoal)
                            self.replaceMode = False
                        else:
                            dlg = replacePokeDialog(self.bingo.pokemon_list)
                            if dlg.exec():
                                self.prev_bingo = deepcopy(self.bingo)
                                random, new_poke = dlg.output()
                                self.bingo.replace(int(self.bingo.size/2), int(self.bingo.size/2), random, new_poke)
                        self.updateBingoUI()
                    else:
                        if not (self.bingo.pokemon_bool and i == j and i == int(self.bingo.size/2)):
                            if self.bingo.list[self.bingo.grid[i][j]] == 0:
                                self.bingo.list[self.bingo.grid[i][j]] = 1
                                square.setStyleSheet("background-color: " + self.settings["appearance"]["complete_color"])
                            elif self.bingo.list[self.bingo.grid[i][j]] == 1:
                                self.bingo.list[self.bingo.grid[i][j]] = 0
                                square.setStyleSheet("")
                        else:
                            if self.bingo.pokemon_status == 0:
                                self.bingo.pokemon_status = 1
                                square.setStyleSheet("background-color: " + self.settings["appearance"]["complete_color"])
                            elif self.bingo.pokemon_status == 1:
                                self.bingo.pokemon_status = 0
                                square.setStyleSheet("")
        self.save()
        self.bingo_layout.update()

    def getPokemonSprite(self, pokemon: str="") -> QIcon:
        pokemon_str = pokemon.lower()
        pokemon_str = pokemon_str.replace(" ", "-")
        pokemon_str = pokemon_str.replace("'", "")
        pokemon_str = pokemon_str.replace("%", "")
        pokemon_str = pokemon_str.replace(".", "")
        self.url = "https://img.pokemondb.net/sprites/home/normal/" + pokemon_str + ".png"
        req = request.Request(self.url, headers={"User-Agent": "Mozilla/5.0"})
        response = request.urlopen(req)
        img = Image.open(BytesIO(response.read()))
        img = img.crop(img.getbbox())   # crop empty borders
        return QIcon(img.toqpixmap())
    
    def importSettings(self):
        try:
            with open("resources/settings.json", 'r') as f:
                data = json_load(f)
            appearance = data["appearance"]
            pokemon_sprite = appearance["pokemon_sprite"]   # check if all the necessary elements are there
            complete_color = appearance["complete_color"] if self.hexCheck(appearance["complete_color"]) else "green"
            replace_color = appearance["replace_color"] if self.hexCheck(appearance["replace_color"]) else "red"
            text_font = appearance["font"]
            text_size = appearance["text_size"]
            text_bold = appearance["text_bold"]
            text_color = appearance["text_color"]

            self.settings = {"appearance": {"pokemon_sprite": pokemon_sprite,
                                            "complete_color": complete_color,
                                            "replace_color": replace_color,
                                            "font": text_font,
                                            "text_size": text_size,
                                            "text_bold": text_bold,
                                            "text_color": text_color}}
        except:
            self.settings = {"appearance": {"pokemon_sprite": True,
                                            "complete_color": "#008000",
                                            "replace_color": "#ff0000",
                                            "font": QFontDatabase.SystemFont.GeneralFont.name,
                                            "text_size": 10,
                                            "text_bold": False,
                                            "text_color": "#ffffff"}}
            self.saveSettings()
            msg = QMessageBox()
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setWindowTitle("Settings import error")
            msg.setWindowIcon(QIcon("resources/icon.ico"))
            msg.setText("Couldn't import settings. Default settings were used and saved.")
            msg.exec()

    def saveSettings(self):
        try:
            with open("resources/settings.json", 'w') as f:
                json_dump(self.settings, f)
        except:
            with open("resources/settings.json", 'x') as f:
                json_dump(self.settings, f)

    def hexCheck(self, hex: str):
        hexa_code = re_compile(r'^#([a-fA-F0-9]{6}|[a-fA-F0-9]{3})$')
        return bool(re_match(hexa_code, hex))

##################
# Custom dialogs #
##################

class newBingoSetupDialog(QDialog):
    def __init__(self):
        super().__init__()

        self.setWindowIcon(QIcon("resources/icon.ico"))
        self.setWindowTitle("New Bingo Setup")

        buttonBox = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttonBox.accepted.connect(self.accept)
        buttonBox.rejected.connect(self.reject)

        layout = QFormLayout(self)

        open = QPushButton("Open", self)
        open.pressed.connect(self.openButton)
        layout.addRow("Import List of Objectives:", open)
        self.list_file = ""
        self.list_file_label = QLabel(self)
        layout.addRow("List of Objectives Location:", self.list_file_label)
        self.bingo_size = QSpinBox(self, minimum=1, singleStep=2, value=5)
        layout.addRow("Bingo Size (x by x):", self.bingo_size)
        self.pokemon = QCheckBox(self)
        self.pokemon.setChecked(True)
        layout.addRow("Pokemon in Middle Square:", self.pokemon)
        save = QPushButton("Save", self)
        save.pressed.connect(self.saveButton)
        layout.addRow("Save Bingo File:", save)
        self.save_file = ""
        self.save_file_label = QLabel(self)
        layout.addRow("Save File Location:", self.save_file_label)
        
        layout.addWidget(buttonBox)

    def openButton(self):
        fileName, _ = QFileDialog.getOpenFileName(self, "THE List File", "","CSV File (*.csv);;Text File (*.txt);;All Files (*)")
        if fileName:
            self.list_file = fileName
            self.list_file_label.setText(fileName)

    def saveButton(self):
        fileName, _ = QFileDialog.getSaveFileName(self, "Save As", "","JSON File (*.json)")
        if fileName:
            root, ext = os_path.splitext(fileName)
            ext = ".json"
            fileName = root + ext
            self.save_file = fileName
            self.save_file_label.setText(fileName)

    def output(self) -> dict:
        return {"list_file": self.list_file,
                "size": self.bingo_size.value(),
                "pokemon": self.pokemon.isChecked(),
                "save_file": self.save_file}
    
class replacePokeDialog(QDialog):
    def __init__(self, poke_list: list):
        super().__init__()
        
        self.setWindowIcon(QIcon("resources/icon.ico"))
        self.setWindowTitle("Change Pokemon")

        buttonBox = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttonBox.accepted.connect(self.accept)
        buttonBox.rejected.connect(self.reject)

        layout = QFormLayout(self)

        self.random = QRadioButton("Random:", self)
        layout.addWidget(self.random)
        self.chooseGoal_check = QRadioButton("Choose Pokemon:", self)
        layout.addWidget(self.chooseGoal_check)
        self.choose_goal = QComboBox(self)
        self.choose_goal.setEditable(True)
        self.choose_goal.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.choose_goal.addItems(poke_list)
        self.choose_goal.clearEditText()
        layout.addWidget(self.choose_goal)
        
        layout.addWidget(buttonBox)

    def output(self) -> tuple[bool, str]:
        """
        Returns a bool for random in 1 and new goal if not random in 2.
        """
        if self.random.isChecked():
            return True, ""
        elif self.chooseGoal_check.isChecked():
            return False, self.choose_goal.currentText()
        else:
            return False, ""

class replaceSquareDialog(QDialog):
    def __init__(self, obj_list: dict, grid: list):
        super().__init__()

        grid_list = []
        for row in grid:
            for obj in row:
                grid_list.append(obj)
        
        self.setWindowIcon(QIcon("resources/icon.ico"))
        self.setWindowTitle("Replace Objective")

        buttonBox = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttonBox.accepted.connect(self.accept)
        buttonBox.rejected.connect(self.reject)

        layout = QVBoxLayout(self)

        self.random = QRadioButton("Random:", self)
        layout.addWidget(self.random)
        self.chooseGoal_check = QRadioButton("Choose existing objective:", self)
        layout.addWidget(self.chooseGoal_check)
        self.choose_goal = QComboBox(self)
        self.choose_goal.setEditable(True)
        self.choose_goal.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        for key in obj_list:
            if obj_list[key] == 0 and not grid_list.__contains__(key):
                self.choose_goal.addItem(key)
        self.choose_goal.clearEditText()
        layout.addWidget(self.choose_goal)
        self.newGoal_check = QRadioButton("New objective:", self)
        layout.addWidget(self.newGoal_check)
        self.newGoal = QLineEdit(self)
        self.newGoal.setEnabled(True)
        layout.addWidget(self.newGoal)
        
        layout.addWidget(buttonBox)

    def output(self) -> tuple[bool, str]:
        """
        Returns a bool for random in 1 and new goal if not random in 2.
        """
        if self.random.isChecked():
            return True, ""
        elif self.chooseGoal_check.isChecked():
            return False, self.choose_goal.currentText()
        elif self.newGoal_check.isChecked():
            return False, self.newGoal.text()
        else:
            return False, ""
    
class manageListDialog(QDialog):
    def __init__(self, obj_list: dict):
        super().__init__()

        self.setWindowIcon(QIcon("resources/icon.ico"))
        self.setWindowTitle("Manage Objectives")

        buttonBox = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttonBox.accepted.connect(self.accept)
        buttonBox.rejected.connect(self.reject)

        tabWidget = QTabWidget()
        tabWidget.addTab(self.status_tab(obj_list), "Status")
        tabWidget.addTab(self.add_tab(), "Add")
        tabWidget.addTab(self.remove_tab(), "Remove")

        layout = QVBoxLayout(self)
        layout.addWidget(tabWidget)
        layout.addWidget(buttonBox)

    def status_tab(self, obj_list: dict) -> QWidget:
        form = QWidget()
        self.form_layout = QFormLayout()
        self.form_dict = {}

        for key in obj_list:
            value = QSpinBox(self)
            value.setMinimum(0)
            value.setMaximum(1)
            value.setValue(obj_list[key])
            self.form_dict[key] = value
            self.form_layout.addRow(key, value)
        form.setLayout(self.form_layout)

        scroll = QScrollArea()
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidgetResizable(True)
        scroll.setWidget(form)

        searchbar = QLineEdit()
        searchbar.textChanged.connect(self.search_update)

        container = QWidget()
        containerLayout = QVBoxLayout()
        containerLayout.addWidget(searchbar)
        containerLayout.addWidget(scroll)
        container.setLayout(containerLayout)
        return container
    
    def add_tab(self) -> QWidget:
        add_layout = QFormLayout()
        self.new_goal = QLineEdit()
        add_layout.addRow("New Objective:", self.new_goal)
        add_goal = QPushButton("Add")
        add_goal.pressed.connect(self.add_goal)
        add_layout.addRow("", add_goal)
        container = QWidget()
        container.setLayout(add_layout)
        return container
    
    def remove_tab(self) -> QWidget:
        remove_layout = QFormLayout()
        self.remove_goal = QComboBox()
        self.remove_goal.setEditable(True)
        self.remove_goal.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.remove_goal.addItems(list(self.form_dict.keys()))
        self.remove_goal.clearEditText()
        remove_layout.addRow("Remove:", self.remove_goal)
        remove = QPushButton("Remove")
        remove.pressed.connect(self.remove)
        remove_layout.addRow("", remove)
        container = QWidget()
        container.setLayout(remove_layout)
        return container

    def search_update(self, text: str):
        for key in self.form_dict:
            for idx in range(self.form_layout.rowCount()):
                widgetItem = self.form_layout.itemAt(idx, QFormLayout.ItemRole.LabelRole)
                if key == widgetItem.widget().text(): # type: ignore
                    if text.lower() in key.lower():
                        self.form_layout.setRowVisible(idx, True)
                    else:
                        self.form_layout.setRowVisible(idx, False)

    def add_goal(self):
        if self.new_goal.text():
            value = QSpinBox(self)
            value.setMinimum(0)
            value.setMaximum(1)
            value.setValue(0)
            self.form_dict[self.new_goal.text()] = value
            self.form_layout.addRow(self.new_goal.text(), value)
            self.remove_goal.addItem(self.new_goal.text())
            self.new_goal.clear()
    
    def remove(self):
        if self.remove_goal.currentText():
            if self.remove_goal.currentText() in self.form_dict:
                self.form_layout.removeRow(list(self.form_dict.keys()).index(self.remove_goal.currentText()))
                self.form_dict.pop(self.remove_goal.currentText())
                self.remove_goal.removeItem(self.remove_goal.findText(self.remove_goal.currentText()))
                self.remove_goal.clearEditText()
            else:
                msg = QMessageBox()
                msg.setIcon(QMessageBox.Icon.Warning)
                msg.setWindowTitle("Warning")
                msg.setWindowIcon(QIcon("resources/icon.ico"))
                msg.setText("Objective not found. Nothing was removed.")
                msg.exec()

    def output(self) -> dict:
        output_dict = {}
        for key in self.form_dict:
            output_dict[key] = self.form_dict[key].value()
        return output_dict
    
class appearanceDialog(QDialog):
    def __init__(self, current_settings: dict):
        super().__init__()

        self.setWindowIcon(QIcon("resources/icon.ico"))
        self.setWindowTitle("Manage Objectives")

        buttonBox = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttonBox.accepted.connect(self.accept)
        buttonBox.rejected.connect(self.reject)

        layout = QFormLayout(self)

        current_app_settings = current_settings["appearance"]

        self.pokemon_sprite = QCheckBox(self)
        self.pokemon_sprite.setChecked(current_app_settings["pokemon_sprite"])
        layout.addRow("Show Pokemon Sprite:", self.pokemon_sprite)
        self.complete_color = QLineEdit(self)
        self.complete_color.setText(current_app_settings["complete_color"])
        self.completeColorChange()
        self.complete_color.textChanged.connect(self.completeColorChange)
        layout.addRow("Completed Objective Colour (hex):", self.complete_color)
        self.replace_color = QLineEdit(self)
        self.replace_color.setText(current_app_settings["replace_color"])
        self.replaceColorChange()
        self.replace_color.textChanged.connect(self.replaceColorChange)
        layout.addRow("Replace Objective Colour (hex):", self.replace_color)
        self.text_font = QComboBox(self)
        self.text_font.setEditable(False)
        self.text_font.addItems(QFontDatabase.families())
        self.text_font.setCurrentText(current_app_settings["font"])
        layout.addRow("Font", self.text_font)
        self.text_size = QSpinBox(self)
        self.text_size.setValue(current_app_settings["text_size"])
        self.text_size.setMinimum(10)
        self.text_size.setMaximum(50)
        layout.addRow("Text size:", self.text_size)
        self.text_bold = QCheckBox(self)
        self.text_bold.setChecked(current_app_settings["text_bold"])
        layout.addRow("Bold text:", self.text_bold)
        self.text_color = QLineEdit(self)
        self.text_color.setText(current_app_settings["text_color"])
        self.textColorChange()
        self.text_color.textChanged.connect(self.textColorChange)
        layout.addRow("Text Colour (hex):", self.text_color)

        layout.addWidget(buttonBox)
        
    def completeColorChange(self):
        if self.hexCheck(self.complete_color.text()):
            self.complete_color.setStyleSheet("background-color: " + self.complete_color.text())
        else:
            self.complete_color.setStyleSheet("background-color: #008000")

    def replaceColorChange(self):
        if self.hexCheck(self.replace_color.text()):
            self.replace_color.setStyleSheet("background-color: " + self.replace_color.text())
        else:
            self.replace_color.setStyleSheet("background-color: #ff0000")

    def textColorChange(self):
        if self.hexCheck(self.text_color.text()):
            self.text_color.setStyleSheet("background-color: " + self.text_color.text())
        else:
            self.text_color.setStyleSheet("background-color: #ffffff")

    def hexCheck(self, hex: str):
        hexa_code = re_compile(r'^#([a-fA-F0-9]{6}|[a-fA-F0-9]{3})$')
        return bool(re_match(hexa_code, hex))

    def output(self) -> dict:
        return {"pokemon_sprite": self.pokemon_sprite.isChecked(),
                "complete_color": self.complete_color.text() if self.hexCheck(self.complete_color.text()) else "#008000",
                "replace_color": self.replace_color.text() if self.hexCheck(self.replace_color.text()) else "#ff0000",
                "font": self.text_font.currentText(),
                "text_size": self.text_size.value(),
                "text_bold": self.text_bold.isChecked(),
                "text_color": self.text_color.text() if self.hexCheck(self.text_color.text()) else "#ffffff"}