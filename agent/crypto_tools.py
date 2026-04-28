"""
Crypto Portfolio Monitor Tools.
Fetches live prices from public APIs (Binance public API used here for simplicity and no auth requirement).
"""
import requests
import json
import logging

def get_crypto_price(symbol: str) -> str:
    """
    Get the current price of a cryptocurrency pair (e.g., BTCUSDT, ETHUSDT) using Binance Public API.
    """
    symbol = symbol.upper()
    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
    try:
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        price = float(data['price'])
        return f"{symbol} price: {price}"
    except Exception as e:
        return f"Error fetching price for {symbol}: {e}"

def get_crypto_portfolio_value(portfolio_json: str) -> str:
    """
    Calculate the total value of a portfolio given as JSON string.
    Format: {"BTCUSDT": 0.5, "ETHUSDT": 10}
    """
    try:
        portfolio = json.loads(portfolio_json)
        total_value = 0.0
        details = []
        for symbol, amount in portfolio.items():
            price_str = get_crypto_price(symbol)
            if "Error" in price_str:
                details.append(f"{symbol}: {price_str}")
                continue
            
            # Extract price from string "BTCUSDT price: 50000.0"
            price = float(price_str.split()[-1])
            value = price * amount
            total_value += value
            details.append(f"{symbol}: {amount} x ${price:,.2f} = ${value:,.2f}")
        
        details.append("-" * 20)
        details.append(f"Total Portfolio Value: ${total_value:,.2f}")
        return "\n".join(details)
    except Exception as e:
        return f"Error calculating portfolio value: {e}"
