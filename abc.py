# fno_news_app_fixed.py
"""
Fixed Streamlit app: F&O Stock News Tracker using GNews (offline, educational).
Save as fno_news_app_fixed.py and run:
    pip install -r requirements.txt
    streamlit run fno_news_app_fixed.py
"""

import streamlit as st
from gnews import GNews
import pandas as pd
from datetime import datetime, timedelta
from dateutil import parser as date_parser

st.set_page_config(page_title="F&O Stock News Tracker (Fixed)", layout="wide", page_icon="📰")

st.title("📰 F&O Stock News Tracker (Fixed)")
st.markdown("Fetch Google News headlines for NSE F&O stocks (via `gnews`). This app filters news by chosen time window.")

# -------------------------
# Sidebar: Filters
# -------------------------
st.sidebar.header("Filters")

range_choice = st.sidebar.selectbox(
    "Select Time Range",
    ["1 Week", "1 Month", "3 Months", "6 Months"]
)
days_map = {"1 Week": 7, "1 Month": 30, "3 Months": 90, "6 Months": 180}
days = days_map[range_choice]
cutoff_dt = datetime.now() - timedelta(days=days)

# Basic F&O stocks list (expand as needed)
fno_stocks = sorted([
    "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "HDFC", "ITC",
    "KOTAKBANK", "LT", "SUNPHARMA", "WIPRO", "TECHM", "TATAMOTORS", "HCLTECH", "MARUTI",
    "BAJFINANCE", "ADANIENT", "ADANIPORTS", "ONGC", "POWERGRID", "COALINDIA", "NTPC",
    "BHARTIARTL", "TITAN", "ULTRACEMCO", "NESTLEIND", "HEROMOTOCO", "JSWSTEEL", "GRASIM",
    "EICHERMOT", "BPCL", "IOC", "INDUSINDBK", "BRITANNIA", "CIPLA", "DRREDDY", "HINDALCO"
])

selected_stocks = st.sidebar.multiselect(
    "Select Stocks (one or more)",
    fno_stocks,
    default=["RELIANCE"]
)

max_results = st.sidebar.number_input("Max results per stock (gnews)", min_value=5, max_value=100, value=20, step=5)

st.sidebar.markdown(f"Showing articles posted since **{cutoff_dt.strftime('%Y-%m-%d')}** (approx).")

# -------------------------
# GNews initialization
# -------------------------
google_news = GNews(language='en', country='IN', max_results=int(max_results))

# -------------------------
# Helper functions
# -------------------------
def safe_parse_date(date_str):
    """
    Try to parse a date string using dateutil.parser.
    Return datetime object on success, else None.
    """
    if not date_str or not isinstance(date_str, str):
        return None
    try:
        dt = date_parser.parse(date_str, fuzzy=True)
        # If parsed date has no tzinfo, treat as local time
        return dt
    except Exception:
        return None

def normalize_item(item, stock):
    """
    Extract fields from raw gnews item safely.
    Returns dict with Title, Publisher, Published Date (str), Published Datetime (dt or None), URL, Stock.
    """
    title = item.get('title') or item.get('title', '')
    publisher = ''
    # some versions return publisher as dict, some as string
    pub = item.get('publisher') or item.get('source')
    if isinstance(pub, dict):
        publisher = pub.get('title') or pub.get('name') or ''
    elif isinstance(pub, str):
        publisher = pub
    # published date field name may vary
    pub_date_raw = item.get('published date') or item.get('published') or item.get('publishedAt') or item.get('time')
    parsed_dt = safe_parse_date(pub_date_raw) if pub_date_raw else None
    # if gnews returns 'published date' as dict sometimes, handle
    if isinstance(pub_date_raw, dict):
        # try common keys
        for k in ('date', 'publishedAt', 'utc'):
            if k in pub_date_raw:
                parsed_dt = safe_parse_date(pub_date_raw.get(k))
                break

    url = item.get('url') or item.get('link') or ''
    return {
        "Stock": stock,
        "Title": title,
        "Publisher": publisher,
        "Published Date (raw)": pub_date_raw if pub_date_raw is not None else "",
        "Published Datetime": parsed_dt,
        "URL": url
    }

# -------------------------
# Fetch & Display logic
# -------------------------
if st.button("🚀 Fetch News"):
    if not selected_stocks:
        st.warning("Please select at least one stock from the sidebar.")
    else:
        all_items = []
        progress_bar = st.progress(0)
        total = len(selected_stocks)
        i = 0
        for stock in selected_stocks:
            i += 1
            progress_bar.progress(int(i/total*100))
            st.write(f"Fetching for **{stock}** ...")
            try:
                raw_news = google_news.get_news(stock)
            except Exception as e:
                st.error(f"Error fetching news for {stock}: {e}")
                raw_news = []
            if not raw_news:
                st.info(f"No raw results from GNews for {stock}.")
            for item in raw_news:
                normalized = normalize_item(item, stock)
                # Filter by cutoff if parsed datetime available
                dt = normalized["Published Datetime"]
                if dt is None:
                    # If we can't parse date, include the article but mark date unknown
                    all_items.append(normalized)
                else:
                    if dt >= cutoff_dt:
                        all_items.append(normalized)
            # small delay not necessary; omitted

        progress_bar.empty()

        if not all_items:
            st.warning("No articles found in the selected time window for chosen stocks.")
        else:
            # build DataFrame
            df = pd.DataFrame(all_items)
            # Convert Published Datetime to ISO string for display/sorting
            df['Published ISO'] = df['Published Datetime'].apply(lambda x: x.isoformat() if pd.notnull(x) else "")
            # Sort newest first when possible
            try:
                df_sorted = df.sort_values(by=['Published Datetime'], ascending=False, na_position='last')
            except Exception:
                df_sorted = df

            st.success(f"Found {len(df_sorted)} matching articles (filtered).")
            # show selected columns only
            display_df = df_sorted[["Stock", "Title", "Publisher", "Published ISO", "URL", "Published Date (raw)"]]
            display_df = display_df.rename(columns={"Published ISO": "Published (parsed)"})
            st.dataframe(display_df, use_container_width=True)

            # Download button
            csv = display_df.to_csv(index=False).encode('utf-8')
            st.download_button("⬇️ Download CSV", data=csv, file_name="fno_news_fixed.csv", mime="text/csv")

st.markdown("---")
st.caption("Notes: This tool uses the gnews library (an unofficial Google News scraper). Parsing of 'published date' is heuristic; not all results include reliable timestamps.")
