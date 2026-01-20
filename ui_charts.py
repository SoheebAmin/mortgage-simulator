"""
UI_CHARTS.PY - All Plotly chart builders

=============================================================================
AI ASSISTANT GUIDE - WHEN TO MODIFY THIS FILE:
=============================================================================
- Changing chart appearance (colors, sizes, fonts)
- Adding new chart types
- Modifying hover templates
- Adding new data series to existing charts
- Changing axis ranges or labels
- Adding annotations or reference lines

Each function returns a Plotly figure object.
Chart configuration (zoom, pan) is applied in app.py when rendering.
=============================================================================
"""

import plotly.graph_objects as go
import pandas as pd
from config import SCENARIO_COLORS, START_YEAR, END_YEAR, HIDDEN_COSTS, PMT_30YR, PMT_15YR


# =============================================================================
# METRIC COLUMN MAPPING
# Maps user-friendly metric names to DataFrame column names
# =============================================================================
METRIC_COLUMNS = {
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


def build_main_comparison_chart(
    df: pd.DataFrame,
    metric_choice: str,
    view_mode: str,
    scenarios_to_show: list[str]
) -> go.Figure:
    """
    Build the main 30-year comparison line chart.
    
    Args:
        df: Simulation results DataFrame
        metric_choice: One of "Net Worth", "Home Equity", "Stocks Value", "Total Cash Invested"
        view_mode: "Total" (cumulative) or "Yearly" (year-over-year change)
        scenarios_to_show: List of scenario names to display
    
    Returns:
        Plotly Figure object
    
    MODIFICATION GUIDE:
    - To add new metrics: Add to METRIC_COLUMNS dict above
    - To change colors: Modify SCENARIO_COLORS in config.py
    - To add reference lines: Use fig.add_hline() or fig.add_vline()
    """
    fig = go.Figure()
    
    if not scenarios_to_show:
        return fig
    
    for scenario in scenarios_to_show:
        col_name = METRIC_COLUMNS[metric_choice][scenario]
        
        if col_name is None:
            # For rent with home equity, show zeros
            y_data = [0] * len(df)
        else:
            y_data = df[col_name].tolist()
        
        # Calculate year-over-year change if in Yearly view
        if view_mode == "Yearly":
            yearly_data = [y_data[0]]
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
            line=dict(color=SCENARIO_COLORS[scenario], width=3),
            marker=dict(size=8),
            hovertemplate=f"<b>{scenario}</b><br>{metric_choice}{label_suffix}: $%{{y:,.0f}}<extra></extra>"
        ))
    
    # Calculate axis ranges
    y_values = []
    for scenario in scenarios_to_show:
        col_name = METRIC_COLUMNS[metric_choice][scenario]
        if col_name is not None:
            vals = df[col_name].tolist()
            if view_mode == "Yearly":
                yearly_vals = [vals[0]]
                for i in range(1, len(vals)):
                    yearly_vals.append(vals[i] - vals[i-1])
                y_values.extend(yearly_vals)
            else:
                y_values.extend(vals)
    
    y_max = max(y_values) * 1.05 if y_values else 1000000
    y_min = min(0, min(y_values) * 1.05) if y_values else 0
    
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
            range=[START_YEAR, END_YEAR],
            constrain="range",
            tickmode='array',
            tickvals=list(range(START_YEAR, END_YEAR + 1, 5)),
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
    
    return fig


def build_capital_vs_value_chart(capital_df: pd.DataFrame) -> go.Figure:
    """
    Build bar chart comparing capital invested vs final investment value.
    
    Args:
        capital_df: DataFrame with columns: Scenario, Total Capital Invested, Final Investment Value
    
    Returns:
        Plotly Figure object
    """
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Capital Invested',
        x=capital_df['Scenario'],
        y=capital_df['Total Capital Invested'],
        marker_color='#95a5a6',
        hovertemplate="<b>%{x}</b><br>Capital Invested: $%{y:,.0f}<extra></extra>"
    ))
    
    fig.add_trace(go.Bar(
        name='Final Investment Value',
        x=capital_df['Scenario'],
        y=capital_df['Final Investment Value'],
        marker_color='#2ecc71',
        hovertemplate="<b>%{x}</b><br>Final Value: $%{y:,.0f}<extra></extra>"
    ))
    
    fig.update_layout(
        barmode='group',
        height=400,
        margin=dict(l=0, r=0, t=40, b=0),
        yaxis_tickformat="$,.0f",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5)
    )
    
    return fig


def build_annual_investment_chart(
    monthly_budget_base: float,
    annual_budget_increase: float,
    initial_rent: float,
    annual_rent_increase: float
) -> go.Figure:
    """
    Build line chart showing annual investment amounts by scenario.
    
    Args:
        monthly_budget_base: Starting monthly budget
        annual_budget_increase: Annual budget growth rate (decimal)
        initial_rent: Starting monthly rent
        annual_rent_increase: Annual rent increase rate (decimal)
    
    Returns:
        Plotly Figure object
    
    MODIFICATION GUIDE:
    - To change how investments are calculated per scenario, modify the loop below
    - This is a simplified view - actual simulation may differ slightly
    """
    yearly_invest = {
        "30-Year Mortgage": [],
        "15-Year Mortgage": [],
        "5-Year Payoff": [],
        "Rent Only": []
    }
    yearly_labels = []
    est_payoff_years = 5  # 5-Year scenario pays off in exactly 5 years
    
    for year in range(1, 31):
        yearly_labels.append(START_YEAR + year)
        year_budget = monthly_budget_base * ((1 + annual_budget_increase) ** (year - 1))
        
        for scenario in yearly_invest.keys():
            if scenario == "Rent Only":
                rent = initial_rent * ((1 + annual_rent_increase) ** (year - 1))
                monthly_housing = rent + 25  # renter's insurance
            elif scenario == "30-Year Mortgage":
                monthly_housing = PMT_30YR + HIDDEN_COSTS
            elif scenario == "15-Year Mortgage":
                monthly_housing = PMT_15YR + HIDDEN_COSTS if year <= 15 else HIDDEN_COSTS
            else:  # 5-Year Payoff
                if year <= est_payoff_years:
                    yearly_invest[scenario].append(0)
                    continue
                else:
                    monthly_housing = HIDDEN_COSTS
            
            annual_investable = max(0, (year_budget - monthly_housing) * 12)
            yearly_invest[scenario].append(annual_investable)
    
    # Pad to 30 values if needed
    for scenario, values in yearly_invest.items():
        while len(values) < 30:
            year_idx = len(values)
            year_budget = monthly_budget_base * ((1 + annual_budget_increase) ** year_idx)
            if scenario == "5-Year Payoff":
                values.append((year_budget - HIDDEN_COSTS) * 12)
            else:
                values.append(values[-1] if values else 0)
    
    fig = go.Figure()
    
    for scenario, values in yearly_invest.items():
        fig.add_trace(go.Scatter(
            x=yearly_labels,
            y=values,
            mode='lines+markers',
            name=scenario,
            line=dict(color=SCENARIO_COLORS[scenario], width=2),
            marker=dict(size=5),
            hovertemplate=f"<b>{scenario}</b><br>%{{x}}<br>Annual Investment: $%{{y:,.0f}}<extra></extra>"
        ))
    
    y_max_invest = max(max(v) for v in yearly_invest.values()) * 1.05
    
    fig.update_layout(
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
            range=[START_YEAR + 1, END_YEAR],
            constrain="range",
            tickmode='array',
            tickvals=list(range(START_YEAR + 1, END_YEAR + 1, 5)),
            fixedrange=False,
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
        hovermode="x unified",
        dragmode="pan",
    )
    
    return fig


# =============================================================================
# CHART CONFIGURATION (used when rendering with st.plotly_chart)
# =============================================================================
INTERACTIVE_CHART_CONFIG = {
    'scrollZoom': True,
    'displayModeBar': True,
    'displaylogo': False,
    'modeBarButtonsToRemove': ['lasso2d', 'select2d', 'autoScale2d', 'zoomOut2d'],
}

STATIC_CHART_CONFIG = {
    'displayModeBar': False,
    'displaylogo': False,
}
