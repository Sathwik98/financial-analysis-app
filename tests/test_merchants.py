from core.merchants import extract_merchant


def test_upi_swiggy_instamart():
    desc = "UPI/SWIGGY INSTAMART/4567890123/Payment to merchant"
    assert extract_merchant(desc) == "Swiggy Instamart"


def test_pos_zepto_marketplace():
    desc = "POS 5239 ZEPTO MARKETPLACE BANGALORE"
    assert extract_merchant(desc) == "Zepto Marketplace"


def test_neft_salary_drops_rail_and_refs():
    desc = "NEFT-CITI0001234-ACME CORP SALARY"
    assert extract_merchant(desc) == "Acme Corp"


def test_plain_merchant():
    assert extract_merchant("ZOMATO ONLINE ORDER") == "Zomato Online"


def test_empty_returns_unknown():
    assert extract_merchant("") == "Unknown"
    assert extract_merchant("   ") == "Unknown"


def test_only_noise_returns_unknown():
    assert extract_merchant("UPI/123456/0099887766") == "Unknown"
