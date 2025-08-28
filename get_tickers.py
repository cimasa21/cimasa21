import pandas as pd
import requests

def get_sp500_tickers():
    """
    Scrapes the Wikipedia page for the list of S&P 500 companies and returns a list of their tickers.
    The tickers are modified to be compatible with the yfinance library (e.g., 'BRK.B' -> 'BRK-B').

    This version uses the requests library with a User-Agent header to avoid HTTP 403 Forbidden errors.
    """
    # The Wikipedia page with the list of S&P 500 companies
    url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'

    # Set a User-Agent header to mimic a web browser
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }

    # Fetch the page content using requests
    response = requests.get(url, headers=headers)
    response.raise_for_status()  # Raise an exception for bad status codes

    # pandas.read_html can take the HTML text content directly
    tables = pd.read_html(response.text)

    # The first table on the page is the one we want
    sp500_table = tables[0]

    # The tickers are in the 'Symbol' column
    # Some tickers in Wikipedia have a '.' which should be a '-' for yfinance
    tickers = sp500_table['Symbol'].str.replace('.', '-', regex=False).tolist()

    return tickers

def save_tickers_to_file(tickers, filename="sp500_tickers.txt"):
    """
    Saves a list of tickers to a text file, one ticker per line.
    """
    with open(filename, 'w') as f:
        for ticker in tickers:
            f.write(f"{ticker}\n")
    print(f"Saved {len(tickers)} tickers to {filename}")

if __name__ == "__main__":
    sp500_tickers = get_sp500_tickers()
    save_tickers_to_file(sp500_tickers)
