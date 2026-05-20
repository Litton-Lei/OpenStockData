import pytest

from openstockdata.utils import detect_market, eastmoney_sec_code, normalize_code, tencent_symbol


def test_normalize_code_accepts_prefixed_values():
    assert normalize_code("sh600519") == "600519"
    assert normalize_code("0.000001") == "000001"


def test_detect_market():
    assert detect_market("600519") == "sh"
    assert detect_market("000001") == "sz"
    assert detect_market("bj832000") == "bj"


def test_provider_symbols():
    assert eastmoney_sec_code("600519") == "1.600519"
    assert eastmoney_sec_code("000001") == "0.000001"
    assert tencent_symbol("600519") == "sh600519"


def test_invalid_code():
    with pytest.raises(ValueError):
        normalize_code("not-a-code")
