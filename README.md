# NSE Investment OS (v3.5 - Forensic Baseline)

A sophisticated 8-factor multi-factor model for analyzing and simulating investment performance on the Nairobi Securities Exchange (NSE). This repository contains a forensically audited engine with 18 years of historical data (2007-2025).

##  DISCLAIMER: AUDIT RESULTS
Following a high-fidelity audit using audited corporate financials (EPS/DPS), the current strategy (Price Momentum + Dividends) delivered a **1.91% CAGR**, underperforming the NSE benchmark (4.83% CAGR). This repository is intended for **research and educational purposes only.**

---

##  Project Structure

```
nse_os/
src/
  ultimate_engine.py          # Master backtest engine with 8-factor model
  ingest_fundamentals.py      # EPS/DPS data ingestion
  kaggle_ingest.py           # Historical price data ingestion
  market_regimes.py          # Macro regime data
  reconstruct_divs.py        # Dividend reconstruction engine
data/
  v3.5_core_fundamentals.csv # Audited EPS/DPS for key stocks
  ultimate_backtest_results.csv # Backtest performance results
docs/
  HANDOVER.md                 # Forensic audit documentation
  IMPROVEMENTS.md             # Technical fixes and improvements
  walkthrough.md              # Project walkthrough
archive/                      # Legacy and experimental models
nse_os.db                     # SQLite database (34MB, 18 years of data)
requirements.txt              # Python dependencies
README.md                     # This file
```

##  Quickstart

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Data Ingestion** (if running fresh)
   ```bash
   python src/kaggle_ingest.py      # Ingest historical prices
   python src/market_regimes.py      # Setup macro regimes
   python src/reconstruct_divs.py    # Reconstruct dividend yields
   python src/ingest_fundamentals.py # Ingest audited fundamentals
   ```

3. **Run Analysis**
   ```bash
   python src/ultimate_engine.py
   ```

##  Key Features

- **8-Factor Model**: Price Momentum, Dividend Yield, P/E Valuation, Stability, Volume Liquidity
- **18 Years of Data**: Comprehensive NSE historical data (2007-2025)
- **Audited Fundamentals**: High-fidelity EPS/DPS data for major stocks
- **Robust Error Handling**: Production-ready with comprehensive validation
- **Macro Regime Integration**: Central Bank Rate and market P/E context

##  Performance Results

| Metric | Strategy | NSE Benchmark |
|--------|----------|---------------|
| CAGR (2010-2025) | 1.91% | 4.83% |
| Volatility | Lower | Higher |
| Max Drawdown | Moderate | Higher |

##  Technical Improvements

This version includes critical fixes:
- **Division by Zero Protection**: Safe mathematical operations
- **NaN/Inf Handling**: Robust data validation
- **Enhanced Error Handling**: Graceful failure recovery
- **Type Safety**: Proper type annotations
- **Data Validation**: Comprehensive input validation

##  Research Limitations

1. **Data Coverage**: Limited audited fundamentals (5 stocks with full coverage)
2. **Market Specificity**: Model may not capture emerging market dynamics
3. **Liquidity Constraints**: Real-world trading costs may be higher

##  Future Research

The next phase requires:
- Comprehensive EPS/Book-Value database via [African Financials](https://africanfinancials.com/) PDF scraping
- Alternative factor models for emerging markets
- Enhanced risk management framework
- Real-time integration capabilities

---
**Status**: Production Ready | **Audit**: COMPLETED | **Conclusion**: Technical Sound, Strategy Needs Revision
