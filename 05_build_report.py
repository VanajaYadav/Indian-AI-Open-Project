"""Assemble FINAL_REPORT.md from verified outputs and export it to PDF."""
import re, json
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Image, PageBreak, Spacer
from common import *

def table(df):
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    return head + "".join("| " + " | ".join(f"{v:,.4f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v) for v in r) + " |\n" for r in df.itertuples(index=False))

pfmt = lambda t: t.assign(p_value=t.p_value.map(lambda v: "<0.0001" if v < 1e-4 else f"{v:.4f}"))
img = lambda f: f"![{f}](charts/{f})\n"
read_out = lambda f: pd.read_csv(OUT / f)
srm = json.loads((OUT / "m4_srm.json").read_text()); meta = json.loads((OUT / "m2_meta.json").read_text())
band = read_out("m2_waterfall_band.csv")[["band","orders","gmv","discount","net_revenue","rider_cost","packaging","store_cost","cm","cm_per_order","cm_after_refunds_per_order"]]
city = read_out("m2_waterfall_city_band.csv")[["city","band","orders","gmv","net_revenue","rider_cost","packaging","store_cost","cm","cm_per_order"]]
memo = (ROOT / "CFO_MEMO.md").read_text(encoding="utf-8")

report = "\n".join([
 "# Zippto Night Owl: final report",
 "## M1 Data quality", table(read_out("m1_data_quality_summary.csv")),
 "Refunds are linked to the parent order and inherit its time, city and band.",
 "## M2 Unit economics (since launch, INR)",
 f"**Night orders are margin-{meta['verdict']}.** Empty night store-nights: {meta['zero']} of {meta['grid']} (the full store x night grid is checked, so any would be charged).",
 table(band.iloc[:, :6]), table(band[["band","rider_cost","packaging","store_cost","cm","cm_per_order","cm_after_refunds_per_order"]]),
 table(city[["city","band","orders","net_revenue","store_cost","cm","cm_per_order"]]),
 img("margin_waterfall.png"), img("city_comparison.png"), img("hour_band_analysis.png"),
 "## M3 Twelve questions", (OUT / "m3_answers_table.md").read_text(encoding="utf-8"),
 "## M4 Experiment",
 f"SRM: {srm['free']:,} free vs {srm['control']:,} control, chi-square {srm['chi2']:.3f}, p = {srm['p']:.3f}: no mismatch. Pre-launch orders per user are also balanced. Tests are Welch t-tests with normal 95% intervals per assigned user (AOV: per ordering user). Variable CM excludes fixed store cost.",
 table(pfmt(read_out("m4_experiment.csv")[["metric","free","control","ci_low","ci_high","lift_pct","p_value","significant_5pct"]]).round(4)),
 "ci_low and ci_high are for the difference (free minus control).", img("experiment_lift.png"),
 "### Weekly novelty check", table(pfmt(read_out("m4_weekly_lift.csv")).round(4)), img("weekly_novelty_trend.png"),
 "The lift decays from large in week 1 to none in week 8, consistent with a novelty effect.",
 "## M5 Dashboard", "`app.py` (Streamlit) has city, hour band, week and group filters, six KPIs and drill-down charts.",
 "## M6 CFO memo", memo.replace("# CFO memo", "### CFO memo").replace("\n## ", "\n### "),
 "## M7 AI judgment",
 "- **Where AI helped:** an AI assistant (Claude) inspected the files, wrote the scripts, ran them and drafted the memo and report. The recommendation should be reviewed by the person submitting it.",
 "- **How numbers were checked:** tables are generated from script outputs. `04_verify.py` recomputes Q1, Q3, Q6, Q10, Q11 and Q12 from the raw file with separate standard-library code. The other answers have no independent second implementation. Memo and prep-sheet numbers were typed from script output.",
 "- **Trap: duplicates.** Exact matching finds 1,133 rows; 3,702 appear only after fixing time zone and city.",
 "- **Trap: refunds.** Their IDs end in `-R`, so a direct join on order_id links nothing.",
 "- **Trap: UTC.** legacy_pos times are 5.5 hours behind IST, which would misclassify night and day.",
 "- **Trap: empty store-nights.** A group-by on orders would skip them; a full grid was built. This data has none.",
 "- **Trap: novelty.** The average 14.85% lift hides a week-8 lift of about zero.",
 "- **Judgment calls:** cancelled orders carry no rider or packaging cost; refunds are outside headline margin; the INR 25 scenario assumes no change in order mix or volume.",
 "- **Not tested here:** the Streamlit app was not run or deployed, because Streamlit and Plotly were not available.",
])
(ROOT / "FINAL_REPORT.md").write_text(report, encoding="utf-8")

S = getSampleStyleSheet(); S["Normal"].fontSize = 9
small = S["Normal"].clone("s", fontSize=7, leading=8.5)
def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    return re.sub(r"`(.+?)`", r"<font face='Courier'>\1</font>", t)
story, rows = [], []
width = A4[0] - 72
def flush():
    if rows:
        t = Table([[Paragraph(inline(c), small) for c in r] for r in rows], colWidths=[width/len(rows[0])]*len(rows[0]) if len(rows[0]) != 4 else [width*x for x in (.07,.25,.38,.30)], repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0,0), (-1,-1), .4, colors.grey), ("BACKGROUND", (0,0), (-1,0), colors.whitesmoke), ("VALIGN", (0,0), (-1,-1), "TOP")]))
        story.extend([t, Spacer(1, 8)]); rows.clear()
for line in report.splitlines():
    if line.startswith("|"):
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not all(set(c) <= {"-"} for c in cells): rows.append(cells)
        continue
    flush()
    if line.startswith("!["):
        path = ROOT / line[line.index("(")+1:-1]; w, h = ImageReader(str(path)).getSize()
        story.append(Image(str(path), width=width, height=width*h/w))
    elif line.startswith("#"):
        level = len(line) - len(line.lstrip("#"))
        if line.startswith("## M6"): story.append(PageBreak())
        story.append(Paragraph(inline(line.lstrip("# ")), S[f"Heading{level}"]))
    elif line: story.append(Paragraph(inline(line), S["Normal"], bulletText="•" if line.startswith("- ") else None) if not line.startswith("- ") else Paragraph(inline(line[2:]), S["Normal"], bulletText="•"))
flush()
SimpleDocTemplate(str(ROOT / "FINAL_REPORT.pdf"), pagesize=A4, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36).build(story)
print("report built")
