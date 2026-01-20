"""
CONFIG.PY - All constants, rates, and configuration for the Mortgage Calculator

=============================================================================
AI ASSISTANT GUIDE - WHEN TO MODIFY THIS FILE:
=============================================================================
- Adding/changing property details (price, down payment, location)
- Modifying mortgage rates or terms
- Adjusting hidden costs (taxes, insurance, repairs, HOA)
- Adding new historical market data
- Changing default slider values or ranges
- Adding new scenarios (add to SCENARIOS dict)

This file contains NO logic - only configuration values.
=============================================================================
"""

# =============================================================================
# PROPERTY DETAILS (Your actual house - 6169 Arbor Green Dr, Oakville, MO 63129)
# =============================================================================
HOME_VALUE_START = 500_000
DOWN_PAYMENT = 75_000
CLOSING_COSTS = 7_000
LOAN_AMOUNT = 424_500  # HOME_VALUE_START - DOWN_PAYMENT

PROPERTY_ADDRESS = "6169 Arbor Green Dr, Oakville, MO 63129"
PURCHASE_DATE = "May 2025"

# =============================================================================
# MORTGAGE RATES AND PAYMENTS
# =============================================================================
RATE_30YR = 0.07      # 7.0% annual rate
RATE_15YR = 0.065     # 6.5% annual rate

PMT_30YR = 2824.21    # Monthly payment for 30-year mortgage
PMT_15YR = 3697.85    # Monthly payment for 15-year mortgage

# 5-Year Payoff: Calculate exact payment to pay off in 60 months
# Formula: PMT = P * [r(1+r)^n] / [(1+r)^n - 1]
PAYOFF_5YR_MONTHS = 60
_monthly_rate = RATE_15YR / 12
_factor = (1 + _monthly_rate) ** PAYOFF_5YR_MONTHS
PMT_5YR = LOAN_AMOUNT * (_monthly_rate * _factor) / (_factor - 1)  # ~$8,306.67/month

# =============================================================================
# REMAINING HOME COSTS (Monthly amounts - taxes, insurance, repairs, HOA)
# =============================================================================
PROP_TAX = 500        # ~$6,000/year actual for 63129
INSURANCE = 200       # $2,400/year homeowner's insurance
REPAIRS = 200         # $2,400/year maintenance/repairs estimate
HOA = 29.17           # $350/year HOA dues
HIDDEN_COSTS = PROP_TAX + INSURANCE + REPAIRS + HOA  # Total: $929.17/month

RENTER_INSURANCE = 25  # Monthly renter's insurance for Rent Only scenario

# =============================================================================
# BUDGET CONSTRAINTS
# =============================================================================
# Minimum budget = 15-year mortgage + remaining home costs (can't go lower or 15-yr defaults)
MIN_BUDGET = PMT_15YR + HIDDEN_COSTS  # ~$4,627.02/month

# Default budget = 5-year aggressive payoff amount
DEFAULT_BUDGET = PMT_5YR + HIDDEN_COSTS  # ~$9,235.84/month

# =============================================================================
# SIMULATION PARAMETERS
# =============================================================================
MONTHS = 360          # 30 years total simulation
START_YEAR = 2025     # Year house was purchased
END_YEAR = 2055       # Final year of simulation

# =============================================================================
# HISTORICAL S&P 500 RETURNS (1995-2024)
# Maps to simulation years 2026-2055 in "Historical Mapping" mode
# Source: S&P 500 total return including dividends
# =============================================================================
SP500_HISTORICAL = {
    1995: 37.58, 1996: 22.96, 1997: 33.36, 1998: 28.58, 1999: 21.04,
    2000: -9.10, 2001: -11.89, 2002: -22.10, 2003: 28.68, 2004: 10.88,
    2005: 4.91, 2006: 15.79, 2007: 5.49, 2008: -37.00, 2009: 26.46,
    2010: 15.06, 2011: 2.11, 2012: 16.00, 2013: 32.39, 2014: 13.69,
    2015: 1.38, 2016: 11.96, 2017: 21.83, 2018: -4.38, 2019: 31.49,
    2020: 18.40, 2021: 28.71, 2022: -18.11, 2023: 26.29, 2024: 25.02
}
HISTORICAL_AVG = sum(SP500_HISTORICAL.values()) / len(SP500_HISTORICAL)  # ~10.4%

# =============================================================================
# SLIDER DEFAULTS AND RANGES
# Modify these to change the sidebar slider behavior
# =============================================================================
SLIDER_DEFAULTS = {
    # Market return: -10% allows depression-level scenarios (1929-1932 had -40% years)
    # Home appreciation: -5% allows 2008-style crash scenarios
    "market_return": {"min": -10.0, "max": 12.0, "default": 10.4, "step": 0.1},
    "home_appreciation": {"min": -5.0, "max": 6.0, "default": 3.8, "step": 0.1},
    "initial_rent": {"min": 2500, "max": 4000, "default": 3200, "step": 50},
    "rent_increase": {"min": 2.0, "max": 5.0, "default": 3.5, "step": 0.1},
    "monthly_budget": {"min": int(MIN_BUDGET), "max": 15000, "default": int(DEFAULT_BUDGET), "step": 100},
    "budget_increase": {"min": 0.0, "max": 5.0, "default": 0.0, "step": 0.1},
}

# =============================================================================
# SCENARIO COLORS (for charts)
# =============================================================================
SCENARIO_COLORS = {
    "30-Year Mortgage": "#FF9F43",   # Orange
    "15-Year Mortgage": "#7BED9F",   # Light Green
    "5-Year Payoff": "#006400",      # Dark Green (more distinct)
    "Rent Only": "#EE5A5A"           # Red
}

# =============================================================================
# SCENARIO DEFINITIONS
# Add new scenarios here - simulation.py will pick them up automatically
# =============================================================================
SCENARIO_NAMES = ["30-Year Mortgage", "15-Year Mortgage", "5-Year Payoff", "Rent Only"]
