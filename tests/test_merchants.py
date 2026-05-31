from core.merchants import extract_merchant


def test_upi_swiggy_instamart():
    desc = "UPI/SWIGGY INSTAMART/4567890123/Payment to merchant"
    assert extract_merchant(desc) == "Swiggy Instamart"


def test_pos_zepto_marketplace():
    desc = "POS 5239 ZEPTO MARKETPLACE BANGALORE"
    assert extract_merchant(desc) == "Zepto Marketplace"


def test_neft_drops_rail_and_ref_ids():
    desc = "NEFT-CITI0001234-ACME CORP SALARY"
    assert extract_merchant(desc) == "Acme Corp"


def test_plain_merchant():
    assert extract_merchant("ZOMATO ONLINE ORDER") == "Zomato Online"


def test_empty_returns_unknown():
    assert extract_merchant("") == "Unknown"
    assert extract_merchant("   ") == "Unknown"


def test_only_noise_returns_unknown():
    assert extract_merchant("UPI/123456/0099887766") == "Unknown"


def test_truncates_to_two_tokens():
    assert extract_merchant("SWIGGY INSTAMART BANGALORE INDIA") == "Swiggy Instamart"


def test_none_returns_unknown():
    assert extract_merchant(None) == "Unknown"


def test_non_string_input_returns_unknown():
    assert extract_merchant(12345) == "Unknown"
