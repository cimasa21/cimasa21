import yfinance as yf
import pandas as pd
import numpy as np

def read_tickers(filename="sp500_tickers.txt"):
    """Reads tickers from a text file."""
    with open(filename, 'r') as f:
        return [line.strip() for line in f if line.strip()]

def calculate_superbands(close_prices):
    """
    Calculates the SUPERBANDS indicator (PB, RMS+, RMS-) based on ProRealTime logic.
    Returns a DataFrame with Close, PB, RMSplus, and RMSminus columns.
    """
    flen = 40
    slen = 60
    rmsperiod = 50

    a1 = 5 / flen
    a2 = 5 / slen

    pb_values = pd.Series(np.nan, index=close_prices.index)

    # The PB calculation is recursive, so we iterate.
    # Start from index 2 because the formula needs close[1] and pb[1], pb[2].
    # We initialize pb[0] and pb[1] to 0 to handle the first calculations.

    # Initialize first two PB values
    if len(close_prices) > 2:
        pb_values.iloc[0] = 0
        pb_values.iloc[1] = 0
        pb_values.iloc[2] = 0

    for i in range(3, len(close_prices)):
        pb_values.iloc[i] = (a1 - a2) * close_prices.iloc[i] \
                          + (a2 * (1 - a1) - a1 * (1 - a2)) * close_prices.iloc[i-1] \
                          + ((1 - a1) + (1 - a2)) * pb_values.iloc[i-1] \
                          - (1 - a1) * (1 - a2) * pb_values.iloc[i-2]

    # Calculate RMS
    rmsa = (pb_values**2).rolling(window=rmsperiod).sum()
    rmsplus = np.sqrt(rmsa / rmsperiod)
    rmsminus = -rmsplus

    # Combine into a single DataFrame
    indicator_df = pd.DataFrame({
        'Close': close_prices,
        'PB': pb_values,
        'RMSplus': rmsplus,
        'RMSminus': rmsminus
    })

    return indicator_df


def screen_stocks(tickers):
    """
    Screens stocks based on the custom SUPERBANDS crossover logic.
    """
    signals = []
    print(f"Starting to screen {len(tickers)} stocks with SUPERBANDS logic...")

    for i, ticker_symbol in enumerate(tickers):
        try:
            print(f"Screening ({i+1}/{len(tickers)}): {ticker_symbol}", end='\r')

            # Download historical data
            ticker_data = yf.download(ticker_symbol, period="1y", progress=False)

            if ticker_data.empty or len(ticker_data) < 60: # Need enough data for slen
                continue

            # Calculate indicators
            df = calculate_superbands(ticker_data['Close'])
            df['Volume'] = ticker_data['Volume'] # Add Volume for the condition check

            # Get the last two rows for analysis
            latest = df.iloc[-1]
            previous = df.iloc[-2]

            # --- Bullish Crossover Condition ---
            # PB crosses OVER RMS-
            cruce_arriba = previous['PB'] < previous['RMSminus'] and latest['PB'] > latest['RMSminus']

            # Confirmation: last 2 closes are above RMS-
            confirmacion_alcista = latest['Close'] > latest['RMSminus'] and previous['Close'] > previous['RMSminus']

            # Volume condition
            condicion_volumen = latest['Volume'] > 1000000

            if cruce_arriba and confirmacion_alcista and condicion_volumen:
                signal_info = (ticker_symbol, "BUY", latest['Close'], latest['Volume'])
                signals.append(signal_info)
                print(f"\n>>> BUY Signal for {ticker_symbol}: Price={latest['Close']:.2f}, Volume={latest['Volume']:.0f}")

            # --- Bearish Crossover Condition ---
            # PB crosses UNDER RMS+
            cruce_abajo = previous['PB'] > previous['RMSplus'] and latest['PB'] < latest['RMSplus']

            # Confirmation: last 2 closes are below RMS+
            confirmacion_bajista = latest['Close'] < latest['RMSplus'] and previous['Close'] < previous['RMSplus']

            if cruce_abajo and confirmacion_bajista and condicion_volumen:
                signal_info = (ticker_symbol, "SELL", latest['Close'], latest['Volume'])
                signals.append(signal_info)
                print(f"\n>>> SELL Signal for {ticker_symbol}: Price={latest['Close']:.2f}, Volume={latest['Volume']:.0f}")

        except Exception as e:
            # print(f"\nAn error occurred for ticker {ticker_symbol}: {e}")
            continue

    print("\nScreening complete.")
    return signals

if __name__ == "__main__":
    tickers_to_screen = read_tickers()

    # To avoid timeouts, let's process a smaller batch first for validation.
    # tickers_to_screen = tickers_to_screen[:50]

    found_signals = screen_stocks(tickers_to_screen)

    if found_signals:
        print("\n--- Found Signals ---")
        for signal in found_signals:
            print(f"Ticker: {signal[0]}, Signal: {signal[1]}, Price: {signal[2]:.2f}, Volume: {signal[3]:.0f}")
    else:
        print("\nNo stocks found that meet the specified SUPERBANDS criteria in this batch.")
