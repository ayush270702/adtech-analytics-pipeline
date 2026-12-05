from decimal import Decimal
def test_ctr_ratio():
 assert Decimal(50)/Decimal(1000)==Decimal("0.05")
def test_roas_zero_spend_is_null():
 spend=Decimal("0")
 roas=None if spend==0 else Decimal("100")/spend
 assert roas is None
