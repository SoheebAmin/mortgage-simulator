"""
UI_SIDEBAR.PY - All sidebar controls and user inputs

=============================================================================
AI ASSISTANT GUIDE - WHEN TO MODIFY THIS FILE:
=============================================================================
- Adding new sliders or controls to the sidebar
- Changing slider ranges, defaults, or labels
- Adding new input sections (e.g., "Advanced Options")
- Modifying help text for controls
- Adding toggles for new features

This file returns a UserInputs dataclass with all user selections.
The main app.py uses these values to run the simulation.
=============================================================================
"""

import streamlit as st
from dataclasses import dataclass
from config import (
    SLIDER_DEFAULTS, MIN_BUDGET, DEFAULT_BUDGET, HISTORICAL_AVG
)


@dataclass
class UserInputs:
    """
    Container for all user inputs from the sidebar.
    Add new fields here when adding new controls.
    """
    # Market settings
    market_mode: str              # "Flat Assumption" or "Historical Mapping"
    market_return: float          # Annual return percentage (e.g., 10.4)
    annual_invest_return: float   # As decimal (e.g., 0.104)
    historical_scale: float       # Scale factor for historical mapping
    
    # Home appreciation
    home_appreciation: float      # Annual percentage (e.g., 3.8)
    annual_home_appreciation: float  # As decimal
    
    # Rent settings
    initial_rent: float           # Monthly rent in dollars
    rent_increase: float          # Annual percentage (e.g., 3.5)
    annual_rent_increase: float   # As decimal
    
    # Budget settings
    monthly_budget_base: float    # Monthly budget in dollars
    budget_increase: float        # Annual percentage (e.g., 0.0)
    annual_budget_increase: float # As decimal


def render_sidebar() -> UserInputs:
    """
    Render all sidebar controls and return user selections.
    
    Returns:
        UserInputs dataclass with all user selections
    
    MODIFICATION GUIDE:
    - To add a new slider: Add it in the appropriate section below,
      then add the field to UserInputs dataclass and return statement
    - To add a new section: Create a new st.sidebar.subheader() block
    """
    
    st.sidebar.header("📊 Adjust Assumptions")
    
    # ==========================================================================
    # INVESTMENT & APPRECIATION
    # ==========================================================================
    st.sidebar.subheader("Investment & Appreciation")
    
    market_mode = st.sidebar.radio(
        "Market Return Mode",
        ["Flat Assumption", "Historical Mapping"],
        horizontal=True,
        help="Flat: Same return every year. Historical: Uses actual S&P 500 returns from 1995-2024 mapped to 2026-2055."
    )
    
    s = SLIDER_DEFAULTS["market_return"]
    market_return = st.sidebar.slider(
        "Annual Market Return (%)",
        min_value=s["min"], max_value=s["max"], value=s["default"], step=s["step"],
        help="Flat: This exact rate each year. Historical: Scales all historical returns so average equals this value."
    )
    
    s = SLIDER_DEFAULTS["home_appreciation"]
    home_appreciation = st.sidebar.slider(
        "Annual Home Appreciation (%)",
        min_value=s["min"], max_value=s["max"], value=s["default"], step=s["step"],
        help="Oakville, MO historical average is ~3.8%"
    )
    
    # ==========================================================================
    # RENT ASSUMPTIONS
    # ==========================================================================
    st.sidebar.subheader("Rent Assumptions (Scenario 4)")
    
    s = SLIDER_DEFAULTS["initial_rent"]
    initial_rent = st.sidebar.slider(
        "Initial Monthly Rent ($)",
        min_value=s["min"], max_value=s["max"], value=s["default"], step=s["step"],
        help="Market rate for a 4BR ~3,800 sq ft in Oakville, MO"
    )
    
    s = SLIDER_DEFAULTS["rent_increase"]
    rent_increase = st.sidebar.slider(
        "Annual Rent Increase (%)",
        min_value=s["min"], max_value=s["max"], value=s["default"], step=s["step"],
        help="Historical average rent increase is 3-4%"
    )
    
    # ==========================================================================
    # HOUSING/INVESTMENT BUDGET
    # ==========================================================================
    st.sidebar.subheader("💵 Housing/Investment Budget")
    st.sidebar.caption(f"Min: ${MIN_BUDGET:,.0f}/mo (covers 15-yr mortgage + costs)")
    
    s = SLIDER_DEFAULTS["monthly_budget"]
    monthly_budget_base = st.sidebar.slider(
        "Monthly Budget ($)",
        min_value=s["min"], max_value=s["max"], value=s["default"], step=s["step"],
        help=f"Total cash available for housing OR investment each month. Default ${DEFAULT_BUDGET:,.0f} is your 5-year aggressive payoff amount."
    )
    
    s = SLIDER_DEFAULTS["budget_increase"]
    budget_increase = st.sidebar.slider(
        "Annual Budget Increase (%)",
        min_value=s["min"], max_value=s["max"], value=s["default"], step=s["step"],
        help="Simulates income growth. Budget increases by this % each year."
    )
    
    # ==========================================================================
    # CONVERT TO DECIMALS AND CALCULATE DERIVED VALUES
    # ==========================================================================
    annual_invest_return = market_return / 100
    annual_home_appreciation = home_appreciation / 100
    annual_rent_increase = rent_increase / 100
    annual_budget_increase = budget_increase / 100
    historical_scale = market_return / HISTORICAL_AVG
    
    return UserInputs(
        market_mode=market_mode,
        market_return=market_return,
        annual_invest_return=annual_invest_return,
        historical_scale=historical_scale,
        home_appreciation=home_appreciation,
        annual_home_appreciation=annual_home_appreciation,
        initial_rent=initial_rent,
        rent_increase=rent_increase,
        annual_rent_increase=annual_rent_increase,
        monthly_budget_base=monthly_budget_base,
        budget_increase=budget_increase,
        annual_budget_increase=annual_budget_increase,
    )
