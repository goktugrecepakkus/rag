"""
Advanced Fraud Detection Engine.
Analyzes transaction data (CSV/Excel) using multiple rule-based heuristics.
"""
import os
import pandas as pd
from datetime import datetime, timedelta

from config import DATA_DIR


def _resolve_path(file_path: str) -> str:
    """Resolve file path with fallback to data/ directory."""
    if os.path.exists(file_path):
        return file_path
    fallback = os.path.join(DATA_DIR, os.path.basename(file_path))
    if os.path.exists(fallback):
        return fallback
    return file_path  # will fail later with a clear message


def _load_dataframe(file_path: str) -> pd.DataFrame:
    """Load a CSV or Excel file into a DataFrame."""
    if file_path.endswith('.csv'):
        return pd.read_csv(file_path)
    elif file_path.endswith('.xlsx'):
        return pd.read_excel(file_path)
    else:
        raise ValueError("Unsupported file format. Use CSV or Excel.")


def _rule_high_amount(row, avg_amount: float) -> int:
    """High amount rule: transaction > 3x average."""
    return 30 if row['amount'] > avg_amount * 3 else 0


def _rule_risky_category(row) -> int:
    """Risky category rule: Crypto or Gambling."""
    return 40 if row['category'] in ['Crypto', 'Gambling'] else 0


def _rule_foreign_country(row) -> int:
    """Foreign country rule: transaction outside Turkey."""
    return 20 if row['country'] != 'Turkey' else 0


def _rule_night_transaction(row) -> int:
    """Night transaction rule: high-value transactions between 00:00–05:00."""
    try:
        dt = pd.to_datetime(row['date'])
        hour = dt.hour
        if 0 <= hour < 5 and row['amount'] > 1000:
            return 25
    except Exception:
        pass
    return 0


def _rule_rapid_sequence(df: pd.DataFrame) -> dict:
    """
    Rapid sequence rule: 3+ transactions from same account within 10 minutes.
    Returns a dict of {index: score_bonus}.
    """
    bonuses = {}
    try:
        df_sorted = df.copy()
        df_sorted['_dt'] = pd.to_datetime(df_sorted['date'])
        df_sorted = df_sorted.sort_values(['account_id', '_dt'])

        for acc_id in df_sorted['account_id'].unique():
            acc_rows = df_sorted[df_sorted['account_id'] == acc_id]
            if len(acc_rows) < 3:
                continue

            indices = acc_rows.index.tolist()
            times = acc_rows['_dt'].tolist()

            for i in range(len(times) - 2):
                window_end = times[i] + timedelta(minutes=10)
                cluster = [j for j, t in zip(indices[i:], times[i:]) if t <= window_end]
                if len(cluster) >= 3:
                    for idx in cluster:
                        bonuses[idx] = bonuses.get(idx, 0) + 25
    except Exception:
        pass
    return bonuses


def _rule_duplicate_amount(df: pd.DataFrame) -> dict:
    """
    Duplicate amount rule: 3+ transactions with the exact same amount in sequence.
    Returns a dict of {index: score_bonus}.
    """
    bonuses = {}
    try:
        df_sorted = df.copy()
        df_sorted['_dt'] = pd.to_datetime(df_sorted['date'])
        df_sorted = df_sorted.sort_values(['account_id', '_dt'])

        for acc_id in df_sorted['account_id'].unique():
            acc_rows = df_sorted[df_sorted['account_id'] == acc_id]
            amounts = acc_rows['amount'].tolist()
            indices = acc_rows.index.tolist()

            streak_start = 0
            for i in range(1, len(amounts)):
                if amounts[i] == amounts[streak_start]:
                    if i - streak_start + 1 >= 3:
                        for j in range(streak_start, i + 1):
                            bonuses[indices[j]] = bonuses.get(indices[j], 0) + 15
                else:
                    streak_start = i
    except Exception:
        pass
    return bonuses


def _rule_impossible_travel(df: pd.DataFrame) -> dict:
    """
    Impossible travel rule: same account transacting from different countries on the same day.
    Returns a dict of {index: score_bonus}.
    """
    bonuses = {}
    try:
        df_copy = df.copy()
        df_copy['_dt'] = pd.to_datetime(df_copy['date'])
        df_copy['_date_only'] = df_copy['_dt'].dt.date

        for acc_id in df_copy['account_id'].unique():
            acc_rows = df_copy[df_copy['account_id'] == acc_id]
            for day in acc_rows['_date_only'].unique():
                day_rows = acc_rows[acc_rows['_date_only'] == day]
                countries = day_rows['country'].unique()
                if len(countries) > 1:
                    for idx in day_rows.index:
                        bonuses[idx] = bonuses.get(idx, 0) + 30
    except Exception:
        pass
    return bonuses


def analyze_transactions(file_path: str) -> str:
    """
    Main fraud analysis function. Applies all rules and returns a formatted summary.
    """
    try:
        file_path = _resolve_path(file_path)
        if not os.path.exists(file_path):
            return f"Error: File '{file_path}' not found."

        df = _load_dataframe(file_path)

        required_cols = ['date', 'account_id', 'transaction_type', 'merchant',
                         'category', 'amount', 'currency', 'country', 'channel']
        missing_cols = [col for col in required_cols if col not in df.columns]
        if missing_cols:
            return f"Error: Eksik kolonlar var: {', '.join(missing_cols)}"

        avg_amount = df['amount'].mean()

        # Pre-compute batch rules
        rapid_bonuses = _rule_rapid_sequence(df)
        duplicate_bonuses = _rule_duplicate_amount(df)
        travel_bonuses = _rule_impossible_travel(df)

        # Calculate per-row scores
        risk_scores = []
        for idx, row in df.iterrows():
            score = 0
            score += _rule_high_amount(row, avg_amount)
            score += _rule_risky_category(row)
            score += _rule_foreign_country(row)
            score += _rule_night_transaction(row)
            score += rapid_bonuses.get(idx, 0)
            score += duplicate_bonuses.get(idx, 0)
            score += travel_bonuses.get(idx, 0)
            risk_scores.append(min(score, 100))

        df['risk_score'] = risk_scores

        # Categorize
        total = len(df)
        high_risk = df[df['risk_score'] > 60]
        medium_risk = df[(df['risk_score'] > 30) & (df['risk_score'] <= 60)]
        low_risk = df[df['risk_score'] <= 30]

        # Build summary
        summary = (
            f"{'═' * 50}\n"
            f"  📊 FRAUD ANALİZ RAPORU\n"
            f"{'═' * 50}\n"
            f"\n"
            f"  Toplam İşlem     : {total}\n"
            f"  Ortalama Tutar   : {avg_amount:,.0f} TRY\n"
            f"\n"
            f"  🟢 Düşük Risk    : {len(low_risk)} işlem (skor ≤ 30)\n"
            f"  🟡 Orta Risk     : {len(medium_risk)} işlem (skor 31-60)\n"
            f"  🔴 Yüksek Risk   : {len(high_risk)} işlem (skor > 60)\n"
            f"\n"
        )

        if len(high_risk) > 0:
            summary += f"{'─' * 50}\n"
            summary += f"  ⚠️  YÜKSEK RİSKLİ İŞLEMLER:\n"
            summary += f"{'─' * 50}\n"
            for _, row in high_risk.head(10).iterrows():
                summary += (
                    f"  • {row['date']} | {row['merchant']} ({row['category']})\n"
                    f"    {row['amount']:,.0f} {row['currency']} | {row['country']} | "
                    f"Kanal: {row['channel']} | Risk: {row['risk_score']}\n"
                )
            summary += "\n"

        if len(medium_risk) > 0:
            summary += f"{'─' * 50}\n"
            summary += f"  ⚡ ORTA RİSKLİ İŞLEMLER:\n"
            summary += f"{'─' * 50}\n"
            for _, row in medium_risk.head(5).iterrows():
                summary += (
                    f"  • {row['date']} | {row['merchant']} ({row['category']})\n"
                    f"    {row['amount']:,.0f} {row['currency']} | {row['country']} | "
                    f"Risk: {row['risk_score']}\n"
                )
            summary += "\n"

        summary += f"{'═' * 50}\n"
        return summary

    except Exception as e:
        return f"Error analyzing transactions: {e}"
