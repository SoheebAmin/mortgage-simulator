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
        
        # Different line widths so overlapping lines are both visible
        line_widths = {"5-Year Payoff": 5, "15-Year Mortgage": 4, "30-Year Mortgage": 3, "Rent Only": 2}
        fig.add_trace(go.Scatter(
            x=df["Year"],
            y=y_data,
            mode='lines+markers',
            name=scenario,
            line=dict(color=SCENARIO_COLORS[scenario], width=line_widths.get(scenario, 3)),
            marker=dict(size=8),
            opacity=0.85,  # Slight transparency so overlapping lines show through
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
    
    # Get actual year range from data
    x_min = df["Year"].min()
    x_max = df["Year"].max()
    
    # Calculate tick intervals based on range
    year_span = x_max - x_min
    if year_span <= 10:
        tick_interval = 1
    elif year_span <= 20:
        tick_interval = 2
    else:
        tick_interval = 5
    
    fig.update_layout(
        height=500,
        margin=dict(l=0, r=0, t=40, b=0),
        xaxis_title="Year",
        yaxis_title=y_axis_title,
        yaxis_tickformat="$,.0f",
        yaxis=dict(
            range=[y_min, y_max],
            autorange=False,
            fixedrange=False,
            # Allow negative values for depression scenarios
            minallowed=y_min * 1.1 if y_min < 0 else y_min,
            maxallowed=y_max * 1.1,
        ),
        xaxis=dict(
            range=[x_min, x_max],
            autorange=False,
            tickmode='array',
            tickvals=list(range(x_min, x_max + 1, tick_interval)),
            fixedrange=False,
            minallowed=x_min,
            maxallowed=x_max,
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


def build_capital_vs_value_chart(capital_df: pd.DataFrame, value_type: str = "📊 Net Worth (Stocks + Equity)") -> go.Figure:
    """
    Build bar chart comparing capital invested vs final value.
    Shows how much money was put in vs what it grew to.
    
    Args:
        capital_df: DataFrame with columns: Scenario, Total Capital Invested, Final Investment Value, Home Equity
        value_type: What to show - "📊 Net Worth (Stocks + Equity)", "📈 Stocks Only", or "🏠 Home Equity Only"
    
    Returns:
        Plotly Figure object
    """
    fig = go.Figure()
    
    scenarios = capital_df['Scenario'].tolist()
    stocks = capital_df['Final Investment Value'].tolist()
    equity = capital_df['Home Equity'].tolist()
    stock_capital = capital_df['Total Capital Invested'].tolist()
    housing_capital = capital_df['Housing Capital'].tolist() if 'Housing Capital' in capital_df.columns else [0] * len(scenarios)
    
    # Determine what value AND what capital to show based on selection
    # Match capital to value type for accurate ROI comparison
    if "Stocks Only" in value_type:
        final_value = stocks
        capital_in = stock_capital  # Only stock contributions
        value_label = "📈 Final Stocks Value"
        capital_label = "💵 Stock Capital"
        bar_color = '#10b981'  # Green
        hover_text = "Stock Portfolio"
    elif "Home Equity" in value_type:
        final_value = equity
        capital_in = housing_capital  # Only housing costs
        value_label = "🏠 Home Equity"
        capital_label = "💵 Housing Capital"
        bar_color = '#3b82f6'  # Blue
        hover_text = "Home Equity"
    else:  # Net Worth (Stocks + Equity)
        final_value = [s + e for s, e in zip(stocks, equity)]
        capital_in = [sc + hc for sc, hc in zip(stock_capital, housing_capital)]  # Total capital
        value_label = "📊 Net Worth"
        capital_label = "💵 Total Capital"
        bar_color = '#8b5cf6'  # Purple
        hover_text = "Net Worth (Stocks + Equity)"
    
    # Create x positions for grouped bars
    x_positions = list(range(len(scenarios)))
    bar_width = 0.25  # Thin bars
    
    fig.add_trace(go.Bar(
        name=capital_label,
        x=[x - bar_width/2 for x in x_positions],
        y=capital_in,
        width=bar_width,
        marker_color='#6b7280',  # Gray
        hovertemplate="<b>%{customdata}</b><br>Money Put In: $%{y:,.0f}<extra></extra>",
        customdata=scenarios
    ))
    
    fig.add_trace(go.Bar(
        name=value_label,
        x=[x + bar_width/2 for x in x_positions],
        y=final_value,
        width=bar_width,
        marker_color=bar_color,
        hovertemplate=f"<b>%{{customdata}}</b><br>{hover_text}: $%{{y:,.0f}}<extra></extra>",
        customdata=scenarios
    ))
    
    # Add gain labels on top of the value bars
    for i, (cap, val) in enumerate(zip(capital_in, final_value)):
        gain = val - cap
        gain_pct = (gain / cap * 100) if cap > 0 else 0
        label_color = bar_color if gain >= 0 else '#ef4444'
        fig.add_annotation(
            x=x_positions[i] + bar_width/2,
            y=val,
            text=f"{gain_pct:+.0f}%",
            showarrow=False,
            yshift=12,
            font=dict(size=11, color=label_color, weight='bold')
        )
    
    fig.update_layout(
        barmode='group',
        height=350,
        margin=dict(l=0, r=0, t=50, b=0),
        yaxis_tickformat="$,.0f",
        yaxis_title="Value ($)",
        xaxis=dict(
            tickmode='array',
            tickvals=x_positions,
            ticktext=scenarios,
            tickfont=dict(size=11)
        ),
        legend=dict(
            orientation="h", 
            yanchor="bottom", 
            y=1.02, 
            xanchor="center", 
            x=0.5
        ),
        bargap=0.5,  # Gap between scenario groups
    )
    
    return fig


def build_annual_investment_chart(
    monthly_budget_base: float,
    annual_budget_increase: float,
    initial_rent: float,
    annual_rent_increase: float,
    view_start_year: int = 0,
    view_end_year: int = 30
) -> go.Figure:
    """
    Build line chart showing annual investment amounts by scenario.
    
    Args:
        monthly_budget_base: Starting monthly budget
        annual_budget_increase: Annual budget growth rate (decimal)
        initial_rent: Starting monthly rent
        annual_rent_increase: Annual rent increase rate (decimal)
        view_start_year: Start of view range (0-30)
        view_end_year: End of view range (0-30)
    
    Returns:
        Plotly Figure object
    
    MODIFICATION GUIDE:
    - To change how investments are calculated per scenario, modify the loop below
    - This is a simplified view - actual simulation may differ slightly
    """
    # Order: 5-Year, 15-Year, 30-Year, Rent Only (matches cards)
    scenario_order = ["5-Year Payoff", "15-Year Mortgage", "30-Year Mortgage", "Rent Only"]
    yearly_invest = {s: [] for s in scenario_order}
    yearly_labels = []
    est_payoff_years = 5  # 5-Year scenario pays off in exactly 5 years
    
    # Only include years in view range (year 1-30 maps to index 0-29)
    start_idx = max(1, view_start_year)  # Can't start at year 0 for investment
    end_idx = view_end_year
    
    for year in range(start_idx, end_idx + 1):
        yearly_labels.append(START_YEAR + year)
        year_budget = monthly_budget_base * ((1 + annual_budget_increase) ** (year - 1))
        
        for scenario in scenario_order:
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
    
    fig = go.Figure()
    
    # Different line widths so overlapping lines are both visible
    line_widths = {"5-Year Payoff": 4, "15-Year Mortgage": 3, "30-Year Mortgage": 2, "Rent Only": 2}
    
    for scenario in scenario_order:
        values = yearly_invest[scenario]
        fig.add_trace(go.Scatter(
            x=yearly_labels,
            y=values[:len(yearly_labels)],  # Match lengths
            mode='lines+markers',
            name=scenario,
            line=dict(color=SCENARIO_COLORS[scenario], width=line_widths.get(scenario, 2)),
            marker=dict(size=6),
            opacity=0.85,  # Slight transparency so overlapping lines show through
            hovertemplate=f"<b>{scenario}</b><br>%{{x}}<br>Annual Investment: $%{{y:,.0f}}<extra></extra>"
        ))
    
    # Calculate y-axis max from visible data
    all_values = [v for vals in yearly_invest.values() for v in vals[:len(yearly_labels)]]
    y_max_invest = max(all_values) * 1.05 if all_values else 100000
    
    # Calculate x-axis range and ticks
    x_min = min(yearly_labels) if yearly_labels else START_YEAR + 1
    x_max = max(yearly_labels) if yearly_labels else END_YEAR
    year_span = x_max - x_min
    tick_interval = 1 if year_span <= 10 else (2 if year_span <= 20 else 5)
    
    fig.update_layout(
        height=400,
        margin=dict(l=0, r=0, t=40, b=0),
        xaxis_title="Year",
        yaxis_title="Annual Investment ($)",
        yaxis_tickformat="$,.0f",
        yaxis=dict(
            range=[0, y_max_invest],
            autorange=False,
            fixedrange=False,
            rangemode="tozero",
            minallowed=0,
            maxallowed=y_max_invest * 1.1,
        ),
        xaxis=dict(
            range=[x_min, x_max],
            autorange=False,
            tickmode='array',
            tickvals=list(range(x_min, x_max + 1, tick_interval)),
            fixedrange=False,
            minallowed=x_min,
            maxallowed=x_max,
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
