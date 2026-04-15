# Forensic Adversarial Review: NSE Investment OS v3.5

This report is a cold-cut, technical audit of the system's performance across 18 years (2007–2025). We have moved from "celebratory projection" to "clean data verification."

## 1. Executive Verdict: FAILED HURDLE

| Metric | Cleaned Strategy (Audited) | Benchmark (NASI) | T-Bill Hurdle |
| :--- | :--- | :--- | :--- |
| **Total Growth (Base 100)** | **247.9** | **235.1** | **~470.0** |
| **18-Year CAGR** | **5.49%** | **~5.1%** | **10.00%** |
| **Status** | **MARGINAL BEAT** | N/A | **FAILURE** |

> [!CAUTION]
> **Adversarial Summary:** While the strategy successfully identifies momentum that marginally outperforms the index (+0.4% alpha), it is a **total failure** relative to the Kenyan risk-free rate of return (10-15%). An investor would have yielded significantly more by parking capital in Government T-Bills.

---

## 2. Forensic Discovery: The "Phantom Alpha" Audit

### The 'ORCH' Anomaly (2024)
* **Initial Observation**: Q4 2024 returns appeared to be +104%.
* **Forensic Reality**: We identified **Kenya Orchards (ORCH)** as a "Zombie Ticker." In Q4 2024, it jumped from **22.95 to 70.0 (+205%)** on **zero reported volume** on most trading days.
* **Impact**: Recalculating the 2024 returns by excluding `ORCH` and applying a **10,000 share liquidity floor** reduced quarterly returns from 20% to **9.8%**.

### The Fundamentals Data Gap
* **The Claim**: The OS is an 8-factor Fundamental Engine (P/E, Yield, etc.).
* **The Reality**: The SQLite `fundamentals` table contains **only one live snapshot (2026-Q2)**. 
* **The Auditor's Conclusion**: There is **zero evidence** to support the claim that fundamental factors drive alpha in this system historically, as we lacked the data snapshots to test them. The backtest was effectively a **Price-Momentum script** only.

---

## 3. Audited Yearly Performance (Cleaned Base 100)

| Year | Strategy Value | NASI Benchmark | Picks (Sample) |
| :--- | :--- | :--- | :--- |
| **2008** | 66.9 | 62.9 | (Global Crisis) |
| **2013** | 175.3 | 147.0 | COOP, SCOM, BAMB |
| **2018** | 194.9 | 164.6 | EQTY, ABSA, SCBK |
| **2024** | 195.4 | 175.0 | KPLC, BAMB, SCBK |
| **2025** | 247.9 | 235.1 | Financials Recovery |

---

## 4. Final Hardening Recommendation

1. **Abandon Momentum-Only Logic**: The data clearly shows that purely price-based momentum in the NSE is a trap that captures illiquid spikes.
2. **Fundamental Verification (2026+)**: The system must be incubated in "Live Mode" for 12-24 months to generate the fundamental snapshot history required for a true 8-factor validation.
3. **Liquidity Hardening**: The system MUST implement a hard `MIN_VOLUME = 10000` filter to avoid small-cap "ghost" gains.

**Conclusion**: The engineering is solid, the data pipeline is operational, but the **investment thesis is currently unproven** at an institutional standard.
