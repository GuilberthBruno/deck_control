import calendar
import datetime
import re
from pathlib import Path
from typing import Optional

import gspread
from google.oauth2.service_account import Credentials

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/drive",
]

_ROOT = Path(__file__).resolve().parent.parent


def _resolve_credentials_path() -> Path:
    for candidate in (
        _ROOT / "secrets" / "planilha-deck.json",
        _ROOT / "planilha-deck-2308fd05208c.json",
    ):
        if candidate.is_file():
            return candidate
    return _ROOT / "secrets" / "planilha-deck.json"


meses = {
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

meses_reverso = {nome.lower(): num for num, nome in meses.items()}

colunas = {
    "pix": "B",
    "ifood": "C",
    "cartao": "D",
    "especie": "E",
}

_creds_path = _resolve_credentials_path()
creds = Credentials.from_service_account_file(str(_creds_path), scopes=SCOPES)
client = gspread.authorize(creds)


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


def column_letter_to_index(letter: str) -> int:
    s = letter.strip().upper()
    if not s.isalpha():
        raise ValueError("Coluna deve ser letra(s), ex.: A, B, C, ...")
    index = 0
    for ch in s:
        index = index * 26 + (ord(ch) - ord("A") + 1)
    return index


def find_row_by_day(worksheet: gspread.Worksheet, target_day: int) -> Optional[int]:
    col_a_values = worksheet.col_values(1)
    for i, cell_value in enumerate(col_a_values, start=1):
        day = parse_day_from_cell(cell_value)
        if day == target_day:
            return i
    return None


def get_wed_sun_dates(year: int, month: int) -> list[datetime.date]:
    dates = []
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
    for date in dates:
        date_str = date.strftime("%d/%m/%Y")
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

    print(
        f"Aba '{worksheet.title}' criada com sucesso com {len(rows_data)} datas (Qua a Dom)."
    )
    return worksheet


def get_or_create_worksheet(
    spreadsheet: gspread.Spreadsheet, month_name: str, year: int, month: int
) -> gspread.Worksheet:
    worksheet_title = f"{month_name}_{year}"

    try:
        worksheet = spreadsheet.worksheet(worksheet_title)
        print(f"Aba '{worksheet.title}' já existe e foi selecionada.")
        return worksheet
    except gspread.exceptions.WorksheetNotFound:
        print(f"Aba '{worksheet_title}' não encontrada. Criando nova aba...")
        return create_month_worksheet(spreadsheet, month_name, year, month)


def select_month_and_year() -> tuple[str, int, int]:
    mes_atual_num = int(datetime.datetime.now().strftime("%m"))
    ano_atual_num = int(datetime.datetime.now().strftime("%Y"))

    print("\n=== Seleção de Mês ===")
    print("1 - Usar mês atual")
    print("2 - Selecionar mês passado")

    while True:
        opcao = input("Escolha uma opção (1 ou 2): ").strip()

        if opcao == "1":
            mes_selecionado = mes_atual_num
            ano_selecionado = ano_atual_num
            mes_nome = meses[f"{mes_selecionado:02d}"]
            print(f"Usando mês atual: {mes_nome}/{ano_selecionado}")
            return mes_nome, ano_selecionado, mes_selecionado

        elif opcao == "2":
            print("\nMeses disponíveis:")
            for num, nome in sorted(meses.items()):
                print(f"  {num} - {nome}")

            while True:
                mes_input = input("Digite o número ou nome do mês (ex: 01 ou janeiro): ").strip().lower()

                if mes_input.isdigit():
                    mes_num = int(mes_input)
                    if 1 <= mes_num <= 12:
                        mes_input_formatado = f"{mes_num:02d}"
                        mes_selecionado = mes_num
                        mes_nome = meses[mes_input_formatado]
                        break
                elif mes_input in meses_reverso:
                    mes_input_num = meses_reverso[mes_input]
                    mes_selecionado = int(mes_input_num)
                    mes_nome = meses[mes_input_num]
                    break

                print("Mês inválido. Digite um número de 1 a 12 ou o nome do mês. Tente novamente.")

            while True:
                ano_input = input(f"Digite o ano (ex: {ano_atual_num}): ").strip()
                if ano_input.isdigit():
                    ano_selecionado = int(ano_input)
                    if 2000 <= ano_selecionado <= 2100:
                        print(f"Mês selecionado: {mes_nome}/{ano_selecionado}")
                        return mes_nome, ano_selecionado, mes_selecionado
                    else:
                        print("Ano deve estar entre 2000 e 2100.")
                else:
                    print("Ano inválido. Digite apenas números.")

        else:
            print("Opção inválida. Digite 1 ou 2.")


def main() -> None:
    try:
        print(f"Usando conta de serviço: {creds.service_account_email}")
        print(f"Credenciais: {_creds_path}")

        try:
            spreadsheet = client.open("Faturamento_Deck")
            print("Planilha encontrada por nome com sucesso!")
        except gspread.exceptions.SpreadsheetNotFound:
            print("Não foi possível abrir por nome 'Faturamento_Deck'.")
            print("Dica: verifique o nome exato da planilha e o compartilhamento com a conta acima.")
            planilha_id_ou_url = input("Cole o ID ou URL da planilha do Google Sheets: ").strip()
            if "/d/" in planilha_id_ou_url:
                try:
                    planilha_id_ou_url = planilha_id_ou_url.split("/d/")[1].split("/")[0]
                except Exception:
                    pass
            spreadsheet = client.open_by_key(planilha_id_ou_url)
            print("Planilha encontrada pelo ID com sucesso!")

        mes_nome, ano_selecionado, mes_selecionado = select_month_and_year()

        worksheet = get_or_create_worksheet(spreadsheet, mes_nome, ano_selecionado, mes_selecionado)

        while True:
            dia_str = input("Informe o dia (1-31): ").strip()
            if not dia_str.isdigit():
                print("Dia inválido.")
                continue
            dia = int(dia_str)
            if not (1 <= dia <= 31):
                print("Dia fora do intervalo (1-31).")
                continue

            while True:
                coluna_str = input("Informe a coluna (pix, ifood, cartao, especie): ").strip()
                try:
                    col_letter = colunas[coluna_str.lower()]
                    column_letter_to_index(col_letter)
                    break
                except (KeyError, ValueError) as ve:
                    print(f"Coluna inválida: {ve}")
                    continue

            row = find_row_by_day(worksheet, dia)
            if row is None:
                print("Dia não encontrado.")
                continue

            soma = 0.0
            print("Digite valores (use ponto ou vírgula). Quando terminar, digite 's':")
            while True:
                resp = input().strip()
                if resp.lower() == "s":
                    break
                if not resp:
                    continue
                valor_normalizado = resp.replace(",", ".")
                try:
                    soma += float(valor_normalizado)
                except ValueError:
                    print("Valor inválido, tente novamente (ex.: 10.5 ou 10,5).")
                    continue

            if coluna_str.lower() == "ifood":
                soma = soma - soma * 0.15

            soma = round(soma, 2)
            print(soma)
            a1 = f"{col_letter}{row}"
            worksheet.update(a1, [[soma]], value_input_option="USER_ENTERED")
            print(f"Atualizado com sucesso: {a1} = {soma}.")

    except gspread.exceptions.SpreadsheetNotFound:
        print("ERRO: Planilha não encontrada. Verifique o nome da planilha.")
        print("Dica: Você compartilhou a planilha com o e-mail da conta de serviço?")
    except gspread.exceptions.WorksheetNotFound:
        print("ERRO: Aba (worksheet) não encontrada. Verifique o nome da aba.")
    except Exception as e:
        print(f"Ocorreu um erro inesperado: {e}")


if __name__ == "__main__":
    main()
