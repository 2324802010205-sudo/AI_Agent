"""Shared checks for generated Excel deliverables: archive, formulas, errors and values.

Formula results are calculated with the optional ``formulas`` package. Excel itself is not
needed, and nothing here starts a model or a service. Install ``formulas`` into a scratch
directory and put it on PYTHONPATH when a calculated check is wanted.
"""

import re
import tempfile
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook

ERRORS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!")


def archive_ok(path):
    with ZipFile(path) as archive:
        return archive.testzip() is None


def formula_inventory(path):
    """Formula counts per sheet and any formula or literal that spells an Excel error."""
    book = load_workbook(path, data_only=False)
    counts, problems = {}, []
    try:
        for sheet in book.worksheets:
            counts[sheet.title] = 0
            for row in sheet.iter_rows():
                for cell in row:
                    value = cell.value
                    if cell.data_type == "f":
                        counts[sheet.title] += 1
                    if isinstance(value, str) and any(e in value for e in ERRORS):
                        problems.append((sheet.title, cell.coordinate, value[:60]))
    finally:
        book.close()
    return counts, problems


def calculate(path):
    """Return {sheet: {coordinate: value}} after calculating every formula."""
    import formulas

    with tempfile.TemporaryDirectory() as folder:
        model = formulas.ExcelModel().loads(str(path)).finish()
        model.calculate()
        model.write(dirpath=folder)
        written = next(Path(folder).glob("*.[xX][lL][sS][xX]"))
        book = load_workbook(written, data_only=True)
        try:
            return {
                sheet.title.upper(): {
                    cell.coordinate: cell.value
                    for row in sheet.iter_rows()
                    for cell in row
                    if cell.value is not None
                }
                for sheet in book.worksheets
            }
        finally:
            book.close()


def error_values(calculated):
    return [
        (sheet, coordinate, value)
        for sheet, cells in calculated.items()
        for coordinate, value in cells.items()
        if isinstance(value, str) and value.strip() in ERRORS
    ]


def column_width(values, low=10, high=60):
    longest = max((len(str(v)) for v in values if v is not None), default=low)
    return max(low, min(high, longest + 2))


def sheet_key(name):
    return re.sub(r"\s+", "_", name).upper()
