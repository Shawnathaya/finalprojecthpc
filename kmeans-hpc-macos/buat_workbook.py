"""Bangun analisis_A_thread.xlsx ... analisis_D_run.xlsx dari results_*.csv.

Pemakaian: .venv/bin/python buat_workbook.py [--range]
  default  : rumus memakai referensi terstruktur results[...]
  --range  : rumus memakai rentang mutlak ke sheet data_X (cadangan)
"""
import csv
import sys

from openpyxl import Workbook
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.chart.layout import Layout, ManualLayout
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

USE_RANGE = "--range" in sys.argv

COLS = ["N", "K", "threads", "run", "t_init_ns", "t_par_ns", "t_seq_ns", "t_total_ns", "wcss"]
HEAD = ["N", "K", "p", "T(p) (ms)", "S terukur", "Efisiensi", "f", "S Amdahl",
        "Selisih", "Ideal", "WCSS", "Selisih WCSS", "T min (ms)", "T maks (ms)"]
FMT = {"D": "0.000", "E": "0.00", "F": "0.00%", "G": "0.0000%", "H": "0.00", "I": "0.00%",
       "J": "0", "K": "#,##0", "L": "0.00%", "M": "0.000", "N": "0.000", "O": "0.00%"}
# hitam, abu-abu tua, merah bata, hijau tua, oranye (tanpa biru)
COLORS = ["000000", "595959", "B03A2E", "1E6B3A", "E67E22"]
FONT = "Calibri"
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")

EXPS = {
    "A": dict(file="analisis_A_thread.xlsx",
              rows=[(1000000, 5, p) for p in range(1, 11)]),
    "B": dict(file="analisis_B_data.xlsx",
              rows=[(n, 5, p) for n in (10000, 100000, 1000000, 10000000) for p in (1, 2, 4, 10)]),
    "C": dict(file="analisis_C_K.xlsx",
              rows=[(1000000, k, p) for k in (2, 5, 10, 20, 50) for p in (1, 2, 4, 10)]),
    "D": dict(file="analisis_D_run.xlsx",
              rows=[(1000000, 5, 1), (1000000, 5, 10)]),
}


def ref_factory(x, nrows):
    if not USE_RANGE:
        return lambda col: f"results[{col}]"
    last = nrows + 1

    def r(col):
        L = get_column_letter(COLS.index(col) + 1)
        return f"data_{x}!${L}$2:${L}${last}"
    return r


def formulas(R, i):
    crit = lambda p: f"{R('N')},$A{i},{R('K')},$B{i},{R('threads')},{p}"
    avg = lambda col, p: f"AVERAGEIFS({R(col)},{crit(p)})"
    return {
        "D": f"={avg('t_total_ns', f'$C{i}')}/1000000",
        "E": f"={avg('t_total_ns', 1)}/1000000/D{i}",
        "F": f"=E{i}/C{i}",
        "G": f"=({avg('t_init_ns', 1)}+{avg('t_seq_ns', 1)})/{avg('t_total_ns', 1)}",
        "H": f"=1/(G{i}+(1-G{i})/C{i})",
        "I": f"=(H{i}-E{i})/H{i}",
        "J": f"=C{i}",
        "K": f"={avg('wcss', f'$C{i}')}",
        "L": f"=ABS(K{i}-{avg('wcss', 1)})/{avg('wcss', 1)}",
        # _xlfn. wajib agar Excel mengenali MINIFS/MAXIFS (fungsi Excel 2019+)
        "M": f"=_xlfn.MINIFS({R('t_total_ns')},{crit(f'$C{i}')})/1000000",
        "N": f"=_xlfn.MAXIFS({R('t_total_ns')},{crit(f'$C{i}')})/1000000",
    }


def add_chart(ws, x, groups):
    ch = ScatterChart()
    ch.title = f"Speedup eksperimen {x}"
    ch.style = 2
    ch.x_axis.title = "Jumlah thread (p)"
    ch.y_axis.title = "Speedup"
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.legend.position = "b"
    ch.height, ch.width = 10, 18
    for n, (label, r0, r1, ycol) in enumerate(groups):
        xs = Reference(ws, min_col=3, min_row=r0, max_row=r1)
        ys = Reference(ws, min_col=ycol, min_row=r0, max_row=r1)
        s = Series(ys, xs, title=label)
        c = COLORS[n % len(COLORS)]
        s.graphicalProperties.line.solidFill = c
        s.graphicalProperties.line.width = 22000
        s.marker.symbol = "circle"
        s.marker.size = 6
        s.marker.graphicalProperties.solidFill = c
        s.marker.graphicalProperties.line.solidFill = c
        s.smooth = False
        ch.series.append(s)
    ws.add_chart(ch, "P2")


def build(x, spec):
    with open(f"results_{x}.csv", newline="") as fh:
        data = [[int(v) for v in row] for row in list(csv.reader(fh))[1:]]
    wb = Workbook()
    wd = wb.active
    wd.title = f"data_{x}"
    wd.append(COLS)
    for row in data:
        wd.append(row)
    for c in wd[1]:
        c.font = Font(name=FONT, bold=True)
    t = Table(displayName="results", ref=f"A1:I{len(data) + 1}")
    t.tableStyleInfo = TableStyleInfo(name=None, showFirstColumn=False, showLastColumn=False,
                                      showRowStripes=False, showColumnStripes=False)
    wd.add_table(t)
    for j, col in enumerate(COLS, 1):
        w = max(len(col), max(len(str(r[j - 1])) for r in data)) + 3
        wd.column_dimensions[get_column_letter(j)].width = w

    ws = wb.create_sheet("Analisis")
    head = HEAD + (["Rentang relatif"] if x == "D" else [])
    ws.append(head)
    for c in ws[1]:
        c.font = Font(name=FONT, bold=True)
        c.alignment = Alignment(horizontal="center")
    R = ref_factory(x, len(data))
    for i, (n, k, p) in enumerate(spec["rows"], start=2):
        for col, v in zip("ABC", (n, k, p)):
            cell = ws[f"{col}{i}"]
            cell.value = v
            cell.fill = INPUT_FILL
            cell.number_format = "#,##0" if col == "A" else "0"
        for col, f in formulas(R, i).items():
            ws[f"{col}{i}"] = f
        if x == "D":
            ws[f"O{i}"] = f"=(N{i}-M{i})/D{i}"
        for col, fmt in FMT.items():
            if col != "O" or x == "D":
                ws[f"{col}{i}"].number_format = fmt
    widths = {"A": 12, "B": 6, "C": 6, "D": 11, "E": 11, "F": 11, "G": 11, "H": 11,
              "I": 10, "J": 7, "K": 14, "L": 13, "M": 12, "N": 12, "O": 16}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w

    last = len(spec["rows"]) + 1
    if x == "A":
        add_chart(ws, x, [("S terukur", 2, last, 5), ("S Amdahl", 2, last, 8), ("Ideal", 2, last, 10)])
    elif x == "B":
        names = ["N = 10.000", "N = 100.000", "N = 1.000.000", "N = 10.000.000"]
        add_chart(ws, x, [(nm, 2 + 4 * g, 5 + 4 * g, 5) for g, nm in enumerate(names)])
    elif x == "C":
        names = [f"K = {k}" for k in (2, 5, 10, 20, 50)]
        add_chart(ws, x, [(nm, 2 + 4 * g, 5 + 4 * g, 5) for g, nm in enumerate(names)])

    wb.active = 1
    wb.calculation.fullCalcOnLoad = True
    wb.save(spec["file"])
    print("tersimpan", spec["file"])


if __name__ == "__main__":
    for x, spec in EXPS.items():
        build(x, spec)
