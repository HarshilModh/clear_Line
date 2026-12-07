"""Business limits and file paths. All money is in integer cents."""

from decimal import Decimal
from pathlib import Path

# A wire fee is a bank charge taken out of the payment before it arrives.
FEE_MAX_CENTS = 50_00
# Payments at or above this amount always go to a human.
AUTO_LIMIT_CENTS = 50_000_00

# "2/10 net 30": 2% off if paid within 10 days of the invoice date, else full amount in 30.
DISCOUNT_RATE = Decimal("0.02")
DISCOUNT_DAYS = 10
NET_DAYS = 30

MAX_INVOICES_PER_PAYMENT = 4

# Fuzzy payer-name match: minimum score, and minimum lead over the second best.
NAME_MATCH_MIN_SCORE = 92
NAME_MATCH_MIN_LEAD = 5

PROMPT_VERSION = "extract_v1"

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
