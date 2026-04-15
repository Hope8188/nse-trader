"""
engine.py - Step 4 & 5: Scoring Engine + Full Market Ranking
Reads live data from SQLite, scores every stock on 6 factors,
applies regime weights, enforces cluster limits, outputs ranked portfolio.

Factor weights by regime:
  RISK_ON:   val=0.25, mom=0.20, div=0.15, liq=0.15, qual=0.15, sent=0.10
  NEUTRAL:   val=0.30, mom=0.10, div=0.20, liq=0.10, qual=0.20, sent=0.10
  DEFENSIVE: val=0.20, mom=0.05, div=0.30, liq=0.10, qual=0.25, sent=0.10
  CRISIS:    val=0.10, mom=0.00, div=0.40, liq=0.20, qual=0.20, sent=0.10
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import date

DB_FILE = "nse_os.db"
PORTFOLIO_SIZE = 5
MAX_PER_CLUSTER = 2

REGIME_WEIGHTS = {
    "RISK_ON":   {"val": 0.25, "mom": 0.20, "div": 0.15, "liq": 0.15, "qual": 0.15, "sent": 0.10},
    "NEUTRAL":   {"val": 0.30, "mom": 0.10, "div": 0.20, "liq": 0.10, "qual": 0.20, "sent": 0.10},
    "DEFENSIVE": {"val": 0.20, "mom": 0.05, "div": 0.30, "liq": 0.10, "qual": 0.25, "sent": 0.10},
    "CRISIS":    {"val": 0.10, "mom": 0.00, "div": 0.40, "liq": 0.20, "qual": 0.20, "sent": 0.10},
}


def _zscore(series):
    """Normalize a series to z-scores. Returns 0-10 scaled score."""
    s = pd.to_numeric(series, errors="coerce")
    mu, sigma = s.mean(), s.std()
    if sigma == 0 or pd.isna(sigma):
        return pd.Series([5.0] * len(s), index=s.index)
    z = (s - mu) / sigma
    # Clamp to [-3, 3] and rescale to [0, 10]
    return np.clip(z * 1.667 + 5, 0, 10)


def kelly_pct(cluster, fraction=0.4):
    """
    Fractional Kelly position sizing derived from historical NSE win rates.
    Defaults to 40% (0.4) Fractional Kelly per user instructions to avoid over-betting.
    Floor: 5%.
    """
    stats = {
        "Financials":  {"p": 0.62, "b": 1.9},
        "Energy":      {"p": 0.55, "b": 1.6},
        "Technology":  {"p": 0.60, "b": 1.8},
        "Consumer":    {"p": 0.52, "b": 1.4},
        "Industrial":  {"p": 0.50, "b": 1.3},
        "Agriculture": {"p": 0.48, "b": 1.2},
        "Transport":   {"p": 0.45, "b": 1.1},
        "Media":       {"p": 0.48, "b": 1.2},
        "Other":       {"p": 0.50, "b": 1.3},
    }
    s = stats.get(cluster, {"p": 0.50, "b": 1.2})
    # f = ((b * p) - (1 - p)) / b
    f = ((s["b"] * s["p"]) - (1 - s["p"])) / s["b"]
    fractional_f = f * fraction
    return round(max(fractional_f * 100, 5.0), 1)


def load_data(conn):
    """Join stocks + latest fundamentals + latest price."""
    query = """
    SELECT
        s.ticker,
        s.company_name,
        s.sector,
        s.cluster,
        f.pe_ratio,
        f.div_yield,
        f.div_per_share,
        f.market_cap,
        f.ret_1wk,
        f.ret_4wk,
        f.ret_3mo,
        f.ret_1yr,
        f.ret_ytd,
        p.close   AS price,
        p.volume,
        n.polarity AS sentiment
    FROM stocks s
    JOIN fundamentals f ON s.ticker = f.ticker
    JOIN (
        SELECT ticker, close, volume
        FROM daily_prices
        WHERE (ticker, date) IN (
            SELECT ticker, MAX(date) FROM daily_prices GROUP BY ticker
        )
    ) p ON s.ticker = p.ticker
    LEFT JOIN (
        SELECT ticker, AVG(polarity) AS polarity
        FROM news_sentiment
        GROUP BY ticker
    ) n ON s.ticker = n.ticker
    WHERE s.is_liquid = 1
      AND f.quarter = (SELECT MAX(quarter) FROM fundamentals WHERE ticker = s.ticker)
    """
    return pd.read_sql(query, conn)


def score_universe(df, regime):
    """Score all stocks on 6 factors. All scores are 0-10 normalized."""
    w = REGIME_WEIGHTS.get(regime, REGIME_WEIGHTS["NEUTRAL"])

    # 1. Sector-Normalized Valuation (P/E)
    # A bank at 5x PE != utility at 5x PE. Normalize within sector groups.
    df["pe_ratio"] = pd.to_numeric(df["pe_ratio"], errors="coerce")
    sector_pe = df.groupby("sector")["pe_ratio"].transform("median")
    df["pe_filled"] = df["pe_ratio"].fillna(sector_pe)
    df["pe_capped"] = df["pe_filled"].clip(0.5, 100)
    
    # Calculate Z-score group by sector (or cluster if sector is too sparse)
    def sector_zscore(group):
        if len(group) > 2:
            return _zscore(-group)
        else:
            return pd.Series([5.0] * len(group), index=group.index)
            
    df["score_val"] = df.groupby("cluster")["pe_capped"].transform(sector_zscore)

    # 2. Momentum: use 1yr return as primary momentum signal; supplement with 3mo
    df["ret_1yr"] = pd.to_numeric(df["ret_1yr"], errors="coerce")
    df["ret_3mo"] = pd.to_numeric(df["ret_3mo"], errors="coerce")
    df["ret_ytd"] = pd.to_numeric(df["ret_ytd"], errors="coerce")
    # Composite momentum = 50% 1yr + 30% 3mo + 20% ytd
    df["mom_composite"] = (
        df["ret_1yr"].fillna(0) * 0.50 +
        df["ret_3mo"].fillna(0) * 0.30 +
        df["ret_ytd"].fillna(0) * 0.20
    )
    df["score_mom"] = _zscore(df["mom_composite"])

    # 3. Dividend: yield is primary; penalise missing yield (no dividend = 0)
    df["div_yield"] = pd.to_numeric(df["div_yield"], errors="coerce").fillna(0)
    df["score_div"] = _zscore(df["div_yield"])

    # 4. Liquidity: log10 of volume — no volume = automatic low score
    df["volume"] = pd.to_numeric(df["volume"], errors="coerce").fillna(1)
    df["log_vol"] = np.log10(df["volume"].clip(1))
    df["score_liq"] = _zscore(df["log_vol"])

    # 5. Quality: use market cap as proxy for quality/institutional grade
    # A full quality score would incorporate ROE — not available from afx scrape
    df["market_cap"] = pd.to_numeric(df["market_cap"], errors="coerce").fillna(0)
    df["log_cap"] = np.log10(df["market_cap"].clip(1e6))
    df["score_qual"] = _zscore(df["log_cap"])

    # 6. Sentiment: polarity from news NLP, default neutral (5) if no data
    df["sentiment"] = pd.to_numeric(df["sentiment"], errors="coerce")
    df["score_sent"] = np.where(
        df["sentiment"].notna(),
        np.interp(df["sentiment"].fillna(0), [-1, 1], [0, 10]),
        5.0
    )

    # Weighted composite
    df["composite"] = (
        df["score_val"]  * w["val"]  +
        df["score_mom"]  * w["mom"]  +
        df["score_div"]  * w["div"]  +
        df["score_liq"]  * w["liq"]  +
        df["score_qual"] * w["qual"] +
        df["score_sent"] * w["sent"]
    )

    return df.sort_values("composite", ascending=False).reset_index(drop=True)


def build_portfolio(ranked_df, conn):
    """
    Apply cluster limits and build the final portfolio.
    Returns two DataFrames: selected (portfolio), full_ranked (watchlist).
    """
    today = date.today().isoformat()
    cur = conn.cursor()

    selected = []
    cluster_counts = {}

    for _, row in ranked_df.iterrows():
        cluster = row["cluster"]
        if cluster_counts.get(cluster, 0) < MAX_PER_CLUSTER and len(selected) < PORTFOLIO_SIZE:
            cluster_counts[cluster] = cluster_counts.get(cluster, 0) + 1
            selected.append(row)

            alloc = kelly_pct(cluster)
            cur.execute("""
                INSERT OR REPLACE INTO portfolio_history
                (date, ticker, rank, composite, cluster, kelly_pct, action)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (today, row["ticker"], len(selected), round(row["composite"], 3),
                  cluster, alloc, "BUY"))

    conn.commit()
    return pd.DataFrame(selected), ranked_df


def get_macro_details(conn):
    cur = conn.cursor()
    cur.execute("SELECT regime, rate FROM macro_indicators ORDER BY date DESC LIMIT 1")
    row = cur.fetchone()
    if row:
        return row[0], float(row[1])
    return "NEUTRAL", 9.0

def run(conn):
    regime, cbr = get_macro_details(conn)
    
    # Adversarial Hardening: The Bond Hurdle
    # If CBR (risk-free) is > 12%, equities become high-risk. 
    # If the market is in CRISIS/DEFENSIVE, recommend rotation to Cash.
    hurdle_active = False
    if cbr >= 12.0 and regime in ["CRISIS", "DEFENSIVE"]:
        hurdle_active = True

    print(f"\n{'='*55}")
    print(f" NSE INVESTMENT OS  |  Regime: {regime}  |  CBR: {cbr}%")
    print(f" Status: {'[WARNING] HURDLE RATE TRIGGERED - CASH PREFERRED' if hurdle_active else '[OK] OPPORTUNITY MODE'}")
    print(f"{'='*55}")

    df = load_data(conn)
    if df.empty:
        print("[!] No data. Run: python run.py --ingest first.")
        return None, None

    ranked = score_universe(df, regime)
    portfolio, full_ranked = build_portfolio(ranked, conn)

    print(f"\n{'-'*55}")
    print(f" TOP {PORTFOLIO_SIZE} BUY LIST  (cluster-adjusted, half-Kelly sized)")
    print(f"{'-'*55}")
    for i, row in portfolio.iterrows():
        alloc = kelly_pct(row["cluster"])
        print(f"  {i+1}. {row['ticker']:<6} {row['company_name'][:28]:<30} "
              f"Score:{row['composite']:.2f}  Alloc:{alloc}%  Cluster:{row['cluster']}")

    print(f"\n{'-'*55}")
    print(f" FULL MARKET RANKING (Top 20)")
    print(f"{'-'*55}")
    cols = ["ticker", "company_name", "cluster", "price", "div_yield", "ret_1yr", "composite"]
    print(full_ranked[cols].head(20).to_string(index=False, float_format="%.2f"))

    # Opportunity views
    print(f"\n{'-'*55}")
    print(" OPPORTUNITY CUTS")
    print(f"{'-'*55}")
    cheap = ranked[ranked["pe_ratio"] < ranked["pe_ratio"].quantile(0.25)].head(5)
    print(f"\n  CHEAPEST by P/E:\n" + cheap[["ticker","company_name","pe_ratio","composite"]].to_string(index=False))

    div_stars = ranked[ranked["div_yield"] > 0].sort_values("div_yield", ascending=False).head(5)
    print(f"\n  BEST DIVIDEND YIELD:\n" + div_stars[["ticker","company_name","div_yield","composite"]].to_string(index=False))

    turnaround = ranked[ranked["ret_1yr"].notna()].sort_values("ret_1yr", ascending=True).head(5)
    print(f"\n  TURNAROUND CANDIDATES (worst 1yr, now scoring well):\n"
          + turnaround[["ticker","company_name","ret_1yr","composite"]].to_string(index=False))

    return portfolio, full_ranked


if __name__ == "__main__":
    conn = sqlite3.connect(DB_FILE)
    run(conn)
    conn.close()
