from openstockdata.tencent import _parse_tencent_line


def test_parse_tencent_quote_line():
    line = (
        'v_sh600519="1~贵州茅台~600519~1500.00~1499.00~1501.00~1000~0~0~'
        '1499.90~1~1500.00~2~~~~~~~1500.10~3~~~~~~~~~~20260518150000~1.00~0.07~'
        '1510.00~1490.00~~~1500000.00~0.10~30.00~~~~~~20000.00~8.00";'
    )
    data = _parse_tencent_line(line)
    assert data["name"] == "贵州茅台"
    assert data["code"] == "600519"
    assert data["price"] == 1500.00
    assert data["pe_ttm"] == 30.0
    assert data["pb"] == 8.0
