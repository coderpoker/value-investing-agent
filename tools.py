import yfinance as yf
from ddgs import DDGS
import requests

def get_financial_metrics(ticker: str) -> dict:
    """
    Fetches key value investing metrics for a given stock ticker.
    """
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        
        # Extract relevant value investing metrics
        metrics = {
            "Ticker": ticker,
            "Current Price": info.get("currentPrice"),
            "Market Cap": info.get("marketCap"),
            "Trailing P/E": info.get("trailingPE"),
            "Forward P/E": info.get("forwardPE"),
            "Price to Book (P/B)": info.get("priceToBook"),
            "Dividend Yield": info.get("dividendYield"),
            "Debt to Equity": info.get("debtToEquity"),
            "Free Cash Flow": info.get("freeCashflow"),
            "Return on Equity (ROE)": info.get("returnOnEquity"),
            "52 Week Low": info.get("fiftyTwoWeekLow"),
            "52 Week High": info.get("fiftyTwoWeekHigh"),
            "Industry": info.get("industry"),
            "Sector": info.get("sector")
        }
        return metrics
    except Exception as e:
        return {"error": f"Failed to fetch data for {ticker}: {str(e)}"}

def search_web(query: str, max_results: int = 5) -> list:
    """
    Searches the web for recent news or context about a stock or topic.
    """
    try:
        with DDGS() as ddgs:
            results = ddgs.text(query, max_results=max_results)
            return [res for res in results]
    except Exception as e:
        return [{"error": f"Failed to search web: {str(e)}"}]

def search_indian_ticker(company_name: str) -> str:
    """
    Searches for the correct Yahoo Finance ticker for an Indian company name.
    Prioritizes NSE (.NS) and BSE (.BO) tickers.
    """
    try:
        url = f"https://query2.finance.yahoo.com/v1/finance/search?q={company_name}&quotesCount=5&newsCount=0"
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        if 'quotes' in data and data['quotes']:
            quotes = data['quotes']
            # Try to find an Indian ticker first
            for q in quotes:
                symbol = q.get('symbol', '')
                if symbol.endswith('.NS') or symbol.endswith('.BO'):
                    return symbol
            # Fallback to the first symbol if no Indian specific one found
            return quotes[0].get('symbol', '')
        return f"No ticker found for {company_name}"
    except Exception as e:
        return f"Error searching ticker: {str(e)}"

