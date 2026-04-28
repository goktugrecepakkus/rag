"""
Unit tests for the Windows AI Agent.
Run with: pytest tests/ -v
"""
import os
import sys
import json
import hashlib
import pytest
import pandas as pd

# Ensure project root is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent.core import parse_action, _extract_trade_amount, _normalize_trade_params_from_user
from agent.trading_tools import _amount_to_lots
from agent.fraud import (
    analyze_transactions,
    _rule_high_amount, _rule_risky_category,
    _rule_foreign_country, _rule_night_transaction,
    _rule_rapid_sequence, _rule_duplicate_amount,
    _rule_impossible_travel,
)
from config import SAFE_COMMANDS, PIN_HASH


# ═══════════════════════════════════════════════════════════════
# PARSE ACTION TESTS
# ═══════════════════════════════════════════════════════════════

class TestParseAction:

    def test_valid_json(self):
        text = 'I will check system info. {"tool": "get_system_info", "params": {}}'
        result = parse_action(text)
        assert result is not None
        assert result["tool"] == "get_system_info"

    def test_no_json(self):
        text = "Hello, I am just chatting with you."
        result = parse_action(text)
        assert result is None

    def test_nested_json(self):
        text = '{"tool": "run_command", "params": {"cmd": "dir"}}'
        result = parse_action(text)
        assert result["tool"] == "run_command"
        assert result["params"]["cmd"] == "dir"

    def test_malformed_json(self):
        text = '{"tool": "broken'
        result = parse_action(text)
        assert result is None


class TestTradeAmountParsing:

    def test_extract_euroluk_amount(self):
        assert _extract_trade_amount("EURUSD 100 euroluk al") == "100"

    def test_normalize_trade_params_overrides_model_volume(self):
        params = {"symbol": "EURUSD", "action": "buy", "volume": "0.1"}
        normalized = _normalize_trade_params_from_user(
            "execute_trade_gui", params, "100 euro al"
        )
        assert normalized["amount"] == "100"
        assert normalized["volume"] == "0.1"

    def test_amount_to_lots_rounds_to_broker_minimum(self):
        class SymbolInfo:
            trade_contract_size = 100000
            volume_min = 0.01
            volume_max = 100
            volume_step = 0.01

        volume, warning = _amount_to_lots(100, SymbolInfo())
        assert volume == 0.01
        assert "minimum" in warning.lower()


# ═══════════════════════════════════════════════════════════════
# FRAUD DETECTION TESTS
# ═══════════════════════════════════════════════════════════════

class TestFraudRules:

    def _make_row(self, **kwargs):
        defaults = {
            'date': '2026-04-01 10:00',
            'account_id': 1001,
            'transaction_type': 'debit',
            'merchant': 'TestMerchant',
            'category': 'Shopping',
            'amount': 500,
            'currency': 'TRY',
            'country': 'Turkey',
            'channel': 'card'
        }
        defaults.update(kwargs)
        return pd.Series(defaults)

    def test_high_amount_triggered(self):
        row = self._make_row(amount=10000)
        assert _rule_high_amount(row, 1000) == 30

    def test_high_amount_not_triggered(self):
        row = self._make_row(amount=500)
        assert _rule_high_amount(row, 1000) == 0

    def test_risky_category_crypto(self):
        row = self._make_row(category='Crypto')
        assert _rule_risky_category(row) == 40

    def test_risky_category_gambling(self):
        row = self._make_row(category='Gambling')
        assert _rule_risky_category(row) == 40

    def test_risky_category_normal(self):
        row = self._make_row(category='Groceries')
        assert _rule_risky_category(row) == 0

    def test_foreign_country(self):
        row = self._make_row(country='Nigeria')
        assert _rule_foreign_country(row) == 20

    def test_domestic_country(self):
        row = self._make_row(country='Turkey')
        assert _rule_foreign_country(row) == 0

    def test_night_transaction(self):
        row = self._make_row(date='2026-04-01 02:30', amount=5000)
        assert _rule_night_transaction(row) == 25

    def test_day_transaction(self):
        row = self._make_row(date='2026-04-01 14:00', amount=5000)
        assert _rule_night_transaction(row) == 0

    def test_night_low_amount(self):
        """Night but low amount should not trigger."""
        row = self._make_row(date='2026-04-01 02:30', amount=100)
        assert _rule_night_transaction(row) == 0


class TestFraudBatchRules:

    def _make_df(self, rows):
        return pd.DataFrame(rows)

    def test_rapid_sequence(self):
        rows = [
            {'date': '2026-04-01 01:00', 'account_id': 1, 'amount': 100, 'country': 'Turkey',
             'transaction_type': 'debit', 'merchant': 'A', 'category': 'X', 'currency': 'TRY', 'channel': 'card'},
            {'date': '2026-04-01 01:03', 'account_id': 1, 'amount': 200, 'country': 'Turkey',
             'transaction_type': 'debit', 'merchant': 'B', 'category': 'X', 'currency': 'TRY', 'channel': 'card'},
            {'date': '2026-04-01 01:05', 'account_id': 1, 'amount': 300, 'country': 'Turkey',
             'transaction_type': 'debit', 'merchant': 'C', 'category': 'X', 'currency': 'TRY', 'channel': 'card'},
        ]
        df = self._make_df(rows)
        bonuses = _rule_rapid_sequence(df)
        assert len(bonuses) == 3
        assert all(v >= 25 for v in bonuses.values())

    def test_no_rapid_sequence(self):
        rows = [
            {'date': '2026-04-01 01:00', 'account_id': 1, 'amount': 100, 'country': 'Turkey',
             'transaction_type': 'debit', 'merchant': 'A', 'category': 'X', 'currency': 'TRY', 'channel': 'card'},
            {'date': '2026-04-01 12:00', 'account_id': 1, 'amount': 200, 'country': 'Turkey',
             'transaction_type': 'debit', 'merchant': 'B', 'category': 'X', 'currency': 'TRY', 'channel': 'card'},
        ]
        df = self._make_df(rows)
        bonuses = _rule_rapid_sequence(df)
        assert len(bonuses) == 0

    def test_impossible_travel(self):
        rows = [
            {'date': '2026-04-01 08:00', 'account_id': 1, 'amount': 100, 'country': 'Turkey',
             'transaction_type': 'debit', 'merchant': 'A', 'category': 'X', 'currency': 'TRY', 'channel': 'card'},
            {'date': '2026-04-01 09:00', 'account_id': 1, 'amount': 200, 'country': 'Nigeria',
             'transaction_type': 'debit', 'merchant': 'B', 'category': 'X', 'currency': 'TRY', 'channel': 'card'},
        ]
        df = self._make_df(rows)
        bonuses = _rule_impossible_travel(df)
        assert len(bonuses) == 2
        assert all(v >= 30 for v in bonuses.values())

    def test_duplicate_amount(self):
        rows = [
            {'date': f'2026-04-01 0{i}:00', 'account_id': 1, 'amount': 500, 'country': 'Turkey',
             'transaction_type': 'debit', 'merchant': 'A', 'category': 'X', 'currency': 'TRY', 'channel': 'card'}
            for i in range(1, 4)
        ]
        df = self._make_df(rows)
        bonuses = _rule_duplicate_amount(df)
        assert len(bonuses) == 3


class TestAnalyzeTransactions:

    def test_sample_file(self):
        result = analyze_transactions("data/sample_transactions.csv")
        assert "FRAUD ANALİZ RAPORU" in result
        assert "Toplam İşlem" in result
        assert "Error" not in result

    def test_missing_file(self):
        result = analyze_transactions("nonexistent_file.csv")
        assert "Error" in result or "not found" in result


# ═══════════════════════════════════════════════════════════════
# SECURITY TESTS
# ═══════════════════════════════════════════════════════════════

class TestSecurity:

    def test_pin_hash_default(self):
        """Default PIN '1234' should match the stored hash."""
        computed = hashlib.sha256("1234".encode()).hexdigest()
        assert computed == PIN_HASH

    def test_pin_hash_wrong(self):
        computed = hashlib.sha256("0000".encode()).hexdigest()
        assert computed != PIN_HASH

    def test_whitelist_allowed(self):
        assert 'dir' in SAFE_COMMANDS
        assert 'tasklist' in SAFE_COMMANDS
        assert 'ipconfig' in SAFE_COMMANDS

    def test_whitelist_blocked(self):
        assert 'rm' not in SAFE_COMMANDS
        assert 'del' not in SAFE_COMMANDS
        assert 'format' not in SAFE_COMMANDS
        assert 'shutdown' not in SAFE_COMMANDS


# ═══════════════════════════════════════════════════════════════
# INTEGRATION-LEVEL: Full analysis with sample data
# ═══════════════════════════════════════════════════════════════

class TestIntegration:

    def test_full_analysis_detects_fraud(self):
        """The sample data contains known fraud patterns — analysis should catch them."""
        result = analyze_transactions("data/sample_transactions.csv")
        # Should detect high-risk transactions
        assert "Yüksek Risk" in result or "YÜKSEK RİSKLİ" in result
