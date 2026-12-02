"""Read the first sheet of an Excel .xlsx file as CSV text, for Import, and write a
simple one-sheet .xlsx file, for Export.

Standard library only: an .xlsx file is a zip of XML files. Text, numbers and
times/dates are read; formulas give their last saved value. Formatting is ignored.
"""
import csv
import io
import re
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
from datetime import datetime, timedelta

_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
       "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
       "rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
# Built-in Excel number formats that are dates or times
_DATE_IDS = set(range(14, 18)) | {22}
_TIME_IDS = set(range(18, 22)) | {45, 46, 47}


def _first_sheet_path(z):
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    sheet = wb.find("m:sheets/m:sheet", _NS)
    rid = sheet.get("{%s}id" % _NS["r"])
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = next(r.get("Target") for r in rels.findall("rel:Relationship", _NS)
                  if r.get("Id") == rid)
    target = target.lstrip("/")
    return target if target.startswith("xl/") else "xl/" + target


def _shared_strings(z):
    try:
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    return ["".join(t.text or "" for t in si.iter("{%s}t" % _NS["m"]))
            for si in root.findall("m:si", _NS)]


def _style_kinds(z):
    """For each cell style number: 'date', 'time' or None."""
    try:
        root = ET.fromstring(z.read("xl/styles.xml"))
    except KeyError:
        return []
    custom = {}
    for nf in root.findall("m:numFmts/m:numFmt", _NS):
        code = re.sub(r'"[^"]*"|\[[^\]]*\]', "", nf.get("formatCode", "")).lower()
        has_date = any(c in code for c in "dy") or re.search(r"(^|[^h:])m{3,}", code)
        has_time = "h" in code or "s" in code
        custom[int(nf.get("numFmtId"))] = "time" if has_time and not has_date else (
            "date" if has_date else None)
    kinds = []
    for xf in root.findall("m:cellXfs/m:xf", _NS):
        fid = int(xf.get("numFmtId", 0))
        kinds.append("date" if fid in _DATE_IDS else "time" if fid in _TIME_IDS
                     else custom.get(fid))
    return kinds


def _col_index(ref):
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + ord(ch) - 64
    return n - 1


def _number_text(v, kind):
    x = float(v)
    if kind == "time" or (kind == "date" and 0 <= x < 1):
        t = datetime(1900, 1, 1) + timedelta(seconds=round((x % 1) * 86400))
        return t.strftime("%H:%M")
    if kind == "date":
        d = datetime(1899, 12, 30) + timedelta(days=x)
        return d.strftime("%Y-%m-%d %H:%M") if x % 1 else d.strftime("%Y-%m-%d")
    if x == int(x) and abs(x) < 1e15:
        return str(int(x))
    return f"{x:.6f}".rstrip("0").rstrip(".")


def xlsx_to_csv(path):
    """The first sheet of the workbook as CSV text."""
    with zipfile.ZipFile(path) as z:
        strings = _shared_strings(z)
        kinds = _style_kinds(z)
        sheet = ET.fromstring(z.read(_first_sheet_path(z)))
    rows = []
    for row in sheet.iter("{%s}row" % _NS["m"]):
        cells = {}
        for c in row.findall("m:c", _NS):
            ref = c.get("r")
            col = _col_index(ref) if ref else (max(cells) + 1 if cells else 0)
            t, s = c.get("t"), int(c.get("s", 0))
            v = c.find("m:v", _NS)
            if t == "s" and v is not None:
                text = strings[int(v.text)]
            elif t == "inlineStr":
                text = "".join(x.text or "" for x in c.iter("{%s}t" % _NS["m"]))
            elif t in ("str", "e") and v is not None:
                text = v.text or ""
            elif t == "b" and v is not None:
                text = "TRUE" if v.text == "1" else "FALSE"
            elif v is not None and v.text:
                text = _number_text(v.text, kinds[s] if s < len(kinds) else None)
            else:
                text = ""
            cells[col] = text
        if cells:
            rows.append([cells.get(i, "") for i in range(max(cells) + 1)])
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue()


_X_TYPES = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" '
            'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/'
            'vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
_X_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
           '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
           'relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
_X_BOOK = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
           '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
           'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
           '<sheets><sheet name="{name}" sheetId="1" r:id="rId1"/></sheets></workbook>')
_X_BOOK_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
                'relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/'
                'officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
                '</Relationships>')


def _col_letters(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def write_xlsx(path, rows, sheet_name="Stations"):
    """Save rows (lists of values, header first) as a one-sheet .xlsx file. Every cell is
    text, so frequencies and times look exactly as they do in the CSV."""
    body = []
    for r, row in enumerate(rows, 1):
        cells = "".join(
            f'<c r="{_col_letters(c)}{r}" t="inlineStr"><is><t xml:space="preserve">'
            f'{escape(str(v))}</t></is></c>'
            for c, v in enumerate(row) if v not in (None, ""))
        body.append(f'<row r="{r}">{cells}</row>')
    sheet = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
             '<sheetData>' + "".join(body) + '</sheetData></worksheet>')
    name = escape(re.sub(r"[\\/?*\[\]:]", " ", sheet_name)[:31] or "Stations", {'"': "&quot;"})
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", _X_TYPES)
        z.writestr("_rels/.rels", _X_RELS)
        z.writestr("xl/workbook.xml", _X_BOOK.format(name=name))
        z.writestr("xl/_rels/workbook.xml.rels", _X_BOOK_RELS)
        z.writestr("xl/worksheets/sheet1.xml", sheet)
