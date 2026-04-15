# NSE Investment OS: Forensic Handover Dossier (v3.5)

This document serves as the "Audited Memory" of the project for the next researcher or AI system. It summarizes the transition from a "Marketing Prototype" to a "Hardened Forensic Baseline."

---

## 1. Project High-Level Summary
*   **Original Objective**: To build an institutional-grade 8-factor investment OS for the Nairobi Securities Exchange (NSE).
*   **Initial Status**: The model reported high-alpha returns (~35% CAGR) based on "Momentum-only" and "Proxy-Value" simulations.
*   **Final Audited Status**: Following a deep forensic audit with high-fidelity corporate snapshots, the strategy delivered a **-0.66% CAGR** (2010–2025), significantly underperforming the Bond Hurdle (~12%).
*   **The Verdict**: The "8-Factor Price Momentum + Dividend" thesis is structurally invalid in the Kenyan market for this period due to high friction, liquidity traps, and capital depreciation exceeding yields.

---

## 2. Model Evolution (The Chain of Custody)

| Version | Narrative | Data Grounding | Key Finding |
| :--- | :--- | :--- | :--- |
| **v1.0** | Momentum Alpha | Price/Vol Only | High Alpha (Hallucination of Liquidity) |
| **v2.0** | Main OS (8-Factor) | Regime Proxies | Alpha persisted (Simulated Value layer) |
| **v3.4** | Cleaned Momentum | Hard Liquidity Floor | Alpha dropped to ~2% CAGR |
| **v3.5** | **Ultimate Audit** | **Audited EPS/DPS** | **Negative CAGR (-0.66%)** |

---

## 3. Data Integrity Mapping

| Component | Status | Source |
| :--- | :--- | :--- |
| **Prices** | **GOLD** | Mendeley/Kaggle daily historical CSVs. |
| **Liquidity** | **GOLD** | Real-time volume tracking with 10k share filter. |
| **Dividends** | **SILVER** | Audited for Top 10; Reconstructed from `adj_price` for the rest. |
| **Valuation (P/E)**| **BRONZE** | Audited for Top 10; **Proxy Regimes** for the rest. |

---

## 4. The "P/E Data Gap" (Work for the Next AI)
The single biggest limitation of this repository is the **absence of ticker-level historical Earnings Per Share (EPS)** for smaller stocks prior to 2024. 

**Recommendation for the next AI:**
Target the [African Financials](https://africanfinancials.com/company/ke-nse/) annual report archive (PDFs). Build a specialized OCR parser to extract the "Summary Financials" table for every year from 2007–2010. Without this, the "Value" factor in the 8-factor model remains a synthetic estimate.

---

## 5. Repository Structure (Cleaned)
*   `ultimate_engine.py`: The master simulation engine.
*   `v3.5_core_fundamentals.csv`: The 15-year audited EPS/DPS for Safaricom, EABL, and the Banks.
*   `nse_os.db`: The consolidated SQLite database (34MB).
*   `archive/`: Contains all legacy/failed experimental scripts for reference.

---

## 6. Closing Forensic Statement
"Data is the only cure for a flawed thesis. By moving from proxies to audited corporate accounting, we revealed that what looked like alpha was often a masking of capital decay and transaction friction. The engine is architecturally sound; the investment universe is the problem."
