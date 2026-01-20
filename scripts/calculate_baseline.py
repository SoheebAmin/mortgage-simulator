#!/usr/bin/env python3
"""Calculate baseline housing OR investment budget from 5.17-year scenario"""

mortgage = 3697.85
prop_tax = 500
insurance = 200
repairs = 200
hoa_annual = 350
hoa_monthly = hoa_annual / 12

total_monthly = mortgage + prop_tax + insurance + repairs + hoa_monthly
total_yearly = total_monthly * 12

print("=" * 60)
print("BASELINE HOUSING OR INVESTMENT BUDGET")
print("(Derived from your 5.17-year payoff scenario)")
print("=" * 60)
print(f"Monthly Mortgage Payment:    ${mortgage:>12,.2f}")
print(f"Monthly Property Tax:        ${prop_tax:>12,.2f}")
print(f"Monthly Insurance:           ${insurance:>12,.2f}")
print(f"Monthly Repairs/Maintenance: ${repairs:>12,.2f}")
print(f"Monthly HOA:                 ${hoa_monthly:>12,.2f}")
print("-" * 60)
print(f"TOTAL MONTHLY BUDGET:        ${total_monthly:>12,.2f}")
print(f"TOTAL ANNUAL BUDGET:         ${total_yearly:>12,.2f}")
print("=" * 60)
print()
print("This $4,627.02/month is the baseline for all scenarios.")
print("Any amount NOT spent on housing goes to investment.")
print()
print("SCENARIO BREAKDOWN:")
print("-" * 60)
print("30-Year: Housing = $3,753.38 -> Invest $873.64/month")
print("15-Year: Housing = $4,627.02 -> Invest $0/month (then $3,697.85/month after payoff)")
print("5.17-Year: Housing = $4,627.02 -> Invest $0/month (then $3,697.85/month after payoff)")
print("Rent: Housing = (rent + insurance) -> Invest remainder")
