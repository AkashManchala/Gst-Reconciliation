import streamlit as st
import pdfplumber
import re
import pandas as pd
import plotly.express as px
from io import BytesIO

st.set_page_config(page_title="GSTR Reconciliation Dashboard", layout="wide", page_icon="📊")

# ── Styles ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* ── Base table ── */
.gst-table {
    width:100%; border-collapse:collapse;
    font-family:'Inter','Segoe UI',sans-serif;
    font-size:12.5px; margin-bottom:4px;
    box-shadow:0 2px 12px rgba(0,0,0,0.07);
    border-radius:8px; overflow:hidden;
}
.gst-table td {
    border:1px solid #e2e8f0; padding:8px 12px;
    text-align:right; color:#1e293b;
}
/* Month column — bold black */
.gst-table td:first-child {
    text-align:center;
    font-weight:700;
    color:#0f172a !important;
    background:#f1f5f9 !important;
    font-size:12px;
    letter-spacing:0.3px;
    border-right:2px solid #cbd5e1;
}
.gst-table tr:nth-child(even) td { background:#f8fafc; }
.gst-table tr:nth-child(even) td:first-child { background:#e9eef5 !important; }
.gst-table tr:hover td { background:#eff6ff !important; transition:background 0.15s; }
.gst-table tr:hover td:first-child { background:#dbeafe !important; }

/* Totals row */
.gst-table tr.totals-row td {
    background:#1e293b !important;
    color:#f8fafc !important;
    font-weight:700;
    border-top:2px solid #0f172a;
}
.gst-table tr.totals-row td:first-child {
    background:#0f172a !important;
    color:#fbbf24 !important;
    letter-spacing:0.5px;
}

/* Per-table header colours */
.tbl-blue   thead tr th { background:linear-gradient(135deg,#1565C0,#1976D2); color:#fff; }
.tbl-green  thead tr th { background:linear-gradient(135deg,#2E7D32,#388E3C); color:#fff; }
.tbl-amber  thead tr th { background:linear-gradient(135deg,#E65100,#F57C00); color:#fff; }
.tbl-purple thead tr th { background:linear-gradient(135deg,#6A1B9A,#7B1FA2); color:#fff; }
.tbl-pink   thead tr th { background:linear-gradient(135deg,#AD1457,#C2185B); color:#fff; }

.gst-table thead tr th {
    border:1px solid rgba(255,255,255,0.25);
    padding:10px 12px;
    text-align:center;
    font-weight:700;
    font-size:11.5px;
    letter-spacing:0.4px;
    white-space:nowrap;
}
/* First header cell (Month) */
.gst-table thead tr th:first-child {
    background:rgba(0,0,0,0.2) !important;
    border-right:2px solid rgba(255,255,255,0.4);
}

/* Diff columns */
.diff-cell {
    background:#fff1f2 !important;
    color:#b91c1c !important;
    font-weight:600;
}
.diff-pos  { background:#f0fdf4 !important; color:#15803d !important; font-weight:600; }
.diff-zero { background:#fefce8 !important; color:#78716c !important; font-weight:500; }

/* Section badges */
.section-badge {
    display:inline-block; padding:4px 14px;
    border-radius:20px; font-size:11.5px;
    font-weight:700; letter-spacing:0.5px; margin-bottom:4px;
}

/* Metric cards */
.metric-row { display:flex; gap:14px; flex-wrap:wrap; margin-bottom:20px; }
.metric-card {
    flex:1; min-width:150px;
    background:#fff;
    border-radius:12px;
    padding:16px 20px;
    box-shadow:0 2px 12px rgba(0,0,0,0.08);
    border-left:5px solid #1565C0;
    transition:transform 0.2s;
}
.metric-card:hover { transform:translateY(-2px); box-shadow:0 4px 16px rgba(0,0,0,0.12); }
.metric-card .mc-label { font-size:10.5px; color:#94a3b8; font-weight:600; text-transform:uppercase; letter-spacing:0.6px; }
.metric-card .mc-value { font-size:24px; font-weight:800; color:#0f172a; margin-top:4px; font-family:'Inter',sans-serif; }
.metric-card .mc-sub   { font-size:10px; color:#64748b; margin-top:2px; }

/* Dashboard header */
.dash-header {
    background:linear-gradient(135deg,#0f172a 0%,#1e3a5f 100%);
    border-radius:14px; padding:22px 28px; margin-bottom:22px;
    box-shadow:0 4px 20px rgba(0,0,0,0.15);
}
.dash-header h1 { color:#f8fafc; font-size:26px; font-weight:800; margin:0; font-family:'Inter',sans-serif; }
.dash-header p  { color:#94a3b8; font-size:13px; margin:4px 0 0 0; }

/* Section headers */
.sec-header {
    display:flex; align-items:center; gap:10px;
    background:#f8fafc; border-left:4px solid #1565C0;
    padding:10px 16px; border-radius:0 8px 8px 0;
    margin:18px 0 10px 0;
}
.sec-header span { font-weight:700; font-size:14px; color:#1e293b; }
.sec-header small { color:#64748b; font-size:11px; }

/* Upload zone */
.upload-zone {
    background:#f8fafc; border:2px dashed #cbd5e1;
    border-radius:12px; padding:6px 12px;
    text-align:center; transition:border-color 0.2s;
}

/* ── Pro dashboard skin ───────────────────────────────────────────────────── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #06133f 0%, #020617 100%);
    border-right: 1px solid rgba(255,255,255,0.08);
}
[data-testid="stSidebar"] * { color: #f8fafc !important; }
[data-testid="stSidebar"] .stButton > button {
    background: rgba(255,255,255,0.08);
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 12px;
    color: #ffffff !important;
    font-weight: 700;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: linear-gradient(135deg,#2563eb,#7c3aed);
    border-color: rgba(255,255,255,0.35);
}
.block-container { padding-top: 1.2rem; background: #f8fafc; }
.hero-wrap {
    background: linear-gradient(135deg, #ffffff 0%, #eef6ff 55%, #f5f3ff 100%);
    border: 1px solid #e2e8f0;
    border-radius: 22px;
    padding: 22px 26px;
    margin-bottom: 20px;
    box-shadow: 0 12px 30px rgba(15, 23, 42, 0.08);
}
.hero-kicker { font-size: 12px; color:#2563eb; font-weight:800; letter-spacing:.7px; text-transform:uppercase; }
.hero-title { font-size: 30px; line-height:1.1; font-weight:900; color:#0f172a; margin-top:4px; }
.hero-sub { color:#64748b; font-size:13px; margin-top:6px; }
.pro-card-row { display:flex; gap:16px; flex-wrap:wrap; margin: 12px 0 20px 0; }
.pro-card {
    flex: 1; min-width: 210px; border-radius: 18px; padding: 20px 18px; color: #fff;
    box-shadow: 0 14px 28px rgba(15,23,42,0.16); position: relative; overflow:hidden;
}
.pro-card:after { content:""; position:absolute; width:130px; height:130px; right:-38px; top:-32px; border-radius:50%; background:rgba(255,255,255,0.22); }
.pro-card .pc-label { font-size: 12px; font-weight: 800; opacity:.95; letter-spacing:.4px; text-transform:uppercase; }
.pro-card .pc-value { font-size: 28px; font-weight: 900; margin-top: 8px; }
.pro-card .pc-sub { font-size: 12px; margin-top: 7px; opacity:.95; }
.pc-blue { background: linear-gradient(135deg,#1687ff,#005eff); }
.pc-green { background: linear-gradient(135deg,#22c55e,#15803d); }
.pc-orange { background: linear-gradient(135deg,#ff8a00,#ea580c); }
.pc-purple { background: linear-gradient(135deg,#a855f7,#6d28d9); }
.chart-card {
    background:#ffffff; border:1px solid #e2e8f0; border-radius:18px; padding:14px 14px 4px 14px;
    box-shadow:0 10px 24px rgba(15,23,42,0.08); margin-bottom: 16px;
}
.chart-title { font-size:14px; font-weight:800; color:#0f172a; margin: 4px 0 8px 4px; }
.ai-box {
    background: linear-gradient(135deg,#fff7ed,#fff1f2);
    border: 1px solid #fed7aa;
    border-radius: 16px;
    padding: 14px 16px;
    color:#9a3412;
    font-size:13px;
    font-weight:600;
    margin: 12px 0 16px 0;
}


.risk-low { background:#dcfce7; color:#166534; padding:5px 10px; border-radius:999px; font-weight:800; }
.risk-med { background:#fef3c7; color:#92400e; padding:5px 10px; border-radius:999px; font-weight:800; }
.risk-high { background:#fee2e2; color:#991b1b; padding:5px 10px; border-radius:999px; font-weight:800; }
.report-box {
    background:#ffffff; border:1px solid #e2e8f0; border-radius:18px; padding:16px 18px;
    box-shadow:0 10px 24px rgba(15,23,42,0.08); margin:12px 0 18px 0;
}
.report-box h3 { margin:0 0 8px 0; color:#0f172a; font-size:17px; font-weight:900; }
.report-box li { margin:6px 0; color:#334155; font-size:13px; }
.filter-box {
    background:#eff6ff; border:1px solid #bfdbfe; border-radius:16px; padding:12px 16px; margin-bottom:14px;
}

</style>
""", unsafe_allow_html=True)

# ── Pro Dashboard Header + Sidebar Uploads ───────────────────────────────────
with st.sidebar:
    st.markdown("## 🧾 GST RECO ENGINE")
    st.caption("Auto Reconciliation Pro")
    st.markdown("---")
    st.button("🏠 Dashboard", use_container_width=True)
    st.button("📘 GSTR-1 vs 3B", use_container_width=True)
    st.button("📗 2B vs 3B ITC", use_container_width=True)
    st.button("⚠️ RCM Reconciliation", use_container_width=True)
    st.button("🌸 CDN Notes", use_container_width=True)
    st.markdown("---")
    st.markdown("### Upload Section")
    gstr1_files  = st.file_uploader("📄 Upload GSTR-1 PDF(s)",  type="pdf", accept_multiple_files=True)
    gstr3b_files = st.file_uploader("📄 Upload GSTR-3B PDF(s)", type="pdf", accept_multiple_files=True)
    gstr2b_files = st.file_uploader("📊 Upload GSTR-2B Excel(s)", type=["xlsx","xls"], accept_multiple_files=True)
    st.markdown("---")
    submit = st.button("🚀 Run Reconciliation", type="primary", use_container_width=True)

st.markdown("""
<div class="hero-wrap">
  <div class="hero-kicker">GST Analytics Dashboard</div>
  <div class="hero-title">GST Reconciliation Auto Engine — Pro</div>
  <div class="hero-sub">GSTR-1 vs GSTR-3B | ITC 2B vs 3B | RCM Alerts | CDN Notes | Excel Export</div>
</div>
""", unsafe_allow_html=True)

if not submit:
    st.markdown("""
    <div class="pro-card-row">
      <div class="pro-card pc-blue"><div class="pc-label">Outward Reco</div><div class="pc-value">GSTR-1 vs 3B</div><div class="pc-sub">Sales, IGST, CGST, SGST comparison</div></div>
      <div class="pro-card pc-green"><div class="pc-label">ITC Review</div><div class="pc-value">2B vs 3B</div><div class="pc-sub">Auto-drafted ITC vs claimed ITC</div></div>
      <div class="pro-card pc-orange"><div class="pc-label">Risk Alerts</div><div class="pc-value">RCM</div><div class="pc-sub">Liability vs ITC checks</div></div>
      <div class="pro-card pc-purple"><div class="pc-label">Notes Summary</div><div class="pc-value">CDNR/CDNUR</div><div class="pc-sub">Credit/debit note analytics</div></div>
    </div>
    <div class="ai-box">👈 Upload files from the sidebar and click <b>Run Reconciliation</b>. Dashboard graphics will appear after processing.</div>
    """, unsafe_allow_html=True)

month_order = ["April","May","June","July","August","September",
               "October","November","December","January","February","March"]

# ── Helpers ───────────────────────────────────────────────────────────────────
def fmt(v):
    try:    return f"{float(v):,.2f}"
    except: return "0.00"

def safe_f(val):
    try:
        return float(str(val).replace(",","").replace("−","-").replace("–","-").strip())
    except:
        return 0.0

def diff_class(val):
    """Return CSS class based on diff sign."""
    try:
        v = float(val)
        if v < 0:   return 'diff-cell'
        if v > 0:   return 'diff-pos'
        return 'diff-zero'
    except:
        return ''

# ── HTML table builder with smart diff colouring + totals row ─────────────────
def build_html_table(df, tbl_class, diff_cols=None, show_totals=True):
    diff_cols = diff_cols or []
    html = f'<table class="gst-table {tbl_class}"><thead><tr>'
    for c in df.columns:
        html += f"<th>{c}</th>"
    html += "</tr></thead><tbody>"

    for _, row in df.iterrows():
        html += "<tr>"
        for c in df.columns:
            val = row[c]
            is_diff = c in diff_cols
            try:
                num = float(val)
                cell_val = f"{num:,.2f}"
                if is_diff:
                    css = diff_class(num)
                    extra = f' class="{css}"' if css else ""
                else:
                    extra = ""
            except:
                cell_val = str(val)
                extra = ""
            html += f"<td{extra}>{cell_val}</td>"
        html += "</tr>"

    # Totals row
    if show_totals and len(df) > 1:
        html += '<tr class="totals-row"><td>TOTAL</td>'
        for c in df.columns[1:]:
            numeric_series = pd.to_numeric(df[c], errors="coerce")
            if numeric_series.notna().any():
                total = numeric_series.sum()
                html += f"<td>{total:,.2f}</td>"
            else:
                html += "<td>—</td>"
        html += "</tr>"

    html += "</tbody></table>"
    return html

# ── GSTR-1 extractor ─────────────────────────────────────────────────────────
def extract_gstr1(pdf_file):
    with pdfplumber.open(pdf_file) as pdf:
        text = "".join([p.extract_text() or "" for p in pdf.pages])
    month_match  = re.search(r"Tax period\s*(\w+)", text)
    values_match = re.search(
        r"Total Liability \(Outward supplies other than Reverse charge\)"
        r".*?([\d,.]+)\s+([\d,.]+)\s+([\d,.]+)\s+([\d,.]+)", text)
    if month_match and values_match:
        return month_match.group(1), [float(v.replace(",","")) for v in values_match.groups()]
    return None, [0,0,0,0]

# ── GSTR-1 CDN extractor ─────────────────────────────────────────────────────
def extract_gstr1_cdn(pdf_file):
    with pdfplumber.open(pdf_file) as pdf:
        text = "".join([p.extract_text() or "" for p in pdf.pages])

    month_match = re.search(r"Tax period\s*(\w+)", text)
    month = month_match.group(1) if month_match else None
    NUM = r"-?[\d,]+\.?\d*"

    def extract_cdn_section(section_text):
        result = {"records": 0, "taxable": 0.0, "igst": 0.0, "cgst": 0.0, "sgst": 0.0}
        pat1 = re.search(
            r"Total\s*[-–]\s*Net off debit/credit notes"
            r".*?(\d[\d,]*)\s+\w+\s+(" + NUM + r")\s+(" + NUM + r")\s+(" + NUM + r")\s+(" + NUM + r")",
            section_text, re.DOTALL | re.IGNORECASE)
        if pat1:
            result.update(records=safe_f(pat1.group(1)), taxable=safe_f(pat1.group(2)),
                          igst=safe_f(pat1.group(3)), cgst=safe_f(pat1.group(4)), sgst=safe_f(pat1.group(5)))
            return result
        pat2 = re.search(
            r"Total\s*[-–]\s*Net off debit/credit notes"
            r".*?(\d[\d,]*)\s+(" + NUM + r")\s+(" + NUM + r")\s+(" + NUM + r")\s+(" + NUM + r")",
            section_text, re.DOTALL | re.IGNORECASE)
        if pat2:
            result.update(records=safe_f(pat2.group(1)), taxable=safe_f(pat2.group(2)),
                          igst=safe_f(pat2.group(3)), cgst=safe_f(pat2.group(4)), sgst=safe_f(pat2.group(5)))
            return result
        pat3 = re.search(
            r"Total\s*[-–]\s*Net off debit/credit notes"
            r".*?(" + NUM + r")\s+(" + NUM + r")\s+(" + NUM + r")\s+(" + NUM + r")",
            section_text, re.DOTALL | re.IGNORECASE)
        if pat3:
            result.update(taxable=safe_f(pat3.group(1)), igst=safe_f(pat3.group(2)),
                          cgst=safe_f(pat3.group(3)), sgst=safe_f(pat3.group(4)))
        return result

    cdnr_data  = {"records": 0, "taxable": 0.0, "igst": 0.0, "cgst": 0.0, "sgst": 0.0}
    cdnr_block = re.search(
        r"9B\s*[-–]\s*Credit/Debit Notes.*?(?:Registered).*?CDNR(.*?)"
        r"(?=9B\s*[-–]\s*Credit/Debit Notes.*?Unregistered|9C\s|10\s|$)",
        text, re.DOTALL | re.IGNORECASE)
    if cdnr_block:
        cdnr_data = extract_cdn_section(cdnr_block.group(1))
    else:
        cdnr_broad = re.search(r"CDNR(.*?)(?=CDNUR|9C\s|$)", text, re.DOTALL | re.IGNORECASE)
        if cdnr_broad:
            cdnr_data = extract_cdn_section(cdnr_broad.group(1))

    cdnur_data  = {"records": 0, "taxable": 0.0, "igst": 0.0, "cgst": 0.0, "sgst": 0.0}
    cdnur_block = re.search(
        r"9B\s*[-–]\s*Credit/Debit Notes.*?(?:Unregistered).*?CDNUR(.*?)"
        r"(?=9C\s|10\s|$)",
        text, re.DOTALL | re.IGNORECASE)
    if cdnur_block:
        cdnur_data = extract_cdn_section(cdnur_block.group(1))
    else:
        cdnur_broad = re.search(r"CDNUR(.*?)(?=9C\s|$)", text, re.DOTALL | re.IGNORECASE)
        if cdnur_broad:
            cdnur_data = extract_cdn_section(cdnur_broad.group(1))

    return month, cdnr_data, cdnur_data

# ── GSTR-3B extractor ─────────────────────────────────────────────────────────
def extract_gstr3b(pdf_file):
    with pdfplumber.open(pdf_file) as pdf:
        text = "".join([p.extract_text() or "" for p in pdf.pages])

    month_match           = re.search(r"Period\s*(\w+)", text)
    outward_taxable_match = re.search(r"\(a\)\s*Outward taxable supplies.*?(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)", text, re.DOTALL)
    zero_rated_match      = re.search(r"\(b\)\s*Outward taxable supplies.*?zero rated.*?(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)", text, re.DOTALL)
    nil_rated_match       = re.search(r"\(c\s*\)\s*Other outward supplies.*?nil rated.*?exempted.*?(\d+(?:,\d+)*\.?\d*)", text, re.DOTALL)
    non_gst_match         = re.search(r"\(e\)\s*Non-GST outward supplies.*?(\d+(?:,\d+)*\.?\d*)", text, re.DOTALL)
    reverse_match         = re.search(r"\(d\)\s*Inward supplies.*?liable to reverse charge.*?(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)", text, re.DOTALL)
    reverse_itc_match     = re.search(r"\(3\)\s*Inward supplies liable to reverse charge.*?(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)", text, re.DOTALL)
    itc_match             = re.search(r"\(5\)\s*All other ITC.*?(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)", text, re.DOTALL)
    import_goods_match    = re.search(r"\(1\)\s*Import of goods.*?(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)", text, re.DOTALL)
    import_services_match = re.search(r"\(2\)\s*Import of services.*?(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)\s+(\d+(?:,\d+)*\.?\d*)", text, re.DOTALL)

    def sfc(groups, n=4):
        if groups:
            result = [float(v.replace(",","")) for v in groups]
            while len(result) < n: result.append(0.0)
            return result[:n]
        return [0.0] * n

    def ssf(m, g=1):
        return float(m.group(g).replace(",","")) if m else 0

    outward = sfc(outward_taxable_match.groups() if outward_taxable_match else None)
    if zero_rated_match:
        zg   = zero_rated_match.groups()
        zero = [float(zg[0].replace(",","")), float(zg[1].replace(",","")), 0, 0] if len(zg)>=2 else [0,0,0,0]
    else:
        zero = [0,0,0,0]

    nil_v  = ssf(nil_rated_match)
    nongst = ssf(non_gst_match)
    total_outward = [
        outward[0]+zero[0]+nil_v+nongst,
        outward[1]+zero[1],
        outward[2]+zero[2],
        outward[3]+zero[3],
    ]

    reverse_values   = sfc(reverse_match.groups()         if reverse_match         else None, n=4)
    reverse_itc_vals = sfc(reverse_itc_match.groups()     if reverse_itc_match     else None, n=3)
    itc_vals         = sfc(itc_match.groups()             if itc_match             else None, n=3)
    imp_goods_vals   = sfc(import_goods_match.groups()    if import_goods_match    else None, n=3)
    imp_svc_vals     = sfc(import_services_match.groups() if import_services_match else None, n=3)

    revised_itc = [imp_goods_vals[i] + imp_svc_vals[i] + itc_vals[i] for i in range(3)]

    if month_match:
        return month_match.group(1), total_outward, reverse_values, reverse_itc_vals, revised_itc
    return None, [0,0,0,0], [0,0,0,0], [0,0,0], [0,0,0]

# ── GSTR-2B extractor ─────────────────────────────────────────────────────────
def extract_gstr2b(file):
    try:
        xl          = pd.ExcelFile(file)
        readme_name = next((s for s in xl.sheet_names if "read" in s.lower()), None)
        itc_name    = next((s for s in xl.sheet_names if "itc available" in s.lower()), None)
        if not itc_name:
            itc_name = next((s for s in xl.sheet_names if "itc" in s.lower()), None)
        if not readme_name or not itc_name:
            return None, [0,0,0], [0,0,0]

        readme = xl.parse(readme_name, header=None)
        month  = None
        for r, c in [(4,2),(3,2),(5,2),(4,1),(3,1),(2,2)]:
            try:
                val = readme.iloc[r, c]
                if pd.notna(val) and str(val).strip():
                    month = str(val).strip(); break
            except Exception:
                pass
        if not month:
            month = "Unknown"

        df = xl.parse(itc_name, header=5).copy()
        df.columns = [str(c).strip().replace("\n"," ").lower() for c in df.columns]

        def find_col(kw):
            for c in df.columns:
                if kw in c: return c
            return None

        col_igst   = find_col("integrated tax")
        col_cgst   = find_col("central tax")
        col_sgst   = find_col("state/ut tax")
        col_head   = find_col("heading")
        col_g3btbl = find_col("gstr-3b table")

        if not col_igst or not col_cgst or not col_sgst:
            st.warning(f"Some tax columns not found in GSTR-2B (sheet: {itc_name}). Columns found: {list(df.columns)}")
            return month, [0,0,0], [0,0,0]

        def sf(x):
            try:    return float(x)
            except: return 0.0

        def col_contains(col_name, pattern, regex=False, case=False):
            if col_name is None or col_name not in df.columns:
                return df.iloc[0:0]
            return df[df[col_name].astype(str).str.contains(pattern, case=case, regex=regex, na=False)]

        def col_fullmatch(col_name, pattern, case=False):
            if col_name is None or col_name not in df.columns:
                return df.iloc[0:0]
            return df[df[col_name].astype(str).str.strip().str.fullmatch(pattern, case=case, na=False)]

        part_a = col_contains(col_head, "all other itc", regex=False, case=False)
        part_a = part_a[part_a.index.isin(
            col_contains(col_g3btbl, r"4\(A\)\(5\)", regex=True).index
        )] if col_g3btbl else part_a

        part_b = col_contains(col_head, "others", regex=False, case=False)
        part_b = part_b[part_b.index.isin(
            col_fullmatch(col_g3btbl, r"4\(A\)", case=False).index
        )] if col_g3btbl else part_b

        igst = sf(part_a[col_igst].sum()) - sf(part_b[col_igst].sum())
        cgst = sf(part_a[col_cgst].sum()) - sf(part_b[col_cgst].sum())
        sgst = sf(part_a[col_sgst].sum()) - sf(part_b[col_sgst].sum())

        imp_goods_igst = imp_goods_cgst = imp_goods_sgst = 0.0
        imp_svc_igst   = imp_svc_cgst   = imp_svc_sgst   = 0.0

        if col_g3btbl:
            ig_rows = col_contains(col_g3btbl, r"4\(A\)\(1\)", regex=True)
            imp_goods_igst = sf(ig_rows[col_igst].sum())
            imp_goods_cgst = sf(ig_rows[col_cgst].sum())
            imp_goods_sgst = sf(ig_rows[col_sgst].sum())
            is_rows = col_contains(col_g3btbl, r"4\(A\)\(2\)", regex=True)
            imp_svc_igst = sf(is_rows[col_igst].sum())
            imp_svc_cgst = sf(is_rows[col_cgst].sum())
            imp_svc_sgst = sf(is_rows[col_sgst].sum())
        elif col_head:
            ig_rows = col_contains(col_head, "import of goods", regex=False, case=False)
            imp_goods_igst = sf(ig_rows[col_igst].sum())
            imp_goods_cgst = sf(ig_rows[col_cgst].sum())
            imp_goods_sgst = sf(ig_rows[col_sgst].sum())
            is_rows = col_contains(col_head, "import of services", regex=False, case=False)
            imp_svc_igst = sf(is_rows[col_igst].sum())
            imp_svc_cgst = sf(is_rows[col_cgst].sum())
            imp_svc_sgst = sf(is_rows[col_sgst].sum())

        if imp_goods_igst == 0.0:
            try:
                raw = xl.parse(itc_name, header=None)
                for idx, row in raw.iterrows():
                    rs = " ".join([str(v) for v in row.values if pd.notna(v)]).lower()
                    if "import of goods" in rs and "4(a)(1)" in rs:
                        imp_goods_igst = sf(raw.iloc[idx,3]) if raw.shape[1]>3 else 0.0
                        imp_goods_cgst = sf(raw.iloc[idx,4]) if raw.shape[1]>4 else 0.0
                        imp_goods_sgst = sf(raw.iloc[idx,5]) if raw.shape[1]>5 else 0.0
                        break
                for idx, row in raw.iterrows():
                    rs = " ".join([str(v) for v in row.values if pd.notna(v)]).lower()
                    if "import of services" in rs and "4(a)(2)" in rs:
                        imp_svc_igst = sf(raw.iloc[idx,3]) if raw.shape[1]>3 else 0.0
                        imp_svc_cgst = sf(raw.iloc[idx,4]) if raw.shape[1]>4 else 0.0
                        imp_svc_sgst = sf(raw.iloc[idx,5]) if raw.shape[1]>5 else 0.0
                        break
            except Exception:
                pass

        igst += imp_goods_igst + imp_svc_igst
        cgst += imp_goods_cgst + imp_svc_cgst
        sgst += imp_goods_sgst + imp_svc_sgst

        rcm = col_contains(col_head, "reverse charge", regex=False, case=False)
        if col_g3btbl:
            rcm = rcm[rcm.index.isin(col_contains(col_g3btbl, r"4\(A\)\(3\)", regex=True).index)]
        return month, [igst, cgst, sgst], [sf(rcm[col_igst].sum()), sf(rcm[col_cgst].sum()), sf(rcm[col_sgst].sum())]

    except Exception as e:
        st.error(f"Error processing GSTR-2B: {e}")
        return None, [0,0,0], [0,0,0]

# ── Month sort ────────────────────────────────────────────────────────────────
def month_key(m):
    try:    return month_order.index(m)
    except: return len(month_order)

# ═════════════════════════════════════════════════════════════════════════════
# MAIN PROCESSING
# ═════════════════════════════════════════════════════════════════════════════
if submit and (gstr1_files or gstr3b_files or gstr2b_files):

    gstr1_data, gstr3b_data, reverse_data          = {}, {}, {}
    gstr2b_data, gstr3b_itc_data, gstr2b_rcm_itc_data = {}, {}, {}
    gstr1_cdnr_data, gstr1_cdnur_data              = {}, {}

    total_files = len(gstr1_files or []) + len(gstr3b_files or []) + len(gstr2b_files or [])
    progress_bar = st.progress(0, text="⏳ Processing files...")
    _processed = [0]  # mutable list — avoids nonlocal (invalid at module level)

    def tick(label):
        _processed[0] += 1
        pct = int(_processed[0] / max(total_files, 1) * 100)
        progress_bar.progress(pct, text=f"⏳ {label}")

    for file in gstr1_files or []:
        tick(f"Reading GSTR-1: {file.name}")
        month, vals = extract_gstr1(file)
        if month:
            gstr1_data[month] = vals
        file.seek(0)
        cdn_month, cdnr_d, cdnur_d = extract_gstr1_cdn(file)
        if cdn_month:
            gstr1_cdnr_data[cdn_month]  = cdnr_d
            gstr1_cdnur_data[cdn_month] = cdnur_d

    for file in gstr3b_files or []:
        tick(f"Reading GSTR-3B: {file.name}")
        month, out_vals, rev_vals, rev_itc_vals, revised_itc = extract_gstr3b(file)
        if month:
            gstr3b_data[month]     = out_vals
            reverse_data[month]    = rev_vals + rev_itc_vals
            gstr3b_itc_data[month] = revised_itc

    for file in gstr2b_files or []:
        tick(f"Reading GSTR-2B: {file.name}")
        month, itc_vals, rcm_itc_vals = extract_gstr2b(file)
        if month:
            gstr2b_data[month]         = [x+y for x,y in zip(gstr2b_data.get(month,[0,0,0]), itc_vals)]
            gstr2b_rcm_itc_data[month] = [x+y for x,y in zip(gstr2b_rcm_itc_data.get(month,[0,0,0]), rcm_itc_vals)]

    progress_bar.progress(100, text="✅ All files processed!")

    all_months = sorted(
        set(list(gstr1_data)+list(gstr3b_data)+list(gstr2b_data)+
            list(gstr1_cdnr_data)+list(gstr1_cdnur_data)),
        key=month_key)

    if not all_months:
        st.error("No valid data found. Please check your files.")
        st.stop()

    # ── Build rows ────────────────────────────────────────────────────────────
    rows, rev_rows, itc_rows, rcm_itc_rows, cdn_rows = [], [], [], [], []
    ZERO3 = [0,0,0]; ZERO4 = [0,0,0,0]; ZERO7 = [0,0,0,0,0,0,0]

    for m in all_months:
        g1  = gstr1_data.get(m, ZERO4)
        g3b = gstr3b_data.get(m, ZERO4)
        rows.append([m] + g1 + g3b + [a-b for a,b in zip(g1, g3b)])

        rev = reverse_data.get(m, ZERO7)
        rev_rows.append([m, rev[0], rev[1], rev[2], rev[3],
                         rev[4], rev[5], rev[6],
                         rev[1]-rev[4], rev[2]-rev[5], rev[3]-rev[6]])

        itc_2b = gstr2b_data.get(m, ZERO3)
        itc_3b = gstr3b_itc_data.get(m, ZERO3)
        itc_rows.append([m] + itc_2b + itc_3b + [itc_2b[i]-itc_3b[i] for i in range(3)])

        rcm_2b = gstr2b_rcm_itc_data.get(m, ZERO3)
        rcm_3b = list(reverse_data.get(m, ZERO7)[4:7])
        while len(rcm_3b) < 3: rcm_3b.append(0.0)
        rcm_itc_rows.append([m] + rcm_2b + rcm_3b + [rcm_2b[i]-rcm_3b[i] for i in range(3)])

        cdnr  = gstr1_cdnr_data.get(m,  {"records":0,"taxable":0.0,"igst":0.0,"cgst":0.0,"sgst":0.0})
        cdnur = gstr1_cdnur_data.get(m, {"records":0,"taxable":0.0,"igst":0.0,"cgst":0.0,"sgst":0.0})
        cdn_rows.append([
            m,
            cdnr["records"],  cdnr["taxable"],  cdnr["igst"],  cdnr["cgst"],  cdnr["sgst"],
            cdnur["records"], cdnur["taxable"], cdnur["igst"], cdnur["cgst"], cdnur["sgst"],
            cdnr["taxable"]+cdnur["taxable"],
            cdnr["igst"]+cdnur["igst"],
            cdnr["cgst"]+cdnur["cgst"],
            cdnr["sgst"]+cdnur["sgst"],
        ])

    # ── DataFrames ────────────────────────────────────────────────────────────
    df_gstr1_3b = pd.DataFrame(rows, columns=[
        "Month",
        "Taxable (1)","IGST (1)","CGST (1)","SGST (1)",
        "Taxable (3B)","IGST (3B)","CGST (3B)","SGST (3B)",
        "Diff Taxable","Diff IGST","Diff CGST","Diff SGST",
    ])
    df_rcm = pd.DataFrame(rev_rows, columns=[
        "Month","Taxable","IGST (Rev)","CGST (Rev)","SGST (Rev)",
        "IGST (ITC)","CGST (ITC)","SGST (ITC)",
        "Diff IGST","Diff CGST","Diff SGST",
    ])
    df_itc = pd.DataFrame(itc_rows, columns=[
        "Month",
        "IGST (2B)","CGST (2B)","SGST (2B)",
        "IGST (3B Rev)","CGST (3B Rev)","SGST (3B Rev)",
        "Diff IGST","Diff CGST","Diff SGST",
    ])
    df_rcm_itc = pd.DataFrame(rcm_itc_rows, columns=[
        "Month",
        "IGST (2B RCM)","CGST (2B RCM)","SGST (2B RCM)",
        "IGST (3B RCM)","CGST (3B RCM)","SGST (3B RCM)",
        "Diff IGST","Diff CGST","Diff SGST",
    ])
    df_cdn = pd.DataFrame(cdn_rows, columns=[
        "Month",
        "CDNR Rec","CDNR Taxable","CDNR IGST","CDNR CGST","CDNR SGST",
        "CDNUR Rec","CDNUR Taxable","CDNUR IGST","CDNUR CGST","CDNUR SGST",
        "Total Taxable","Total IGST","Total CGST","Total SGST",
    ])

    # ── V2 Enhancements: Month Filter, Status, Risk Score, KPI, Charts, Reports ─────
    def money(v):
        try:
            v = float(v)
            sign = "-" if v < 0 else ""
            v_abs = abs(v)
            if v_abs >= 10000000:
                return f"{sign}₹{v_abs/10000000:.2f} Cr"
            if v_abs >= 100000:
                return f"{sign}₹{v_abs/100000:.2f} L"
            return f"{sign}₹{v_abs:,.0f}"
        except Exception:
            return "₹0"

    def status_from_amount(value, base=0):
        v = abs(safe_f(value))
        threshold_minor = max(abs(safe_f(base)) * 0.005, 100)
        threshold_high = max(abs(safe_f(base)) * 0.02, 1000)
        if v == 0:
            return "Matched"
        if v <= threshold_minor:
            return "Minor Difference"
        if v >= threshold_high:
            return "High Risk"
        return "Review Required"

    def calc_row_total_abs(df, cols):
        cols = [c for c in cols if c in df.columns]
        if not cols or df.empty:
            return pd.Series([0]*len(df), index=df.index)
        return df[cols].apply(pd.to_numeric, errors="coerce").fillna(0).abs().sum(axis=1)

    # Status columns for tables
    if "Diff Taxable" in df_gstr1_3b.columns:
        df_gstr1_3b["Status"] = df_gstr1_3b.apply(
            lambda r: status_from_amount(abs(safe_f(r.get("Diff Taxable",0))) + abs(safe_f(r.get("Diff IGST",0))) + abs(safe_f(r.get("Diff CGST",0))) + abs(safe_f(r.get("Diff SGST",0))), r.get("Taxable (3B)",0)), axis=1)
    if not df_rcm.empty:
        df_rcm["Status"] = calc_row_total_abs(df_rcm, ["Diff IGST","Diff CGST","Diff SGST"]).apply(lambda x: status_from_amount(x))
    if not df_itc.empty:
        df_itc["Status"] = calc_row_total_abs(df_itc, ["Diff IGST","Diff CGST","Diff SGST"]).apply(lambda x: status_from_amount(x))
    if not df_rcm_itc.empty:
        df_rcm_itc["Status"] = calc_row_total_abs(df_rcm_itc, ["Diff IGST","Diff CGST","Diff SGST"]).apply(lambda x: status_from_amount(x))
    if not df_cdn.empty:
        df_cdn["Status"] = df_cdn[["Total Taxable","Total IGST","Total CGST","Total SGST"]].apply(pd.to_numeric, errors="coerce").fillna(0).abs().sum(axis=1).apply(lambda x: "CDN Available" if x > 0 else "No CDN")

    # Risk scoring per month
    risk_source = pd.DataFrame({"Month": all_months})
    sales_risk = df_gstr1_3b[["Month","Diff Taxable","Diff IGST","Diff CGST","Diff SGST"]].copy() if not df_gstr1_3b.empty else pd.DataFrame(columns=["Month"])
    sales_risk["Sales_Diff_Abs"] = calc_row_total_abs(sales_risk, ["Diff Taxable","Diff IGST","Diff CGST","Diff SGST"]) if not sales_risk.empty else 0
    itc_risk = df_itc[["Month","Diff IGST","Diff CGST","Diff SGST"]].copy() if not df_itc.empty else pd.DataFrame(columns=["Month"])
    itc_risk["ITC_Diff_Abs"] = calc_row_total_abs(itc_risk, ["Diff IGST","Diff CGST","Diff SGST"]) if not itc_risk.empty else 0
    rcm_risk = df_rcm[["Month","Diff IGST","Diff CGST","Diff SGST"]].copy() if not df_rcm.empty else pd.DataFrame(columns=["Month"])
    rcm_risk["RCM_Diff_Abs"] = calc_row_total_abs(rcm_risk, ["Diff IGST","Diff CGST","Diff SGST"]) if not rcm_risk.empty else 0

    risk_df = risk_source.merge(sales_risk[["Month","Sales_Diff_Abs"]], on="Month", how="left")\
                         .merge(itc_risk[["Month","ITC_Diff_Abs"]], on="Month", how="left")\
                         .merge(rcm_risk[["Month","RCM_Diff_Abs"]], on="Month", how="left").fillna(0)
    risk_df["Risk Score"] = (
        (risk_df["Sales_Diff_Abs"].apply(lambda x: 35 if x > 0 else 0)) +
        (risk_df["ITC_Diff_Abs"].apply(lambda x: 40 if x > 0 else 0)) +
        (risk_df["RCM_Diff_Abs"].apply(lambda x: 25 if x > 0 else 0))
    ).clip(upper=100)
    risk_df["Risk Level"] = risk_df["Risk Score"].apply(lambda x: "Low Risk" if x <= 20 else ("Medium Risk" if x <= 60 else "High Risk"))
    risk_df["Recommended Action"] = risk_df["Risk Level"].map({
        "Low Risk":"Document as matched / no major exception.",
        "Medium Risk":"Obtain reconciliation breakup and verify sample invoices.",
        "High Risk":"Immediate client query + invoice-level verification required."
    })

    # Month filter
    st.markdown('<div class="filter-box"><b>🔎 Review Filter:</b> Select a month to view dashboard and working papers for that period only.</div>', unsafe_allow_html=True)
    selected_month = st.selectbox("Select Month", ["All Months"] + all_months, index=0)
    if selected_month != "All Months":
        df_gstr1_3b = df_gstr1_3b[df_gstr1_3b["Month"] == selected_month].copy()
        df_rcm = df_rcm[df_rcm["Month"] == selected_month].copy()
        df_itc = df_itc[df_itc["Month"] == selected_month].copy()
        df_rcm_itc = df_rcm_itc[df_rcm_itc["Month"] == selected_month].copy()
        df_cdn = df_cdn[df_cdn["Month"] == selected_month].copy()
        risk_df_view = risk_df[risk_df["Month"] == selected_month].copy()
    else:
        risk_df_view = risk_df.copy()

    # KPI calculations after filter
    total_gstr1_sales = float(df_gstr1_3b["Taxable (1)"].sum()) if "Taxable (1)" in df_gstr1_3b else 0
    total_sales_diff = float(df_gstr1_3b["Diff Taxable"].sum()) if "Diff Taxable" in df_gstr1_3b else 0
    total_2b_itc = float(df_itc[["IGST (2B)","CGST (2B)","SGST (2B)"]].sum().sum()) if not df_itc.empty else 0
    total_3b_itc = float(df_itc[["IGST (3B Rev)","CGST (3B Rev)","SGST (3B Rev)"]].sum().sum()) if not df_itc.empty else 0
    total_itc_diff = total_2b_itc - total_3b_itc
    total_rcm_diff = float(df_rcm[["Diff IGST","Diff CGST","Diff SGST"]].sum().sum()) if not df_rcm.empty else 0
    high_risk_months = int((risk_df_view["Risk Level"] == "High Risk").sum()) if not risk_df_view.empty else 0
    matched_months = int((risk_df_view["Risk Score"] == 0).sum()) if not risk_df_view.empty else 0
    total_cdn = float(df_cdn[["Total Taxable","Total IGST","Total CGST","Total SGST"]].sum().sum()) if not df_cdn.empty else 0

    st.markdown(f"""
    <div class="pro-card-row">
      <div class="pro-card pc-blue"><div class="pc-label">Total Outward Difference</div><div class="pc-value">{money(total_sales_diff)}</div><div class="pc-sub">GSTR-1 minus GSTR-3B taxable</div></div>
      <div class="pro-card pc-green"><div class="pc-label">Total ITC Difference</div><div class="pc-value">{money(total_itc_diff)}</div><div class="pc-sub">2B available minus 3B claimed</div></div>
      <div class="pro-card pc-orange"><div class="pc-label">RCM Difference</div><div class="pc-value">{money(total_rcm_diff)}</div><div class="pc-sub">RCM liability vs ITC gap</div></div>
      <div class="pro-card pc-purple"><div class="pc-label">High Risk Months</div><div class="pc-value">{high_risk_months}</div><div class="pc-sub">Matched months: {matched_months}</div></div>
    </div>
    <div class="pro-card-row">
      <div class="pro-card pc-blue"><div class="pc-label">GSTR-1 Outward</div><div class="pc-value">{money(total_gstr1_sales)}</div><div class="pc-sub">Taxable value captured</div></div>
      <div class="pro-card pc-green"><div class="pc-label">2B ITC Available</div><div class="pc-value">{money(total_2b_itc)}</div><div class="pc-sub">3B ITC claimed: {money(total_3b_itc)}</div></div>
      <div class="pro-card pc-orange"><div class="pc-label">Credit/Debit Notes</div><div class="pc-value">{money(total_cdn)}</div><div class="pc-sub">CDNR + CDNUR total impact</div></div>
      <div class="pro-card pc-purple"><div class="pc-label">Risk Coverage</div><div class="pc-value">{len(risk_df_view)}</div><div class="pc-sub">Month(s) under review</div></div>
    </div>
    """, unsafe_allow_html=True)

    # Charts section
    chart_col1, chart_col2, chart_col3 = st.columns(3)
    with chart_col1:
        st.markdown('<div class="chart-card"><div class="chart-title">Month-wise Outward Difference</div>', unsafe_allow_html=True)
        if not df_gstr1_3b.empty:
            fig_sales_diff = px.bar(df_gstr1_3b, x="Month", y="Diff Taxable", text_auto=True)
            fig_sales_diff.update_layout(height=330, margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_sales_diff, use_container_width=True)
        else:
            st.info("Upload GSTR-1 and GSTR-3B to view this chart.")
        st.markdown('</div>', unsafe_allow_html=True)
    with chart_col2:
        st.markdown('<div class="chart-card"><div class="chart-title">ITC Available vs Claimed</div>', unsafe_allow_html=True)
        if not df_itc.empty:
            itc_chart = df_itc[["Month"]].copy()
            itc_chart["2B ITC Available"] = df_itc[["IGST (2B)","CGST (2B)","SGST (2B)"]].sum(axis=1)
            itc_chart["3B ITC Claimed"] = df_itc[["IGST (3B Rev)","CGST (3B Rev)","SGST (3B Rev)"]].sum(axis=1)
            fig_itc = px.bar(itc_chart, x="Month", y=["2B ITC Available", "3B ITC Claimed"], barmode="group")
            fig_itc.update_layout(height=330, margin=dict(l=10,r=10,t=10,b=10), legend_title_text="")
            st.plotly_chart(fig_itc, use_container_width=True)
        else:
            st.info("Upload GSTR-2B and GSTR-3B to view this chart.")
        st.markdown('</div>', unsafe_allow_html=True)
    with chart_col3:
        st.markdown('<div class="chart-card"><div class="chart-title">Risk Score by Month</div>', unsafe_allow_html=True)
        if not risk_df_view.empty:
            fig_risk = px.bar(risk_df_view, x="Month", y="Risk Score", text="Risk Level")
            fig_risk.update_layout(height=330, margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_risk, use_container_width=True)
        else:
            st.info("Risk score will appear after reconciliation.")
        st.markdown('</div>', unsafe_allow_html=True)

    chart_col4, chart_col5 = st.columns(2)
    with chart_col4:
        st.markdown('<div class="chart-card"><div class="chart-title">RCM Liability vs RCM ITC</div>', unsafe_allow_html=True)
        if not df_rcm.empty:
            rcm_chart = df_rcm[["Month"]].copy()
            rcm_chart["RCM Liability"] = df_rcm[["IGST (Rev)","CGST (Rev)","SGST (Rev)"]].sum(axis=1)
            rcm_chart["RCM ITC"] = df_rcm[["IGST (ITC)","CGST (ITC)","SGST (ITC)"]].sum(axis=1)
            fig_rcm = px.bar(rcm_chart, x="Month", y=["RCM Liability", "RCM ITC"], barmode="group")
            fig_rcm.update_layout(height=330, margin=dict(l=10,r=10,t=10,b=10), legend_title_text="")
            st.plotly_chart(fig_rcm, use_container_width=True)
        else:
            st.info("Upload GSTR-3B to view this chart.")
        st.markdown('</div>', unsafe_allow_html=True)
    with chart_col5:
        st.markdown('<div class="chart-card"><div class="chart-title">CDNR / CDNUR Credit Note Mix</div>', unsafe_allow_html=True)
        if not df_cdn.empty:
            cdn_mix = pd.DataFrame({
                "Type": ["CDNR Taxable", "CDNUR Taxable"],
                "Amount": [float(df_cdn["CDNR Taxable"].sum()), float(df_cdn["CDNUR Taxable"].sum())]
            })
            fig_cdn = px.pie(cdn_mix, names="Type", values="Amount", hole=0.45)
            fig_cdn.update_layout(height=330, margin=dict(l=10,r=10,t=10,b=10), legend_title_text="")
            st.plotly_chart(fig_cdn, use_container_width=True)
        else:
            st.info("Upload GSTR-1 to view CDN chart.")
        st.markdown('</div>', unsafe_allow_html=True)

    # Audit observations and client query generator
    observations = []
    queries = []
    if abs(total_sales_diff) > 0:
        observations.append(f"Outward supply difference of {money(total_sales_diff)} observed between GSTR-1 and GSTR-3B.")
        queries.append("Please provide invoice-wise/month-wise reconciliation for GSTR-1 vs GSTR-3B outward supply difference.")
    if abs(total_itc_diff) > 0:
        observations.append(f"ITC difference of {money(total_itc_diff)} observed between GSTR-2B and GSTR-3B ITC.")
        if total_itc_diff < 0:
            queries.append("Please provide reasons and supporting invoices for ITC claimed in GSTR-3B in excess of GSTR-2B.")
        else:
            queries.append("Please confirm whether eligible ITC appearing in GSTR-2B but not claimed in GSTR-3B was deferred or missed.")
    if abs(total_rcm_diff) > 0:
        observations.append(f"RCM mismatch of {money(total_rcm_diff)} observed between RCM liability and RCM ITC.")
        queries.append("Please provide RCM working, challan/payment details and ITC claim month for reverse charge transactions.")
    if total_cdn > 0:
        observations.append(f"Credit/Debit note impact of {money(total_cdn)} identified from CDNR/CDNUR summary.")
        queries.append("Please provide breakup and linkage of credit/debit notes with original invoices and tax period reporting.")
    if not observations:
        observations.append("No major mismatch observed based on uploaded data extraction.")
        queries.append("No major client query generated based on uploaded files.")

    audit_summary_df = pd.DataFrame({
        "Area": ["Outward Supplies", "ITC", "RCM", "Credit/Debit Notes"],
        "Amount / Count": [money(total_sales_diff), money(total_itc_diff), money(total_rcm_diff), money(total_cdn)],
        "Audit View": [
            "Review Required" if abs(total_sales_diff) > 0 else "Matched",
            "Review Required" if abs(total_itc_diff) > 0 else "Matched",
            "Review Required" if abs(total_rcm_diff) > 0 else "Matched",
            "CDN Available" if total_cdn > 0 else "No CDN"
        ]
    })
    observations_df = pd.DataFrame({"Sr No": range(1, len(observations)+1), "Audit Observation": observations})
    client_queries_df = pd.DataFrame({"Sr No": range(1, len(queries)+1), "Client Query": queries})

    dashboard_tab, obs_tab, query_tab, risk_tab = st.tabs(["📌 Audit Summary", "🧠 Auto Observations", "📩 Client Queries", "🚦 Risk Dashboard"])
    with dashboard_tab:
        st.markdown('<div class="report-box"><h3>Executive Audit Summary</h3>', unsafe_allow_html=True)
        st.dataframe(audit_summary_df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with obs_tab:
        st.markdown('<div class="report-box"><h3>Auto-generated Audit Observations</h3>', unsafe_allow_html=True)
        st.dataframe(observations_df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with query_tab:
        st.markdown('<div class="report-box"><h3>Client Query Generator</h3>', unsafe_allow_html=True)
        st.dataframe(client_queries_df, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)
    with risk_tab:
        st.markdown('<div class="report-box"><h3>Month-wise Risk Score</h3>', unsafe_allow_html=True)
        st.dataframe(risk_df_view, use_container_width=True, hide_index=True)
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown(f"""
    <div class="ai-box">
      💡 <b>Auto Explanation:</b> Sales difference is <b>{money(total_sales_diff)}</b>, ITC difference is <b>{money(total_itc_diff)}</b>, RCM difference is <b>{money(total_rcm_diff)}</b>, and <b>{high_risk_months}</b> month(s) are high risk.
      Use generated observations and client queries directly in audit working papers.
    </div>
    """, unsafe_allow_html=True)


    DIFF_COLS = ["Diff Taxable","Diff IGST","Diff CGST","Diff SGST"]
    st.markdown("---")

    if gstr1_files and gstr3b_files:
        st.markdown("""
        <div class="sec-header">
          <span>🔵 GSTR-1 vs GSTR-3B — Outward Supply Reconciliation</span>
          <small>GSTR-3B includes Taxable + Zero-rated + Nil-rated + Non-GST supplies</small>
        </div>""", unsafe_allow_html=True)
        st.markdown(build_html_table(df_gstr1_3b, "tbl-blue", DIFF_COLS), unsafe_allow_html=True)
        st.markdown("")

    if gstr3b_files:
        st.markdown("""
        <div class="sec-header" style="border-color:#2E7D32">
          <span>🟢 Reverse Charge Reconciliation (3.1d vs 4A3)</span>
          <small>Comparing inward RCM liability vs ITC claimed</small>
        </div>""", unsafe_allow_html=True)
        st.markdown(build_html_table(df_rcm, "tbl-green", ["Diff IGST","Diff CGST","Diff SGST"]), unsafe_allow_html=True)
        st.markdown("")

    if gstr2b_files and gstr3b_files:
        st.markdown("""
        <div class="sec-header" style="border-color:#E65100">
          <span>🟠 GSTR-2B vs GSTR-3B — ITC Reconciliation</span>
          <small>3B ITC = 4A(1) Import of Goods + 4A(2) Import of Services + 4A(5) All Other ITC</small>
        </div>""", unsafe_allow_html=True)
        st.markdown(build_html_table(df_itc, "tbl-amber", ["Diff IGST","Diff CGST","Diff SGST"]), unsafe_allow_html=True)
        st.markdown("")

        st.markdown("""
        <div class="sec-header" style="border-color:#6A1B9A">
          <span>🟣 GSTR-2B RCM ITC vs GSTR-3B RCM ITC</span>
          <small>4(A)(3) Reverse charge ITC comparison</small>
        </div>""", unsafe_allow_html=True)
        st.markdown(build_html_table(df_rcm_itc, "tbl-purple", ["Diff IGST","Diff CGST","Diff SGST"]), unsafe_allow_html=True)
        st.markdown("")

    if gstr1_files:
        st.markdown("""
        <div class="sec-header" style="border-color:#AD1457">
          <span>🌸 GSTR-1 — Credit / Debit Notes Summary (Section 9B)</span>
          <small>Net off debit/credit notes from CDNR (Registered) and CDNUR (Unregistered)</small>
        </div>""", unsafe_allow_html=True)

        tab1, tab2, tab3 = st.tabs(["📋 CDNR (Registered)", "📋 CDNUR (Unregistered)", "📋 Combined Total"])
        with tab1:
            v = df_cdn[["Month","CDNR Rec","CDNR Taxable","CDNR IGST","CDNR CGST","CDNR SGST"]].copy()
            v.columns = ["Month","No. of Records","Taxable Value (₹)","IGST (₹)","CGST (₹)","SGST (₹)"]
            st.markdown(build_html_table(v, "tbl-pink"), unsafe_allow_html=True)
        with tab2:
            v = df_cdn[["Month","CDNUR Rec","CDNUR Taxable","CDNUR IGST","CDNUR CGST","CDNUR SGST"]].copy()
            v.columns = ["Month","No. of Records","Taxable Value (₹)","IGST (₹)","CGST (₹)","SGST (₹)"]
            st.markdown(build_html_table(v, "tbl-pink"), unsafe_allow_html=True)
        with tab3:
            v = df_cdn[["Month","Total Taxable","Total IGST","Total CGST","Total SGST"]].copy()
            v.columns = ["Month","Total Taxable Value (₹)","Total IGST (₹)","Total CGST (₹)","Total SGST (₹)"]
            st.markdown(build_html_table(v, "tbl-pink"), unsafe_allow_html=True)
        st.markdown("")

    # ══════════════════════════════════════════════════════════════════════════
    # EXCEL EXPORT — professional formatting + live Excel formulas for diffs
    # ══════════════════════════════════════════════════════════════════════════
    st.markdown("---")
    output = BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        wb = writer.book

        # ── Global formats ────────────────────────────────────────────────────
        num_fmt   = "#,##0.00"
        zero_fmt  = "#,##0.00;[Red]-#,##0.00;-"   # negative = red

        def mf(props):
            """Shorthand: merge default props then add_format."""
            base = {
                "font_name": "Calibri", "font_size": 10,
                "valign": "vcenter", "border": 1, "border_color": "#D0D7E0",
            }
            base.update(props)
            return wb.add_format(base)

        # Header format factory
        def hdr_fmt(bg):
            return mf({"bold": True, "font_size": 11, "bg_color": bg,
                        "font_color": "#FFFFFF", "align": "center",
                        "num_format": "General", "text_wrap": True})

        # Month cell — dark navy text, light blue-grey background, bold
        month_fmt = mf({"bold": True, "font_size": 10, "bg_color": "#E8EDF5",
                         "font_color": "#0D1B2A", "align": "center",
                         "num_format": "General"})

        # Totals row
        total_lbl_fmt = mf({"bold": True, "font_size": 10, "bg_color": "#1E293B",
                             "font_color": "#FCD34D", "align": "center",
                             "num_format": "General"})
        total_num_fmt = mf({"bold": True, "font_size": 10, "bg_color": "#1E293B",
                            "font_color": "#F8FAFC", "align": "right",
                            "num_format": num_fmt})

        # Normal number cell (alternating row colours handled per-row)
        def num_cell_fmt(row_idx, is_diff=False, diff_sign=0):
            if is_diff:
                if diff_sign < 0:
                    return mf({"align":"right","num_format":num_fmt,
                               "bg_color":"#FFF1F2","font_color":"#B91C1C","bold":True})
                elif diff_sign > 0:
                    return mf({"align":"right","num_format":num_fmt,
                               "bg_color":"#F0FDF4","font_color":"#15803D","bold":True})
                else:
                    return mf({"align":"right","num_format":num_fmt,
                               "bg_color":"#FEFCE8","font_color":"#78716C"})
            bg = "#F8FAFC" if row_idx % 2 == 0 else "#FFFFFF"
            return mf({"align":"right","num_format":num_fmt,"bg_color":bg,"font_color":"#1E293B"})

        # ── Sheet writer with Excel formulas for diff columns ─────────────────
        def write_sheet(df, sheet_name, hdr_color, diff_map=None):
            """
            diff_map: dict of { diff_col_name: (col_a_name, col_b_name) }
                      When provided, diff cells are written as Excel formulas =ColA - ColB
                      instead of static values.
            """
            diff_map = diff_map or {}
            diff_col_names = list(diff_map.keys())

            ws = writer.book.add_worksheet(sheet_name)
            writer.sheets[sheet_name] = ws

            cols   = list(df.columns)
            n_rows = len(df)
            n_cols = len(cols)

            # ── Column widths ────────────────────────────────────────────────
            ws.set_column(0, 0, 14)                  # Month
            ws.set_column(1, n_cols - 1, 17)         # data cols
            ws.set_row(0, 28)                         # header row height

            hf = hdr_fmt(hdr_color)

            # ── Header row ───────────────────────────────────────────────────
            for ci, col in enumerate(cols):
                ws.write(0, ci, col, hf)

            # Build column-letter lookup (A=0, B=1 … Z=25, AA=26 …)
            def col_letter(ci):
                letters = ""
                ci += 1
                while ci:
                    ci, rem = divmod(ci - 1, 26)
                    letters = chr(65 + rem) + letters
                return letters

            col_idx = {col: i for i, col in enumerate(cols)}

            # ── Data rows ────────────────────────────────────────────────────
            for ri, row_data in enumerate(df.values, 1):
                ws.set_row(ri, 18)
                for ci, val in enumerate(row_data):
                    col_name = cols[ci]

                    if ci == 0:
                        # Month column
                        ws.write(ri, ci, val, month_fmt)
                        continue

                    is_diff = col_name in diff_col_names

                    # Try to get numeric value for sign-based formatting
                    try:    num_val = float(val)
                    except: num_val = 0.0

                    if is_diff and col_name in diff_map:
                        # Write as Excel formula: =<ColA><row> - <ColB><row>
                        a_col, b_col = diff_map[col_name]
                        if a_col in col_idx and b_col in col_idx:
                            a_letter = col_letter(col_idx[a_col])
                            b_letter = col_letter(col_idx[b_col])
                            excel_row = ri + 1  # 1-based for Excel formulas
                            formula = f"={a_letter}{excel_row}-{b_letter}{excel_row}"
                            fmt = num_cell_fmt(ri, is_diff=True, diff_sign=num_val)
                            ws.write_formula(ri, ci, formula, fmt, num_val)
                        else:
                            fmt = num_cell_fmt(ri, is_diff=True, diff_sign=num_val)
                            ws.write(ri, ci, num_val, fmt)
                    else:
                        fmt = num_cell_fmt(ri, is_diff=False)
                        try:
                            ws.write_number(ri, ci, float(val), fmt)
                        except:
                            ws.write(ri, ci, str(val), fmt)

            # ── Totals row (SUM formulas) ─────────────────────────────────────
            total_row = n_rows + 1   # 0-indexed (header=0, data=1..n_rows, total=n_rows+1)
            ws.set_row(total_row, 22)
            ws.write(total_row, 0, "GRAND TOTAL", total_lbl_fmt)

            for ci in range(1, n_cols):
                col_name = cols[ci]
                numeric_series = pd.to_numeric(df[col_name], errors="coerce")
                if numeric_series.notna().any():
                    cl = col_letter(ci)
                    sum_formula = f"=SUM({cl}2:{cl}{n_rows+1})"
                    ws.write_formula(total_row, ci, sum_formula, total_num_fmt, 0)
                else:
                    ws.write(total_row, ci, "—", total_num_fmt)

            # ── Freeze panes: keep header + month col visible ─────────────────
            ws.freeze_panes(1, 1)

            # ── Auto-filter on header row ─────────────────────────────────────
            ws.autofilter(0, 0, n_rows, n_cols - 1)

        # ── diff_map definitions ─────────────────────────────────────────────
        dm_g1_3b = {
            "Diff Taxable": ("Taxable (1)", "Taxable (3B)"),
            "Diff IGST":    ("IGST (1)",    "IGST (3B)"),
            "Diff CGST":    ("CGST (1)",    "CGST (3B)"),
            "Diff SGST":    ("SGST (1)",    "SGST (3B)"),
        }
        dm_rcm = {
            "Diff IGST": ("IGST (Rev)", "IGST (ITC)"),
            "Diff CGST": ("CGST (Rev)", "CGST (ITC)"),
            "Diff SGST": ("SGST (Rev)", "SGST (ITC)"),
        }
        dm_itc = {
            "Diff IGST": ("IGST (2B)",    "IGST (3B Rev)"),
            "Diff CGST": ("CGST (2B)",    "CGST (3B Rev)"),
            "Diff SGST": ("SGST (2B)",    "SGST (3B Rev)"),
        }
        dm_rcm_itc = {
            "Diff IGST": ("IGST (2B RCM)", "IGST (3B RCM)"),
            "Diff CGST": ("CGST (2B RCM)", "CGST (3B RCM)"),
            "Diff SGST": ("SGST (2B RCM)", "SGST (3B RCM)"),
        }

        # ── Enhanced dashboard / working paper sheets ─────────────────────────────
        try:
            write_sheet(audit_summary_df, "Summary_Dashboard", "#0F172A")
            write_sheet(risk_df_view, "Risk_Dashboard", "#DC2626")
            write_sheet(observations_df, "Audit_Observations", "#2563EB")
            write_sheet(client_queries_df, "Client_Queries", "#7C3AED")
        except Exception:
            pass

        if gstr1_files and gstr3b_files:
            write_sheet(df_gstr1_3b, "GSTR1_vs_3B",       "#1565C0", dm_g1_3b)
        if gstr3b_files:
            write_sheet(df_rcm,      "Reverse_Charge",     "#2E7D32", dm_rcm)
        if gstr2b_files and gstr3b_files:
            write_sheet(df_itc,      "2B_vs_3B_ITC",       "#E65100", dm_itc)
            write_sheet(df_rcm_itc,  "2B_vs_3B_RCM_ITC",  "#6A1B9A", dm_rcm_itc)
        if gstr1_files:
            write_sheet(df_cdn,      "GSTR1_CDN_Notes",    "#AD1457")

    st.download_button(
        "📥 Download Full Reconciliation (Excel)",
        output.getvalue(),
        file_name="GST_Reconciliation.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

elif submit:
    st.warning("⚠️ Please upload at least one file to proceed.")
