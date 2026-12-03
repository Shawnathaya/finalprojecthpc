"""Membangun analisis_A_thread.xlsx ... analisis_D_run.xlsx dari results_A.csv ... results_D.csv."""
import csv
import os

from openpyxl import Workbook
from openpyxl.chart import Reference, ScatterChart, Series
from openpyxl.chart.layout import Layout, ManualLayout
from openpyxl.chart.series import SeriesLabel
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

KM = os.path.dirname(os.path.abspath(__file__))

FONT = Font(name="Calibri", size=11)
BOLD = Font(name="Calibri", size=11, bold=True)
CREAM = PatternFill("solid", start_color="FFF2CC", end_color="FFF2CC")
COLORS = ["000000", "404040", "B5442B", "1E6B32", "E07B00"]  # hitam, abu tua, merah bata, hijau tua, oranye
MARKERS = ["circle", "square", "triangle", "diamond", "x"]

HEAD = ["N", "K", "p", "T(p) (ms)", "S terukur", "Efisiensi", "f", "S Amdahl", "Selisih",
        "Ideal", "WCSS", "Selisih WCSS", "T min (ms)", "T maks (ms)"]

FMT = {"D": "0.000", "E": "0.00", "F": "0.00%", "G": "0.0000%", "H": "0.00", "I": "0.00%",
       "J": "0", "K": "#,##0", "L": "0.00%", "M": "0.000", "N": "0.000", "O": "0.00%"}

AVG = "AVERAGEIFS(results[{c}],results[N],$A{r},results[K],$B{r},results[threads],{p})"


def formulas(r):
    a = lambda col, p: AVG.format(c=col, r=r, p=p)
    p_r = f"$C{r}"
    return {
        "D": f"={a('t_total_ns', p_r)}/1000000",
        "E": f"={a('t_total_ns', 1)}/1000000/D{r}",
        "F": f"=E{r}/C{r}",
        "G": f"=({a('t_init_ns', 1)}+{a('t_seq_ns', 1)})/{a('t_total_ns', 1)}",
        "H": f"=1/(G{r}+(1-G{r})/C{r})",
        "I": f"=(H{r}-E{r})/H{r}",
        "J": f"=C{r}",
        "K": f"={a('wcss', p_r)}",
        "L": f"=ABS(K{r}-{a('wcss', 1)})/{a('wcss', 1)}",
        "M": f"=_xlfn.MINIFS(results[t_total_ns],results[N],$A{r},results[K],$B{r},results[threads],$C{r})/1000000",
        "N": f"=_xlfn.MAXIFS(results[t_total_ns],results[N],$A{r},results[K],$B{r},results[threads],$C{r})/1000000",
    }


def add_chart(ws, title, series_specs, last_row):
    ch = ScatterChart()
    ch.title = title
    ch.style = 2
    ch.scatterStyle = "lineMarker"
    ch.x_axis.title = "Jumlah thread p"
    ch.y_axis.title = "Speedup"
    ch.x_axis.delete = False
    ch.y_axis.delete = False
    ch.legend.position = "b"
    ch.height = 9
    ch.width = 16
    ch.x_axis.scaling.min = 0
    ch.x_axis.scaling.max = 16
    ch.x_axis.majorUnit = 2
    ch.x_axis.majorGridlines = None
    ch.y_axis.scaling.min = 0
    ch.y_axis.number_format = "0.0"
    for i, spec in enumerate(series_specs):
        name, ycol, r0, r1 = spec[:4]
        gaya = spec[4] if len(spec) > 4 else {}
        x = Reference(ws, min_col=3, min_row=r0, max_row=r1)
        y = Reference(ws, min_col=ycol, min_row=r0, max_row=r1)
        s = Series(y, x)
        s.tx = SeriesLabel(v=name)
        c = gaya.get("warna", COLORS[i % len(COLORS)])
        if gaya.get("tanpa_garis"):
            s.graphicalProperties.line.noFill = True
        else:
            s.graphicalProperties.line.solidFill = c
            s.graphicalProperties.line.width = 19050
            if gaya.get("putus"):
                s.graphicalProperties.line.dashStyle = "dash"
        if gaya.get("tanpa_marker"):
            s.marker.symbol = "none"
        else:
            s.marker.symbol = gaya.get("marker", MARKERS[i % len(MARKERS)])
            s.marker.size = 7
            s.marker.graphicalProperties.solidFill = c
            s.marker.graphicalProperties.line.solidFill = c
        s.smooth = False
        ch.series.append(s)
    ws.add_chart(ch, "P2")


def build(exp, fname, rows_in, chart_specs, extra_O=False):
    with open(os.path.join(KM, f"results_{exp}.csv"), newline="") as f:
        data = list(csv.reader(f))
    header, body = data[0], [[int(v) for v in row] for row in data[1:]]

    wb = Workbook()
    wsd = wb.active
    wsd.title = f"data_{exp}"
    wsd.append(header)
    for row in body:
        wsd.append(row)
    ref = f"A1:{get_column_letter(len(header))}{len(body) + 1}"
    tab = Table(displayName="results", ref=ref)
    tab.tableStyleInfo = TableStyleInfo(name=None, showFirstColumn=False, showLastColumn=False,
                                        showRowStripes=False, showColumnStripes=False)
    wsd.add_table(tab)
    for row in wsd.iter_rows():
        for c in row:
            c.font = BOLD if c.row == 1 else FONT
    for i, h in enumerate(header, 1):
        w = max(len(h), max(len(str(r[i - 1])) for r in body)) + 2
        wsd.column_dimensions[get_column_letter(i)].width = w

    ws = wb.create_sheet("Analisis")
    heads = HEAD + (["Rentang relatif"] if extra_O else [])
    for i, h in enumerate(heads, 1):
        c = ws.cell(row=1, column=i, value=h)
        c.font = BOLD
        c.alignment = Alignment(horizontal="center")
    last = len(rows_in) + 1
    for idx, (n, k, p) in enumerate(rows_in):
        r = idx + 2
        for col, v in zip("ABC", (n, k, p)):
            c = ws[f"{col}{r}"]
            c.value = v
            c.fill = CREAM
            c.font = FONT
            c.number_format = "#,##0" if col == "A" else "0"
        fs = formulas(r)
        if extra_O:
            fs["O"] = f"=(N{r}-M{r})/D{r}"
        for col, fml in fs.items():
            c = ws[f"{col}{r}"]
            c.value = fml
            c.font = FONT
            c.number_format = FMT[col]
    widths = {"A": 12, "B": 6, "C": 6, "D": 12, "E": 11, "F": 11, "G": 11, "H": 11, "I": 10,
              "J": 7, "K": 14, "L": 13, "M": 12, "N": 13, "O": 16}
    for col, w in widths.items():
        if col == "O" and not extra_O:
            continue
        ws.column_dimensions[col].width = w

    if chart_specs:
        add_chart(ws, f"Speedup eksperimen {exp}", chart_specs, last)

    wb.calculation.fullCalcOnLoad = True
    out = os.path.join(KM, fname)
    wb.save(out)
    print("disimpan:", out)


def main():
    P = list(range(1, 17))
    build("A", "analisis_A_thread.xlsx", [(1000000, 5, p) for p in P],
          [("S terukur", 5, 2, 17, {"warna": "000000", "marker": "circle"}),
           ("S Amdahl", 8, 2, 17, {"warna": "B5442B", "marker": "triangle", "tanpa_garis": True}),
           ("Ideal", 10, 2, 17, {"warna": "404040", "putus": True, "tanpa_marker": True})])

    NS = [10000, 100000, 1000000, 10000000]
    PL = [1, 2, 4, 16]
    build("B", "analisis_B_data.xlsx", [(n, 5, p) for n in NS for p in PL],
          [(f"N = {n:,}".replace(",", "."), 5, 2 + 4 * i, 5 + 4 * i) for i, n in enumerate(NS)])

    KS = [2, 5, 10, 20, 50]
    build("C", "analisis_C_K.xlsx", [(1000000, k, p) for k in KS for p in PL],
          [(f"K = {k}", 5, 2 + 4 * i, 5 + 4 * i) for i, k in enumerate(KS)])

    build("D", "analisis_D_run.xlsx", [(1000000, 5, 1), (1000000, 5, 16)], None, extra_O=True)


if __name__ == "__main__":
    main()
