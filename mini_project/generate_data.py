import random
from datetime import datetime, timedelta

import pandas as pd


random.seed(41)

campaigns = ["Education", "Health", "Relief", "Environment", "Community"]
donor_types = ["Individual", "Corporate"]

rows = []
start = datetime(2025, 1, 1)

for i in range(1, 121):
    campaign = random.choice(campaigns) if i != 118 else None
    donor_type = "Corporate" if i % 11 == 0 or i in (41, 73, 102) else "Individual"
    if donor_type == "Corporate":
        amount = random.choice([25000, 50000, 75000, 100000, 250000])
    else:
        amount = random.choice([500, 1000, 1500, 2500, 5000, 10000])

    rows.append(
        {
            "donation_id": f"DON{i:03d}",
            "donor_ref": f"D-{((i - 1) % 72) + 1:03d}",
            "campaign": campaign,
            "amount": amount,
            "donated_on": (start + timedelta(days=random.randint(0, 364))).strftime("%Y-%m-%d"),
            "donor_type": donor_type,
            "first_time": "Yes" if i <= 55 else random.choice(["Yes", "No"]),
        }
    )

pd.DataFrame(rows).to_csv("data/donations.csv", index=False)
print("Created data/donations.csv with 120 records")
