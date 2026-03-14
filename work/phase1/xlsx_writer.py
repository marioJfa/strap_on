"""
Minimal XLSX writer using only Python stdlib (zipfile + xml).
Supports: text, numbers, bold, background colors, borders, column widths.
"""

import zipfile
import io

class XlsxWriter:
    """Simple XLSX generator — no external dependencies."""

    def __init__(self):
        self.sheets = []          # list of Sheet objects
        self.shared_strings = []  # shared string table
        self._ss_index = {}

    def add_sheet(self, name):
        s = Sheet(name, self)
        self.sheets.append(s)
        return s

    def _get_string_index(self, s):
        s = str(s)
        if s not in self._ss_index:
            self._ss_index[s] = len(self.shared_strings)
            self.shared_strings.append(s)
        return self._ss_index[s]

    def save(self, path):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", self._content_types())
            z.writestr("_rels/.rels", self._root_rels())
            z.writestr("xl/workbook.xml", self._workbook())
            z.writestr("xl/_rels/workbook.xml.rels", self._workbook_rels())
            z.writestr("xl/sharedStrings.xml", self._shared_strings())
            z.writestr("xl/styles.xml", self._styles())
            for i, sheet in enumerate(self.sheets, 1):
                z.writestr(f"xl/worksheets/sheet{i}.xml", sheet._xml())
        with open(path, "wb") as f:
            f.write(buf.getvalue())

    def _content_types(self):
        parts = ''.join(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" '
            f'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for i in range(1, len(self.sheets)+1)
        )
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            + parts +
            '</Types>'
        )

    def _root_rels(self):
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>'
        )

    def _workbook(self):
        sheets = ''.join(
            f'<sheet name="{s.name}" sheetId="{i}" r:id="rId{i}"/>'
            for i, s in enumerate(self.sheets, 1)
        )
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            f'<sheets>{sheets}</sheets>'
            '</workbook>'
        )

    def _workbook_rels(self):
        rels = ''.join(
            f'<Relationship Id="rId{i}" '
            f'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{i}.xml"/>'
            for i in range(1, len(self.sheets)+1)
        )
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + rels +
            '<Relationship Id="rId100" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" '
            'Target="sharedStrings.xml"/>'
            '<Relationship Id="rId101" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
            'Target="styles.xml"/>'
            '</Relationships>'
        )

    def _shared_strings(self):
        items = ''.join(f'<si><t xml:space="preserve">{_esc(s)}</t></si>' for s in self.shared_strings)
        count = len(self.shared_strings)
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" count="{count}" uniqueCount="{count}">'
            + items + '</sst>'
        )

    def _styles(self):
        # Fonts: 0=normal, 1=bold, 2=bold-white, 3=bold-red
        fonts = (
            '<font><sz val="10"/><name val="Calibri"/></font>'
            '<font><b/><sz val="10"/><name val="Calibri"/></font>'
            '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
            '<font><b/><sz val="10"/><color rgb="FF9C0006"/><name val="Calibri"/></font>'
            '<font><b/><sz val="13"/><color rgb="FF1F4E79"/><name val="Calibri"/></font>'
            '<font><sz val="10"/><i/><name val="Calibri"/></font>'
        )
        # Fills: 0=none, 1=gray (required), 2=dark-blue header, 3=pass-green, 4=fail-red, 5=warn-yellow, 6=light-blue
        fills = (
            '<fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FF1F4E79"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFC6EFCE"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFFFC7CE"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFFFEB9C"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FFDCE6F1"/></patternFill></fill>'
        )
        # Borders: 0=none, 1=thin all
        thin = '<color rgb="FF808080"/>'
        borders = (
            '<border><left/><right/><top/><bottom/></border>'
            f'<border><left style="thin">{thin}</left><right style="thin">{thin}</right>'
            f'<top style="thin">{thin}</top><bottom style="thin">{thin}</bottom></border>'
        )
        # Number formats
        numFmts = '<numFmts count="0"/>'
        # Cell xfs (style index):
        # 0: normal
        # 1: bold
        # 2: header (bold white on dark blue, border)
        # 3: pass (green bg, border)
        # 4: fail (red bg, border)
        # 5: warn (yellow bg, border)
        # 6: data (border, center)
        # 7: data left-align (border)
        # 8: title (bold, large, blue)
        # 9: subtitle italic
        # 10: bold red
        xfs = (
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>'                                         # 0 normal
            '<xf numFmtId="0" fontId="1" fillId="0" borderId="0"><alignment horizontal="left"/></xf>'       # 1 bold
            '<xf numFmtId="0" fontId="2" fillId="2" borderId="1"><alignment horizontal="center" wrapText="1"/></xf>'  # 2 header
            '<xf numFmtId="0" fontId="0" fillId="3" borderId="1"><alignment horizontal="center"/></xf>'     # 3 pass
            '<xf numFmtId="0" fontId="3" fillId="4" borderId="1"><alignment horizontal="center"/></xf>'     # 4 fail
            '<xf numFmtId="0" fontId="0" fillId="5" borderId="1"><alignment horizontal="center"/></xf>'     # 5 warn
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="1"><alignment horizontal="center"/></xf>'     # 6 data
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="1"><alignment horizontal="left" wrapText="1"/></xf>'   # 7 data left
            '<xf numFmtId="0" fontId="4" fillId="0" borderId="0"><alignment horizontal="left"/></xf>'       # 8 title
            '<xf numFmtId="0" fontId="5" fillId="0" borderId="0"><alignment horizontal="left"/></xf>'       # 9 subtitle
            '<xf numFmtId="0" fontId="3" fillId="0" borderId="0"><alignment horizontal="left" wrapText="1"/></xf>'  # 10 bold-red
            '<xf numFmtId="0" fontId="0" fillId="6" borderId="1"><alignment horizontal="center"/></xf>'     # 11 light-blue data
        )
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            + numFmts +
            f'<fonts count="6">{fonts}</fonts>'
            f'<fills count="7">{fills}</fills>'
            f'<borders count="2">{borders}</borders>'
            f'<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            f'<cellXfs count="12">{xfs}</cellXfs>'
            '</styleSheet>'
        )


# Style index constants
NORMAL   = 0
BOLD     = 1
HEADER   = 2   # bold white on dark blue
PASS     = 3   # green
FAIL     = 4   # red
WARN     = 5   # yellow
DATA     = 6   # centered with border
DATA_L   = 7   # left-aligned with border
TITLE    = 8   # large blue bold
SUBTITLE = 9   # italic
BOLD_RED = 10  # bold red
DATA_B   = 11  # light blue


def _esc(s):
    return str(s).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace('"',"&quot;")


class Sheet:
    def __init__(self, name, wb):
        self.name = name
        self.wb = wb
        self._rows = {}          # {(row,col): (value, style)}
        self._col_widths = {}    # {col: width}
        self._row_heights = {}   # {row: height}
        self._max_row = 0
        self._max_col = 0

    def write(self, row, col, value, style=DATA):
        """row and col are 1-based."""
        self._rows[(row, col)] = (value, style)
        if row > self._max_row: self._max_row = row
        if col > self._max_col: self._max_col = col

    def set_col_width(self, col, width):
        self._col_widths[col] = width

    def set_row_height(self, row, height):
        self._row_heights[row] = height

    def _col_letter(self, col):
        result = ""
        while col > 0:
            col, rem = divmod(col - 1, 26)
            result = chr(65 + rem) + result
        return result

    def _xml(self):
        # Column widths
        if self._col_widths:
            cols_xml = '<cols>' + ''.join(
                f'<col min="{c}" max="{c}" width="{w}" customWidth="1"/>'
                for c, w in sorted(self._col_widths.items())
            ) + '</cols>'
        else:
            cols_xml = ''

        # Rows
        rows_xml = ''
        for r in range(1, self._max_row + 1):
            ht = self._row_heights.get(r, '')
            ht_attr = f' ht="{ht}" customHeight="1"' if ht else ''
            cells = ''
            for c in range(1, self._max_col + 1):
                key = (r, c)
                if key in self._rows:
                    val, style = self._rows[key]
                    ref = f"{self._col_letter(c)}{r}"
                    if val is None or val == '':
                        cells += f'<c r="{ref}" s="{style}"><v></v></c>'
                    elif isinstance(val, (int, float)):
                        cells += f'<c r="{ref}" t="n" s="{style}"><v>{val}</v></c>'
                    else:
                        si = self.wb._get_string_index(str(val))
                        cells += f'<c r="{ref}" t="s" s="{style}"><v>{si}</v></c>'
            if cells:
                rows_xml += f'<row r="{r}"{ht_attr}>{cells}</row>'

        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            + cols_xml +
            f'<sheetData>{rows_xml}</sheetData>'
            '</worksheet>'
        )
