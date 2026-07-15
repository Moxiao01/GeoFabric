"""
专题图导出对话框。
"""

from __future__ import annotations

from PyQt5 import QtCore, QtWidgets


class Ui_Form(QtWidgets.QWidget):
    """专题图预览与导出参数窗口。"""

    def __init__(self) -> None:
        super().__init__()
        self.setupUi()
        self.pushButton_choose.clicked.connect(self.Button_choose)
        self.pushButton_Cancel.clicked.connect(self.Button_Cancel)

    def setupUi(self) -> None:
        self.setObjectName("OutputDialog")
        self.resize(860, 620)

        layout = QtWidgets.QHBoxLayout(self)

        form_panel = QtWidgets.QWidget(self)
        form_layout = QtWidgets.QFormLayout(form_panel)

        self.textEdit_Scale = self._line_edit("")
        self.textEdit_MapX = self._line_edit("10")
        self.textEdit_MapY = self._line_edit("25")
        self.textEdit_Length = self._line_edit("180")
        self.textEdit_Width = self._line_edit("140")
        self.textEdit_TitleName = self._line_edit("专题地图")
        self.spinBox_FontSize = QtWidgets.QSpinBox(self)
        self.spinBox_FontSize.setRange(8, 48)
        self.spinBox_FontSize.setValue(18)
        self.textEdit_TitleX = self._line_edit("80")
        self.textEdit_TitleY = self._line_edit("10")
        self.textEdit_LegendName = self._line_edit("图例")
        self.textEdit_LegendX = self._line_edit("200")
        self.textEdit_LegendY = self._line_edit("30")
        self.textEdit_ScaleBarX = self._line_edit("25")
        self.textEdit_ScaleBarY = self._line_edit("175")
        self.textBrowser_Path = self._line_edit("")
        self.textEdit_OutputName = self._line_edit("thematic_map.pdf")

        form_layout.addRow("Scale", self.textEdit_Scale)
        form_layout.addRow("Map X", self.textEdit_MapX)
        form_layout.addRow("Map Y", self.textEdit_MapY)
        form_layout.addRow("Map Length", self.textEdit_Length)
        form_layout.addRow("Map Width", self.textEdit_Width)
        form_layout.addRow("Title Name", self.textEdit_TitleName)
        form_layout.addRow("Title Font", self.spinBox_FontSize)
        form_layout.addRow("Title X", self.textEdit_TitleX)
        form_layout.addRow("Title Y", self.textEdit_TitleY)
        form_layout.addRow("Legend Name", self.textEdit_LegendName)
        form_layout.addRow("Legend X", self.textEdit_LegendX)
        form_layout.addRow("Legend Y", self.textEdit_LegendY)
        form_layout.addRow("ScaleBar X", self.textEdit_ScaleBarX)
        form_layout.addRow("ScaleBar Y", self.textEdit_ScaleBarY)
        form_layout.addRow("Output Path", self.textBrowser_Path)
        form_layout.addRow("Output Name", self.textEdit_OutputName)

        button_layout = QtWidgets.QHBoxLayout()
        self.pushButton_choose = QtWidgets.QPushButton("Choose", self)
        self.pushButton_Preview = QtWidgets.QPushButton("Preview", self)
        self.pushButton_Export = QtWidgets.QPushButton("Export", self)
        self.pushButton_Cancel = QtWidgets.QPushButton("Cancel", self)
        button_layout.addWidget(self.pushButton_choose)
        button_layout.addWidget(self.pushButton_Preview)
        button_layout.addWidget(self.pushButton_Export)
        button_layout.addWidget(self.pushButton_Cancel)
        form_layout.addRow(button_layout)

        self.label_Preview = QtWidgets.QLabel(self)
        self.label_Preview.setMinimumSize(600, 420)
        self.label_Preview.setAlignment(QtCore.Qt.AlignCenter)
        self.label_Preview.setFrameShape(QtWidgets.QFrame.Box)
        self.label_Preview.setText("Preview")

        layout.addWidget(form_panel)
        layout.addWidget(self.label_Preview, stretch=1)
        self.retranslateUi()

    def retranslateUi(self) -> None:
        self.setWindowTitle(
            QtCore.QCoreApplication.translate("OutputDialog", "专题图导出")
        )

    def Button_choose(self) -> None:
        dir_choose = QtWidgets.QFileDialog.getExistingDirectory(self, "选择输出目录")
        if dir_choose:
            self.textBrowser_Path.setText(dir_choose)

    def Button_Cancel(self) -> None:
        self.close()

    def _line_edit(self, text: str) -> QtWidgets.QLineEdit:
        line_edit = QtWidgets.QLineEdit(self)
        line_edit.setText(text)
        return line_edit
