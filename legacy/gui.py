from __future__ import annotations

import datetime
from dataclasses import dataclass
from pathlib import Path

try:
    from PySide6 import QtCore, QtGui, QtWidgets

    USING_QT = "PySide6"
except ImportError:
    from PyQt5 import QtCore, QtGui, QtWidgets

    USING_QT = "PyQt5"

from sheets_service import (
    MESES,
    create_client,
    get_cell_a1_for_day_and_kind,
    get_or_create_worksheet,
    month_name_from_number,
    open_spreadsheet_by_name_or_id,
    read_cell_float,
    write_cell_float,
)


def _default_creds_path() -> str:
    root = Path(__file__).resolve().parent.parent
    for p in (
        root / "secrets" / "planilha-deck.json",
        root / "planilha-deck-2308fd05208c.json",
    ):
        if p.is_file():
            return str(p)
    return str(root / "secrets" / "planilha-deck.json")


def _align_right() -> int:
    if hasattr(QtCore.Qt, "AlignmentFlag"):
        return int(QtCore.Qt.AlignmentFlag.AlignRight | QtCore.Qt.AlignmentFlag.AlignVCenter)
    return int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)


@dataclass(frozen=True)
class LaunchRecord:
    timestamp: datetime.datetime
    month_title: str
    day: int
    kind: str
    mode: str
    typed_value: float
    effective_value: float
    a1: str
    before_value: float
    after_value: float


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Deck - Lançamentos no Google Sheets (legado)")
        self.resize(960, 600)

        self._ctx = None
        self._spreadsheet = None
        self._worksheet = None
        self._worksheet_title = None
        self._history: list[LaunchRecord] = []

        self._build_ui()
        self._wire_events()
        self._refresh_controls_enabled()

    def _build_ui(self) -> None:
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        root = QtWidgets.QVBoxLayout(central)
        root.setSpacing(10)

        header = QtWidgets.QGroupBox("Conexão e período")
        root.addWidget(header)
        h = QtWidgets.QGridLayout(header)
        h.setColumnStretch(1, 1)

        self.credentials_path = QtWidgets.QLineEdit(_default_creds_path())
        self.credentials_path.setPlaceholderText("Caminho do JSON de credenciais (service account)")
        self.btn_connect = QtWidgets.QPushButton("Conectar")
        self.lbl_account = QtWidgets.QLabel("Conta: -")

        self.spreadsheet_name = QtWidgets.QLineEdit("Faturamento_Deck")
        self.spreadsheet_name.setPlaceholderText("Nome da planilha (ex.: Faturamento_Deck)")
        self.spreadsheet_id_or_url = QtWidgets.QLineEdit()
        self.spreadsheet_id_or_url.setPlaceholderText("ID/URL (opcional, se não achar pelo nome)")

        now = datetime.datetime.now()
        self.month_combo = QtWidgets.QComboBox()
        for num, nome in sorted(MESES.items()):
            self.month_combo.addItem(nome.capitalize(), int(num))
        self.month_combo.setCurrentIndex(now.month - 1)

        self.year_spin = QtWidgets.QSpinBox()
        self.year_spin.setRange(2000, 2100)
        self.year_spin.setValue(now.year)

        self.btn_load_sheet = QtWidgets.QPushButton("Carregar aba do mês")
        self.lbl_sheet_status = QtWidgets.QLabel("Status: desconectado")
        self.lbl_sheet_status.setWordWrap(True)

        r = 0
        h.addWidget(QtWidgets.QLabel("Credenciais (JSON):"), r, 0)
        h.addWidget(self.credentials_path, r, 1)
        h.addWidget(self.btn_connect, r, 2)
        r += 1
        h.addWidget(self.lbl_account, r, 1, 1, 2)
        r += 1
        h.addWidget(QtWidgets.QLabel("Planilha (nome):"), r, 0)
        h.addWidget(self.spreadsheet_name, r, 1, 1, 2)
        r += 1
        h.addWidget(QtWidgets.QLabel("Fallback (ID/URL):"), r, 0)
        h.addWidget(self.spreadsheet_id_or_url, r, 1, 1, 2)
        r += 1
        h.addWidget(QtWidgets.QLabel("Mês/Ano:"), r, 0)
        month_year = QtWidgets.QHBoxLayout()
        month_year.setContentsMargins(0, 0, 0, 0)
        month_year.addWidget(self.month_combo, 2)
        month_year.addWidget(self.year_spin, 1)
        w_month_year = QtWidgets.QWidget()
        w_month_year.setLayout(month_year)
        h.addWidget(w_month_year, r, 1)
        h.addWidget(self.btn_load_sheet, r, 2)
        r += 1
        h.addWidget(self.lbl_sheet_status, r, 0, 1, 3)

        main = QtWidgets.QHBoxLayout()
        root.addLayout(main, 1)

        left = QtWidgets.QGroupBox("Lançamento (uma comanda por vez)")
        main.addWidget(left, 2)
        l = QtWidgets.QGridLayout(left)
        l.setColumnStretch(1, 1)

        self.day_spin = QtWidgets.QSpinBox()
        self.day_spin.setRange(1, 31)
        self.day_spin.setValue(now.day)

        self.kind_combo = QtWidgets.QComboBox()
        self.kind_combo.addItem("Pix", "pix")
        self.kind_combo.addItem("iFood", "ifood")
        self.kind_combo.addItem("Cartão", "cartao")
        self.kind_combo.addItem("Espécie", "especie")

        self.mode_combo = QtWidgets.QComboBox()
        self.mode_combo.addItem("Somar ao valor atual", "increment")
        self.mode_combo.addItem("Definir valor final da célula", "set_final")

        self.value_edit = QtWidgets.QLineEdit()
        self.value_edit.setPlaceholderText("Ex.: 19,90")
        self.value_edit.setAlignment(_align_right())

        self.btn_launch = QtWidgets.QPushButton("Lançar (Enter)")
        self.btn_launch.setDefault(True)

        self.lbl_a1 = QtWidgets.QLabel("Célula: -")
        self.lbl_before = QtWidgets.QLabel("Valor atual: -")
        self.lbl_effective = QtWidgets.QLabel("Valor lançado (efetivo): -")
        self.lbl_after = QtWidgets.QLabel("Total após lançar: -")

        _sel = (
            QtCore.Qt.TextInteractionFlag.TextSelectableByMouse
            if hasattr(QtCore.Qt, "TextInteractionFlag")
            else QtCore.Qt.TextSelectableByMouse
        )
        self.lbl_a1.setTextInteractionFlags(_sel)
        self.lbl_before.setTextInteractionFlags(_sel)
        self.lbl_after.setTextInteractionFlags(_sel)

        rr = 0
        l.addWidget(QtWidgets.QLabel("Dia:"), rr, 0)
        l.addWidget(self.day_spin, rr, 1, 1, 2)
        rr += 1
        l.addWidget(QtWidgets.QLabel("Forma:"), rr, 0)
        l.addWidget(self.kind_combo, rr, 1, 1, 2)
        rr += 1
        l.addWidget(QtWidgets.QLabel("Modo:"), rr, 0)
        l.addWidget(self.mode_combo, rr, 1, 1, 2)
        rr += 1
        l.addWidget(QtWidgets.QLabel("Valor:"), rr, 0)
        l.addWidget(self.value_edit, rr, 1)
        l.addWidget(self.btn_launch, rr, 2)
        rr += 1
        l.addWidget(self.lbl_a1, rr, 0, 1, 3)
        rr += 1
        l.addWidget(self.lbl_before, rr, 0, 1, 3)
        rr += 1
        l.addWidget(self.lbl_effective, rr, 0, 1, 3)
        rr += 1
        l.addWidget(self.lbl_after, rr, 0, 1, 3)
        rr += 1
        l.setRowStretch(rr, 1)

        right = QtWidgets.QGroupBox("Histórico (sessão atual)")
        main.addWidget(right, 3)
        rlay = QtWidgets.QVBoxLayout(right)

        self.history_table = QtWidgets.QTableWidget(0, 6)
        self.history_table.setHorizontalHeaderLabels(
            ["Hora", "Aba", "Dia", "Forma", "Valor", "Total"]
        )
        self.history_table.horizontalHeader().setStretchLastSection(True)
        self.history_table.setEditTriggers(QtWidgets.QAbstractItemView.EditTrigger.NoEditTriggers)
        self.history_table.setSelectionBehavior(
            QtWidgets.QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.history_table.setAlternatingRowColors(True)

        self.btn_undo = QtWidgets.QPushButton("Desfazer último (sessão)")
        self.btn_undo.setToolTip(
            "Regrava a célula com o valor anterior do último lançamento registrado na sessão."
        )
        self.btn_delete_selected = QtWidgets.QPushButton("Apagar lançamento selecionado")
        self.btn_delete_selected.setToolTip(
            "Remove do histórico e reverte o efeito do lançamento selecionado na célula."
        )

        rlay.addWidget(self.history_table, 1)
        rlay.addWidget(self.btn_undo, 0)
        rlay.addWidget(self.btn_delete_selected, 0)

        self._status = QtWidgets.QStatusBar()
        self.setStatusBar(self._status)

        font = self.value_edit.font()
        font.setPointSize(font.pointSize() + 2)
        self.value_edit.setFont(font)

    def _wire_events(self) -> None:
        self.btn_connect.clicked.connect(self._on_connect)
        self.btn_load_sheet.clicked.connect(self._on_load_month_sheet)
        self.btn_launch.clicked.connect(self._on_launch)
        self.btn_undo.clicked.connect(self._on_undo)
        self.btn_delete_selected.clicked.connect(self._on_delete_selected)
        self.value_edit.returnPressed.connect(self._on_launch)
        self.day_spin.valueChanged.connect(self._refresh_preview)
        self.kind_combo.currentIndexChanged.connect(self._refresh_preview)
        self.mode_combo.currentIndexChanged.connect(self._refresh_preview)

    def _refresh_controls_enabled(self) -> None:
        connected = self._ctx is not None
        loaded = self._worksheet is not None

        self.btn_load_sheet.setEnabled(connected)
        self.day_spin.setEnabled(loaded)
        self.kind_combo.setEnabled(loaded)
        self.value_edit.setEnabled(loaded)
        self.btn_launch.setEnabled(loaded)
        self.btn_undo.setEnabled(loaded and len(self._history) > 0)
        self.btn_delete_selected.setEnabled(loaded and len(self._history) > 0)

    def _show_error(self, title: str, msg: str) -> None:
        QtWidgets.QMessageBox.critical(self, title, msg)

    def _set_status(self, msg: str) -> None:
        self._status.showMessage(msg, 8000)
        self.lbl_sheet_status.setText(f"Status: {msg}")

    def _on_connect(self) -> None:
        path = self.credentials_path.text().strip()
        if not path:
            self._show_error("Credenciais", "Informe o caminho do JSON de credenciais.")
            return
        try:
            self._ctx = create_client(path)
            self.lbl_account.setText(f"Conta: {self._ctx.creds_email}")
            self._set_status("Conectado. Carregue a aba do mês.")
        except Exception as e:
            self._ctx = None
            self._spreadsheet = None
            self._worksheet = None
            self._worksheet_title = None
            self._show_error("Falha ao conectar", str(e))
        finally:
            self._refresh_controls_enabled()

    def _on_load_month_sheet(self) -> None:
        if not self._ctx:
            return
        name = self.spreadsheet_name.text().strip() or "Faturamento_Deck"
        fallback = self.spreadsheet_id_or_url.text().strip() or None

        month = int(self.month_combo.currentData())
        year = int(self.year_spin.value())
        month_name = month_name_from_number(month)

        try:
            self._spreadsheet = open_spreadsheet_by_name_or_id(self._ctx.client, name, fallback)
            self._worksheet = get_or_create_worksheet(self._spreadsheet, month_name, year, month)
            self._worksheet_title = self._worksheet.title
            self._set_status(f"Aba carregada: {self._worksheet_title}")
            self._refresh_preview()
        except Exception as e:
            self._worksheet = None
            self._worksheet_title = None
            self._show_error("Falha ao carregar aba", str(e))
        finally:
            self._refresh_controls_enabled()

    def _parse_typed_value(self) -> float | None:
        raw = self.value_edit.text().strip()
        if not raw:
            return None
        s = raw.replace(" ", "")
        s = s.replace(",", ".")
        try:
            v = float(s)
        except ValueError:
            return None
        if v < 0:
            return None
        return v

    def _effective_value(self, kind: str, typed_value: float) -> float:
        if kind.lower() == "ifood":
            return round(typed_value * (1.0 - 0.15), 2)
        return round(typed_value, 2)

    def _selected_mode(self) -> str:
        return str(self.mode_combo.currentData())

    def _refresh_preview(self) -> None:
        if not self._worksheet:
            self.lbl_a1.setText("Célula: -")
            self.lbl_before.setText("Valor atual: -")
            self.lbl_effective.setText("Valor lançado (efetivo): -")
            self.lbl_after.setText("Total após lançar: -")
            return

        day = int(self.day_spin.value())
        kind = str(self.kind_combo.currentData())
        mode = self._selected_mode()
        try:
            a1, _row = get_cell_a1_for_day_and_kind(self._worksheet, day, kind)
            before = read_cell_float(self._worksheet, a1)
            self.lbl_a1.setText(f"Célula: {a1} ({kind})")
            self.lbl_before.setText(f"Valor atual: {before:.2f}")

            tv = self._parse_typed_value()
            if tv is None:
                self.lbl_effective.setText("Valor lançado (efetivo): -")
                self.lbl_after.setText("Total após lançar: -")
            else:
                if mode == "increment":
                    eff = self._effective_value(kind, tv)
                    self.lbl_effective.setText(f"Valor lançado (efetivo): {eff:.2f}")
                    self.lbl_after.setText(f"Total após lançar: {before + eff:.2f}")
                else:
                    final_value = round(tv, 2)
                    delta = round(final_value - before, 2)
                    self.lbl_effective.setText(f"Ajuste aplicado na célula: {delta:.2f}")
                    self.lbl_after.setText(f"Total após lançar: {final_value:.2f}")
        except Exception as e:
            self.lbl_a1.setText("Célula: -")
            self.lbl_before.setText("Valor atual: -")
            self.lbl_effective.setText("Valor lançado (efetivo): -")
            self.lbl_after.setText("Total após lançar: -")
            self._set_status(str(e))

    def _on_launch(self) -> None:
        if not self._worksheet or not self._worksheet_title:
            return

        typed_value = self._parse_typed_value()
        if typed_value is None:
            self._show_error("Valor inválido", "Digite um valor válido (ex.: 19,90).")
            return

        day = int(self.day_spin.value())
        kind = str(self.kind_combo.currentData())
        mode = self._selected_mode()

        try:
            a1, _row = get_cell_a1_for_day_and_kind(self._worksheet, day, kind)
            before = read_cell_float(self._worksheet, a1)
            if mode == "increment":
                eff = self._effective_value(kind, typed_value)
                after = round(before + eff, 2)
            else:
                after = round(typed_value, 2)
                eff = round(after - before, 2)
            write_cell_float(self._worksheet, a1, after)

            rec = LaunchRecord(
                timestamp=datetime.datetime.now(),
                month_title=self._worksheet_title,
                day=day,
                kind=kind,
                mode=mode,
                typed_value=round(typed_value, 2),
                effective_value=eff,
                a1=a1,
                before_value=before,
                after_value=after,
            )
            self._history.append(rec)
            self._append_history_row(rec)

            self.value_edit.clear()
            self.value_edit.setFocus()
            if mode == "increment":
                self._set_status(f"Lançado {eff:.2f} em {a1}. Total agora: {after:.2f}")
            else:
                self._set_status(f"Célula {a1} definida para {after:.2f} (ajuste {eff:.2f}).")
            self._refresh_preview()
        except Exception as e:
            self._show_error("Falha ao lançar", str(e))
        finally:
            self._refresh_controls_enabled()

    def _append_history_row(self, rec: LaunchRecord) -> None:
        row = self.history_table.rowCount()
        self.history_table.insertRow(row)

        def item(text: str, align_right: bool = False) -> QtWidgets.QTableWidgetItem:
            it = QtWidgets.QTableWidgetItem(text)
            if align_right:
                it.setTextAlignment(_align_right())
            return it

        self.history_table.setItem(row, 0, item(rec.timestamp.strftime("%H:%M:%S")))
        self.history_table.setItem(row, 1, item(rec.month_title))
        self.history_table.setItem(row, 2, item(str(rec.day), True))
        self.history_table.setItem(row, 3, item(rec.kind))
        self.history_table.setItem(row, 4, item(f"{rec.typed_value:.2f}", True))
        self.history_table.setItem(row, 5, item(f"{rec.after_value:.2f}", True))
        self.history_table.scrollToBottom()

    def _on_undo(self) -> None:
        if not self._worksheet or not self._history:
            return
        last = self._history[-1]

        resp = QtWidgets.QMessageBox.question(
            self,
            "Desfazer último",
            f"Regravar {last.a1} de {last.after_value:.2f} para {last.before_value:.2f}?\n\n"
            "Isso só desfaz o último lançamento registrado nesta sessão.",
        )
        if hasattr(QtWidgets.QMessageBox, "StandardButton"):
            yes_button = QtWidgets.QMessageBox.StandardButton.Yes
        else:
            yes_button = QtWidgets.QMessageBox.Yes
        if resp != yes_button:
            return

        try:
            write_cell_float(self._worksheet, last.a1, last.before_value)
            self._history.pop()
            self.history_table.removeRow(self.history_table.rowCount() - 1)
            self._set_status(f"Desfeito. {last.a1} voltou para {last.before_value:.2f}")
            self._refresh_preview()
        except Exception as e:
            self._show_error("Falha ao desfazer", str(e))
        finally:
            self._refresh_controls_enabled()

    def _on_delete_selected(self) -> None:
        if not self._worksheet or not self._history:
            return

        selected_rows = self.history_table.selectionModel().selectedRows()
        if not selected_rows:
            self._show_error("Seleção necessária", "Selecione um lançamento no histórico para apagar.")
            return

        row = selected_rows[0].row()
        if row < 0 or row >= len(self._history):
            self._show_error("Seleção inválida", "Não foi possível identificar o lançamento selecionado.")
            return

        rec = self._history[row]
        resp = QtWidgets.QMessageBox.question(
            self,
            "Apagar lançamento selecionado",
            f"Apagar o lançamento selecionado e reverter seu efeito?\n\n"
            f"Célula: {rec.a1}\n"
            f"Efeito registrado: {rec.effective_value:.2f}",
        )
        if hasattr(QtWidgets.QMessageBox, "StandardButton"):
            yes_button = QtWidgets.QMessageBox.StandardButton.Yes
        else:
            yes_button = QtWidgets.QMessageBox.Yes
        if resp != yes_button:
            return

        try:
            current = read_cell_float(self._worksheet, rec.a1)
            reverted = round(current - rec.effective_value, 2)
            write_cell_float(self._worksheet, rec.a1, reverted)

            self._history.pop(row)
            self.history_table.removeRow(row)
            self._set_status(f"Lançamento apagado. {rec.a1} ajustada para {reverted:.2f}")
            self._refresh_preview()
        except Exception as e:
            self._show_error("Falha ao apagar lançamento", str(e))
        finally:
            self._refresh_controls_enabled()


def run() -> None:
    app = QtWidgets.QApplication([])
    app.setApplicationName("Deck Sheets")
    w = MainWindow()
    w.show()
    if hasattr(app, "exec"):
        app.exec()
    else:
        app.exec_()
