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
import random
from dataclasses import dataclass, field
from typing import Optional
from config import (
    SLIDER_DEFAULTS, MIN_BUDGET, DEFAULT_BUDGET, HISTORICAL_AVG, SP500_HISTORICAL,
    HIDDEN_COSTS
)


@dataclass
class UserInputs:
    """
    Container for all user inputs from the sidebar.
    Add new fields here when adding new controls.
    """
    # Market settings
    market_mode: str              # "Flat Assumption", "Historical Mapping", or "Historical Random"
    market_return: float          # Annual return percentage (e.g., 10.4)
    annual_invest_return: float   # As decimal (e.g., 0.104)
    historical_scale: float       # Additive shift for historical mapping (allows negative returns)
    shuffled_returns: Optional[dict] = None  # For Historical Random mode: {sim_year: return_pct}
    
    # View range (which years to display/compare)
    view_start_year: int = 0      # 0 = Year 0 (2025), 1 = Year 1 (2026), etc.
    view_end_year: int = 30       # 30 = Year 30 (2055)
    
    # Home appreciation
    home_appreciation: float = 0.0      # Annual percentage (e.g., 3.8)
    annual_home_appreciation: float = 0.0  # As decimal
    
    # Rent settings
    initial_rent: float = 0.0           # Monthly rent in dollars
    rent_increase: float = 0.0          # Annual percentage (e.g., 3.5)
    annual_rent_increase: float = 0.0   # As decimal
    
    # Budget settings
    monthly_budget_base: float = 0.0    # Monthly budget in dollars
    budget_increase: float = 0.0        # Annual percentage (e.g., 0.0)
    annual_budget_increase: float = 0.0 # As decimal
    
    # Post-payoff budget settings (Advanced)
    post_payoff_budget: float = 0.0           # Monthly budget after mortgage paid off
    post_payoff_budget_increase: float = 0.0  # Annual percentage
    annual_post_payoff_increase: float = 0.0  # As decimal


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
        ["Flat Assumption", "Historical Mapping", "Historical Random"],
        horizontal=False,
        help="""
        **Flat Assumption:** Same return every year (predictable growth).
        
        **Historical Mapping:** Uses actual S&P 500 returns from 1995-2024 mapped sequentially to 2026-2055. Shows realistic volatility including crashes (2008→2033).
        
        **Historical Random:** Shuffles historical returns to random years. Click 🔀 to see different sequences. Shows how timing luck affects outcomes.
        """
    )
    
    # Show shuffle button for Historical Random mode
    shuffled_returns = None
    if market_mode == "Historical Random":
        # Initialize session state for random seed if not exists
        if "random_seed" not in st.session_state:
            st.session_state.random_seed = random.randint(0, 999999)
        
        col1, col2 = st.sidebar.columns([3, 1])
        with col1:
            st.caption("Historic years shuffled randomly")
        with col2:
            if st.button("🔀", help="Reshuffle"):
                st.session_state.random_seed = random.randint(0, 999999)
                # Clear any cached shuffled_returns
                if "shuffled_returns" in st.session_state:
                    del st.session_state["shuffled_returns"]
        
        # Generate or retrieve shuffled returns
        current_seed = st.session_state.random_seed
        
        # Check if we need to regenerate (seed changed or not in session)
        if ("shuffled_returns" not in st.session_state or 
            st.session_state.get("shuffled_seed") != current_seed):
            
            random.seed(current_seed)
            historical_years = list(SP500_HISTORICAL.keys())
            shuffled_years = historical_years.copy()
            random.shuffle(shuffled_years)
            
            # Map: simulation year (2026-2055) -> shuffled historical year's return
            new_shuffled = {}
            for i, sim_year in enumerate(range(2026, 2056)):
                hist_year = shuffled_years[i]
                new_shuffled[sim_year] = SP500_HISTORICAL[hist_year]
            
            st.session_state.shuffled_returns = new_shuffled
            st.session_state.shuffled_seed = current_seed
        
        shuffled_returns = st.session_state.shuffled_returns
    
    s = SLIDER_DEFAULTS["market_return"]
    market_return = st.sidebar.slider(
        "Annual Market Return (%)",
        min_value=s["min"], max_value=s["max"], value=s["default"], step=s["step"],
        help="""
        **Flat mode:** This exact rate applies every year.
        
        **Historical modes:** Shifts all historical returns to average this value.
        Example: If set to -5% (vs historical 10.4%), all years are reduced by 15.4%.
        """
    )
    
    # Show shift info for historical modes
    if market_mode != "Flat Assumption":
        shift = market_return - HISTORICAL_AVG
        # Verify shift calculation
        expected_avg = HISTORICAL_AVG + shift
        st.sidebar.caption(f"Target avg: {market_return:.1f}% | Shift: {shift:+.1f}%")
        # Show sample adjusted returns for verification
        sample_years = [1995, 2008, 2020]  # Best, worst, recent
        samples = [f"{SP500_HISTORICAL[yr] + shift:+.0f}%" for yr in sample_years]
        st.sidebar.caption(f"Adjusted samples: {', '.join(samples)}")
    
    s = SLIDER_DEFAULTS["home_appreciation"]
    home_appreciation = st.sidebar.slider(
        "Annual Home Appreciation (%)",
        min_value=s["min"], max_value=s["max"], value=s["default"], step=s["step"],
        help="St. Louis metro historical average is ~3.8%"
    )
    
    # ==========================================================================
    # RENT ASSUMPTIONS
    # ==========================================================================
    st.sidebar.subheader("Rent Assumptions (Scenario 4)")
    
    s = SLIDER_DEFAULTS["initial_rent"]
    rent_options = [f"${x:,}" for x in range(s["min"], s["max"] + 1, s["step"])]
    rent_default = f"${s['default']:,}"
    initial_rent_str = st.sidebar.select_slider(
        "Initial Monthly Rent",
        options=rent_options,
        value=rent_default,
        help="Market rate for a comparable 4BR home in St. Louis metro"
    )
    initial_rent = int(initial_rent_str.replace("$", "").replace(",", ""))
    
    s = SLIDER_DEFAULTS["rent_increase"]
    rent_increase = st.sidebar.slider(
        "Annual Rent Increase (%)",
        min_value=s["min"], max_value=s["max"], value=s["default"], step=s["step"],
        help="Historical average rent increase is 3-4%"
    )
    
    # ==========================================================================
    # HOUSING/INVESTMENT BUDGET (Annual)
    # ==========================================================================
    st.sidebar.subheader("💵 Housing/Investment Budget")
    
    # Convert defaults to annual
    min_annual = int(MIN_BUDGET * 12)  # ~$55,524/year
    default_annual = int(DEFAULT_BUDGET * 12)  # ~$110,830/year
    max_annual = 150_000
    
    st.sidebar.caption(f"Min: ${min_annual:,}/yr (covers 15-yr mortgage + costs)")
    
    # Round min to nearest 1000 for cleaner slider
    min_annual_rounded = ((min_annual // 1000) + 1) * 1000  # Round up to next 1000
    budget_options = [f"${x:,}" for x in range(min_annual_rounded, max_annual + 1, 1000)]
    budget_default = f"${((default_annual // 1000) * 1000):,}"  # Round to nearest 1000
    
    annual_budget_str = st.sidebar.select_slider(
        "Annual Budget",
        options=budget_options,
        value=budget_default,
        help=f"Total cash available for housing OR investment per year. Default ~${default_annual:,} is your 5-year aggressive payoff amount."
    )
    annual_budget = int(annual_budget_str.replace("$", "").replace(",", ""))
    st.sidebar.caption(f"= ${annual_budget/12:,.0f}/month")
    monthly_budget_base = annual_budget / 12  # Convert to monthly for simulation
    
    s = SLIDER_DEFAULTS["budget_increase"]
    budget_increase = st.sidebar.slider(
        "Annual Budget Increase (%)",
        min_value=s["min"], max_value=s["max"], value=s["default"], step=s["step"],
        help="Simulates income growth. Budget increases by this % each year."
    )
    
    # ==========================================================================
    # ADVANCED: POST-PAYOFF BUDGET (Annual)
    # ==========================================================================
    with st.sidebar.expander("🔧 Advanced: Post-Payoff Budget"):
        st.caption("After mortgage is paid off, use a different annual budget")
        
        annual_home_costs = int(HIDDEN_COSTS * 12)  # ~$11,150/year
        min_post_payoff_annual = 12000  # Rounded up from ~$11,150
        
        st.caption(f"Min: ${min_post_payoff_annual:,}/yr (covers remaining home costs)")
        
        post_payoff_options = [f"${x:,}" for x in range(min_post_payoff_annual, max_annual + 1, 1000)]
        post_payoff_default = annual_budget_str  # Default: same as main budget
        
        post_payoff_annual_str = st.select_slider(
            "Post-Payoff Annual Budget",
            options=post_payoff_options,
            value=post_payoff_default if post_payoff_default in post_payoff_options else post_payoff_options[-1],
            help="Annual budget available for investment after mortgage is paid off. Remaining home costs (~$11k/yr: taxes, insurance, repairs, HOA) are deducted first, rest goes to investment."
        )
        post_payoff_annual = int(post_payoff_annual_str.replace("$", "").replace(",", ""))
        annual_to_stocks = post_payoff_annual - annual_home_costs
        st.caption(f"= ${post_payoff_annual/12:,.0f}/month → **${annual_to_stocks:,}/yr into stocks**")
        post_payoff_budget = post_payoff_annual / 12  # Convert to monthly for simulation
        
        post_payoff_budget_increase = st.slider(
            "Post-Payoff Budget Growth (%)",
            min_value=0.0, max_value=5.0, value=0.0, step=0.5,
            help="Annual growth rate for the post-payoff budget."
        )
    
    # ==========================================================================
    # VIEW RANGE (which years to compare)
    # ==========================================================================
    st.sidebar.subheader("📅 View Range")
    
    view_range = st.sidebar.slider(
        "Compare Years",
        min_value=0, max_value=30, value=(0, 30), step=1,
        help="""
        **Select the year range to compare.**
        
        This filters which years are shown in charts and determines the "winner" calculation.
        
        - Year 0 = Purchase date (2025)
        - Year 30 = End of simulation (2055)
        
        Example: Set to 5-15 to compare scenarios from Year 5 to Year 15 only.
        The simulation still runs all 30 years - this just changes the view.
        """
    )
    view_start_year, view_end_year = view_range
    
    # Show actual calendar years
    st.sidebar.caption(f"Viewing: {2025 + view_start_year} → {2025 + view_end_year}")
    
    # ==========================================================================
    # FIXED PARAMETERS (Reference Only - Not Adjustable)
    # ==========================================================================
    with st.sidebar.expander("📌 Fixed Parameters"):
        st.markdown("""
        | Parameter | Value |
        |-----------|-------|
        | Home Price | $500,000 |
        | Down Payment | $75,000 (15%) |
        | Closing Costs | $7,000 |
        | Loan Amount | $424,500 |
        | 30-Year Rate | 7.0% |
        | 15-Year Rate | 6.5% |
        | 30-Yr Payment | $2,824/mo |
        | 15-Yr Payment | $3,698/mo |
        | Property Tax | $500/mo |
        | Insurance | $200/mo |
        | Repairs | $200/mo |
        | HOA | $29/mo |
        """)
    
    # ==========================================================================
    # CONVERT TO DECIMALS AND CALCULATE DERIVED VALUES
    # ==========================================================================
    annual_invest_return = market_return / 100
    annual_home_appreciation = home_appreciation / 100
    annual_rent_increase = rent_increase / 100
    annual_budget_increase = budget_increase / 100
    annual_post_payoff_increase = post_payoff_budget_increase / 100
    # Use additive shift (not multiplicative) so negative returns work correctly
    # At 10.4% (historical avg): shift = 0
    # At 5%: shift = -5.4% (all years reduced by 5.4%)
    # At -5%: shift = -15.4% (all years reduced by 15.4%, making bad years terrible)
    historical_scale = (market_return - HISTORICAL_AVG) / 100  # Now a decimal shift
    
    return UserInputs(
        market_mode=market_mode,
        market_return=market_return,
        annual_invest_return=annual_invest_return,
        historical_scale=historical_scale,
        shuffled_returns=shuffled_returns,
        view_start_year=view_start_year,
        view_end_year=view_end_year,
        home_appreciation=home_appreciation,
        annual_home_appreciation=annual_home_appreciation,
        initial_rent=initial_rent,
        rent_increase=rent_increase,
        annual_rent_increase=annual_rent_increase,
        monthly_budget_base=monthly_budget_base,
        budget_increase=budget_increase,
        annual_budget_increase=annual_budget_increase,
        post_payoff_budget=float(post_payoff_budget),
        post_payoff_budget_increase=post_payoff_budget_increase,
        annual_post_payoff_increase=annual_post_payoff_increase,
    )
