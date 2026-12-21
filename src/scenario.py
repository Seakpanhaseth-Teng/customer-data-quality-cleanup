"""How often each problem occurs, and the traps for matching."""

TRUE_CUSTOMERS = 12_000
# System: share of true customers it holds, share holding a second record of the same person
COVERAGE = {"CBS": (0.78, 0.03), "LOS": (0.38, 0.0), "MOB": (0.45, 0.05)}

NAME_VARIANT = 0.22          # given name written another way
SURNAME_VARIANT = 0.08
GIVEN_FIRST = {"CBS": 0.0, "LOS": 0.0, "MOB": 0.30}      # name order reversed
UPPER_CASE = {"CBS": 0.03, "LOS": 0.25, "MOB": 0.20}
EXTRA_SPACES = 0.08

MOVED = 0.10                 # customers who changed province and phone; older records keep the old values
PROVINCE_VARIANT = {"CBS": 0.08, "LOS": 0.30, "MOB": 0.45}

DOB_MISSING = {"CBS": 0.01, "LOS": 0.02, "MOB": 0.10}
DOB_PLACEHOLDER = 0.012      # 1900-01-01 from the CBS migration
DOB_FUTURE = 0.004
DOB_IMPOSSIBLE_DAY = 0.004   # such as 30 February
DOB_SWAPPED = 0.03           # day and month swapped in the app, when both are 12 or less

ID_MISSING = {"CBS": 0.04, "LOS": 0.03, "MOB": 0.80}
ID_TYPO = 0.008              # one digit wrong
SHARED_ID_PAIRS = 20         # a loan record carries another customer's ID card number

PHONE_MISSING = {"CBS": 0.04, "LOS": 0.02, "MOB": 0.01}
PHONE_INVALID = 0.01
EMAIL_HAS = {"CBS": 0.50, "LOS": 0.40, "MOB": 0.90}
EMAIL_INVALID = 0.04
EMAIL_DOMAIN_TYPO = 0.02

SAME_NAME_SAME_DOB_PAIRS = 25   # two different people with the same name and birth date
