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
    PROPERTY_ADDRESS, PURCHASE_DATE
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
    details: list = None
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
    
    MODIFICATION GUIDE:
    - To change card styling: Modify the CSS in the markdown strings below
    - To add new metrics: Add to details list
    """
    details = details or []
    
    # Build details HTML
    details_html = ""
    for label, value, color in details:
        if isinstance(value, (int, float)):
            if "%" in label or label == "Return":
                details_html += f'<div style="color: {color}; font-size: 12px;">{label}: {value:+.1f}%</div>'
            else:
                details_html += f'<div style="color: {color}; font-size: 12px;">{label}: ${value:,.0f}</div>'
        else:
            details_html += f'<div style="color: {color}; font-size: 12px;">{label}: {value}</div>'
    
    if rank == 1:
        # Winner card - green gradient
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #1a472a 0%, #2d5a3d 100%); padding: 15px; border-radius: 12px; border: 2px solid #4ade80;">
            <div style="color: #4ade80; font-size: 12px; font-weight: 600; margin-bottom: 2px;">🏆 {name}</div>
            <div style="color: #6b7280; font-size: 10px; margin-bottom: 4px;">{metric_label}</div>
            <div style="color: white; font-size: 28px; font-weight: 700; margin-bottom: 8px;">${main_value:,.0f}</div>
            <div style="color: #4ade80; font-size: 13px; font-weight: 600; margin-bottom: 6px;">WINNER</div>
            {details_html}
        </div>
        """, unsafe_allow_html=True)
    else:
        # Non-winner card - dark gray
        rank_color = "#c0c0c0" if rank == 2 else "#cd7f32" if rank == 3 else "#9ca3af"
        st.markdown(f"""
        <div style="background: #1f2937; padding: 15px; border-radius: 12px; border: 1px solid #374151;">
            <div style="color: #9ca3af; font-size: 12px; font-weight: 600; margin-bottom: 2px;">{name}</div>
            <div style="color: #6b7280; font-size: 10px; margin-bottom: 4px;">{metric_label}</div>
            <div style="color: white; font-size: 28px; font-weight: 700; margin-bottom: 8px;">${main_value:,.0f}</div>
            <div style="color: {rank_color}; font-size: 12px; font-weight: 500; margin-bottom: 6px;">{RANK_LABELS[rank]} → ${behind_amount:,.0f} behind</div>
            {details_html}
        </div>
        """, unsafe_allow_html=True)


def render_winner_cards(df: pd.DataFrame, scenarios: dict, view_end_year: int = 30, metric_choice: str = "Net Worth"):
    """
    Render all four scenario cards in columns with rankings based on selected metric.
    
    Args:
        df: Simulation results DataFrame (filtered to view range)
        scenarios: Final scenario state dict from simulation
        view_end_year: The end year of the view range (0-30)
        metric_choice: Which metric to rank by ("Net Worth", "Home Equity", "Stocks Value", "Total Cash Invested")
    """
    # Use the last row of the (possibly filtered) dataframe
    final_row = df.iloc[-1]
    
    # Map metric choice to column names
    metric_columns = {
        "Net Worth": {
            "30-Year Mortgage": "30-Year Mortgage",
            "15-Year Mortgage": "15-Year Mortgage",
            "5-Year Payoff": "5-Year Payoff",
            "Rent Only": "Rent Only",
        },
        "Home Equity": {
            "30-Year Mortgage": "30yr_equity",
            "15-Year Mortgage": "15yr_equity",
            "5-Year Payoff": "5yr_equity",
            "Rent Only": None,  # No equity for renters
        },
        "Stocks Value": {
            "30-Year Mortgage": "30yr_invested",
            "15-Year Mortgage": "15yr_invested",
            "5-Year Payoff": "5yr_invested",
            "Rent Only": "rent_invested",
        },
        "Total Cash Invested": {
            "30-Year Mortgage": "30yr_capital",
            "15-Year Mortgage": "15yr_capital",
            "5-Year Payoff": "5yr_capital",
            "Rent Only": "rent_capital",
        },
    }
    
    # Get values for the selected metric
    cols = metric_columns[metric_choice]
    scenario_values = {}
    for name, col in cols.items():
        if col is None:
            scenario_values[name] = 0  # Rent has no equity
        else:
            scenario_values[name] = final_row[col]
    
    # Calculate rankings based on selected metric
    sorted_scenarios = sorted(scenario_values.items(), key=lambda x: x[1], reverse=True)
    rankings = {name: rank + 1 for rank, (name, _) in enumerate(sorted_scenarios)}
    winner = sorted_scenarios[0][0]
    winner_value = sorted_scenarios[0][1]
    
    # Get all values we need for details
    all_values = {
        "30-Year Mortgage": {
            "net_worth": final_row["30-Year Mortgage"],
            "equity": final_row["30yr_equity"],
            "stocks": final_row["30yr_invested"],
            "capital": final_row["30yr_capital"] + DOWN_PAYMENT + CLOSING_COSTS + (HIDDEN_COSTS * view_end_year * 12),
        },
        "15-Year Mortgage": {
            "net_worth": final_row["15-Year Mortgage"],
            "equity": final_row["15yr_equity"],
            "stocks": final_row["15yr_invested"],
            "capital": final_row["15yr_capital"] + DOWN_PAYMENT + CLOSING_COSTS + (HIDDEN_COSTS * view_end_year * 12),
        },
        "5-Year Payoff": {
            "net_worth": final_row["5-Year Payoff"],
            "equity": final_row["5yr_equity"],
            "stocks": final_row["5yr_invested"],
            "capital": final_row["5yr_capital"] + DOWN_PAYMENT + CLOSING_COSTS + (HIDDEN_COSTS * view_end_year * 12),
        },
        "Rent Only": {
            "net_worth": final_row["Rent Only"],
            "equity": 0,
            "stocks": final_row["rent_invested"],
            "capital": final_row["rent_capital"],
        },
    }
    
    def build_details(name: str, metric: str) -> list:
        """Build relevant detail lines based on selected metric."""
        v = all_values[name]
        details = []
        
        if metric == "Net Worth":
            # Show equity, stocks, and return %
            if name != "Rent Only":
                details.append(("Equity", v["equity"], "#9ca3af"))
            details.append(("Stocks", v["stocks"], "#60a5fa"))
            return_pct = ((v["net_worth"] - v["capital"]) / v["capital"]) * 100 if v["capital"] > 0 else 0
            details.append(("Return", return_pct, "#4ade80" if return_pct > 0 else "#ef4444"))
        
        elif metric == "Home Equity":
            # Show net worth, stocks
            details.append(("Net Worth", v["net_worth"], "#9ca3af"))
            details.append(("Stocks", v["stocks"], "#60a5fa"))
        
        elif metric == "Stocks Value":
            # Show capital invested, gain
            details.append(("Capital In", v["capital"], "#9ca3af"))
            gain = v["stocks"] - (v["capital"] - (HIDDEN_COSTS * view_end_year * 12) - DOWN_PAYMENT - CLOSING_COSTS if name != "Rent Only" else v["capital"])
            if name == "Rent Only":
                gain = v["stocks"] - v["capital"]
            details.append(("Net Worth", v["net_worth"], "#60a5fa"))
        
        elif metric == "Total Cash Invested":
            # Show net worth and return
            details.append(("Net Worth", v["net_worth"], "#9ca3af"))
            return_pct = ((v["net_worth"] - v["capital"]) / v["capital"]) * 100 if v["capital"] > 0 else 0
            details.append(("Return", return_pct, "#4ade80" if return_pct > 0 else "#ef4444"))
        
        return details
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        render_scenario_card(
            "30-Year Mortgage",
            scenario_values["30-Year Mortgage"],
            metric_choice,
            rankings["30-Year Mortgage"],
            winner_value - scenario_values["30-Year Mortgage"],
            build_details("30-Year Mortgage", metric_choice)
        )
    with col2:
        render_scenario_card(
            "15-Year Mortgage",
            scenario_values["15-Year Mortgage"],
            metric_choice,
            rankings["15-Year Mortgage"],
            winner_value - scenario_values["15-Year Mortgage"],
            build_details("15-Year Mortgage", metric_choice)
        )
    with col3:
        render_scenario_card(
            "5-Year Payoff",
            scenario_values["5-Year Payoff"],
            metric_choice,
            rankings["5-Year Payoff"],
            winner_value - scenario_values["5-Year Payoff"],
            build_details("5-Year Payoff", metric_choice)
        )
    with col4:
        render_scenario_card(
            "Rent Only",
            scenario_values["Rent Only"],
            metric_choice,
            rankings["Rent Only"],
            winner_value - scenario_values["Rent Only"],
            build_details("Rent Only", metric_choice)
        )


def render_key_insights(df: pd.DataFrame, market_return: float, monthly_budget_base: float):
    """
    Render dynamic Key Insights section based on which scenario is winning.
    
    Args:
        df: Simulation results DataFrame
        market_return: Current market return percentage from slider
        monthly_budget_base: Current monthly budget from slider
    
    MODIFICATION GUIDE:
    - To add insights for new scenarios: Add new elif branch
    - To change insight text: Modify the st.markdown() content below
    """
    from config import PMT_30YR, HIDDEN_COSTS
    
    final_row = df.iloc[-1]
    scenario_values = {
        "30-Year Mortgage": final_row["30-Year Mortgage"],
        "15-Year Mortgage": final_row["15-Year Mortgage"],
        "5-Year Payoff": final_row["5-Year Payoff"],
        "Rent Only": final_row["Rent Only"]
    }
    winner = max(scenario_values, key=scenario_values.get)
    
    st.header("🔑 Key Insights")
    
    annual_invest_30yr = (monthly_budget_base - PMT_30YR - HIDDEN_COSTS) * 12
    annual_invest_after_payoff = (monthly_budget_base - HIDDEN_COSTS) * 12
    
    if winner == "30-Year Mortgage":
        st.success(f"### 🏆 Why 30-Year Mortgage Wins at {market_return}% Market Return")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
            **The Power of Early Investment:**
            - In Years 1-5, the 30-year person invests **${annual_invest_30yr:,.0f}/year**
            - This money compounds at **{market_return}%** for the full 30 years
            - Time in market > Timing the market
            
            **The Math:**
            - Lower monthly payment = More to invest early
            - Early dollars have more time to grow
            - At {market_return}% return, market gains beat interest savings
            """)
        with col2:
            st.markdown(f"""
            **To make 5-Year Payoff win:**
            - Lower the market return slider below **~{RATE_15YR*100:.1f}%**
            - When market return ≈ mortgage rate, paying off fast wins
            - The "guaranteed" return of avoiding interest becomes competitive
            """)
    
    elif winner == "15-Year Mortgage":
        st.success(f"### 🏆 Why 15-Year Mortgage Wins")
        st.markdown(f"""
        **The Balance:**
        - Lower interest rate (6.5% vs 7%) saves money on interest
        - After 15 years, invests **${annual_invest_after_payoff:,.0f}/year** for remaining 15 years
        - At current {market_return}% return, this balances well against 30-year
        """)
    
    elif winner == "5-Year Payoff":
        st.success(f"### 🏆 Why 5-Year Payoff Wins at {market_return}% Market Return")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"""
            **The Guaranteed Return:**
            - Paying off mortgage = guaranteed {RATE_15YR*100:.1f}% return (interest avoided)
            - At {market_return}% market return, this is competitive
            - After 5 years, invests **${annual_invest_after_payoff:,.0f}/year** for 25 years
            """)
        with col2:
            st.markdown(f"""
            **Additional Benefits:**
            - Zero debt = Zero risk from market downturns
            - Full ownership in 5 years provides financial security
            - 25 years of aggressive investing with no mortgage payment
            """)
    
    elif winner == "Rent Only":
        st.warning(f"### 🏆 Why Rent Only Wins")
        st.markdown(f"""
        **Rare Scenario - Check Your Assumptions:**
        - This usually only wins with very high market returns AND low rent
        - Down payment (${DOWN_PAYMENT + CLOSING_COSTS:,}) invested immediately compounds for 30 years
        
        **Reality Check:** Rent typically increases faster than assumed, making this scenario less likely in practice.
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
    capital_data = []
    for name, s in scenarios.items():
        if name == "Rent Only":
            capital_data.append({
                "Scenario": name,
                "Total Capital Invested": s["total_invested"],
                "Final Investment Value": s["invested"],
                "Investment Gain": s["invested"] - s["total_invested"],
                "Home Equity": 0,
                "Total Interest Paid": 0,
                "Total Rent Paid": s["total_rent"]
            })
        else:
            capital_data.append({
                "Scenario": name,
                "Total Capital Invested": s["total_invested"],
                "Final Investment Value": s["invested"],
                "Investment Gain": s["invested"] - s["total_invested"],
                "Home Equity": final_home_value,
                "Total Interest Paid": s["total_interest"],
                "Total Rent Paid": 0
            })
    
    capital_df = pd.DataFrame(capital_data)
    
    # Format for display
    display_df = capital_df.copy()
    for col in display_df.columns:
        if col != "Scenario":
            display_df[col] = display_df[col].apply(lambda x: f"${x:,.0f}")
    
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    return capital_df  # Return unformatted for charting


def render_fixed_parameters(monthly_budget_base: float, budget_increase: float):
    """
    Render the expandable Fixed Parameters reference section.
    
    Args:
        monthly_budget_base: Current monthly budget
        budget_increase: Annual budget increase percentage
    
    MODIFICATION GUIDE:
    - To add new parameters: Add rows to the markdown table below
    - Values come from config.py - import them if needed
    """
    from config import MIN_BUDGET
    
    with st.expander("📌 Fixed Parameters (Your Actual Numbers)"):
        st.markdown(f"""
        | Parameter | Value |
        |-----------|-------|
        | Home Purchase Price | ${HOME_VALUE_START:,} |
        | Down Payment (15%) | ${DOWN_PAYMENT:,} |
        | Closing Costs | ${CLOSING_COSTS:,} |
        | Loan Amount | $424,500 |
        | 30-Year Rate | 7.0% |
        | 15-Year Rate | 6.5% |
        | 30-Year Monthly Payment | $2,824.21 |
        | 15-Year Monthly Payment | $3,697.85 |
        | Property Tax | $500/month |
        | Insurance | $200/month |
        | Repairs/Maintenance | $200/month |
        | HOA | $29.17/month |
        | Hidden Costs Total | ${HIDDEN_COSTS:,.2f}/month |
        | **Minimum Budget Required** | ${MIN_BUDGET:,.2f}/month |
        | **Current Budget (adjustable)** | ${monthly_budget_base:,.0f}/month |
        | **Budget Annual Increase** | {budget_increase:.1f}% |
        """)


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
        with st.expander("📈 Historical S&P 500 Mapping (1995-2024 → 2026-2055)"):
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
        with st.expander("🔀 Shuffled Historical Returns (Random Sequence)"):
            st.markdown(f"**Scaling Factor:** {historical_scale:.2f}x (to achieve {market_return}% average)")
            st.caption("Click 🔀 in sidebar to shuffle again and see different outcomes!")
            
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
    st.title("🏠 Mortgage vs Investment Calculator")
    st.markdown(f"**Your House**: {PROPERTY_ADDRESS} | **Purchased**: {PURCHASE_DATE} | **Price**: ${HOME_VALUE_START:,}")
