"""
Trading Tools for MetaTrader 5.
Uses the official MT5 Python API — no GUI automation needed.
MT5 terminal must be running and logged in.
"""
import time
import logging

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False


def execute_trade_gui(symbol: str, action: str, volume: str) -> str:
    """
    Execute a market order in MetaTrader 5 via the official Python API.
    MT5 must be open and logged in. action = 'buy' or 'sell'.
    """
    if not MT5_AVAILABLE:
        return "Error: MetaTrader5 paketi kurulu degil. 'pip install MetaTrader5' calistirin."

    action = action.lower()
    if action not in ['buy', 'sell']:
        return "Error: action 'buy' veya 'sell' olmali."

    try:
        vol = float(volume)
    except ValueError:
        return f"Error: volume gecersiz: '{volume}'"

    # Connect to running MT5 terminal
    if not mt5.initialize():
        err = mt5.last_error()
        return f"BAGLANTI_HATASI: MT5 terminal açık değil veya oturum kapalı. Hata: {err}"

    try:
        # Check AutoTrading is enabled
        term = mt5.terminal_info()
        if term is not None and not term.trade_allowed:
            mt5.shutdown()
            return (
                "OTOTRADING_KAPALI: MT5 araç çubuğundaki robot/AutoTrading butonuna "
                "tıklayarak aktif edin, ardından tekrar deneyin."
            )

        # Make sure symbol is in Market Watch
        if mt5.symbol_info(symbol) is None:
            mt5.shutdown()
            return f"SEMBOL_HATASI: '{symbol}' MT5'te bulunamadı."

        if not mt5.symbol_info(symbol).visible:
            mt5.symbol_select(symbol, True)
            time.sleep(0.5)

        # Get current bid/ask
        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            mt5.shutdown()
            return f"FIYAT_HATASI: '{symbol}' için fiyat alınamadı."

        order_type = mt5.ORDER_TYPE_BUY if action == 'buy' else mt5.ORDER_TYPE_SELL
        price      = tick.ask               if action == 'buy' else tick.bid

        # Detect supported filling mode (broker-specific)
        filling_mode = mt5.symbol_info(symbol).filling_mode
        if filling_mode & 1:        # FOK supported
            type_filling = mt5.ORDER_FILLING_FOK
        elif filling_mode & 2:      # IOC supported
            type_filling = mt5.ORDER_FILLING_IOC
        else:                       # Return (most permissive)
            type_filling = mt5.ORDER_FILLING_RETURN

        request = {
            "action":      mt5.TRADE_ACTION_DEAL,
            "symbol":      symbol,
            "volume":      vol,
            "type":        order_type,
            "price":       price,
            "deviation":   20,
            "magic":       234000,
            "comment":     "Windows AI Agent",
            "type_time":   mt5.ORDER_TIME_GTC,
            "type_filling": type_filling,
        }

        result = mt5.order_send(request)
        mt5.shutdown()

        if result is None:
            return f"EMIR_HATASI: Emir gönderilemedi. Son hata: {mt5.last_error()}"

        if result.retcode == mt5.TRADE_RETCODE_DONE:
            return (
                f"ISLEM_BASARILI: {action.upper()} {vol} lot {symbol} "
                f"@ {price:.5f}. Emir #{result.order}"
            )

        return f"ISLEM_REDDEDILDI: retcode={result.retcode}, aciklama={result.comment}"

    except Exception as e:
        mt5.shutdown()
        logging.error(f"execute_trade_gui error: {e}")
        return f"İşlem hatası ({type(e).__name__}): {e}"


def get_open_positions() -> str:
    """Return all currently open MT5 positions as a summary."""
    if not MT5_AVAILABLE:
        return "Error: MetaTrader5 paketi kurulu degil."

    if not mt5.initialize():
        return f"Error: MT5'e baglanılamadı: {mt5.last_error()}"

    try:
        positions = mt5.positions_get()
        mt5.shutdown()
        if positions is None or len(positions) == 0:
            return "Açık pozisyon yok."

        lines = []
        for p in positions:
            side = "BUY" if p.type == 0 else "SELL"
            lines.append(
                f"#{p.ticket} {side} {p.volume} {p.symbol} "
                f"açılış={p.price_open:.5f} güncel={p.price_current:.5f} "
                f"kâr={p.profit:.2f}"
            )
        return "\n".join(lines)
    except Exception as e:
        mt5.shutdown()
        return f"Pozisyon hatası: {e}"


def close_position(ticket: str) -> str:
    """Close an open position by ticket number."""
    if not MT5_AVAILABLE:
        return "Error: MetaTrader5 paketi kurulu degil."

    if not mt5.initialize():
        return f"Error: MT5'e baglanılamadı: {mt5.last_error()}"

    try:
        ticket_int = int(ticket)
        positions = mt5.positions_get(ticket=ticket_int)
        if not positions:
            mt5.shutdown()
            return f"Error: #{ticket_int} numaralı açık pozisyon bulunamadı."

        p = positions[0]
        close_type  = mt5.ORDER_TYPE_SELL if p.type == 0 else mt5.ORDER_TYPE_BUY
        tick        = mt5.symbol_info_tick(p.symbol)
        close_price = tick.bid if p.type == 0 else tick.ask

        request = {
            "action":      mt5.TRADE_ACTION_DEAL,
            "symbol":      p.symbol,
            "volume":      p.volume,
            "type":        close_type,
            "position":    ticket_int,
            "price":       close_price,
            "deviation":   20,
            "magic":       234000,
            "comment":     "AI Agent close",
            "type_time":   mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        result = mt5.order_send(request)
        mt5.shutdown()

        if result and result.retcode == mt5.TRADE_RETCODE_DONE:
            return f"Pozisyon #{ticket_int} kapatıldı. Emir #{result.order}"
        return f"Kapatma başarısız: retcode={result.retcode if result else 'None'}"

    except Exception as e:
        mt5.shutdown()
        return f"Kapatma hatası: {e}"
