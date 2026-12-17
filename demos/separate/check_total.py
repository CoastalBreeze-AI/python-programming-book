"""Chapter 3 demonstration: Listing 3.9.

Generated from the chapter, so it matches the printed code.
It stops with an AssertionError on purpose.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/separate/check_total.py
"""


# ---- Listing 3.9 ----
parts = [3333, 3333, 3333]
total = 10000
assert sum(parts) == total, f"parts add to {sum(parts)}, not {total}"
print("parts are consistent")
