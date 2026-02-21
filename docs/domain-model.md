# MyAssets — Domain Model

## Overview

MyAssets is a personal investment application that tracks **all** assets a person owns — from real estate and vehicles to stocks, bonds, and crypto — while selectively measuring, predicting, and benchmarking performance **only** for assets that are intended to produce a return on investment.

The model draws a clear distinction between:

| Concept | Purpose |
|---|---|
| **Non-investment assets** (house you live in, personal car, collectibles kept for enjoyment) | Net-worth tracking only |
| **Investment assets** (rental property, brokerage accounts, retirement funds, crypto wallets) | Full performance measurement, prediction & benchmark comparison |

---

## Core Concepts

### 1. Asset Classification

Every asset is assigned to exactly one **AssetCategory**. Each category declares whether it is *investable* — i.e. intended to produce a return.

```
AssetCategory
├── id              : UUID
├── name            : str           # e.g. "Equities", "Real Estate", "Vehicles"
├── investable      : bool          # True → performance tracking enabled
└── description     : str | None
```

**Seed categories (examples)**

| Category | Investable |
|---|---|
| Equities | ✅ |
| Fixed Income / Bonds | ✅ |
| Mutual Funds | ✅ |
| ETFs | ✅ |
| Real Estate – Investment | ✅ |
| REITs | ✅ |
| Crypto / Digital Assets | ✅ |
| Commodities | ✅ |
| Private Equity / Venture | ✅ |
| Cash & Cash Equivalents | ✅ |
| Options / Derivatives | ✅ |
| Retirement Accounts | ✅ |
| Real Estate – Personal | ❌ |
| Vehicles | ❌ |
| Personal Property | ❌ |
| Collectibles (non-investment) | ❌ |
| Other / Misc | ❌ |

---

### 2. Asset

The central entity. Represents a single thing you own.

```
Asset
├── id              : UUID
├── name            : str               # "123 Main St", "Tesla Model 3", "AAPL shares"
├── category_id     : FK → AssetCategory
├── currency        : str               # ISO 4217 (USD, GBP, EUR …)
├── acquired_date   : date | None
├── acquisition_cost: Decimal | None    # original purchase price / cost basis
├── disposed_date   : date | None       # NULL while still owned
├── disposal_value  : Decimal | None
├── notes           : str | None
├── tags            : list[str]         # free-form labels ("retirement", "joint", …)
├── created_at      : datetime
└── updated_at      : datetime
```

**Derived property**: `is_investable → bool` — delegated from `asset.category.investable`.

Only assets where `is_investable` is `True` participate in performance measurement, prediction, and benchmark comparison.

---

### 3. Valuation History

Point-in-time market value snapshots for every asset (investable or not). This powers the net-worth view.

```
Valuation
├── id              : UUID
├── asset_id        : FK → Asset
├── as_of_date      : date
├── market_value    : Decimal
├── source          : str           # "manual", "api:yahoo", "api:zillow", "api:kbb" …
└── created_at      : datetime
```

---

### 4. Investment Vehicle (Investable Assets Only)

Extended attributes attached to an investable asset to describe the specific vehicle through which the investment is made.

```
InvestmentVehicle
├── id                  : UUID
├── asset_id            : FK → Asset (1:1, category.investable must be True)
├── vehicle_type        : enum VehicleType
├── ticker_symbol       : str | None        # AAPL, BTC-USD, VTSAX …
├── exchange            : str | None        # NYSE, NASDAQ, LSE …
├── account_id          : FK → Account | None
├── quantity            : Decimal | None    # shares, units, coins …
├── income_type         : enum IncomeType | None
└── tax_wrapper         : str | None        # "ISA", "401k", "IRA", "SIPP", "Taxable" …
```

```
enum VehicleType:
    INDIVIDUAL_STOCK
    ETF
    MUTUAL_FUND
    INDEX_FUND
    BOND
    BOND_FUND
    GOVERNMENT_BOND
    CORPORATE_BOND
    REIT
    RENTAL_PROPERTY
    CRYPTOCURRENCY
    COMMODITY
    OPTION
    FUTURE
    PRIVATE_EQUITY
    VENTURE_CAPITAL
    SAVINGS_ACCOUNT
    MONEY_MARKET
    CERTIFICATE_OF_DEPOSIT
    PEER_TO_PEER_LENDING
    OTHER

enum IncomeType:
    DIVIDEND
    INTEREST
    RENTAL_INCOME
    CAPITAL_GAINS_ONLY
    MIXED
    NONE
```

---

### 5. Accounts & Holders

Assets are held inside accounts; accounts belong to an owner.

```
Owner
├── id              : UUID
├── name            : str
└── email           : str | None

Account
├── id              : UUID
├── owner_id        : FK → Owner
├── name            : str               # "Fidelity Brokerage", "Coinbase", "Savings Acct"
├── institution     : str | None        # "Fidelity", "Vanguard", "Coinbase"
├── account_type    : str               # "brokerage", "retirement", "crypto_wallet", "bank" …
├── currency        : str
└── opened_date     : date | None
```

Non-investment assets (house, car) can optionally be linked to an account, but typically stand alone.

---

### 6. Transactions

Cash flows in and out of investable assets.

```
Transaction
├── id              : UUID
├── asset_id        : FK → Asset (investable only)
├── date            : date
├── transaction_type: enum TxnType
├── quantity        : Decimal | None
├── price_per_unit  : Decimal | None
├── total_amount    : Decimal
├── fees            : Decimal           # commissions, platform fees
├── currency        : str
├── notes           : str | None
└── created_at      : datetime

enum TxnType:
    BUY
    SELL
    DIVIDEND
    INTEREST
    DISTRIBUTION
    DEPOSIT
    WITHDRAWAL
    FEE
    SPLIT
    TRANSFER_IN
    TRANSFER_OUT
```

---

### 7. Income Events

Captures recurring income generated by investable assets (dividends, rent, interest).

```
IncomeEvent
├── id              : UUID
├── asset_id        : FK → Asset (investable only)
├── date            : date
├── amount          : Decimal
├── income_type     : enum IncomeType
├── is_reinvested   : bool
└── notes           : str | None
```

---

### 8. Benchmarks & Indexes

Reference indexes used to compare investment performance against.

```
BenchmarkIndex
├── id              : UUID
├── name            : str               # "S&P 500", "FTSE 100", "Bloomberg Agg Bond"
├── ticker_symbol   : str | None        # ^GSPC, ^FTSE …
├── description     : str | None
├── asset_class     : str               # "equity", "fixed_income", "multi_asset", "crypto" …
└── geography       : str | None        # "US", "UK", "Global" …
```

```
BenchmarkDataPoint
├── id              : UUID
├── benchmark_id    : FK → BenchmarkIndex
├── as_of_date      : date
├── value           : Decimal           # index level or price
└── source          : str
```

---

### 9. Benchmark Assignments

Links an investable asset (or an entire portfolio / account) to one or more benchmarks for comparison.

```
BenchmarkAssignment
├── id              : UUID
├── asset_id        : FK → Asset | None        # NULL when benchmarking a whole portfolio
├── account_id      : FK → Account | None      # NULL when benchmarking a single asset
├── benchmark_id    : FK → BenchmarkIndex
├── weight          : Decimal                   # 1.0 = 100 % of comparison is this index
└── effective_from  : date
```

*Example*: A diversified portfolio could be benchmarked 60 % against the S&P 500 and 40 % against Bloomberg Aggregate Bond Index — two rows with weights 0.60 and 0.40.

---

### 10. Performance Snapshots (Investable Assets Only)

Pre-computed periodic performance metrics, calculated from valuations, transactions, and income.

```
PerformanceSnapshot
├── id                      : UUID
├── asset_id                : FK → Asset (investable only)
├── period_start            : date
├── period_end              : date
├── period_type             : enum PeriodType        # DAILY, MONTHLY, QUARTERLY, YEARLY, CUSTOM
│
│   # Returns
├── total_return_pct        : Decimal                # (end_value − start_value + income − costs) / start_value
├── time_weighted_return    : Decimal | None          # TWR – removes effect of cash flows
├── money_weighted_return   : Decimal | None          # MWR / IRR – reflects timing of cash flows
│
│   # Risk
├── volatility              : Decimal | None          # annualised std deviation
├── sharpe_ratio            : Decimal | None
├── max_drawdown_pct        : Decimal | None
│
│   # Benchmark comparison
├── benchmark_return_pct    : Decimal | None          # weighted-average benchmark return
├── alpha                   : Decimal | None          # excess return vs benchmark
├── tracking_error          : Decimal | None
│
│   # Income
├── income_return_pct       : Decimal | None          # income ÷ starting value
├── capital_return_pct      : Decimal | None          # price appreciation only
│
└── computed_at             : datetime
```

---

### 11. Predictions / Forecasts (Investable Assets Only)

Model-generated forward-looking estimates.

```
Prediction
├── id                  : UUID
├── asset_id            : FK → Asset (investable only)
├── generated_at        : datetime
├── model_name          : str               # "linear_regression", "monte_carlo", "ml_v2" …
├── horizon_months      : int               # forecast horizon
├── predicted_value     : Decimal           # expected market value at horizon
├── predicted_return_pct: Decimal
├── confidence_low      : Decimal | None    # e.g. 10th percentile
├── confidence_high     : Decimal | None    # e.g. 90th percentile
└── notes               : str | None
```

---

### 12. Financial Goals

A goal represents a future life event that requires a target sum of money by a specific date. Goals are the *why* behind investing.

```
FinancialGoal
├── id                  : UUID
├── owner_id            : FK → Owner
├── name                : str               # "Retirement", "Alice's University", "House deposit"
├── goal_type           : enum GoalType
├── target_amount       : Decimal           # how much is needed
├── currency            : str               # ISO 4217
├── target_date         : date              # when the money is needed
├── priority            : enum Priority     # HIGH, MEDIUM, LOW
├── inflation_adjusted  : bool              # True → target_amount is in today's money
├── assumed_inflation   : Decimal | None    # e.g. 0.03 (3 %) — used when inflation_adjusted
├── notes               : str | None
├── created_at          : datetime
└── updated_at          : datetime

enum GoalType:
    RETIREMENT
    EDUCATION
    HOUSE_PURCHASE
    HOUSE_DEPOSIT
    WEDDING
    EMERGENCY_FUND
    TRAVEL
    CAREER_BREAK
    VEHICLE_PURCHASE
    GIFT_OR_INHERITANCE
    DEBT_REPAYMENT
    CUSTOM

enum Priority:
    HIGH
    MEDIUM
    LOW
```

---

### 13. Goal Funding

Links one or more investable assets (or whole accounts) to a goal, optionally specifying what fraction of each asset is earmarked for it. A single asset can fund multiple goals.

```
GoalFunding
├── id              : UUID
├── goal_id         : FK → FinancialGoal
├── asset_id        : FK → Asset | None     # NULL when funding from a whole account
├── account_id      : FK → Account | None   # NULL when funding from a single asset
├── allocation_pct  : Decimal               # 0.0–1.0 — how much of this asset is earmarked
├── monthly_contribution : Decimal | None   # planned recurring top-up
├── effective_from  : date
└── notes           : str | None
```

*Example*: 50 % of your ISA is earmarked for retirement and 50 % for your child's university fees — two `GoalFunding` rows with `allocation_pct = 0.50`.

---

### 14. Goal Projections (Simulated)

Simulation runs that project whether the funded assets will reach the goal's target amount by the target date. Each run captures inputs, method, and a distribution of outcomes.

```
GoalProjection
├── id                      : UUID
├── goal_id                 : FK → FinancialGoal
├── generated_at            : datetime
│
│   # Simulation parameters
├── simulation_method       : enum SimulationMethod
├── num_simulations         : int | None            # e.g. 10 000 for Monte Carlo
├── assumed_annual_return   : Decimal | None        # mean expected return (may be per-asset)
├── assumed_volatility      : Decimal | None        # annualised std dev (may be per-asset)
├── assumed_inflation       : Decimal | None        # overrides goal default if set
├── monthly_contribution    : Decimal | None        # total planned contributions across funding sources
├── contribution_growth_pct : Decimal | None        # annual increase to contributions (e.g. salary rises)
│
│   # Snapshot of funding at time of simulation
├── starting_value          : Decimal               # current combined value of funded assets
├── time_horizon_months     : int                   # months until target_date
│
│   # Results — distribution of outcomes
├── projected_median        : Decimal               # 50th percentile outcome
├── projected_mean          : Decimal               # mean outcome
├── percentile_10           : Decimal | None         # pessimistic (10th %ile)
├── percentile_25           : Decimal | None         # below-average
├── percentile_75           : Decimal | None         # above-average
├── percentile_90           : Decimal | None         # optimistic (90th %ile)
│
│   # Goal attainment
├── probability_of_success  : Decimal               # 0.0–1.0 — % of simulations that met target
├── shortfall_median        : Decimal | None        # median gap if target not met (negative = surplus)
├── surplus_median          : Decimal | None        # median excess if target exceeded
├── years_to_goal_median    : Decimal | None        # estimated years to reach target at median trajectory
│
│   # Projected return metrics
├── projected_return_annualised : Decimal | None    # implied CAGR to reach median outcome
├── projected_total_return_pct  : Decimal | None    # total return over the horizon
│
└── notes                   : str | None

enum SimulationMethod:
    MONTE_CARLO             # random sampling from return distributions
    HISTORICAL_BOOTSTRAP    # resampling from actual historical returns
    DETERMINISTIC           # single fixed-rate compound growth
    SCENARIO_ANALYSIS       # best / base / worst case
    CUSTOM_MODEL            # user-supplied or ML-based
```

#### How projections work

1. **Gather inputs** — pull current valuations and `GoalFunding` allocations for the goal.
2. **Parameterise** — use per-asset historical returns / volatility, or user-overridden assumptions.
3. **Simulate** — run the chosen method (e.g. 10 000 Monte Carlo paths), compounding returns month-by-month, adding planned contributions, and adjusting for inflation if `inflation_adjusted = True`.
4. **Store outcomes** — persist the percentile distribution, probability of success, and shortfall/surplus.
5. **Re-run periodically** — projections are regenerated as market values, contributions, or assumptions change, giving a time-series of confidence over time.

---

### 15. Goal Projection Time Series

Optionally stores the full simulated trajectory (e.g. monthly projected balances) for charting fan-charts / confidence cones.

```
GoalProjectionPoint
├── id                  : UUID
├── projection_id       : FK → GoalProjection
├── as_of_date          : date              # future month being projected
├── percentile_10       : Decimal
├── percentile_25       : Decimal
├── percentile_50       : Decimal           # median path
├── percentile_75       : Decimal
├── percentile_90       : Decimal
└── target_line         : Decimal           # inflation-adjusted target at this date (for overlay)
```

This powers **fan-chart visualisations** — a cone of possible portfolio values widening into the future, with the goal target drawn as a horizontal line.

---

## Key Relationships Diagram

```
Owner ──< Account ──< Asset ──< Valuation
  │                       │
  │                       ├──< Transaction          (investable only)
  │                       ├──< IncomeEvent           (investable only)
  │                       ├──1 InvestmentVehicle     (investable only)
  │                       ├──< PerformanceSnapshot   (investable only)
  │                       ├──< Prediction            (investable only)
  │                       ├──< BenchmarkAssignment   (investable only)
  │                       │            │
  │                       │      BenchmarkIndex ──< BenchmarkDataPoint
  │                       │
  │                       └──< GoalFunding ──> FinancialGoal ──< GoalProjection ──< GoalProjectionPoint
  │                                                  │
  └──────────────────────────────────────────────────┘

AssetCategory ──< Asset
```

---

## Design Rules

1. **Every asset** (house, car, watch, painting, crypto, stocks) gets a `Valuation` history so the app can calculate **total net worth** at any point in time.
2. **Only investable assets** (where `AssetCategory.investable = True`) get:
   - `InvestmentVehicle` detail
   - `Transaction` records
   - `IncomeEvent` records
   - `PerformanceSnapshot` calculations
   - `Prediction` forecasts
   - `BenchmarkAssignment` comparisons
3. **Benchmarks are composable** — you can assign a blended benchmark (e.g. 60/40 equity/bond) to any single asset or to a whole account/portfolio.
4. **Performance is time-series based** — snapshots are computed for each period and stored, rather than re-calculated on the fly, enabling fast dashboards and historical drill-down.
5. **Multiple investment vehicle types** are first-class — the `VehicleType` enum covers equities, funds, ETFs, bonds, real estate, crypto, derivatives, and more, each with shared and type-specific attributes.
6. **Currency-aware** — every monetary value carries a currency code so multi-currency portfolios are supported.
7. **Goal-driven projections** — `FinancialGoal` entities represent life events (retirement, school fees, house deposit). Each goal is linked to one or more investable assets via `GoalFunding`, and simulated forward using `GoalProjection`. Projections answer *"what is the probability I will have enough by date X?"*.
8. **Projections are repeatable & versioned** — every simulation run is stored as a separate `GoalProjection` row, creating a history of how confidence has changed over time as markets move and contributions are made.
9. **Assets can fund multiple goals** — `GoalFunding.allocation_pct` allows partial earmarking, so a single ISA can contribute 50 % toward retirement and 50 % toward education.
10. **Fan-chart ready** — `GoalProjectionPoint` stores per-month percentile bands so the UI can render confidence cones without re-running simulations.

---

## Example Scenario

| Asset | Category | Investable | Benchmarked Against |
|---|---|---|---|
| Family home – 10 Oak Lane | Real Estate – Personal | ❌ | — |
| 2023 Toyota RAV4 | Vehicles | ❌ | — |
| Antique writing desk | Personal Property | ❌ | — |
| Vanguard S&P 500 ETF (VOO) | ETFs | ✅ | S&P 500 |
| iShares Core US Aggregate Bond (AGG) | Fixed Income | ✅ | Bloomberg US Agg |
| Rental duplex – 42 Elm St | Real Estate – Investment | ✅ | NCREIF Property Index |
| Bitcoin (1.5 BTC) | Crypto / Digital Assets | ✅ | Bitcoin Index |
| Fidelity 401(k) Target Date 2045 | Retirement Accounts | ✅ | 60/40 S&P 500 / Bloomberg Agg |
| High-yield savings account | Cash & Cash Equivalents | ✅ | Fed Funds Rate |

The family home and car appear on the **net-worth dashboard** but have no return calculations, no benchmark lines, and no predictions. The investment assets get full performance analytics.

### Goal Projection Examples

| Goal | Type | Target | Target Date | Funded By | Simulation | P(Success) |
|---|---|---|---|---|---|---|
| Retirement at 60 | RETIREMENT | £750,000 | 2048-03-01 | 401(k) — 100 %, VOO — 60 % | Monte Carlo (10 000 runs) | 78 % |
| Alice's University | EDUCATION | £90,000 | 2035-09-01 | VOO — 40 %, AGG — 100 % | Monte Carlo (10 000 runs) | 92 % |
| Emergency Fund | EMERGENCY_FUND | £15,000 | 2027-01-01 | High-yield savings — 100 % | Deterministic @ 4.5 % | 99 % |
| House deposit (buy-to-let) | HOUSE_DEPOSIT | £60,000 | 2030-06-01 | Bitcoin — 30 %, VOO — 20 % | Historical Bootstrap | 64 % |

Each goal shows a **fan-chart** of projected portfolio value over time, with the target amount overlaid as a horizontal line. As the probability of success drops below a configurable threshold (e.g. 80 %), the app can alert the user to increase contributions or adjust their strategy.
