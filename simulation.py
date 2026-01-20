"""
SIMULATION.PY - Core simulation engine for mortgage scenarios

=============================================================================
AI ASSISTANT GUIDE - WHEN TO MODIFY THIS FILE:
=============================================================================
- Changing how mortgage payments are calculated
- Modifying investment growth logic
- Adding new scenario types (add to _simulate_scenario())
- Implementing strategy changes at certain years (modify the month loop)
- Adding new metrics to track (add to results dict)
- Changing how rent/budget evolves over time

KEY FUNCTIONS:
- run_simulation(): Main entry point, returns DataFrame + final state
- get_annual_return(): Determines market return for a given year
- _simulate_scenario(): Per-scenario logic (mortgage, rent, invest)
=============================================================================
"""

import pandas as pd
import random
from config import (
    HOME_VALUE_START, DOWN_PAYMENT, CLOSING_COSTS, LOAN_AMOUNT,
    RATE_30YR, RATE_15YR, PMT_30YR, PMT_15YR,
    HIDDEN_COSTS, RENTER_INSURANCE, MONTHS, START_YEAR,
    SP500_HISTORICAL, HISTORICAL_AVG
)


def get_annual_return(
    year: int, 
    market_mode: str, 
    annual_invest_return: float, 
    historical_shift: float,
    shuffled_returns: dict = None
) -> float:
    """
    Get the annual investment return for a simulation year (2026-2055).
    
    Args:
        year: Simulation year (2026-2055)
        market_mode: "Flat Assumption", "Historical Mapping", or "Historical Random"
        annual_invest_return: The flat rate (decimal) from slider
        historical_shift: Additive shift to apply to historical returns (allows negative targeting)
        shuffled_returns: For Historical Random mode - dict mapping sim_year to return percentage
    
    Returns:
        Annual return as decimal (e.g., 0.104 for 10.4%)
    
    MODIFICATION GUIDE:
    - To add new market modes, add elif branches here
    - To implement "strategy change at year X", check year parameter
    
    SCALING APPROACH:
    - We use ADDITIVE shift (not multiplicative) so negative targets work correctly
    - If historical avg is 10.4% and user selects -5%, shift = -15.4%
    - Each historical year has this shift added, so good years become worse, bad years become terrible
    """
    if market_mode == "Flat Assumption":
        return annual_invest_return
    elif market_mode == "Historical Random" and shuffled_returns:
        # Historical Random: Use pre-shuffled returns + additive shift
        if year in shuffled_returns:
            raw_return = shuffled_returns[year] / 100
            adjusted_return = raw_return + historical_shift
            return adjusted_return
        else:
            return annual_invest_return  # Fallback
    else:
        # Historical Mapping: 2026 -> 1995, 2027 -> 1996, etc.
        historical_year = 1995 + (year - 2026)
        if historical_year in SP500_HISTORICAL:
            raw_return = SP500_HISTORICAL[historical_year] / 100
            adjusted_return = raw_return + historical_shift
            return adjusted_return
        else:
            return annual_invest_return  # Fallback


def get_monthly_return(
    year: int, 
    market_mode: str, 
    annual_invest_return: float, 
    historical_scale: float,
    shuffled_returns: dict = None
) -> float:
    """Convert annual return to monthly compounding rate."""
    annual = get_annual_return(year, market_mode, annual_invest_return, historical_scale, shuffled_returns)
    return (1 + annual)**(1/12) - 1


def run_simulation(
    market_mode: str,
    annual_invest_return: float,
    historical_scale: float,  # This is the SHIFT value (e.g., -0.204 for -10% target from 10.4% avg)
    annual_home_appreciation: float,
    initial_rent: float,
    annual_rent_increase: float,
    monthly_budget_base: float,
    annual_budget_increase: float,
    shuffled_returns: dict = None,
    post_payoff_budget: float = None,
    annual_post_payoff_increase: float = 0.0
) -> tuple[pd.DataFrame, dict, float]:
    """
    Run the full 30-year simulation for all scenarios.
    
    Args:
        market_mode: "Flat Assumption" or "Historical Mapping"
        annual_invest_return: Expected annual market return (decimal)
        historical_scale: Scale factor for historical mapping mode
        annual_home_appreciation: Annual home value increase (decimal)
        initial_rent: Starting monthly rent for Rent Only scenario
        annual_rent_increase: Annual rent increase rate (decimal)
        monthly_budget_base: Starting monthly housing/investment budget
        annual_budget_increase: Annual budget growth rate (decimal)
        post_payoff_budget: Monthly budget to use after mortgage is paid off (default: same as monthly_budget_base)
        annual_post_payoff_increase: Annual growth rate for post-payoff budget (decimal)
    
    Returns:
        Tuple of (results_df, final_scenarios_dict, final_home_value)
    
    MODIFICATION GUIDE:
    - To add a new scenario: Add to scenarios dict and add processing block in loop
    - To track new metrics: Add fields to scenarios dict and results list
    - To implement year-based strategy changes: Add conditionals in the month loop
    """
    # Default post-payoff budget to same as main budget if not specified
    if post_payoff_budget is None:
        post_payoff_budget = monthly_budget_base
    
    # Initialize scenario state
    # Each scenario tracks: invested (portfolio value), balance (mortgage remaining),
    # total_invested (cumulative contributions), total_interest (interest paid)
    scenarios = {
        "30-Year Mortgage": {
            "invested": 0,
            "balance": LOAN_AMOUNT,
            "rate": RATE_30YR / 12,
            "pmt": PMT_30YR,
            "total_invested": 0,
            "total_interest": 0
        },
        "15-Year Mortgage": {
            "invested": 0,
            "balance": LOAN_AMOUNT,
            "rate": RATE_15YR / 12,
            "pmt": PMT_15YR,
            "total_invested": 0,
            "total_interest": 0
        },
        "5-Year Payoff": {
            "invested": 0,
            "balance": LOAN_AMOUNT,
            "rate": RATE_15YR / 12,
            "pmt": PMT_15YR,  # Base payment (pays extra from budget)
            "total_invested": 0,
            "total_interest": 0
        },
        "Rent Only": {
            "invested": DOWN_PAYMENT + CLOSING_COSTS,  # Starts with down payment invested
            "rent": initial_rent,
            "renter_ins": RENTER_INSURANCE,
            "total_invested": DOWN_PAYMENT + CLOSING_COSTS,
            "total_rent": 0
        }
    }
    
    results = []
    current_home_value = HOME_VALUE_START
    current_budget = monthly_budget_base
    monthly_home_appreciation = (1 + annual_home_appreciation)**(1/12) - 1
    
    # Track post-payoff budgets for each scenario (start when they pay off)
    # These grow independently from when payoff occurs
    post_payoff_budgets = {
        "30-Year Mortgage": post_payoff_budget,
        "15-Year Mortgage": post_payoff_budget,
        "5-Year Payoff": post_payoff_budget,
    }
    # Track if paid off (to know when to start using post-payoff budget)
    paid_off = {
        "30-Year Mortgage": False,
        "15-Year Mortgage": False,
        "5-Year Payoff": False,
    }
    
    # ==========================================================================
    # MAIN SIMULATION LOOP - 360 months (30 years)
    # ==========================================================================
    for m in range(1, MONTHS + 1):
        # Calculate current simulation year (2026 for months 1-12, etc.)
        current_year = START_YEAR + ((m - 1) // 12) + 1
        
        # Get this year's market return (varies in Historical Mapping mode)
        monthly_return = get_monthly_return(
            current_year, market_mode, annual_invest_return, historical_scale, shuffled_returns
        )
        
        # Budget increases annually (at start of each new year after year 1)
        if m % 12 == 1 and m > 1:
            current_budget *= (1 + annual_budget_increase)
            # Also grow post-payoff budgets for scenarios that have paid off
            for scenario_name in post_payoff_budgets:
                if paid_off[scenario_name]:
                    post_payoff_budgets[scenario_name] *= (1 + annual_post_payoff_increase)
        
        month_budget = current_budget
        current_home_value *= (1 + monthly_home_appreciation)
        
        # ----------------------------------------------------------------------
        # SCENARIO 1: 30-Year Mortgage
        # Standard mortgage payment, invests the difference
        # ----------------------------------------------------------------------
        s = scenarios["30-Year Mortgage"]
        scenario_name = "30-Year Mortgage"
        if s["balance"] > 0:
            interest = s["balance"] * s["rate"]
            s["total_interest"] += interest
            principal = min(s["balance"], s["pmt"] - interest)
            s["balance"] -= principal
            housing_cost = s["pmt"] + HIDDEN_COSTS
            effective_budget = month_budget
        else:
            # Mortgage paid off - use post-payoff budget
            if not paid_off[scenario_name]:
                paid_off[scenario_name] = True  # Mark as just paid off
            housing_cost = HIDDEN_COSTS
            effective_budget = post_payoff_budgets[scenario_name]
        
        investable = effective_budget - housing_cost
        if investable > 0:
            s["total_invested"] += investable
        s["invested"] = (s["invested"] + max(0, investable)) * (1 + monthly_return)
        
        # ----------------------------------------------------------------------
        # SCENARIO 2: 15-Year Mortgage
        # Standard 15-year payment, invests the difference
        # ----------------------------------------------------------------------
        s = scenarios["15-Year Mortgage"]
        scenario_name = "15-Year Mortgage"
        if s["balance"] > 0:
            interest = s["balance"] * s["rate"]
            s["total_interest"] += interest
            principal = min(s["balance"], s["pmt"] - interest)
            s["balance"] -= principal
            housing_cost = s["pmt"] + HIDDEN_COSTS
            effective_budget = month_budget
        else:
            # Mortgage paid off - use post-payoff budget
            if not paid_off[scenario_name]:
                paid_off[scenario_name] = True
            housing_cost = HIDDEN_COSTS
            effective_budget = post_payoff_budgets[scenario_name]
        
        investable = effective_budget - housing_cost
        if investable > 0:
            s["total_invested"] += investable
        s["invested"] = (s["invested"] + max(0, investable)) * (1 + monthly_return)
        
        # ----------------------------------------------------------------------
        # SCENARIO 3: 5-Year Payoff (Aggressive)
        # Uses ALL available budget to pay mortgage, then invests everything
        # ----------------------------------------------------------------------
        s = scenarios["5-Year Payoff"]
        scenario_name = "5-Year Payoff"
        if s["balance"] > 0:
            interest = s["balance"] * s["rate"]
            s["total_interest"] += interest
            # Use ALL available budget (minus remaining home costs) to pay down mortgage
            max_toward_mortgage = month_budget - HIDDEN_COSTS
            principal = min(s["balance"], max_toward_mortgage - interest)
            s["balance"] -= principal
            housing_cost = interest + principal + HIDDEN_COSTS
            effective_budget = month_budget
        else:
            # Mortgage paid off - use post-payoff budget
            if not paid_off[scenario_name]:
                paid_off[scenario_name] = True
            housing_cost = HIDDEN_COSTS
            effective_budget = post_payoff_budgets[scenario_name]
        
        investable = effective_budget - housing_cost
        if investable > 0:
            s["total_invested"] += investable
        s["invested"] = (s["invested"] + max(0, investable)) * (1 + monthly_return)
        
        # ----------------------------------------------------------------------
        # SCENARIO 4: Rent Only
        # No mortgage, invests what's left after rent
        # May need to liquidate investments if rent exceeds budget
        # ----------------------------------------------------------------------
        s = scenarios["Rent Only"]
        if m % 12 == 1 and m > 1:
            s["rent"] *= (1 + annual_rent_increase)
        
        housing_cost = s["rent"] + s["renter_ins"]
        s["total_rent"] += housing_cost
        investable = month_budget - housing_cost
        
        if investable >= 0:
            # Can afford rent, invest the rest
            s["total_invested"] += investable
            s["invested"] = (s["invested"] + investable) * (1 + monthly_return)
        else:
            # Rent exceeds budget - must liquidate investments!
            shortfall = abs(investable)
            s["total_invested"] -= shortfall
            s["invested"] = s["invested"] * (1 + monthly_return) - shortfall
            if s["invested"] < 0:
                s["invested"] = 0  # Can't go negative
        
        # ----------------------------------------------------------------------
        # YEARLY SNAPSHOT (every 12 months)
        # ----------------------------------------------------------------------
        if m % 12 == 0:
            year = m // 12
            results.append({
                "Year": START_YEAR + year,
                "Home Value": current_home_value,
                # 30-Year Mortgage
                "30-Year Mortgage": (current_home_value - scenarios["30-Year Mortgage"]["balance"]) + scenarios["30-Year Mortgage"]["invested"],
                "30yr_equity": current_home_value - scenarios["30-Year Mortgage"]["balance"],
                "30yr_invested": scenarios["30-Year Mortgage"]["invested"],
                "30yr_capital": scenarios["30-Year Mortgage"]["total_invested"],
                # 15-Year Mortgage
                "15-Year Mortgage": (current_home_value - scenarios["15-Year Mortgage"]["balance"]) + scenarios["15-Year Mortgage"]["invested"],
                "15yr_equity": current_home_value - scenarios["15-Year Mortgage"]["balance"],
                "15yr_invested": scenarios["15-Year Mortgage"]["invested"],
                "15yr_capital": scenarios["15-Year Mortgage"]["total_invested"],
                # 5-Year Payoff
                "5-Year Payoff": (current_home_value - scenarios["5-Year Payoff"]["balance"]) + scenarios["5-Year Payoff"]["invested"],
                "5yr_equity": current_home_value - scenarios["5-Year Payoff"]["balance"],
                "5yr_invested": scenarios["5-Year Payoff"]["invested"],
                "5yr_capital": scenarios["5-Year Payoff"]["total_invested"],
                # Rent Only
                "Rent Only": scenarios["Rent Only"]["invested"],
                "rent_invested": scenarios["Rent Only"]["invested"],
                "rent_capital": scenarios["Rent Only"]["total_invested"],
            })
    
    # Add starting point (Year 0 / 2025)
    results.insert(0, {
        "Year": START_YEAR,
        "Home Value": HOME_VALUE_START,
        "30-Year Mortgage": DOWN_PAYMENT,
        "30yr_equity": DOWN_PAYMENT,
        "30yr_invested": 0,
        "30yr_capital": 0,
        "15-Year Mortgage": DOWN_PAYMENT,
        "15yr_equity": DOWN_PAYMENT,
        "15yr_invested": 0,
        "15yr_capital": 0,
        "5-Year Payoff": DOWN_PAYMENT,
        "5yr_equity": DOWN_PAYMENT,
        "5yr_invested": 0,
        "5yr_capital": 0,
        "Rent Only": DOWN_PAYMENT + CLOSING_COSTS,
        "rent_invested": DOWN_PAYMENT + CLOSING_COSTS,
        "rent_capital": DOWN_PAYMENT + CLOSING_COSTS,
    })
    
    return pd.DataFrame(results), scenarios, current_home_value


def run_monte_carlo(
    num_simulations: int,
    annual_invest_return: float,
    historical_scale: float,
    annual_home_appreciation: float,
    initial_rent: float,
    annual_rent_increase: float,
    monthly_budget_base: float,
    annual_budget_increase: float,
    view_end_year: int = 30
) -> dict:
    """
    Run multiple random shuffles of historical returns to determine win percentages.
    
    Args:
        num_simulations: Number of random simulations to run (e.g., 200)
        ... (same parameters as run_simulation)
        view_end_year: Which year to compare at (default 30)
    
    Returns:
        Dict with scenario names as keys and win percentages as values
        Also includes 'total_simulations' count
    
    MODIFICATION GUIDE:
    - To change what metric determines the winner, modify the winner calculation
    - To add more statistics (median, std dev), track values in lists
    """
    wins = {
        "30-Year Mortgage": 0,
        "15-Year Mortgage": 0,
        "5-Year Payoff": 0,
        "Rent Only": 0
    }
    
    historical_values = list(SP500_HISTORICAL.values())
    
    for _ in range(num_simulations):
        # Create a new random shuffle
        shuffled_values = historical_values.copy()
        random.shuffle(shuffled_values)
        shuffled_returns = {
            START_YEAR + i + 1: val for i, val in enumerate(shuffled_values)
        }
        
        # Run simulation
        df, scenarios, final_home_value = run_simulation(
            market_mode="Historical Random",
            annual_invest_return=annual_invest_return,
            historical_scale=historical_scale,
            annual_home_appreciation=annual_home_appreciation,
            initial_rent=initial_rent,
            annual_rent_increase=annual_rent_increase,
            monthly_budget_base=monthly_budget_base,
            annual_budget_increase=annual_budget_increase,
            shuffled_returns=shuffled_returns
        )
        
        # Determine winner at view_end_year by Net Worth
        target_year = START_YEAR + view_end_year
        row = df[df["Year"] == target_year].iloc[0] if target_year in df["Year"].values else df.iloc[-1]
        
        net_worths = {
            "30-Year Mortgage": row["30-Year Mortgage"],
            "15-Year Mortgage": row["15-Year Mortgage"],
            "5-Year Payoff": row["5-Year Payoff"],
            "Rent Only": row["Rent Only"]
        }
        
        winner = max(net_worths, key=net_worths.get)
        wins[winner] += 1
    
    # Convert to percentages
    results = {
        scenario: (count / num_simulations) * 100
        for scenario, count in wins.items()
    }
    results["total_simulations"] = num_simulations
    
    return results
