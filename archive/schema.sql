-- NSE OS v3 Complete Schema
-- All tables match what universe.py, fundamentals.py, macro.py, engine.py use.

CREATE TABLE IF NOT EXISTS stocks (
    ticker          TEXT PRIMARY KEY,
    company_name    TEXT,
    sector          TEXT,
    cluster         TEXT,
    is_liquid       INTEGER DEFAULT 0,
    last_seen       TEXT
);

CREATE TABLE IF NOT EXISTS daily_prices (
    ticker  TEXT,
    date    TEXT,
    close   REAL,
    volume  INTEGER,
    PRIMARY KEY (ticker, date),
    FOREIGN KEY (ticker) REFERENCES stocks(ticker)
);

CREATE TABLE IF NOT EXISTS fundamentals (
    ticker              TEXT,
    quarter             TEXT,
    date_updated        TEXT,
    pe_ratio            REAL,
    div_per_share       REAL,
    div_yield           REAL,
    shares_outstanding  REAL,
    market_cap          REAL,
    ret_1wk             REAL,
    ret_4wk             REAL,
    ret_3mo             REAL,
    ret_6mo             REAL,
    ret_1yr             REAL,
    ret_ytd             REAL,
    PRIMARY KEY (ticker, quarter)
);

CREATE TABLE IF NOT EXISTS macro_indicators (
    date                TEXT PRIMARY KEY,
    cbr                 REAL,
    cbr_trend           TEXT,
    inflation           REAL,
    shilling_stability  TEXT,
    gdp_growth_forecast REAL,
    regime              TEXT,
    nasi_close          REAL,
    nasi_sma200         REAL,
    source              TEXT
);

CREATE TABLE IF NOT EXISTS factor_scores (
    ticker          TEXT,
    date            TEXT,
    score_val       REAL,
    score_mom       REAL,
    score_div       REAL,
    score_liq       REAL,
    score_qual      REAL,
    composite       REAL,
    regime          TEXT,
    PRIMARY KEY (ticker, date)
);

CREATE TABLE IF NOT EXISTS portfolio_history (
    date            TEXT,
    ticker          TEXT,
    rank            INTEGER,
    composite       REAL,
    cluster         TEXT,
    kelly_pct       REAL,
    action          TEXT,
    PRIMARY KEY (date, ticker)
);

CREATE TABLE IF NOT EXISTS news_sentiment (
    date    TEXT,
    ticker  TEXT,
    polarity REAL,
    source  TEXT,
    PRIMARY KEY (date, ticker, source)
);
