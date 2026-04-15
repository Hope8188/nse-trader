"""
universe.py - Full NSE Universe Ingestion
Data source: afx.kwayisi.org/nse/

The site uses malformed HTML (unclosed <td> tags) so BeautifulSoup DOM traversal
is unreliable. We parse the raw HTML with regex directly instead.

Confirmed row pattern from live HTML:
  <tr><td><a href=https://afx.kwayisi.org/nse/eqty.html title="NAME">TICKER</a>
      <td><a href=...>NAME</a><td>438,029<td>75.25<td class=hi>+1.25
"""

import sqlite3
import requests
import re
import html
from datetime import date

BASE_URL = "https://afx.kwayisi.org/nse/"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0"}
DB_FILE = "nse_os.db"
MIN_VOLUME = 1000

SECTOR_MAP = {
    "ABSA": "Banking",  "KCB": "Banking",  "EQTY": "Banking",  "COOP": "Banking",
    "DTK": "Banking",   "NCBA": "Banking",  "IMH": "Banking",   "HFCK": "Banking",
    "SBIC": "Banking",  "SCBK": "Banking",
    "BRIT": "Insurance","CIC": "Insurance", "KNRE": "Insurance","JUB": "Insurance",
    "SLAM": "Insurance","LBTY": "Insurance",
    "SCOM": "Telecom",
    "KEGN": "Energy",   "KPLC": "Energy",   "KPC": "Energy",    "TOTL": "Energy",
    "EABL": "Consumer", "BAT": "Consumer",   "UNGA": "Consumer", "UCHM": "Consumer",
    "CARB": "Consumer",
    "BAMB": "Industrial","ARM": "Industrial","CABL": "Industrial",
    "PORT": "Industrial","TCL": "Industrial",
    "NMG": "Media",     "SGL": "Media",
    "KUKZ": "Agriculture","SASN": "Agriculture","KAPC": "Agriculture",
    "WTK": "Agriculture","LIMT": "Agriculture","EGAD": "Agriculture",
    "NSE": "Financial Services","CTUM": "Financial Services",
    "KQ": "Transport",  "SCAN": "Advertising",
    "GLD": "ETF",       "SMWF": "ETF",
    "LAPR": "REIT",     "ALP": "REIT",
}
CLUSTER_MAP = {
    "Banking":"Financials","Insurance":"Financials","Energy":"Energy",
    "Telecom":"Technology","Consumer":"Consumer","Industrial":"Industrial",
    "Agriculture":"Agriculture","Transport":"Transport",
    "Financial Services":"Financials","ETF":"ETF","REIT":"REIT",
    "Media":"Media","Advertising":"Media","Other":"Other",
}

# Matches one full stock row in the raw HTML
ROW_RE = re.compile(
    r'href=(https://afx\.kwayisi\.org/nse/([a-z0-9\-]+)\.html)'
    r'[^>]*title="([^"]+)"[^>]*>(\2|[A-Z0-9\-]+)</a>'   # ticker link
    r'.*?'                                                 # name cell (skip, we have title)
    r'<td>([\d,]+)'                                        # volume
    r'<td>([\d.]+)'                                        # price
    r'<td[^>]*>([-+][\d.]+)',                              # change
    re.IGNORECASE,
)


def _parse_num(s):
    try:
        return float(s.replace(",", ""))
    except Exception:
        return None


def classify(ticker):
    t = ticker.upper()
    sector = SECTOR_MAP.get(t, "Other")
    return sector, CLUSTER_MAP.get(sector, "Other")


def scrape_universe():
    print("[*] Fetching live NSE universe...")
    try:
        resp = requests.get(BASE_URL, headers=HEADERS, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        print(f"[!] Fetch failed: {e}")
        return []

    html = resp.text
    stocks, seen = [], set()

    for m in ROW_RE.finditer(html):
        page_url = m.group(1)
        slug     = m.group(2).upper()   # lowercase slug -> uppercase ticker
        name     = html.unescape(m.group(3))
        ticker   = slug                 # ticker == slug uppercased
        volume   = _parse_num(m.group(5))
        price    = _parse_num(m.group(6))

        if ticker in seen:
            continue
        # Skip preference shares (contain hyphen) and known non-equity instruments
        if "-" in ticker or ticker in ("SMWF", "GLD", "LAPR", "ALP"):
            continue
        seen.add(ticker)

        stocks.append({
            "ticker":   ticker,
            "name":     name,
            "volume":   volume,
            "price":    price,
            "page_url": page_url,
        })

    print(f"[+] Parsed {len(stocks)} stocks from live NSE feed.")
    return stocks


def ingest_universe(conn):
    stocks = scrape_universe()
    if not stocks:
        print("[!] No stocks returned.")
        return

    today = date.today().isoformat()
    cur = conn.cursor()

    # Ensure page_url column exists (safe upgrade)
    cur.execute("PRAGMA table_info(stocks)")
    if "page_url" not in {r[1] for r in cur.fetchall()}:
        cur.execute("ALTER TABLE stocks ADD COLUMN page_url TEXT")

    for s in stocks:
        vol, price = s["volume"] or 0, s["price"]
        sector, cluster = classify(s["ticker"])
        is_liquid = int(vol >= MIN_VOLUME and price and price > 0)

        cur.execute("""
            INSERT OR REPLACE INTO stocks
            (ticker, company_name, sector, cluster, is_liquid, last_seen, page_url)
            VALUES (?,?,?,?,?,?,?)
        """, (s["ticker"], s["name"], sector, cluster, is_liquid, today, s["page_url"]))

        if price and price > 0:
            cur.execute("""
                INSERT OR REPLACE INTO daily_prices (ticker, date, close, volume)
                VALUES (?,?,?,?)
            """, (s["ticker"], today, price, int(vol)))

    conn.commit()
    liquid = sum(1 for s in stocks if (s["volume"] or 0) >= MIN_VOLUME and s["price"])
    print(f"[+] Ingested {len(stocks)} stocks | {liquid} pass liquidity filter (vol >= {MIN_VOLUME}).")


if __name__ == "__main__":
    conn = sqlite3.connect(DB_FILE)
    ingest_universe(conn)
    conn.close()
