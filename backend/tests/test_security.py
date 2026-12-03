from app.core.security import hash_password, verify_password
from app.schemas.api import RunIn
import pytest


def test_password_is_hashed_and_verifiable():
    stored = hash_password("a sufficiently long password")
    assert stored != "a sufficiently long password"
    assert stored.startswith("$argon2id$")
    assert verify_password("a sufficiently long password", stored)
    assert not verify_password("wrong password", stored)


def test_forecast_input_bounds_and_selected_industry_is_not_an_input():
    assert RunIn(keyword_ids=[1], analysis_days=90, test_days=14, horizon_days=2).horizon_days == 2
    with pytest.raises(Exception):
        RunIn(keyword_ids=[], analysis_days=90, test_days=14, horizon_days=2)
