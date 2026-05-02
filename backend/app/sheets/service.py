import calendar
import datetime
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import gspread
from google.oauth2.service_account import Credentials


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/drive",
]


MESES = {
    "01": "janeiro",
    "02": "fevereiro",
    "03": "março",
    "04": "abril",
    "05": "maio",
    "06": "junho",
    "07": "julho",
    "08": "agosto",
    "09": "setembro",
    "10": "outubro",
    "11": "novembro",
    "12": "dezembro",
}

MESES_REVERSO = {nome.lower(): num for num, nome in MESES.items()}

COLUNAS = {
    "pix": "B",
    "ifood": "C",
    "cartao": "D",
    "especie": "E",
}


def parse_day_from_cell(value: str) -> Optional[int]:
    if not value:
        return None

    value_strip = value.strip()

    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y", "%d/%m/%y", "%d-%m-%y"):
        try:
            dt = datetime.datetime.strptime(value_strip, fmt)
            return dt.day
        except Exception:
            pass

    m = re.match(r"\s*(\d{1,2})\D", value_strip)
    if m:
        try:
            day = int(m.group(1))
            if 1 <= day <= 31:
                return day
        except Exception:
            return None

    return None


def find_row_by_day(worksheet: gspread.Worksheet, target_day: int) -> Optional[int]:
    col_a_values = worksheet.col_values(1)
    for i, cell_value in enumerate(col_a_values, start=1):
        day = parse_day_from_cell(cell_value)
        if day == target_day:
            return i
    return None


def get_wed_sun_dates(year: int, month: int) -> list[datetime.date]:
    dates: list[datetime.date] = []
    num_days = calendar.monthrange(year, month)[1]

    for day in range(1, num_days + 1):
        date = datetime.date(year, month, day)
        weekday = date.weekday()
        if weekday >= 2:
            dates.append(date)

    return dates


def create_month_worksheet(
    spreadsheet: gspread.Spreadsheet, month_name: str, year: int, month: int
) -> gspread.Worksheet:
    worksheet = spreadsheet.add_worksheet(title=f"{month_name}_{year}", rows=100, cols=10)

    headers = ["Data", "Pix", "Ifood", "Cartão", "Espécie", "Total do Dia", "Total do Mês"]
    worksheet.update("A1:G1", [headers])

    dates = get_wed_sun_dates(year, month)

    rows_data = []
    for d in dates:
        date_str = d.strftime("%d/%m/%Y")
        row_num = len(rows_data) + 2
        formula_f = f"=SUM(B{row_num}:E{row_num})"
        rows_data.append([date_str, "", "", "", "", formula_f, ""])

    if rows_data:
        range_name = f"A2:G{len(rows_data) + 1}"
        worksheet.update(range_name, rows_data, value_input_option="USER_ENTERED")

        last_row = len(rows_data) + 1
        total_month_formula = f"=SUM(F2:F{last_row})"
        worksheet.update(
            f"G{last_row + 1}", [[total_month_formula]], value_input_option="USER_ENTERED"
        )
        worksheet.update(f"A{last_row + 1}", [["Total do Mês"]], value_input_option="USER_ENTERED")

    return worksheet


def get_or_create_worksheet(
    spreadsheet: gspread.Spreadsheet, month_name: str, year: int, month: int
) -> gspread.Worksheet:
    worksheet_title = f"{month_name}_{year}"

    try:
        return spreadsheet.worksheet(worksheet_title)
    except gspread.exceptions.WorksheetNotFound:
        return create_month_worksheet(spreadsheet, month_name, year, month)


def normalize_money_to_float(value: str | None) -> float:
    if value is None:
        return 0.0
    s = str(value).strip()
    if not s:
        return 0.0
    s = s.replace("R$", "").strip()
    s = s.replace(".", "").replace(",", ".") if s.count(",") == 1 and s.count(".") >= 1 else s
    s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return 0.0


def month_name_from_number(month: int) -> str:
    return MESES[f"{month:02d}"]


@dataclass(frozen=True)
class SheetsContext:
    client: gspread.Client
    creds_email: str


def create_client(credentials_json_path: str | Path) -> SheetsContext:
    creds_path = Path(credentials_json_path)
    creds = Credentials.from_service_account_file(str(creds_path), scopes=SCOPES)
    client = gspread.authorize(creds)
    return SheetsContext(client=client, creds_email=creds.service_account_email)


def open_spreadsheet_by_name_or_id(
    client: gspread.Client, spreadsheet_name: str, spreadsheet_id_or_url: str | None = None
) -> gspread.Spreadsheet:
    try:
        return client.open(spreadsheet_name)
    except gspread.exceptions.SpreadsheetNotFound:
        if not spreadsheet_id_or_url:
            raise

    key = spreadsheet_id_or_url.strip()
    if "/d/" in key:
        try:
            key = key.split("/d/")[1].split("/")[0]
        except Exception:
            pass
    return client.open_by_key(key)


def get_cell_a1_for_day_and_kind(
    worksheet: gspread.Worksheet, day: int, kind: str
) -> tuple[str, int]:
    kind_key = kind.strip().lower()
    if kind_key not in COLUNAS:
        raise ValueError("Forma inválida (pix, ifood, cartao, especie).")
    row = find_row_by_day(worksheet, day)
    if row is None:
        raise ValueError("Dia não encontrado na aba do mês.")
    a1 = f"{COLUNAS[kind_key]}{row}"
    return a1, row


def read_cell_float(worksheet: gspread.Worksheet, a1: str) -> float:
    v = worksheet.acell(a1).value
    return normalize_money_to_float(v)


def write_cell_float(worksheet: gspread.Worksheet, a1: str, value: float) -> None:
    worksheet.update(a1, [[round(value, 2)]], value_input_option="USER_ENTERED")


def batch_write_floats(worksheet: gspread.Worksheet, cells: list[tuple[str, float]]) -> None:
    """Grava várias células (sequencial; compatível com todas as versões do gspread)."""
    for a1, val in cells:
        write_cell_float(worksheet, a1, val)
