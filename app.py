import streamlit as st
import yfinance as yf
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

st.set_page_config(page_title="ETF Sector Dashboard", layout="wide")

st.title("📊 ETF Sector Dashboard")
st.caption("Real-time prices · 52-Week Range · Put/Call Ratios · Organised by Sector")

# ── ETF Universe ──────────────────────────────────────────────────────────────
ETF_UNIVERSE = {
    "Broad Market":            [("VOO","Vanguard S&P 500"),("IVV","iShares S&P 500"),("SPY","SPDR S&P 500"),("VTI","Vanguard Total Market")],
    "Nasdaq / Growth":         [("QQQ","Invesco QQQ")],
    "Technology":              [("XLK","Tech Select Sector"),("IGV","iShares Tech-Software"),("SKYY","First Trust Cloud"),("CIBR","First Trust Cybersecurity")],
    "Semiconductors":          [("SMH","VanEck Semiconductor"),("SOXX","iShares Semiconductor")],
    "Robotics / AI":           [("BOTZ","Global X Robotics & AI")],
    "Data Centers":            [("SRVR","Pacer Data & Infra")],
    "FinTech":                 [("FINX","Global X FinTech")],
    "Healthcare":              [("XLV","Healthcare Select Sector"),("IHI","iShares Medical Devices")],
    "Biotech / Genomics":      [("IBB","iShares Biotech"),("ARKG","ARK Genomics"),("PPH","VanEck Pharma")],
    "Financials":              [("XLF","Financial Select Sector"),("KBE","SPDR Bank"),("KRE","SPDR Regional Bank"),("KIE","SPDR Insurance"),("AMOM","Global X Asset Mgmt")],
    "Energy":                  [("XLE","Energy Select Sector"),("OIH","VanEck Oil Services")],
    "Clean Energy":            [("ICLN","iShares Clean Energy"),("TAN","Invesco Solar"),("URA","Global X Uranium"),("LIT","Global X Lithium")],
    "Industrials":             [("XLI","Industrial Select Sector"),("ITA","iShares Aerospace & Defense"),("PAVE","Global X US Infrastructure"),("IYT","iShares Transportation")],
    "Materials":               [("XLB","Materials Select Sector"),("GDX","VanEck Gold Miners"),("SIL","Global X Silver Miners"),("REMX","VanEck Rare Earth")],
    "Consumer Discretionary":  [("XLY","Consumer Disc. Select"),("XRT","SPDR S&P Retail"),("ITB","iShares Home Construction"),("DRIV","Global X Autonomous & EV"),("PEJ","Invesco Leisure")],
    "Consumer Staples":        [("XLP","Consumer Staples Select"),("PBJ","Invesco Food & Bev"),("DBA","Invesco Agriculture"),("IXJ","iShares Global Tobacco")],
    "Utilities":               [("XLU","Utilities Select Sector"),("PHO","Invesco Water Resources"),("VPU","Vanguard Utilities")],
    "Communications":          [("XLC","Comm Services Select"),("PBS","Invesco Media"),("VOX","Vanguard Telecom"),("SOCL","Global X Social Media")],
    "Real Estate":             [("VNQ","Vanguard Real Estate"),("IFGL","iShares Intl REITs")],
    "Thematic":                [("METV","Roundhill Metaverse"),("BLOK","Amplify Blockchain"),("UFO","Procure Space"),("MILN","Global X Millennials")],
}

ALL_TICKERS = list({t for group in ETF_UNIVERSE.values() for t, _ in group})
TICKER_NAME  = {t: n for group in ETF_UNIVERSE.values() for t, n in group}

# ── Fetch price & 52w data (fast, batch) ─────────────────────────────────────
@st.cache_data(ttl=900)
def fetch_price_data(tickers):
    rows = []
    for t in tickers:
        try:
            info = yf.Ticker(t).fast_info
            rows.append({
                "Ticker":   t,
                "Price":    round(info.last_price, 2) if info.last_price else None,
                "52W High": round(info.year_high,  2) if info.year_high  else None,
                "52W Low":  round(info.year_low,   2) if info.year_low   else None,
            })
        except Exception:
            rows.append({"Ticker": t, "Price": None, "52W High": None, "52W Low": None})
    return pd.DataFrame(rows)

# ── Fetch put/call ratios (slower — optional) ─────────────────────────────────
@st.cache_data(ttl=3600)
def fetch_put_call(tickers):
    result = {}
    for t in tickers:
        try:
            etf   = yf.Ticker(t)
            dates = etf.options
            if not dates:
                result[t] = None
                continue
            tp, tc = 0, 0
            for d in dates:
                chain  = etf.option_chain(d)
                tp    += chain.puts["volume"].sum()
                tc    += chain.calls["volume"].sum()
            result[t] = round(tp / tc, 3) if tc else None
        except Exception:
            result[t] = None
    return result

# ── Sidebar controls ──────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Settings")
    load_pc = st.checkbox(
        "Load Put/Call Ratios",
        value=False,
        help="Fetches options data for all ETFs — may take 2–3 minutes.",
    )
    sectors_selected = st.multiselect(
        "Filter Sectors",
        options=list(ETF_UNIVERSE.keys()),
        default=list(ETF_UNIVERSE.keys()),
    )
    pc_filter = st.selectbox(
        "Sentiment Filter (P/C)",
        ["All", "Bullish (<0.70)", "Neutral (0.70–0.85)", "Bearish (>0.85)"],
    )
    st.divider()
    st.markdown("**Legend — 52W Range %**")
    st.markdown("🟢 ≥ 60% — Strong")
    st.markdown("🟡 35–60% — Mid")
    st.markdown("🔴 < 35% — Weak")
    if load_pc:
        st.divider()
        st.markdown("**Legend — Put/Call**")
        st.markdown("🟢 < 0.70 — Bullish")
        st.markdown("🟡 0.70–0.85 — Neutral")
        st.markdown("🔴 > 0.85 — Bearish")

st.divider()

# ── Load data ─────────────────────────────────────────────────────────────────
with st.spinner("Fetching price & 52-week data…"):
    price_df = fetch_price_data(ALL_TICKERS)

if load_pc:
    with st.spinner("Fetching put/call ratios… (this takes a couple of minutes)"):
        pc_data = fetch_put_call(ALL_TICKERS)
    price_df["P/C Ratio"] = price_df["Ticker"].map(pc_data)
else:
    price_df["P/C Ratio"] = None

# Derived columns
price_df["Name"]           = price_df["Ticker"].map(TICKER_NAME)
price_df["% from 52W High"] = (
    (price_df["Price"] - price_df["52W High"]) / price_df["52W High"] * 100
).round(2)
price_df["% from 52W Low"]  = (
    (price_df["Price"] - price_df["52W Low"]) / price_df["52W Low"] * 100
).round(2)
price_df["52W Range %"] = (
    (price_df["Price"] - price_df["52W Low"]) /
    (price_df["52W High"] - price_df["52W Low"]) * 100
).round(1)

def sentiment(r):
    if r is None or pd.isna(r): return "–"
    if r < 0.70:  return "🟢 Bullish"
    if r <= 0.85: return "🟡 Neutral"
    return "🔴 Bearish"

price_df["Sentiment"] = price_df["P/C Ratio"].apply(sentiment)

# ── Summary metrics ───────────────────────────────────────────────────────────
valid     = price_df.dropna(subset=["Price"])
near_high = (valid["% from 52W High"] >= -5).sum()
near_low  = (valid["% from 52W Low"]  <= 10).sum()

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("ETFs Tracked", len(valid))
col2.metric("Sectors", len(sectors_selected))
col3.metric("Near 52W High (≤5% away)", int(near_high))
col4.metric("Near 52W Low (≤10% above)", int(near_low))
if load_pc:
    bull_n = (price_df["P/C Ratio"] < 0.70).sum()
    bear_n = (price_df["P/C Ratio"] > 0.85).sum()
    col5.metric("Bullish / Bearish (P/C)", f"{int(bull_n)} / {int(bear_n)}")
else:
    col5.metric("Put/Call Ratios", "Enable in sidebar ↖")

st.divider()

# ── 52-Week Range chart ────────────────────────────────────────────────────────
st.subheader("📈 52-Week Range Position — All ETFs")
range_df = valid.dropna(subset=["52W Range %"]).sort_values("52W Range %", ascending=True)

fig_h = max(5, len(range_df) * 0.26)
fig, ax = plt.subplots(figsize=(13, fig_h))
colors_r = ["green" if v >= 60 else "gold" if v >= 35 else "tomato" for v in range_df["52W Range %"]]
bars = ax.barh(range_df["Ticker"], range_df["52W Range %"], color=colors_r, edgecolor="none", height=0.7)
ax.axvline(x=50, color="black", linestyle="--", linewidth=0.8)
ax.set_xlabel("Position in 52-Week Range (%)", fontsize=10)
ax.set_title("ETF Position in 52-Week Range  (100 = at 52W High · 0 = at 52W Low)", fontsize=11)
ax.set_xlim(0, 120)
ax.tick_params(axis="y", labelsize=8)
for bar, val in zip(bars, range_df["52W Range %"]):
    ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
            f"{val:.0f}%", va="center", fontsize=7.5)
green_p  = mpatches.Patch(color="green",  label="Strong (≥60%)")
yellow_p = mpatches.Patch(color="gold",   label="Mid (35–60%)")
red_p    = mpatches.Patch(color="tomato", label="Weak (<35%)")
ax.legend(handles=[green_p, yellow_p, red_p], loc="lower right", fontsize=9)
fig.tight_layout()
st.pyplot(fig)

st.divider()

# ── Sector-by-sector tables ───────────────────────────────────────────────────
st.subheader("📋 ETF Data by Sector")

DISPLAY_COLS = ["Ticker", "Name", "Price", "52W Low", "52W High", "% from 52W High", "52W Range %"]
if load_pc:
    DISPLAY_COLS += ["P/C Ratio", "Sentiment"]

def style_row(row):
    styles = [""] * len(row)
    idx = list(row.index)

    # 52W Range % colouring
    if "52W Range %" in idx:
        v = row["52W Range %"]
        if pd.notna(v):
            if v >= 60:   styles[idx.index("52W Range %")] = "background-color:#d4f0d4"
            elif v >= 35: styles[idx.index("52W Range %")] = "background-color:#fff9cc"
            else:         styles[idx.index("52W Range %")] = "background-color:#fde0e0"

    # % from 52W High colouring
    if "% from 52W High" in idx:
        v = row["% from 52W High"]
        if pd.notna(v):
            if v >= -5:    styles[idx.index("% from 52W High")] = "color:#1a6e1a;font-weight:600"
            elif v >= -15: styles[idx.index("% from 52W High")] = "color:#7a5500"
            else:          styles[idx.index("% from 52W High")] = "color:#8b1a1a"

    # Sentiment colouring
    if "Sentiment" in idx:
        s = row["Sentiment"]
        if "Bullish" in str(s):   styles[idx.index("Sentiment")] = "color:#1a6e1a;font-weight:600"
        elif "Neutral" in str(s): styles[idx.index("Sentiment")] = "color:#7a5500;font-weight:600"
        elif "Bearish" in str(s): styles[idx.index("Sentiment")] = "color:#8b1a1a;font-weight:600"

    return styles

for sector in sectors_selected:
    tickers_in_sector = [t for t, _ in ETF_UNIVERSE[sector]]
    sector_df = price_df[price_df["Ticker"].isin(tickers_in_sector)].copy()

    # Apply P/C sentiment filter
    if pc_filter != "All" and load_pc:
        if "Bullish" in pc_filter:
            sector_df = sector_df[sector_df["P/C Ratio"] < 0.70]
        elif "Neutral" in pc_filter:
            sector_df = sector_df[(sector_df["P/C Ratio"] >= 0.70) & (sector_df["P/C Ratio"] <= 0.85)]
        elif "Bearish" in pc_filter:
            sector_df = sector_df[sector_df["P/C Ratio"] > 0.85]

    if sector_df.empty:
        continue

    with st.expander(f"**{sector}**  —  {len(sector_df)} ETF(s)", expanded=True):
        display = sector_df[DISPLAY_COLS].reset_index(drop=True)
        styled  = display.style.apply(style_row, axis=1)
        st.dataframe(styled, use_container_width=True, hide_index=True)

st.divider()
st.caption("Data via Yahoo Finance · Prices cached 15 min · Put/Call cached 1 hr · Built with Streamlit")
