"""
Day 5, Session 2 -- Exercise 5: right to be forgotten.

Tests clear_profile() and expire_stale_profiles() from src/profile_store.py.
Runs entirely offline (no LLM calls needed).

Run: python -m eval.test_privacy
"""
import datetime as dt
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.profile_store import (
    get_profile, update_profile, clear_profile, expire_stale_profiles, _load_all, _save_all,
)

TEST_USER = "privacy_test_user"


def test_clear_my_data():
    print("=== Test 1: Clear my data ===")
    update_profile(TEST_USER, name="Test User", branch_interest="ECE")
    profile = get_profile(TEST_USER)
    print(f"Profile created: {profile}")
    assert profile["name"] == "Test User"

    deleted = clear_profile(TEST_USER)
    print(f"clear_profile() returned: {deleted}")
    assert deleted is True

    fresh = get_profile(TEST_USER)
    print(f"Profile after clearing (should look brand-new): {fresh}")
    assert fresh["name"] is None, "Profile should be treated as new after clearing"
    print("PASS: user is treated as new after clearing.\n")


def test_auto_expire():
    print("=== Test 2: 30-day auto-expiry ===")
    update_profile(TEST_USER, name="Stale User", branch_interest="EEE")

    # Manually backdate last_accessed_at to simulate 31 days of inactivity.
    data = _load_all()
    stale_date = (dt.datetime.now() - dt.timedelta(days=31)).isoformat()
    data[TEST_USER]["last_accessed_at"] = stale_date
    _save_all(data)
    print(f"Backdated last_accessed_at to {stale_date} (31 days ago).")

    deleted = expire_stale_profiles()
    print(f"expire_stale_profiles() deleted: {deleted}")
    assert TEST_USER in deleted, "Stale profile should have been auto-deleted"
    print("PASS: profile inactive for >30 days was auto-deleted.\n")


if __name__ == "__main__":
    test_clear_my_data()
    test_auto_expire()
    print("All Exercise 5 privacy tests passed.")
