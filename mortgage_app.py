import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# =============================================================================
# PAGE CONFIG
# =============================================================================
st.set_page_config(
    page_title="Mortgage vs Investment Calculator",
    page_icon="🏠",
    layout="wide"
)

# =============================================================================
# FIXED VALUES (Your actual house - May 2025)
# =============================================================================
HOME_VALUE_START = 500_000
DOWN_PAYMENT = 75_000
CLOSING_COSTS = 7_000
LOAN_AMOUNT = 424_500

RATE_30YR = 0.07
RATE_15YR = 0.065

PMT_30YR = 2824.21
PMT_15YR = 3697.85

# Hidden costs (monthly)
PROP_TAX = 500      # ~$6,000/year actual for 63129
INSURANCE = 200     # $2,400/year
REPAIRS = 200       # $2,400/year
HOA = 29.17         # $350/year
HIDDEN_COSTS = PROP_TAX + INSURANCE + REPAIRS + HOA  # $929.17

# 5-Year Payoff: Calculate exact payment to pay off in 60 months
# Formula: PMT = P * [r(1+r)^n] / [(1+r)^n - 1]
PAYOFF_5YR_MONTHS = 60
_monthly_rate = RATE_15YR / 12
_factor = (1 + _monthly_rate) ** PAYOFF_5YR_MONTHS
PMT_5YR = LOAN_AMOUNT * (_monthly_rate * _factor) / (_factor - 1)  # ~$8,306.67/month toward mortgage

# Minimum budget = 15-year mortgage + hidden costs (most expensive required payment)
MIN_BUDGET = PMT_15YR + HIDDEN_COSTS  # ~$4,627.02
# Default budget = 5-year aggressive payoff (mortgage payment + hidden costs)
DEFAULT_BUDGET = PMT_5YR + HIDDEN_COSTS  # ~$9,235.84/month

MONTHS = 360  # 30 years

# Historical S&P 500 annual returns (1995-2024) - maps to simulation years 2026-2055
# Source: S&P 500 total return including dividends
SP500_HISTORICAL = {
    1995: 37.58, 1996: 22.96, 1997: 33.36, 1998: 28.58, 1999: 21.04,
    2000: -9.10, 2001: -11.89, 2002: -22.10, 2003: 28.68, 2004: 10.88,
    2005: 4.91, 2006: 15.79, 2007: 5.49, 2008: -37.00, 2009: 26.46,
    2010: 15.06, 2011: 2.11, 2012: 16.00, 2013: 32.39, 2014: 13.69,
    2015: 1.38, 2016: 11.96, 2017: 21.83, 2018: -4.38, 2019: 31.49,
    2020: 18.40, 2021: 28.71, 2022: -18.11, 2023: 26.29, 2024: 25.02
}
# Calculate historical average (geometric mean would be more accurate, but arithmetic for simplicity)
HISTORICAL_AVG = sum(SP500_HISTORICAL.values()) / len(SP500_HISTORICAL)  # ~10.4%

# =============================================================================
# SIDEBAR - SLIDERS
# =============================================================================
st.sidebar.header("📊 Adjust Assumptions")

st.sidebar.subheader("Investment & Appreciation")
market_mode = st.sidebar.radio(
    "Market Return Mode",
    ["Flat Assumption", "Historical Mapping"],
    horizontal=True,
    help="Flat: Same return every year. Historical: Uses actual S&P 500 returns from 1995-2024 mapped to 2026-2055."
)
market_return = st.sidebar.slider(
    "Annual Market Return (%)",
    min_value=5.0, max_value=12.0, value=10.4, step=0.1,
    help="Flat: This exact rate each year. Historical: Scales all historical returns so average equals this value."
)
home_appreciation = st.sidebar.slider(
    "Annual Home Appreciation (%)",
    min_value=2.0, max_value=6.0, value=3.8, step=0.1,
    help="Oakville, MO historical average is ~3.8%"
)

st.sidebar.subheader("Rent Assumptions (Scenario 4)")
initial_rent = st.sidebar.slider(
    "Initial Monthly Rent ($)",
    min_value=2500, max_value=4000, value=3200, step=50,
    help="Market rate for a 4BR ~3,800 sq ft in Oakville, MO"
)
rent_increase = st.sidebar.slider(
    "Annual Rent Increase (%)",
    min_value=2.0, max_value=5.0, value=3.5, step=0.1,
    help="Historical average rent increase is 3-4%"
)

st.sidebar.subheader("💵 Housing/Investment Budget")
st.sidebar.caption(f"Min: ${MIN_BUDGET:,.0f}/mo (covers 15-yr mortgage + costs)")
monthly_budget_base = st.sidebar.slider(
    "Monthly Budget ($)",
    min_value=int(MIN_BUDGET), max_value=15000, value=int(DEFAULT_BUDGET), step=100,
    help=f"Total cash available for housing OR investment each month. Default ${DEFAULT_BUDGET:,.0f} is your 5-year aggressive payoff amount."
)
budget_increase = st.sidebar.slider(
    "Annual Budget Increase (%)",
    min_value=0.0, max_value=5.0, value=0.0, step=0.1,
    help="Simulates income growth. Budget increases by this % each year."
)

# Convert percentages to decimals
annual_invest_return = market_return / 100
annual_home_appreciation = home_appreciation / 100
monthly_home_appreciation = (1 + annual_home_appreciation)**(1/12) - 1
annual_rent_increase = rent_increase / 100
annual_budget_increase = budget_increase / 100

# Calculate scaling factor for historical mapping
# If user sets 8% and historical avg is 10.4%, scale = 8/10.4 = 0.769
historical_scale = market_return / HISTORICAL_AVG

def get_annual_return(year):
    """Get the annual return for a simulation year (2026-2055)"""
    if market_mode == "Flat Assumption":
        return annual_invest_return
    else:
        # Map simulation year to historical year: 2026 -> 1995, 2027 -> 1996, etc.
        historical_year = 1995 + (year - 2026)
        if historical_year in SP500_HISTORICAL:
            # Scale historical return so average matches slider
            return (SP500_HISTORICAL[historical_year] / 100) * historical_scale
        else:
            return annual_invest_return  # Fallback

def get_monthly_return(year):
    """Convert annual return to monthly compounding rate"""
    annual = get_annual_return(year)
    return (1 + annual)**(1/12) - 1

# =============================================================================
# SIMULATION ENGINE
# =============================================================================
def run_simulation():
    scenarios = {
        "30-Year Mortgage": {
            "invested": 0, "balance": LOAN_AMOUNT, "rate": RATE_30YR/12, 
            "pmt": PMT_30YR, "total_invested": 0, "total_interest": 0
        },
        "15-Year Mortgage": {
            "invested": 0, "balance": LOAN_AMOUNT, "rate": RATE_15YR/12, 
            "pmt": PMT_15YR, "total_invested": 0, "total_interest": 0
        },
        "5-Year Payoff": {
            "invested": 0, "balance": LOAN_AMOUNT, "rate": RATE_15YR/12, 
            "pmt": PMT_15YR, "total_invested": 0, "total_interest": 0
        },
        "Rent Only": {
            "invested": DOWN_PAYMENT + CLOSING_COSTS, "rent": initial_rent, 
            "renter_ins": 25, "total_invested": DOWN_PAYMENT + CLOSING_COSTS,
            "total_rent": 0
        }
    }

    results = []
    current_home_value = HOME_VALUE_START
    current_budget = monthly_budget_base  # Start with base budget

    for m in range(1, MONTHS + 1):
        # Calculate current simulation year (2026 for months 1-12, 2027 for 13-24, etc.)
        current_year = 2025 + ((m - 1) // 12) + 1
        monthly_return = get_monthly_return(current_year)
        
        # Budget increases annually (at start of each new year after year 1)
        if m % 12 == 1 and m > 1:
            current_budget *= (1 + annual_budget_increase)
        
        month_budget = current_budget
        current_home_value *= (1 + monthly_home_appreciation)
        
        # 1. 30-Year Scenario
        s = scenarios["30-Year Mortgage"]
        if s["balance"] > 0:
            interest = s["balance"] * s["rate"]
            s["total_interest"] += interest
            principal = min(s["balance"], s["pmt"] - interest)
            s["balance"] -= principal
            housing_cost = s["pmt"] + HIDDEN_COSTS
        else:
            housing_cost = HIDDEN_COSTS
        investable = month_budget - housing_cost
        if investable > 0:
            s["total_invested"] += investable
        s["invested"] = (s["invested"] + max(0, investable)) * (1 + monthly_return)

        # 2. 15-Year Scenario
        s = scenarios["15-Year Mortgage"]
        if s["balance"] > 0:
            interest = s["balance"] * s["rate"]
            s["total_interest"] += interest
            principal = min(s["balance"], s["pmt"] - interest)
            s["balance"] -= principal
            housing_cost = s["pmt"] + HIDDEN_COSTS
        else:
            housing_cost = HIDDEN_COSTS
        investable = month_budget - housing_cost
        if investable > 0:
            s["total_invested"] += investable
        s["invested"] = (s["invested"] + max(0, investable)) * (1 + monthly_return)

        # 3. 5-Year Payoff (pays mortgage as aggressively as budget allows)
        s = scenarios["5-Year Payoff"]
        if s["balance"] > 0:
            interest = s["balance"] * s["rate"]
            s["total_interest"] += interest
            # Use ALL available budget (minus hidden costs) to pay down mortgage
            max_toward_mortgage = month_budget - HIDDEN_COSTS
            principal = min(s["balance"], max_toward_mortgage - interest)
            s["balance"] -= principal
            housing_cost = interest + principal + HIDDEN_COSTS  # Actual amount spent on housing
        else:
            # Mortgage paid off - only hidden costs
            housing_cost = HIDDEN_COSTS
        investable = month_budget - housing_cost
        if investable > 0:
            s["total_invested"] += investable
        s["invested"] = (s["invested"] + max(0, investable)) * (1 + monthly_return)

        # 4. Rent Only
        s = scenarios["Rent Only"]
        if m % 12 == 1 and m > 1:
            s["rent"] *= (1 + annual_rent_increase)
        # Renter does NOT pay hidden costs (no property tax, insurance, repairs, HOA)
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
            s["total_invested"] -= shortfall  # Track as negative contribution
            # First apply growth, then withdraw
            s["invested"] = s["invested"] * (1 + monthly_return) - shortfall
            # Can't go below zero
            if s["invested"] < 0:
                s["invested"] = 0

        # Snapshot every year (including year 0 start)
        if m % 12 == 0:
            year = m // 12
            results.append({
                "Year": 2025 + year,  # Actual calendar year
                "Home Value": current_home_value,
                # 30-Year
                "30-Year Mortgage": (current_home_value - scenarios["30-Year Mortgage"]["balance"]) + scenarios["30-Year Mortgage"]["invested"],
                "30yr_equity": current_home_value - scenarios["30-Year Mortgage"]["balance"],
                "30yr_invested": scenarios["30-Year Mortgage"]["invested"],
                "30yr_capital": scenarios["30-Year Mortgage"]["total_invested"],
                # 15-Year
                "15-Year Mortgage": (current_home_value - scenarios["15-Year Mortgage"]["balance"]) + scenarios["15-Year Mortgage"]["invested"],
                "15yr_equity": current_home_value - scenarios["15-Year Mortgage"]["balance"],
                "15yr_invested": scenarios["15-Year Mortgage"]["invested"],
                "15yr_capital": scenarios["15-Year Mortgage"]["total_invested"],
                # 5-Year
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
        "Year": 2025,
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

# Run simulation
df, scenarios, final_home_value = run_simulation()

# =============================================================================
# MAIN CONTENT
# =============================================================================
st.title("🏠 Mortgage vs Investment Calculator")
st.markdown("**Your House**: 6169 Arbor Green Dr, Oakville, MO 63129 | **Purchased**: May 2025 | **Price**: $500,000")

# =============================================================================
# NET WORTH GRAPH
# =============================================================================
st.header("📈 Comparison Over 30 Years")

# Controls in a clean grouped layout
col_left, col_right = st.columns([1, 1])

with col_left:
    st.markdown("##### 📊 Metric & View")
    ctrl_cols = st.columns([2, 1])
    with ctrl_cols[0]:
        metric_choice = st.radio(
            "Metric:",
            ["Net Worth", "Home Equity", "Stocks Value", "Total Cash Invested"],
            horizontal=False,
            label_visibility="collapsed"
        )
    with ctrl_cols[1]:
        view_mode = st.radio(
            "View:",
            ["Total", "Yearly"],
            horizontal=False
        )

with col_right:
    st.markdown("##### 📈 Scenarios")
    sc_cols = st.columns(4)
    show_30yr = sc_cols[0].checkbox("30-Yr", value=True)
    show_15yr = sc_cols[1].checkbox("15-Yr", value=True)
    show_5yr = sc_cols[2].checkbox("5-Yr", value=True)
    show_rent = sc_cols[3].checkbox("Rent", value=True)
    st.caption("🖱️ Scroll to zoom • Drag to pan • Double-click to reset")

# Map metric choice to data columns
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
        "Rent Only": None,  # No equity for rent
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

fig = go.Figure()

colors = {
    "30-Year Mortgage": "#FF9F43",   # Orange
    "15-Year Mortgage": "#7BED9F",   # Light Green
    "5-Year Payoff": "#2E8B57",   # Dark Green
    "Rent Only": "#EE5A5A"           # Red
}

scenarios_to_show = []
if show_30yr:
    scenarios_to_show.append("30-Year Mortgage")
if show_15yr:
    scenarios_to_show.append("15-Year Mortgage")
if show_5yr:
    scenarios_to_show.append("5-Year Payoff")
if show_rent:
    scenarios_to_show.append("Rent Only")

if not scenarios_to_show:
    st.warning("Please select at least one scenario to display.")

for scenario in scenarios_to_show:
    col_name = metric_columns[metric_choice][scenario]
    if col_name is None:
        # For rent with home equity, show zeros
        y_data = [0] * len(df)
    else:
        y_data = df[col_name].tolist()
    
    # If Yearly view, calculate year-over-year change
    if view_mode == "Yearly":
        yearly_data = [y_data[0]]  # First year shows full value
        for i in range(1, len(y_data)):
            yearly_data.append(y_data[i] - y_data[i-1])
        y_data = yearly_data
        label_suffix = " (Yearly)"
    else:
        label_suffix = ""
    
    fig.add_trace(go.Scatter(
        x=df["Year"],
        y=y_data,
        mode='lines+markers',
        name=scenario,
        line=dict(color=colors[scenario], width=3),
        marker=dict(size=8),
        hovertemplate=f"<b>{scenario}</b><br>{metric_choice}{label_suffix}: $%{{y:,.0f}}<extra></extra>"
    ))

# Calculate y-axis max based on selected scenarios and metric
y_values = []
for scenario in scenarios_to_show:
    col_name = metric_columns[metric_choice][scenario]
    if col_name is not None:
        vals = df[col_name].tolist()
        if view_mode == "Yearly":
            # Calculate yearly changes
            yearly_vals = [vals[0]]
            for i in range(1, len(vals)):
                yearly_vals.append(vals[i] - vals[i-1])
            y_values.extend(yearly_vals)
        else:
            y_values.extend(vals)
y_max = max(y_values) * 1.05 if y_values else 1000000
y_min = min(0, min(y_values) * 1.05) if y_values else 0  # Allow negative for yearly view

y_axis_title = f"{metric_choice} {'Added' if view_mode == 'Yearly' else ''} ($)"

fig.update_layout(
    height=500,
    margin=dict(l=0, r=0, t=40, b=0),
    xaxis_title="Year",
    yaxis_title=y_axis_title,
    yaxis_tickformat="$,.0f",
    yaxis=dict(
        range=[y_min, y_max],
        constrain="range",
        fixedrange=False,
    ),
    xaxis=dict(
        range=[2025, 2055],
        constrain="range",
        tickmode='array',
        tickvals=list(range(2025, 2056, 5)),
        fixedrange=False,
    ),
    legend=dict(
        orientation="h",
        yanchor="bottom",
        y=1.02,
        xanchor="center",
        x=0.5
    ),
    hovermode="x unified",
    dragmode="pan",
)

st.plotly_chart(fig, use_container_width=True, config={
    'scrollZoom': True,
    'displayModeBar': True,
    'displaylogo': False,
    'modeBarButtonsToRemove': ['lasso2d', 'select2d', 'autoScale2d', 'zoomOut2d'],
})

# =============================================================================
# WINNER CALLOUT
# =============================================================================
final_row = df.iloc[-1]
scenario_values = {
    "30-Year Mortgage": final_row["30-Year Mortgage"],
    "15-Year Mortgage": final_row["15-Year Mortgage"],
    "5-Year Payoff": final_row["5-Year Payoff"],
    "Rent Only": final_row["Rent Only"]
}
winner = max(scenario_values, key=scenario_values.get)
winner_value = scenario_values[winner]

# Calculate rankings
sorted_scenarios = sorted(scenario_values.items(), key=lambda x: x[1], reverse=True)
rankings = {name: rank + 1 for rank, (name, _) in enumerate(sorted_scenarios)}
rank_labels = {1: "🏆 1st", 2: "🥈 2nd", 3: "🥉 3rd", 4: "4th"}

def render_scenario_card(name, net_worth, capital_invested, rank, behind_amount=0):
    """Render a scenario card with all metrics"""
    return_pct = ((net_worth - capital_invested) / capital_invested) * 100
    
    if rank == 1:
        st.markdown(f"""
        <div style="background: linear-gradient(135deg, #1a472a 0%, #2d5a3d 100%); padding: 20px; border-radius: 12px; border: 2px solid #4ade80;">
            <div style="color: #4ade80; font-size: 14px; font-weight: 600; margin-bottom: 4px;">🏆 {name}</div>
            <div style="color: white; font-size: 32px; font-weight: 700; margin-bottom: 12px;">${net_worth:,.0f}</div>
            <div style="color: #4ade80; font-size: 14px; font-weight: 600; margin-bottom: 8px;">WINNER</div>
            <div style="color: #9ca3af; font-size: 13px;">Capital: ${capital_invested:,.0f}</div>
            <div style="color: #4ade80; font-size: 13px; font-weight: 500;">Return: +{return_pct:.1f}%</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        rank_color = "#c0c0c0" if rank == 2 else "#cd7f32" if rank == 3 else "#9ca3af"
        st.markdown(f"""
        <div style="background: #1f2937; padding: 20px; border-radius: 12px; border: 1px solid #374151;">
            <div style="color: #9ca3af; font-size: 14px; font-weight: 600; margin-bottom: 4px;">{name}</div>
            <div style="color: white; font-size: 32px; font-weight: 700; margin-bottom: 12px;">${net_worth:,.0f}</div>
            <div style="color: {rank_color}; font-size: 14px; font-weight: 500; margin-bottom: 8px;">{rank_labels[rank]} → ${behind_amount:,.0f} behind</div>
            <div style="color: #9ca3af; font-size: 13px;">Capital: ${capital_invested:,.0f}</div>
            <div style="color: #60a5fa; font-size: 13px; font-weight: 500;">Return: +{return_pct:.1f}%</div>
        </div>
        """, unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)

# Get capital invested from scenarios dict
capital_30yr = scenarios["30-Year Mortgage"]["total_invested"] + DOWN_PAYMENT + CLOSING_COSTS + (HIDDEN_COSTS * MONTHS)
capital_15yr = scenarios["15-Year Mortgage"]["total_invested"] + DOWN_PAYMENT + CLOSING_COSTS + (HIDDEN_COSTS * MONTHS)
capital_5yr = scenarios["5-Year Payoff"]["total_invested"] + DOWN_PAYMENT + CLOSING_COSTS + (HIDDEN_COSTS * MONTHS)
capital_rent = scenarios["Rent Only"]["total_invested"]

with col1:
    render_scenario_card(
        "30-Year Mortgage",
        scenario_values["30-Year Mortgage"],
        capital_30yr,
        rankings["30-Year Mortgage"],
        winner_value - scenario_values["30-Year Mortgage"]
    )
with col2:
    render_scenario_card(
        "15-Year Mortgage",
        scenario_values["15-Year Mortgage"],
        capital_15yr,
        rankings["15-Year Mortgage"],
        winner_value - scenario_values["15-Year Mortgage"]
    )
with col3:
    render_scenario_card(
        "5-Year Payoff",
        scenario_values["5-Year Payoff"],
        capital_5yr,
        rankings["5-Year Payoff"],
        winner_value - scenario_values["5-Year Payoff"]
    )
with col4:
    render_scenario_card(
        "Rent Only",
        scenario_values["Rent Only"],
        capital_rent,
        rankings["Rent Only"],
        winner_value - scenario_values["Rent Only"]
    )

# =============================================================================
# CAPITAL INVESTED VS VALUE
# =============================================================================
st.header("💰 Capital Invested vs Final Value")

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

# Bar chart comparing capital invested vs final value
fig2 = go.Figure()

fig2.add_trace(go.Bar(
    name='Capital Invested',
    x=capital_df['Scenario'],
    y=capital_df['Total Capital Invested'],
    marker_color='#95a5a6',
    hovertemplate="<b>%{x}</b><br>Capital Invested: $%{y:,.0f}<extra></extra>"
))

fig2.add_trace(go.Bar(
    name='Final Investment Value',
    x=capital_df['Scenario'],
    y=capital_df['Final Investment Value'],
    marker_color='#2ecc71',
    hovertemplate="<b>%{x}</b><br>Final Value: $%{y:,.0f}<extra></extra>"
))

fig2.update_layout(
    barmode='group',
    height=400,
    margin=dict(l=0, r=0, t=40, b=0),
    yaxis_tickformat="$,.0f",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5)
)

st.plotly_chart(fig2, use_container_width=True, config={
    'displayModeBar': False,
    'displaylogo': False,
})

# Detailed breakdown table
st.subheader("📋 Detailed Breakdown")

display_df = capital_df.copy()
for col in display_df.columns:
    if col != "Scenario":
        display_df[col] = display_df[col].apply(lambda x: f"${x:,.0f}")

st.dataframe(display_df, use_container_width=True, hide_index=True)

# =============================================================================
# YEARLY INVESTMENT BREAKDOWN
# =============================================================================
st.header("📅 Annual Investment by Scenario")

# Calculate yearly investments (simplified view based on current budget settings)
yearly_invest = {
    "30-Year Mortgage": [],
    "15-Year Mortgage": [],
    "5-Year Payoff": [],
    "Rent Only": []
}
yearly_labels = []

# 5-Year scenario always pays off in exactly 5 years at default budget
est_payoff_years = 5

for year in range(1, 31):
    yearly_labels.append(2025 + year)  # Actual calendar years (2026-2055)
    # Budget for this year (grows annually)
    year_budget = monthly_budget_base * ((1 + annual_budget_increase) ** (year - 1))
    
    for scenario in yearly_invest.keys():
        if scenario == "Rent Only":
            # Rent increases each year
            rent = initial_rent * ((1 + annual_rent_increase) ** (year - 1))
            monthly_housing = rent + 25  # renter's insurance
        elif scenario == "30-Year Mortgage":
            monthly_housing = PMT_30YR + HIDDEN_COSTS
        elif scenario == "15-Year Mortgage":
            if year <= 15:
                monthly_housing = PMT_15YR + HIDDEN_COSTS
            else:
                monthly_housing = HIDDEN_COSTS
        else:  # 5-Year Payoff
            if year <= est_payoff_years:
                # During payoff, all available goes to house
                yearly_invest[scenario].append(0)
                continue
            else:
                monthly_housing = HIDDEN_COSTS
        
        annual_investable = max(0, (year_budget - monthly_housing) * 12)
        yearly_invest[scenario].append(annual_investable)

# Create yearly investment chart
fig3 = go.Figure()

for scenario, values in yearly_invest.items():
    # Pad to 30 values if needed
    while len(values) < 30:
        # Use the last year's budget with growth
        year_idx = len(values)
        year_budget = monthly_budget_base * ((1 + annual_budget_increase) ** year_idx)
        if scenario == "5-Year Payoff":
            values.append((year_budget - HIDDEN_COSTS) * 12)
        else:
            values.append(values[-1] if values else 0)
    
    fig3.add_trace(go.Scatter(
        x=yearly_labels,
        y=values,
        mode='lines+markers',
        name=scenario,
        line=dict(color=colors[scenario], width=2),
        marker=dict(size=5),
        hovertemplate=f"<b>{scenario}</b><br>%{{x}}<br>Annual Investment: $%{{y:,.0f}}<extra></extra>"
    ))

st.caption("🖱️ Scroll to zoom • Drag to pan • Double-click to reset")

# Calculate y-axis max for annual investment
y_max_invest = max(max(v) for v in yearly_invest.values()) * 1.05

fig3.update_layout(
    height=400,
    margin=dict(l=0, r=0, t=40, b=0),
    xaxis_title="Year",
    yaxis_title="Annual Investment ($)",
    yaxis_tickformat="$,.0f",
    yaxis=dict(
        range=[0, y_max_invest],
        constrain="range",
        fixedrange=False,
    ),
    xaxis=dict(
        range=[2026, 2055],
        constrain="range",
        tickmode='array',
        tickvals=list(range(2026, 2056, 5)),
        fixedrange=False,
    ),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
    hovermode="x unified",
    dragmode="pan",
)

st.plotly_chart(fig3, use_container_width=True, config={
    'scrollZoom': True,
    'displayModeBar': True,
    'displaylogo': False,
    'modeBarButtonsToRemove': ['lasso2d', 'select2d', 'autoScale2d', 'zoomOut2d'],
})

# =============================================================================
# KEY INSIGHTS (Dynamic based on winner)
# =============================================================================
st.header("🔑 Key Insights")

# Calculate key metrics for insights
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
    - Current rent: **${initial_rent:,}/month** growing at **{rent_increase}%/year**
    - Down payment (${DOWN_PAYMENT + CLOSING_COSTS:,}) invested immediately compounds for 30 years
    
    **Reality Check:** Rent typically increases faster than assumed, making this scenario less likely in practice.
    """)

# =============================================================================
# FIXED PARAMETERS REFERENCE
# =============================================================================
with st.expander("📌 Fixed Parameters (Your Actual Numbers)"):
    st.markdown(f"""
    | Parameter | Value |
    |-----------|-------|
    | Home Purchase Price | $500,000 |
    | Down Payment (15%) | $75,000 |
    | Closing Costs | $7,000 |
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

# Show historical mapping if that mode is selected
if market_mode == "Historical Mapping":
    with st.expander("📈 Historical S&P 500 Mapping (1995-2024 → 2026-2055)"):
        st.markdown(f"**Scaling Factor:** {historical_scale:.2f}x (to achieve {market_return}% average)")
        
        # Create mapping table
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
