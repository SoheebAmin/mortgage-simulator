import pandas as pd
import math

# --- CONSTANTS ---
MONTHS = 360
ANNUAL_INVEST_RETURN = 0.104
MONTHLY_INVEST_RETURN = (1 + ANNUAL_INVEST_RETURN)**(1/12) - 1
ANNUAL_HOME_APPRECIATION = 0.038  # Oakville, MO estimate
MONTHLY_HOME_APPRECIATION = (1 + ANNUAL_HOME_APPRECIATION)**(1/12) - 1
ANNUAL_RENT_INCREASE = 0.035

# --- INITIAL VALUES ---
HOME_VALUE_START = 500000
LOAN_AMOUNT = 425000 # 15% down
DOWN_PAYMENT = 75000
CLOSING_COSTS = 7000

# BUDGETS (The "Pool of Money")
EXTRA_PAYMENT_MONTHS = 62
AVG_EXTRA_PAYMENT = 4436.10
BASE_MORTGAGE_15 = 3697.85
HIDDEN_COSTS = 929.17 # Tax (500) + Ins (200) + Repairs (200) + HOA (29.17)

# The total pool of funds available for housing + investment in ALL scenarios
POOL_YRS_1_5 = BASE_MORTGAGE_15 + AVG_EXTRA_PAYMENT + HIDDEN_COSTS # ~$9,063.12
POOL_YRS_6_30 = BASE_MORTGAGE_15 + HIDDEN_COSTS # $4,627.02

def run_simulation():
    # Scenario Data Containers
    scenarios = {
        "30-Year (7%)": {"invested": 0, "balance": 425000, "rate": 0.07/12, "pmt": 2824.21},
        "15-Year (6.5%)": {"invested": 0, "balance": 425000, "rate": 0.065/12, "pmt": 3697.85},
        "5.17-Year Payoff": {"invested": 0, "balance": 425000, "rate": 0.065/12, "pmt": 3697.85},
        "Rent Only": {"invested": DOWN_PAYMENT + CLOSING_COSTS, "rent": 3200, "renter_ins": 25}
    }

    results = []
    current_home_value = HOME_VALUE_START

    for m in range(1, MONTHS + 1):
        month_budget = POOL_YRS_1_5 if m <= EXTRA_PAYMENT_MONTHS else POOL_YRS_6_30
        current_home_value *= (1 + MONTHLY_HOME_APPRECIATION)
        
        # 1. 30-Year Scenario
        s = scenarios["30-Year (7%)"]
        if s["balance"] > 0:
            interest = s["balance"] * s["rate"]
            principal = min(s["balance"], s["pmt"] - interest)
            s["balance"] -= principal
            housing_cost = s["pmt"] + HIDDEN_COSTS
        else:
            housing_cost = HIDDEN_COSTS
        investable = month_budget - housing_cost
        s["invested"] = (s["invested"] + investable) * (1 + MONTHLY_INVEST_RETURN)

        # 2. 15-Year Scenario
        s = scenarios["15-Year (6.5%)"]
        if s["balance"] > 0:
            interest = s["balance"] * s["rate"]
            principal = min(s["balance"], s["pmt"] - interest)
            s["balance"] -= principal
            housing_cost = s["pmt"] + HIDDEN_COSTS
        else:
            housing_cost = HIDDEN_COSTS
        investable = month_budget - housing_cost
        s["invested"] = (s["invested"] + investable) * (1 + MONTHLY_INVEST_RETURN)

        # 3. 5.17-Year Payoff
        s = scenarios["5.17-Year Payoff"]
        if s["balance"] > 0:
            interest = s["balance"] * s["rate"]
            # All pool money (minus hidden costs) goes to mortgage
            principal = min(s["balance"], (month_budget - HIDDEN_COSTS) - interest)
            s["balance"] -= principal
            housing_cost = month_budget # No money left to invest
        else:
            housing_cost = HIDDEN_COSTS
        investable = month_budget - housing_cost
        s["invested"] = (s["invested"] + investable) * (1 + MONTHLY_INVEST_RETURN)

        # 4. Rent Only
        s = scenarios["Rent Only"]
        if m % 12 == 1 and m > 1:
            s["rent"] *= (1 + ANNUAL_RENT_INCREASE)
        housing_cost = s["rent"] + s["renter_ins"]
        investable = month_budget - housing_cost
        s["invested"] = (s["invested"] + investable) * (1 + MONTHLY_INVEST_RETURN)

        # Snapshot every 5 years + final
        if m % 60 == 0 or m == MONTHS:
            year = m // 12
            results.append({
                "Year": year,
                "Home Value": current_home_value,
                "NW_30yr": (current_home_value - scenarios["30-Year (7%)"]["balance"]) + scenarios["30-Year (7%)"]["invested"],
                "NW_15yr": (current_home_value - scenarios["15-Year (6.5%)"]["balance"]) + scenarios["15-Year (6.5%)"]["invested"],
                "NW_5yr": (current_home_value - scenarios["5.17-Year Payoff"]["balance"]) + scenarios["5.17-Year Payoff"]["invested"],
                "NW_Rent": scenarios["Rent Only"]["invested"]
            })

    return pd.DataFrame(results)

df = run_simulation()

# Formatting for display
pd.options.display.float_format = '${:,.2f}'.format
print("\n" + "="*80)
print("CORRECTED NET WORTH COMPARISON: OAKVILLE, MO (63129)")
print("="*80)
print(df.to_string(index=False))

# Calculate Final Winner
final = df.iloc[-1]
winner = final[['NW_30yr', 'NW_15yr', 'NW_5yr', 'NW_Rent']].idxmax()
print("\n" + "="*80)
print(f"THE FINAL WINNER AT 30 YEARS: {winner}")
print("="*80)
