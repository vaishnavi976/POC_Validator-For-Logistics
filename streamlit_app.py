import streamlit as st
import requests
import pandas as pd
from PIL import Image
import time
from datetime import datetime

API_URL = "http://localhost:8001/api/v1/upload-poc"
HEALTH_URL = "http://localhost:8001/health"

st.set_page_config(
    page_title="POC Validator",
    page_icon="assets/logo.png" if False else None,
    layout="wide"
)

st.markdown("""
<style>
    /* ── Global ── */
    html, body, [class*="css"] { font-family: 'Segoe UI', sans-serif; }

    /* ── Top bar ── */
    .top-bar {
        background: #1B2A4A;
        color: white;
        padding: 18px 32px;
        border-radius: 10px;
        margin-bottom: 24px;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .top-bar h1 { margin: 0; font-size: 22px; font-weight: 700; letter-spacing: 0.5px; }
    .top-bar span { font-size: 13px; opacity: 0.7; }

    /* ── Stat cards ── */
    .stat-row { display: flex; gap: 16px; margin-bottom: 24px; }
    .stat-card {
        flex: 1; background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px; padding: 20px 24px;
        box-shadow: 0 1px 4px rgba(0,0,0,0.06);
    }
    .stat-card .label { font-size: 12px; font-weight: 600; text-transform: uppercase;
                        letter-spacing: 0.8px; color: #64748b; margin-bottom: 8px; }
    .stat-card .value { font-size: 36px; font-weight: 700; line-height: 1; }
    .stat-card.total  .value { color: #1B2A4A; }
    .stat-card.accept .value { color: #16a34a; }
    .stat-card.reject .value { color: #dc2626; }
    .stat-card.error  .value { color: #d97706; }
    .stat-card .sub { font-size: 12px; color: #94a3b8; margin-top: 6px; }

    /* ── Status badge ── */
    .badge {
        display: inline-block; padding: 3px 10px;
        border-radius: 20px; font-size: 12px; font-weight: 600;
    }
    .badge-accepted { background: #dcfce7; color: #15803d; }
    .badge-rejected { background: #fee2e2; color: #b91c1c; }
    .badge-error    { background: #fef3c7; color: #b45309; }

    /* ── Section title ── */
    .section-title {
        font-size: 15px; font-weight: 700; color: #1e293b;
        text-transform: uppercase; letter-spacing: 0.6px;
        border-bottom: 2px solid #1B2A4A;
        padding-bottom: 6px; margin-bottom: 16px;
    }

    /* ── API pill ── */
    .api-online  { background:#dcfce7; color:#15803d; padding:6px 14px;
                   border-radius:20px; font-size:13px; font-weight:600;
                   display:inline-block; }
    .api-offline { background:#fee2e2; color:#b91c1c; padding:6px 14px;
                   border-radius:20px; font-size:13px; font-weight:600;
                   display:inline-block; }

    /* ── Hide Streamlit default header chrome ── */
    #MainMenu, footer { visibility: hidden; }
    .block-container { padding-top: 1.5rem; }
</style>
""", unsafe_allow_html=True)

# ── Header ───────────────────────────────────────────────────────────────────
st.markdown("""
<div class="top-bar">
  <h1>POC Validation System</h1>
  <span>Logistics — Proof of Collection Validator</span>
</div>
""", unsafe_allow_html=True)

# ── API Health ────────────────────────────────────────────────────────────────
def check_api():
    try:
        return requests.get(HEALTH_URL, timeout=300).status_code == 200
    except:
        return False

col_status, _ = st.columns([1, 4])
with col_status:
    if check_api():
        st.markdown('<span class="api-online">API Online</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="api-offline">API Offline</span>', unsafe_allow_html=True)
        st.error("Start the FastAPI server: `uvicorn app.main:app --reload --port 8001`")
        st.stop()

st.markdown("<br>", unsafe_allow_html=True)

# ── Upload ────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">Upload Images</div>', unsafe_allow_html=True)

uploaded_files = st.file_uploader(
    "Select one or more POC images",
    type=["jpg", "jpeg", "png", "webp", "bmp"],
    accept_multiple_files=True,
    label_visibility="collapsed"
)

if not uploaded_files:
    st.info("Select images above to begin batch validation. Hold Ctrl / Cmd to select multiple files.")
    with st.expander("View valid docket IDs"):
        cols = st.columns(5)
        dockets = ["SSK1001","SSK1002","SSK1003","SSK2024","SSK9999",
                   "SSK4567","SSK7890","SSK1111","SSK2222","SSK3333"]
        for i, d in enumerate(dockets):
            with cols[i % 5]:
                st.code(d)
    st.stop()

# ── Image preview ─────────────────────────────────────────────────────────────
st.markdown(f'<div class="section-title">{len(uploaded_files)} Image(s) Selected</div>', unsafe_allow_html=True)
preview_cols = st.columns(min(len(uploaded_files), 6))
for i, f in enumerate(uploaded_files):
    with preview_cols[i % 6]:
        st.image(Image.open(f), use_container_width=True)
        st.caption(f"{f.name[:20]}\n{f.size/1024:.1f} KB")

st.markdown("<br>", unsafe_allow_html=True)

# ── Action buttons ────────────────────────────────────────────────────────────
b1, b2, b3 = st.columns([3, 1, 1])
with b1:
    run = st.button("Validate All Images", type="primary", use_container_width=True)
with b2:
    if st.button("Clear Results", use_container_width=True):
        st.session_state.pop("results", None)
        st.rerun()
with b3:
    pass

# ── Processing ────────────────────────────────────────────────────────────────
if run:
    results = []
    bar = st.progress(0)
    msg = st.empty()

    for i, f in enumerate(uploaded_files):
        msg.caption(f"Processing {f.name}  ({i+1} of {len(uploaded_files)})")
        f.seek(0)
        t0 = time.time()
        try:
            resp = requests.post(API_URL,
                files={"file": (f.name, f.getvalue(), f.type)}, timeout=300)
            elapsed = round(time.time() - t0, 2)
            d = resp.json()
            status   = d.get("status", "Error")
            reason   = d.get("reason", "—")
            docket   = d.get("docket_id", "—")
            record   = d.get("record_id", "—")
            blur_var = d.get("blur_variance", "—")
            created  = d.get("created_at", "—")
        except requests.exceptions.Timeout:
            elapsed = 120
            status, reason, docket, record, blur_var, created = "Error","Timed out","—","—","—","—"
        except Exception as e:
            elapsed = round(time.time() - t0, 2)
            status, reason, docket, record, blur_var, created = "Error", str(e),"—","—","—","—"

        results.append({
            "File": f.name,
            "Status": status,
            "Reason": reason,
            "Docket ID": docket,
            "Record ID": record,
            "Blur Variance": blur_var,
            "Time (s)": elapsed,
            "Processed At": created if created != "—" else datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })
        bar.progress((i + 1) / len(uploaded_files))

    msg.empty()
    bar.empty()
    st.session_state["results"] = results
    st.rerun()

# ── Results ───────────────────────────────────────────────────────────────────
if "results" in st.session_state:
    results = st.session_state["results"]
    df = pd.DataFrame(results)

    total    = len(df)
    accepted = len(df[df["Status"] == "Accepted"])
    rejected = len(df[df["Status"] == "Rejected"])
    errors   = len(df[df["Status"] == "Error"])

    # Summary cards
    st.markdown('<div class="section-title">Summary</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="stat-row">
        <div class="stat-card total">
            <div class="label">Total Images</div>
            <div class="value">{total}</div>
            <div class="sub">Submitted for validation</div>
        </div>
        <div class="stat-card accept">
            <div class="label">Accepted</div>
            <div class="value">{accepted}</div>
            <div class="sub">Docket validated successfully</div>
        </div>
        <div class="stat-card reject">
            <div class="label">Rejected</div>
            <div class="value">{rejected}</div>
            <div class="sub">Blurry / docket not found / invalid</div>
        </div>
        <div class="stat-card error">
            <div class="label">Errors</div>
            <div class="value">{errors}</div>
            <div class="sub">API or processing failures</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Filter + search
    st.markdown('<div class="section-title">Results</div>', unsafe_allow_html=True)
    f1, f2 = st.columns([1, 2])
    with f1:
        filter_status = st.selectbox("Filter by status", ["All", "Accepted", "Rejected", "Error"], label_visibility="collapsed")
    with f2:
        search = st.text_input("Search", placeholder="Search by filename or docket ID...", label_visibility="collapsed")

    filtered = df.copy()
    if filter_status != "All":
        filtered = filtered[filtered["Status"] == filter_status]
    if search:
        mask = (
            filtered["File"].str.contains(search, case=False, na=False) |
            filtered["Docket ID"].str.contains(search, case=False, na=False)
        )
        filtered = filtered[mask]

    # Status color map — no emojis
    def style_status(val):
        if val == "Accepted":
            return "color: #16a34a; font-weight: 600;"
        elif val == "Rejected":
            return "color: #dc2626; font-weight: 600;"
        elif val == "Error":
            return "color: #d97706; font-weight: 600;"
        return ""

    styled = filtered.style.applymap(style_status, subset=["Status"])

    st.dataframe(
        styled,
        use_container_width=True,
        hide_index=True,
        height=min(40 + len(filtered) * 35, 500),
        column_config={
            "File":          st.column_config.TextColumn("File", width=200),
            "Status":        st.column_config.TextColumn("Status", width=100),
            "Reason":        st.column_config.TextColumn("Reason", width=220),
            "Docket ID":     st.column_config.TextColumn("Docket ID", width=110),
            "Record ID":     st.column_config.TextColumn("Record ID", width=90),
            "Blur Variance": st.column_config.TextColumn("Blur Variance", width=110),
            "Time (s)":      st.column_config.NumberColumn("Time (s)", width=80, format="%.2f s"),
            "Processed At":  st.column_config.TextColumn("Processed At", width=170),
        }
    )

    st.caption(f"Showing {len(filtered)} of {total} records")
    st.markdown("<br>", unsafe_allow_html=True)

    # Download
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Download Results as CSV",
        data=csv,
        file_name=f"poc_validation_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv",
    )

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("<br><br>", unsafe_allow_html=True)
st.markdown(
    '<hr style="border:none;border-top:1px solid #e2e8f0;margin-bottom:8px">'
    '<p style="text-align:center;font-size:12px;color:#94a3b8;">'
    'POC Validation System &nbsp;|&nbsp;  Logistics &nbsp;|&nbsp; FastAPI + EasyOCR + PostgreSQL'
    '</p>',
    unsafe_allow_html=True
)