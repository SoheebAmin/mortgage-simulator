# Mortgage vs Investment Calculator

A financial modeling tool that compares four housing scenarios over 30 years to determine which strategy builds the most wealth.

## The Question This Answers

Conventional wisdom says: "Take a 30-year mortgage and invest the difference—you'll come out ahead." 

But this advice often ignores what happens after shorter mortgages are paid off. If you pay off your house in 5 or 15 years, you then have decades of aggressive investing ahead. Does the early investment advantage of a 30-year mortgage actually beat 25 years of post-payoff investing?

This calculator models all four scenarios with the same total budget to find out.

## The Four Scenarios

1. **5-Year Payoff** - 15-year mortgage paid off aggressively in exactly 5 years, then 25 years of investing
2. **15-Year Mortgage** - Standard 15-year mortgage at 6.5%, then 15 years of investing  
3. **30-Year Mortgage** - Standard 30-year mortgage at 7.0%, investing the payment difference from day one
4. **Rent Only** - Never buy, invest the down payment immediately, invest what's left after rent

All scenarios use the same annual housing/investment budget, so the comparison is fair.

## Running the App

```bash
pip install -r requirements.txt
streamlit run app.py
```

## How the Math Works

### Budget Allocation

Each scenario gets the same annual budget (default ~$110k/year based on the 5-year aggressive payoff plan). The budget covers:

- Mortgage payment (principal + interest)
- Property tax, insurance, repairs, HOA (~$929/month for owners)
- Whatever remains goes into stock investments

For renters, the budget covers rent plus renter's insurance, and the rest goes to investments. The down payment and closing costs are also invested from day one.

### Investment Returns

Three modes available:

- **Flat Assumption** - Same percentage return every year
- **Historical Mapping** - Uses actual S&P 500 returns from 1995-2024, mapped to 2026-2055
- **Historical Random** - Shuffles historical returns randomly to test different timing scenarios

The return slider adjusts the average. In historical modes, all years shift up or down together to hit the target average.

### What Gets Tracked

Monthly simulation over 360 months tracking:
- Mortgage balance remaining
- Home equity (home value minus loan balance)  
- Investment portfolio value
- Total capital invested
- Total interest paid

### Winner Determination

By default, the winner is whoever has the highest net worth (home equity + investments) at year 30. You can also rank by:
- Home equity alone
- Stock portfolio value alone  
- Return on investment (for "Total Cash Invested" metric)

## File Structure

```
app.py              - Main Streamlit application, page layout
config.py           - All constants: rates, defaults, colors, historical data
simulation.py       - Core calculation engine, monthly simulation loop
ui_sidebar.py       - Sidebar controls, returns UserInputs dataclass
ui_charts.py        - Plotly chart builders
ui_components.py    - Winner cards, key insights, tables
```

### Where to Make Changes

**To adjust default values or add sliders:**
Edit `config.py` for constants, `ui_sidebar.py` for controls

**To change how scenarios are calculated:**
Edit `simulation.py`, specifically `_simulate_scenario()` or `run_simulation()`

**To modify charts:**
Edit `ui_charts.py`

**To change winner cards or insights text:**
Edit `ui_components.py`

## Key Assumptions

| Parameter | Value |
|-----------|-------|
| Home Price | $500,000 |
| Down Payment | 15% ($75,000) |
| Closing Costs | $7,000 |
| 30-Year Rate | 7.0% |
| 15-Year Rate | 6.5% |
| Property Tax | $500/month |
| Insurance | $200/month |
| Repairs | $200/month |
| HOA | $29/month |

These are based on a sample property in the St. Louis Metro Area.

## Limitations

- Does not model inflation (all values are nominal)
- Does not account for tax advantages of mortgage interest deduction
- Assumes constant budget and growth rates
- Home appreciation uses a single annual rate (no volatility)
- Rent increases at a fixed annual rate
- Does not model job loss, medical emergencies, or other life events

## Monte Carlo Analysis

When using Historical Random mode, the app runs 500 simulations with different random shuffles and shows what percentage of the time each scenario wins. This helps understand how much timing luck matters.

## Forced Liquidation

If the renter's annual rent exceeds their allocated housing budget (can happen with high rent growth), they must sell investments to cover the difference. This models the real-world constraint that rent must be paid regardless of market conditions.
