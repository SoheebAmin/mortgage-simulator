"""
UI_COMPONENTS.PY - Reusable UI components (cards, insights, tables)

=============================================================================
AI ASSISTANT GUIDE - WHEN TO MODIFY THIS FILE:
=============================================================================
- Changing the appearance of winner/scenario cards
- Modifying the Key Insights text for each scenario
- Adding new summary components
- Changing ranking display logic
- Modifying the historical mapping table

Each function renders directly using st.markdown() or st.dataframe().
=============================================================================
"""

import streamlit as st
import pandas as pd
from config import (
    DOWN_PAYMENT, CLOSING_COSTS, HIDDEN_COSTS, MONTHS,
    RATE_15YR, SP500_HISTORICAL, HOME_VALUE_START,
    PROPERTY_ADDRESS, PURCHASE_DATE, SCENARIO_COLORS, START_YEAR
)


# =============================================================================
# RANKING LABELS
# =============================================================================
RANK_LABELS = {1: "🏆 1st", 2: "🥈 2nd", 3: "🥉 3rd", 4: "4th"}


def render_scenario_card(
    name: str, 
    main_value: float, 
    metric_label: str,
    rank: int, 
    behind_amount: float = 0,
    details: list = None,
    is_percentage: bool = False,
    behind_is_pct: bool = False
):
    """
    Render a scenario result card with the selected metric as main value.
    
    Args:
        name: Scenario name (e.g., "30-Year Mortgage")
        main_value: The primary value to display (based on selected metric)
        metric_label: Label for the metric (e.g., "Net Worth", "Stocks Value")
        rank: 1-4 ranking position
        behind_amount: How much behind the winner (0 for winner)
        details: List of tuples [(label, value, color), ...] for additional details
        is_percentage: If True, format main_value as percentage instead of dollars
        behind_is_pct: If True, format behind_amount as percentage (for ROI comparison)
    
    MODIFICATION GUIDE:
    - To change card styling: Modify the CSS in the markdown strings below
    - To add new metrics: Add to details list
    """
    details = details or []
    
    # Format main value
    if is_percentage:
        main_display = f"+{main_value:.1f}%" if main_value >= 0 else f"{main_value:.1f}%"
    else:
        main_display = f"${main_value:,.0f}"
    
    # Format behind amount (can be % even if main value is $)
    if behind_is_pct:
        behind_display = f"{behind_amount:.1f}% ROI" if behind_amount != 0 else ""
    elif is_percentage:
        behind_display = f"{behind_amount:.1f}%" if behind_amount != 0 else ""
    else:
        behind_display = f"${behind_amount:,.0f}" if behind_amount != 0 else ""
    
    # Build details HTML
    details_html = ""
    for label, value, color in details:
        if isinstance(value, (int, float)):
            if "%" in label or label == "Return" or label == "Growth":
                details_html += f'<div style="color: {color}; font-size: 12px;">{label}: {value:+.1f}%</div>'
            else:
                details_html += f'<div style="color: {color}; font-size: 12px;">{label}: ${value:,.0f}</div>'
        else:
            details_html += f'<div style="color: {color}; font-size: 12px;">{label}: {value}</div>'
    
    # Define rank-based styling
    # 1st: Gold, 2nd: Silver, 3rd: Bronze (copper/brown), 4th: Red (loser)
    # All use white/light text for maximum readability
    rank_styles = {
        1: {
            "bg": "linear-gradient(135deg, #7a5c1e 0%, #d4a333 50%, #7a5c1e 100%)",
            "border": "#ffd700",
            "title_color": "#ffffff",
            "label_color": "#f0e6d2",
            "value_color": "#ffffff",
            "rank_text": "🏆 WINNER",
            "rank_color": "#fff9e6",
            "detail_color": "#f0e6d2",
            "medal": "🏆"
        },
        2: {
            "bg": "linear-gradient(135deg, #4a4a4a 0%, #8a8a8a 50%, #4a4a4a 100%)",
            "border": "#c0c0c0",
            "title_color": "#ffffff",
            "label_color": "#e0e0e0",
            "value_color": "#ffffff",
            "rank_text": f"🥈 2nd - {behind_display} behind",
            "rank_color": "#e8e8e8",
            "detail_color": "#d0d0d0",
            "medal": "🥈"
        },
        3: {
            # Bronze: True bronze/copper brown - distinct from gold (more orange) and red
            "bg": "linear-gradient(135deg, #4a3728 0%, #a0785a 50%, #4a3728 100%)",
            "border": "#cd7f32",
            "title_color": "#ffffff",
            "label_color": "#f5e6d3",
            "value_color": "#ffffff",
            "rank_text": f"🥉 3rd - {behind_display} behind",
            "rank_color": "#ffe4c4",
            "detail_color": "#deb887",
            "medal": "🥉"
        },
        4: {
            # Red: Darker, more maroon - clearly "loser" territory
            "bg": "linear-gradient(135deg, #2d0a0a 0%, #6b1a1a 50%, #2d0a0a 100%)",
            "border": "#991b1b",
            "title_color": "#ffffff",
            "label_color": "#fecaca",
            "value_color": "#ffffff",
            "rank_text": f"4th - {behind_display} behind",
            "rank_color": "#fca5a5",
            "detail_color": "#f87171",
            "medal": ""
        }
    }
    
    style = rank_styles[rank]
    
    # Fixed height ensures all cards are same size (not min-height)
    st.markdown(f"""
    <div style="background: {style['bg']}; padding: 15px; border-radius: 12px; border: 2px solid {style['border']}; height: 200px; box-sizing: border-box;">
        <div style="color: {style['title_color']}; font-size: 12px; font-weight: 600; margin-bottom: 2px;">{style['medal']} {name}</div>
        <div style="color: {style['label_color']}; font-size: 10px; margin-bottom: 4px;">{metric_label}</div>
        <div style="color: {style['value_color']}; font-size: 28px; font-weight: 700; margin-bottom: 8px;">{main_display}</div>
        <div style="color: {style['rank_color']}; font-size: 12px; font-weight: 600; margin-bottom: 6px;">{style['rank_text']}</div>
        <div style="color: {style['detail_color']};">{details_html}</div>
    </div>
    """, unsafe_allow_html=True)


def render_winner_cards(df: pd.DataFrame, scenarios: dict, view_start_year: int = 0, view_end_year: int = 30, metric_choice: str = "Net Worth", monte_carlo_results: dict = None):
    """
    Render all four scenario cards in columns with rankings based on selected metric.
    
    Args:
        df: Simulation results DataFrame (full simulation data)
        scenarios: Final scenario state dict from simulation
        view_start_year: The start year of the view range (0-30)
        view_end_year: The end year of the view range (0-30)
        metric_choice: Which metric to rank by ("Net Worth", "Home Equity", "Stocks Value", "Total Cash Invested")
        monte_carlo_results: Optional dict with win percentages from Monte Carlo simulation
    
    When view_start_year > 0, we show GAINS during that period only (end - start values).
    """
    # Convert relative years (0-30) to actual years (2025-2055)
    actual_start_year = START_YEAR + view_start_year
    actual_end_year = START_YEAR + view_end_year
    
    # Get rows at start and end of view range
    if 'Year' in df.columns:
        end_matches = df[df['Year'] == actual_end_year]
        end_row = end_matches.iloc[-1] if len(end_matches) > 0 else df.iloc[-1]
    else:
        end_row = df.iloc[-1]
    
    # For start row, if view_start_year is 0, we use zeros (or actual year 0 values)
    if view_start_year > 0 and 'Year' in df.columns:
        start_matches = df[df['Year'] == actual_start_year]
        if len(start_matches) > 0:
            start_row = start_matches.iloc[-1]
        else:
            start_row = df.iloc[min(view_start_year, len(df)-1)]
    else:
        start_row = None  # Will use zeros for deltas (full range from start)
    
    # Get total rent paid from scenarios dict
    total_rent_paid = scenarios["Rent Only"]["total_rent"] if "Rent Only" in scenarios else 0
    
    # Calculate values - when start_row exists, show GAIN during period (end - start)
    if start_row is not None:
        # Calculate gains during the selected period
        years_in_range = view_end_year - view_start_year
        
        all_values = {
            "30-Year Mortgage": {
                "net_worth": end_row["30-Year Mortgage"] - start_row["30-Year Mortgage"],
                "equity": end_row["30yr_equity"] - start_row["30yr_equity"],
                "stocks": end_row["30yr_invested"] - start_row["30yr_invested"],
                "capital": (end_row["30yr_capital"] - start_row["30yr_capital"]) + (HIDDEN_COSTS * years_in_range * 12),
            },
            "15-Year Mortgage": {
                "net_worth": end_row["15-Year Mortgage"] - start_row["15-Year Mortgage"],
                "equity": end_row["15yr_equity"] - start_row["15yr_equity"],
                "stocks": end_row["15yr_invested"] - start_row["15yr_invested"],
                "capital": (end_row["15yr_capital"] - start_row["15yr_capital"]) + (HIDDEN_COSTS * years_in_range * 12),
            },
            "5-Year Payoff": {
                "net_worth": end_row["5-Year Payoff"] - start_row["5-Year Payoff"],
                "equity": end_row["5yr_equity"] - start_row["5yr_equity"],
                "stocks": end_row["5yr_invested"] - start_row["5yr_invested"],
                "capital": (end_row["5yr_capital"] - start_row["5yr_capital"]) + (HIDDEN_COSTS * years_in_range * 12),
            },
            "Rent Only": {
                "net_worth": end_row["Rent Only"] - start_row["Rent Only"],
                "equity": 0,
                "stocks": end_row["rent_invested"] - start_row["rent_invested"],
                "capital": (end_row["rent_capital"] - start_row["rent_capital"]) + (end_row.get("rent_cumulative_rent", 0) - start_row.get("rent_cumulative_rent", 0)) if "rent_cumulative_rent" in end_row else (end_row["rent_capital"] - start_row["rent_capital"]),
            },
        }
    else:
        # Full range from year 0 - use original logic
        all_values = {
            "30-Year Mortgage": {
                "net_worth": end_row["30-Year Mortgage"],
                "equity": end_row["30yr_equity"],
                "stocks": end_row["30yr_invested"],
                "capital": end_row["30yr_capital"] + DOWN_PAYMENT + CLOSING_COSTS + (HIDDEN_COSTS * view_end_year * 12),
            },
            "15-Year Mortgage": {
                "net_worth": end_row["15-Year Mortgage"],
                "equity": end_row["15yr_equity"],
                "stocks": end_row["15yr_invested"],
                "capital": end_row["15yr_capital"] + DOWN_PAYMENT + CLOSING_COSTS + (HIDDEN_COSTS * view_end_year * 12),
            },
            "5-Year Payoff": {
                "net_worth": end_row["5-Year Payoff"],
                "equity": end_row["5yr_equity"],
                "stocks": end_row["5yr_invested"],
                "capital": end_row["5yr_capital"] + DOWN_PAYMENT + CLOSING_COSTS + (HIDDEN_COSTS * view_end_year * 12),
            },
            "Rent Only": {
                "net_worth": end_row["Rent Only"],
                "equity": 0,
                "stocks": end_row["rent_invested"],
                "capital": end_row["rent_capital"] + total_rent_paid,
            },
        }
    
    # Calculate return % and housing cost for each scenario
    for name in all_values:
        v = all_values[name]
        v["return_pct"] = ((v["net_worth"] - v["capital"]) / v["capital"]) * 100 if v["capital"] > 0 else 0
        v["growth"] = v["net_worth"] - v["capital"]
    
    # Calculate housing cost (what you PAID for the house itself)
    # For homeowners: Home Price + Closing Costs + Interest (down payment is part of home price!)
    # For renter: total rent paid (but they have $0 equity)
    all_values["30-Year Mortgage"]["housing_cost"] = HOME_VALUE_START + CLOSING_COSTS + scenarios["30-Year Mortgage"]["total_interest"]
    all_values["15-Year Mortgage"]["housing_cost"] = HOME_VALUE_START + CLOSING_COSTS + scenarios["15-Year Mortgage"]["total_interest"]
    all_values["5-Year Payoff"]["housing_cost"] = HOME_VALUE_START + CLOSING_COSTS + scenarios["5-Year Payoff"]["total_interest"]
    all_values["Rent Only"]["housing_cost"] = scenarios["Rent Only"]["total_rent"]  # Just rent, no equity
    
    # Get values for the selected metric
    scenario_values = {}
    is_percentage_metric = False
    
    if metric_choice == "Net Worth":
        for name in all_values:
            scenario_values[name] = all_values[name]["net_worth"]
    elif metric_choice == "Home Equity":
        for name in all_values:
            scenario_values[name] = all_values[name]["equity"]
    elif metric_choice == "Stocks Value":
        for name in all_values:
            scenario_values[name] = all_values[name]["stocks"]
    elif metric_choice == "Total Cash Invested":
        # Show capital as main value, but RANK by return % (best ROI wins)
        for name in all_values:
            scenario_values[name] = all_values[name]["capital"]
    
    # Calculate rankings
    if metric_choice == "Total Cash Invested":
        # For Total Cash Invested, rank by ROI (best return % wins), not by amount invested
        sorted_by_roi = sorted(all_values.items(), key=lambda x: x[1]["return_pct"], reverse=True)
        rankings = {name: rank + 1 for rank, (name, _) in enumerate(sorted_by_roi)}
        winner = sorted_by_roi[0][0]
        winner_value = scenario_values[winner]
        # For "behind" calculation, use ROI difference (percentage points)
        winner_roi = all_values[winner]["return_pct"]
        winner_housing_cost = None
        behind_is_percentage = True
    elif metric_choice == "Home Equity":
        # For Home Equity, rank homeowners by LOWEST housing cost (best deal wins)
        # Rent Only always last (no equity)
        homeowners = [(n, v) for n, v in all_values.items() if n != "Rent Only"]
        sorted_by_cost = sorted(homeowners, key=lambda x: x[1]["housing_cost"], reverse=False)  # Lowest first
        rankings = {name: rank + 1 for rank, (name, _) in enumerate(sorted_by_cost)}
        rankings["Rent Only"] = 4  # Always last - no equity
        winner = sorted_by_cost[0][0]
        winner_value = scenario_values[winner]
        winner_housing_cost = all_values[winner]["housing_cost"]
        winner_roi = None
        behind_is_percentage = False
    else:
        sorted_scenarios = sorted(scenario_values.items(), key=lambda x: x[1], reverse=True)
        rankings = {name: rank + 1 for rank, (name, _) in enumerate(sorted_scenarios)}
        winner = sorted_scenarios[0][0]
        winner_value = sorted_scenarios[0][1]
        winner_roi = None
        winner_housing_cost = None
        behind_is_percentage = False
    
    def build_details(name: str, metric: str) -> list:
        """Build relevant detail lines based on selected metric."""
        v = all_values[name]
        details = []
        
        # Use bright, visible colors for all detail text
        if metric == "Net Worth":
            # Show equity, stocks, and return %
            if name != "Rent Only":
                details.append(("Equity", v["equity"], "#e0e0e0"))
            details.append(("Stocks", v["stocks"], "#93c5fd"))
            return_pct = ((v["net_worth"] - v["capital"]) / v["capital"]) * 100 if v["capital"] > 0 else 0
            details.append(("Return", return_pct, "#86efac" if return_pct > 0 else "#fca5a5"))
        
        elif metric == "Home Equity":
            # Show cost of house (winner = lowest cost)
            details.append(("Cost of House", v["housing_cost"], "#fca5a5"))  # Light red - cost is "bad"
        
        elif metric == "Stocks Value":
            # Show capital invested, net worth
            details.append(("Capital In", v["capital"], "#e0e0e0"))
            details.append(("Net Worth", v["net_worth"], "#93c5fd"))
        
        elif metric == "Total Cash Invested":
            # Show ROI % first (winner criteria), then net worth
            details.append(("Return", v["return_pct"], "#86efac" if v["return_pct"] > 0 else "#fca5a5"))
            details.append(("Net Worth", v["net_worth"], "#93c5fd"))
        
        return details
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Display label for the metric
    display_label = metric_choice
    
    # Helper to render Monte Carlo text
    def render_mc_text(scenario_name):
        if monte_carlo_results:
            pct = monte_carlo_results.get(scenario_name, 0)
            total = monte_carlo_results.get("total_simulations", 500)
            st.markdown(f'<div style="text-align: center; color: #6b7280; font-size: 11px; margin-top: 4px;">Wins {pct:.1f}% in {total} scenarios</div>', unsafe_allow_html=True)
    
    # Helper to calculate "behind" amount
    def get_behind_amount(scenario_name):
        if metric_choice == "Total Cash Invested":
            # Return the ROI difference (percentage points)
            return winner_roi - all_values[scenario_name]["return_pct"]
        elif metric_choice == "Home Equity":
            # For Home Equity, "behind" = how much MORE you paid vs winner (lower cost wins)
            # Rent Only shows their total rent as "behind" since they have $0 equity
            if scenario_name == "Rent Only":
                return all_values[scenario_name]["housing_cost"]  # Total rent paid
            return all_values[scenario_name]["housing_cost"] - winner_housing_cost
        else:
            return winner_value - scenario_values[scenario_name]
    
    # Order: 5-Year, 15-Year, 30-Year, Rent Only (most aggressive to least)
    with col1:
        render_scenario_card(
            "5-Year Payoff",
            scenario_values["5-Year Payoff"],
            display_label,
            rankings["5-Year Payoff"],
            get_behind_amount("5-Year Payoff"),
            build_details("5-Year Payoff", metric_choice),
            is_percentage=is_percentage_metric,
            behind_is_pct=behind_is_percentage
        )
        render_mc_text("5-Year Payoff")
    with col2:
        render_scenario_card(
            "15-Year Mortgage",
            scenario_values["15-Year Mortgage"],
            display_label,
            rankings["15-Year Mortgage"],
            get_behind_amount("15-Year Mortgage"),
            build_details("15-Year Mortgage", metric_choice),
            is_percentage=is_percentage_metric,
            behind_is_pct=behind_is_percentage
        )
        render_mc_text("15-Year Mortgage")
    with col3:
        render_scenario_card(
            "30-Year Mortgage",
            scenario_values["30-Year Mortgage"],
            display_label,
            rankings["30-Year Mortgage"],
            get_behind_amount("30-Year Mortgage"),
            build_details("30-Year Mortgage", metric_choice),
            is_percentage=is_percentage_metric,
            behind_is_pct=behind_is_percentage
        )
        render_mc_text("30-Year Mortgage")
    with col4:
        render_scenario_card(
            "Rent Only",
            scenario_values["Rent Only"],
            display_label,
            rankings["Rent Only"],
            get_behind_amount("Rent Only"),
            build_details("Rent Only", metric_choice),
            is_percentage=is_percentage_metric,
            behind_is_pct=behind_is_percentage
        )
        render_mc_text("Rent Only")


def render_key_insights(
    df: pd.DataFrame,
    scenarios: dict,
    market_return: float,
    market_mode: str,
    monthly_budget_base: float,
    annual_budget_increase: float,
    post_payoff_monthly_budget: float,
    post_payoff_budget_increase: float,
    initial_rent: float,
    annual_rent_increase: float,
    home_appreciation: float,
    view_end_year: int
):
    """
    Render dynamic Key Insights section based on which scenario is winning and WHY.
    Analyzes all input variables to explain the outcome.
    """
    from config import PMT_30YR, PMT_15YR, HIDDEN_COSTS, RATE_15YR, RATE_30YR, HOME_VALUE_START
    
    final_row = df.iloc[-1]
    scenario_values = {
        "30-Year Mortgage": final_row["30-Year Mortgage"],
        "15-Year Mortgage": final_row["15-Year Mortgage"],
        "5-Year Payoff": final_row["5-Year Payoff"],
        "Rent Only": final_row["Rent Only"]
    }
    
    # Sort scenarios by net worth
    sorted_scenarios = sorted(scenario_values.items(), key=lambda x: x[1], reverse=True)
    winner = sorted_scenarios[0][0]
    winner_value = sorted_scenarios[0][1]
    second_place = sorted_scenarios[1][0]
    second_value = sorted_scenarios[1][1]
    margin = winner_value - second_value
    margin_pct = (margin / second_value) * 100 if second_value > 0 else 0
    
    # Calculate key metrics
    annual_budget = monthly_budget_base * 12
    post_payoff_annual = post_payoff_monthly_budget * 12
    annual_invest_30yr = max(0, (monthly_budget_base - PMT_30YR - HIDDEN_COSTS) * 12)
    annual_invest_15yr = max(0, (monthly_budget_base - PMT_15YR - HIDDEN_COSTS) * 12)
    annual_invest_post_payoff = max(0, (post_payoff_monthly_budget - HIDDEN_COSTS) * 12)
    annual_home_costs = HIDDEN_COSTS * 12
    
    # Determine key factors
    high_market = market_return >= 9
    medium_market = 7 <= market_return < 9
    low_market = 0 <= market_return < 7
    negative_market = market_return < 0  # Depression scenario
    
    high_post_payoff = post_payoff_annual > annual_budget * 0.8
    low_post_payoff = post_payoff_annual < annual_budget * 0.5
    
    budget_growing = annual_budget_increase > 0.01
    post_payoff_growing = post_payoff_budget_increase > 0.01
    
    high_rent_growth = annual_rent_increase >= 0.04
    low_rent = initial_rent < 2800
    high_rent = initial_rent > 3500
    
    high_appreciation = home_appreciation >= 0.04
    low_appreciation = 0 <= home_appreciation < 0.03
    negative_appreciation = home_appreciation < 0  # Housing crash scenario
    
    # Market mode description and impact analysis
    if market_mode == "Flat Assumption":
        market_desc = f"a flat {market_return}% annual return"
        market_mode_impact = "Flat returns favor early investors (30-Year) since every year compounds equally."
        market_mode_short = "Flat"
    elif market_mode == "Historical Mapping":
        market_desc = f"historical S&P 500 returns (1995-2024) scaled to average {market_return}%"
        market_mode_impact = "Historical mapping uses real market volatility - early years (1995-2000) had strong gains, which can favor early investors. But the 2000-2002 crash and 2008 recession hurt early large investments."
        market_mode_short = "Historical"
    else:  # Historical Random
        market_desc = f"randomized historical returns averaging {market_return}%"
        market_mode_impact = "Random shuffling means timing is unpredictable - results vary each shuffle. Early payoff scenarios benefit from reduced sequence-of-returns risk."
        market_mode_short = "Random"
    
    st.markdown("## Key Insights")
    
    # Helper to format dollars cleanly (no $ to avoid LaTeX issues in headers)
    def fmt_dollars(amount, use_dollar=True):
        """Format dollar amounts with commas, using k for thousands over 100k"""
        prefix = "$" if use_dollar else ""
        if abs(amount) >= 100000:
            return f"{prefix}{amount/1000:,.0f}k"
        else:
            return f"{prefix}{amount:,.0f}"
    
    # For headers, avoid $ signs which trigger LaTeX
    def fmt_header(amount):
        """Format for headers without $ to avoid LaTeX"""
        if abs(amount) >= 100000:
            return f"{amount/1000:,.0f}k"
        else:
            return f"{amount:,.0f}"
    
    # Determine primary reason for win (short version for header - no special chars)
    def get_primary_reason(winner_name):
        if winner_name == "5-Year Payoff":
            if negative_market:
                return f"avoiding market losses at {market_return}% returns"
            elif low_market:
                return f"interest savings beat market at {market_return}% returns"
            elif high_post_payoff:
                return f"high post payoff investing ({fmt_header(post_payoff_annual)}/yr)"
            else:
                return f"25 years of post payoff investing"
        elif winner_name == "15-Year Mortgage":
            if negative_market:
                return f"less market exposure plus lower rate ({RATE_15YR*100:.1f}%)"
            return f"balance of early investing plus lower {RATE_15YR*100:.1f}% rate"
        elif winner_name == "30-Year Mortgage":
            if negative_market:
                return f"minimizing cash into declining market"
            elif high_market:
                return f"early investing wins at {market_return}% returns"
            else:
                return f"30 years of compounding"
        else:  # Rent Only
            if negative_appreciation:
                return f"avoiding home value decline ({home_appreciation*100:.1f}%/yr)"
            return f"down payment invested from day 1"
    
    primary_reason = get_primary_reason(winner)
    
    # Show depression/crash warning if applicable
    if negative_market or negative_appreciation:
        warning_parts = []
        if negative_market:
            warning_parts.append(f"market decline ({market_return}%/yr)")
        if negative_appreciation:
            warning_parts.append(f"home value decline ({home_appreciation*100:.1f}%/yr)")
        st.error(f"**Depression Scenario Active:** {' and '.join(warning_parts)}. This simulates worst-case economic conditions.")
    
    # =========================================================================
    # 5-YEAR PAYOFF WINS
    # =========================================================================
    if winner == "5-Year Payoff":
        st.success(f"### 5-Year Payoff Wins (+{fmt_header(margin)}) — {primary_reason}")
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Why This Scenario Wins:**")
            reasons = []
            
            # Negative scenario insights
            if negative_market:
                reasons.append(f"• Negative {market_return}% market means less money exposed to declining stocks")
            if negative_appreciation:
                reasons.append(f"• Home values fall {home_appreciation*100:.1f}%/yr, but you still have a roof")
            
            # Market mode specific insight
            if market_mode == "Historical Mapping" and not negative_market:
                reasons.append(f"• Historical mapping includes early 2000s crash which hurts early investors")
            elif market_mode == "Historical Random" and not negative_market:
                reasons.append(f"• Random market timing favors debt-free flexibility")
            elif market_mode == "Flat Assumption" and low_market:
                reasons.append(f"• Steady {market_return}% returns make guaranteed interest savings more valuable")
            
            if low_market and not negative_market:
                reasons.append(f"• {market_return}% market return is close to the {RATE_15YR*100:.1f}% mortgage rate")
            elif medium_market:
                reasons.append(f"• {market_return}% returns aren't high enough to beat 25 years of investing")
            
            if high_post_payoff:
                reasons.append(f"• Post-payoff budget of {fmt_dollars(post_payoff_annual)}/yr invested for 25 years")
            
            if post_payoff_growing:
                reasons.append(f"• Post-payoff budget grows {post_payoff_budget_increase*100:.1f}%/yr")
            
            if high_appreciation:
                reasons.append(f"• Strong {home_appreciation*100:.1f}% home appreciation builds equity")
            
            interest_saved = scenarios['5-Year Payoff']['total_interest']
            reasons.append(f"• {fmt_dollars(interest_saved)} in interest avoided (guaranteed {RATE_15YR*100:.1f}% return)")
            reasons.append(f"• 25 years of investing {fmt_dollars(annual_invest_post_payoff)}/yr")
            
            st.markdown("\n".join(reasons))
        
        with col2:
            st.markdown("**Key Numbers:**")
            interest_saved = scenarios['5-Year Payoff']['total_interest']
            st.markdown(f"""
            - Interest saved: {fmt_dollars(interest_saved)}
            - Years investing post-payoff: 25 years
            - Annual investment after payoff: {fmt_dollars(annual_invest_post_payoff)}
            - Final home value: {fmt_dollars(final_row['Home Value'])}
            """)
            
            st.markdown("**To make 30-Year win:**")
            if market_return < 10:
                st.markdown(f"- Increase market return above ~10%")
            if high_post_payoff:
                st.markdown(f"- Lower post-payoff budget")
    
    # =========================================================================
    # 15-YEAR MORTGAGE WINS
    # =========================================================================
    elif winner == "15-Year Mortgage":
        st.success(f"### 15-Year Mortgage Wins (+{fmt_header(margin)}) — {primary_reason}")
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Why This Scenario Wins:**")
            reasons = []
            
            # Market mode specific insight
            if market_mode == "Historical Mapping":
                reasons.append(f"• Historical mapping catches 1995-2000 gains early, then 2010s bull market post-payoff")
            elif market_mode == "Historical Random":
                reasons.append(f"• Balanced approach hedges against bad early market sequences")
            elif market_mode == "Flat Assumption":
                reasons.append(f"• Steady {market_return}% returns reward balanced investment timeline")
            
            interest_saved = scenarios['30-Year Mortgage']['total_interest'] - scenarios['15-Year Mortgage']['total_interest']
            reasons.append(f"• Lower rate ({RATE_15YR*100:.1f}% vs {RATE_30YR*100:.1f}%) saves {fmt_dollars(interest_saved)} in interest")
            
            if medium_market:
                reasons.append(f"• {market_return}% returns balance early investment vs interest savings")
            
            reasons.append(f"• Best of both: {fmt_dollars(annual_invest_15yr)}/yr early + 15 years aggressive investing")
            
            if high_post_payoff:
                reasons.append(f"• High post-payoff budget of {fmt_dollars(post_payoff_annual)}/yr for 15 years")
            
            st.markdown("\n".join(reasons))
        
        with col2:
            st.markdown("**Key Numbers:**")
            interest_paid_15 = scenarios['15-Year Mortgage']['total_interest']
            st.markdown(f"""
            - Interest paid: {fmt_dollars(interest_paid_15)}
            - Early investment (Yrs 1-15): {fmt_dollars(annual_invest_15yr)}/yr
            - Post-payoff investment: {fmt_dollars(annual_invest_post_payoff)}/yr
            - Years investing post-payoff: 15 years
            """)
            
            st.markdown("**Close race with:**")
            st.markdown(f"- {second_place}: only {fmt_dollars(margin)} behind")
    
    # =========================================================================
    # 30-YEAR MORTGAGE WINS
    # =========================================================================
    elif winner == "30-Year Mortgage":
        st.success(f"### 30-Year Mortgage Wins (+{fmt_header(margin)}) — {primary_reason}")
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Why This Scenario Wins:**")
            reasons = []
            
            # Market mode specific insight
            if market_mode == "Historical Mapping":
                reasons.append(f"• Historical mapping: 1995-2000 bull market boosts early investments")
            elif market_mode == "Historical Random":
                reasons.append(f"• This shuffle favored early years with strong returns")
            elif market_mode == "Flat Assumption":
                reasons.append(f"• Steady {market_return}% returns maximize early investment compounding")
            
            if high_market:
                reasons.append(f"• {market_return}% returns beat {RATE_30YR*100:.1f}% mortgage rate, so investing wins")
            elif medium_market:
                reasons.append(f"• {market_return}% returns high enough for early investment advantage")
            
            reasons.append(f"• Maximum early investing: {fmt_dollars(annual_invest_30yr)}/yr from day 1")
            reasons.append(f"• 30 years of compounding with {market_desc}")
            
            if low_post_payoff:
                reasons.append(f"• Lower post-payoff budget reduces early payoff advantage")
            
            st.markdown("\n".join(reasons))
        
        with col2:
            st.markdown("**Key Numbers:**")
            interest_paid_30 = scenarios['30-Year Mortgage']['total_interest']
            total_invested_30 = scenarios['30-Year Mortgage']['total_invested']
            st.markdown(f"""
            - Interest paid: {fmt_dollars(interest_paid_30)}
            - Annual investment (30 yrs): {fmt_dollars(annual_invest_30yr)}/yr
            - Total invested in stocks: {fmt_dollars(total_invested_30)}
            """)
            
            st.markdown("**To make 5-Year win:**")
            suggestions = []
            if market_return > 7:
                suggestions.append(f"- Lower market return below ~7%")
            if not high_post_payoff:
                suggestions.append(f"- Increase post-payoff budget")
            if not post_payoff_growing:
                suggestions.append(f"- Add post-payoff budget growth")
            st.markdown("\n".join(suggestions) if suggestions else "- Significantly reduce market return")
    
    # =========================================================================
    # RENT ONLY WINS
    # =========================================================================
    elif winner == "Rent Only":
        st.warning(f"### Rent Only Wins (+{fmt_header(margin)}) — {primary_reason}")
        
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Why This Scenario Wins (Unusual!):**")
            reasons = []
            
            # Market mode specific insight
            if market_mode == "Historical Mapping":
                reasons.append(f"• Historical 1995-2000 gains compound heavily on down payment")
            elif market_mode == "Historical Random":
                reasons.append(f"• This shuffle favored large early lump-sum investing")
            elif market_mode == "Flat Assumption":
                reasons.append(f"• Steady {market_return}% returns maximize down payment compounding")
            
            if high_market:
                reasons.append(f"• {market_return}% returns make investing beat equity growth")
            
            if low_rent:
                reasons.append(f"• Low {fmt_dollars(initial_rent)}/mo rent leaves more for investing")
            
            if low_appreciation:
                reasons.append(f"• {home_appreciation*100:.1f}% home appreciation is too slow to compete")
            
            if not high_rent_growth:
                reasons.append(f"• {annual_rent_increase*100:.1f}%/yr rent growth keeps costs manageable")
            
            down_payment_total = DOWN_PAYMENT + CLOSING_COSTS
            reasons.append(f"• {fmt_dollars(down_payment_total)} invested immediately and compounding")
            
            st.markdown("\n".join(reasons))
        
        with col2:
            st.markdown("**Reality Check:**")
            total_rent = scenarios['Rent Only']['total_rent']
            final_rent = initial_rent * ((1 + annual_rent_increase) ** view_end_year)
            st.markdown(f"""
            - Total rent paid: {fmt_dollars(total_rent)} over {view_end_year} years
            - Final rent: {fmt_dollars(final_rent)}/mo
            - No equity built
            
            **Risks not modeled:**
            - Rent increases can be unpredictable
            - No housing security
            - Landlord can sell or not renew
            """)
            
            st.markdown("**To make ownership win:**")
            st.markdown(f"- Increase home appreciation above {home_appreciation*100:.1f}%")
            st.markdown(f"- Increase rent growth assumption")
    
    # =========================================================================
    # SETTINGS SUMMARY
    # =========================================================================
    with st.expander("Current Settings Summary"):
        st.caption(f"Growth Mode Impact: {market_mode_impact}")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(f"""
            **Market Assumptions:**
            - Mode: {market_mode}
            - Return: {market_return}%/yr
            - Home Appreciation: {home_appreciation*100:.1f}%/yr
            """)
        with col2:
            st.markdown(f"""
            **Budget Settings:**
            - Annual Budget: {fmt_dollars(annual_budget)}
            - Budget Growth: {annual_budget_increase*100:.1f}%/yr
            - Post-Payoff Budget: {fmt_dollars(post_payoff_annual)}
            - Post-Payoff Growth: {post_payoff_budget_increase*100:.1f}%/yr
            """)
        with col3:
            final_rent = initial_rent * ((1 + annual_rent_increase) ** view_end_year)
            st.markdown(f"""
            **Rent Assumptions:**
            - Initial Rent: {fmt_dollars(initial_rent)}/mo
            - Rent Growth: {annual_rent_increase*100:.1f}%/yr
            - Final Rent (Yr {view_end_year}): {fmt_dollars(final_rent)}/mo
            """)


def render_capital_breakdown_table(scenarios: dict, final_home_value: float):
    """
    Render the detailed breakdown table showing capital invested vs final value.
    
    Args:
        scenarios: Final scenario state dict from simulation
        final_home_value: Final appreciated home value
    
    Returns:
        DataFrame for display (also renders it)
    """
    # Order: 5-Year, 15-Year, 30-Year, Rent Only (matches cards)
    scenario_order = ["5-Year Payoff", "15-Year Mortgage", "30-Year Mortgage", "Rent Only"]
    
    capital_data = []
    for name in scenario_order:
        if name not in scenarios:
            continue
        s = scenarios[name]
        if name == "Rent Only":
            capital_data.append({
                "Scenario": name,
                "Total Capital Invested": s["total_invested"],  # Stock contributions
                "Housing Capital": s["total_rent"],  # Rent paid (no equity gained)
                "Final Investment Value": s["invested"],
                "Investment Gain": s["invested"] - s["total_invested"],
                "Home Equity": 0,
                "Rent Paid": s["total_rent"]
            })
        else:
            from config import DOWN_PAYMENT, CLOSING_COSTS, HIDDEN_COSTS, LOAN_AMOUNT
            # Housing capital = ALL money spent on housing:
            # - Down payment + closing costs (upfront)
            # - Full loan amount (principal, which becomes equity)
            # - Total interest paid (goes to bank, no equity)
            # - Hidden costs over 30 years (property tax, insurance, repairs, HOA)
            housing_capital = (DOWN_PAYMENT + CLOSING_COSTS + LOAN_AMOUNT + 
                             s["total_interest"] + (HIDDEN_COSTS * 12 * 30))
            capital_data.append({
                "Scenario": name,
                "Total Capital Invested": s["total_invested"],  # Stock contributions only
                "Housing Capital": housing_capital,  # All money spent on housing
                "Final Investment Value": s["invested"],
                "Investment Gain": s["invested"] - s["total_invested"],
                "Home Equity": final_home_value,
                "Rent Paid": s["total_interest"]  # Interest = "rent" (non-equity housing cost)
            })
    
    capital_df = pd.DataFrame(capital_data)
    
    # Format for display
    display_df = capital_df.copy()
    for col in display_df.columns:
        if col != "Scenario":
            display_df[col] = display_df[col].apply(lambda x: f"${x:,.0f}")
    
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    return capital_df  # Return unformatted for charting




def render_monte_carlo_results(win_percentages: dict, view_end_year: int):
    """
    Display Monte Carlo simulation results showing how often each scenario wins.
    
    Args:
        win_percentages: Dict from run_monte_carlo() with scenario win %s
        view_end_year: The year being compared
    """
    st.markdown("---")
    st.markdown(f"### Monte Carlo Analysis (Year {2025 + view_end_year})")
    st.caption(f"Based on {win_percentages.get('total_simulations', 0):,} random shuffles of historical S&P 500 returns (1995-2024)")
    
    # Sort by win percentage
    scenarios = ["30-Year Mortgage", "15-Year Mortgage", "5-Year Payoff", "Rent Only"]
    sorted_scenarios = sorted(scenarios, key=lambda x: win_percentages.get(x, 0), reverse=True)
    
    cols = st.columns(4)
    
    for i, scenario in enumerate(sorted_scenarios):
        pct = win_percentages.get(scenario, 0)
        color = SCENARIO_COLORS.get(scenario, "#6b7280")
        
        with cols[i]:
            # Trophy for highest, medal for others
            if i == 0 and pct > 0:
                medal = "🏆"
            elif i == 1 and pct > 0:
                medal = "🥈"
            elif i == 2 and pct > 0:
                medal = "🥉"
            else:
                medal = ""
            
            st.markdown(f"""
            <div style="
                background: linear-gradient(135deg, {color}15, {color}30);
                border: 2px solid {color};
                border-radius: 12px;
                padding: 16px;
                text-align: center;
                height: 100%;
            ">
                <div style="font-size: 28px; font-weight: bold; color: {color};">
                    {medal} {pct:.1f}%
                </div>
                <div style="font-size: 13px; color: #9ca3af; margin-top: 4px;">
                    {scenario}
                </div>
                <div style="font-size: 11px; color: #6b7280; margin-top: 2px;">
                    wins {int(pct * win_percentages.get('total_simulations', 0) / 100)} of {win_percentages.get('total_simulations', 0)} times
                </div>
            </div>
            """, unsafe_allow_html=True)


def render_historical_mapping_table(market_mode: str, market_return: float, historical_scale: float, shuffled_returns: dict = None):
    """
    Render the historical S&P 500 mapping table when in Historical Mapping or Random mode.
    
    Args:
        market_mode: Current market mode selection
        market_return: Target market return percentage
        historical_scale: Scale factor being applied
        shuffled_returns: For Historical Random mode - dict mapping sim_year to return percentage
    """
    if market_mode == "Historical Mapping":
        with st.expander("Historical S&P 500 Mapping (1995-2024 to 2026-2055)"):
            st.markdown(f"**Scaling Factor:** {historical_scale:.2f}x (to achieve {market_return}% average)")
            
            mapping_data = []
            for sim_year in range(2026, 2056):
                hist_year = 1995 + (sim_year - 2026)
                orig_return = SP500_HISTORICAL[hist_year]
                scaled_return = orig_return * historical_scale
                mapping_data.append({
                    "Sim Year": sim_year,
                    "Historical Year": hist_year,
                    "Original Return": f"{orig_return:.1f}%",
                    "Scaled Return": f"{scaled_return:.1f}%"
                })
            
            mapping_df = pd.DataFrame(mapping_data)
            st.dataframe(mapping_df, use_container_width=True, hide_index=True, height=300)
    
    elif market_mode == "Historical Random" and shuffled_returns:
        with st.expander("Shuffled Historical Returns (Random Sequence)"):
            st.markdown(f"**Scaling Factor:** {historical_scale:.2f}x (to achieve {market_return}% average)")
            st.caption("Click the shuffle button in sidebar to see different outcomes!")
            
            mapping_data = []
            for sim_year in range(2026, 2056):
                orig_return = shuffled_returns.get(sim_year, 0)
                scaled_return = orig_return * historical_scale
                mapping_data.append({
                    "Sim Year": sim_year,
                    "Original Return": f"{orig_return:.1f}%",
                    "Scaled Return": f"{scaled_return:.1f}%"
                })
            
            mapping_df = pd.DataFrame(mapping_data)
            st.dataframe(mapping_df, use_container_width=True, hide_index=True, height=300)


def render_header():
    """Render the main page header with property info."""
    st.title("Mortgage vs Investment Calculator")
    st.markdown(f"**Your House**: {PROPERTY_ADDRESS} | **Purchased**: {PURCHASE_DATE} | **Price**: ${HOME_VALUE_START:,}")
