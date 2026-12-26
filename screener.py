import agent as my_agent
import yfinance as yf
import pandas as pd

def run_screener(api_key: str, provider: str, sector_prompt: str, filter_prompt: str):
    """
    1. Discovers 30-50 stocks in a sector.
    2. Fetches bulk fundamentals.
    3. Uses LLM to translate filter_prompt to a pandas query.
    4. Filters, sorts by Market Cap, and returns top 10 companies.
    """
    executor, _ = my_agent.build_agent(api_key, provider)
    
    # --- STEP 1: Broad Discovery ---
    print(f"\n[Screener] Discovering stocks for sector: '{sector_prompt}'...")
    discovery_prompt = f"""
    Identify up to 40 publicly traded Indian companies in the '{sector_prompt}' sector.
    Return ONLY a comma-separated list of their exact Yahoo Finance NSE tickers (ending in .NS).
    Do NOT include company names or any other text, JUST the comma separated tickers.
    Example output: HAL.NS, BEL.NS, BDL.NS, MAZDOCK.NS
    """
    
    response = executor.invoke({"messages": [("user", discovery_prompt)]})
    content = response["messages"][-1].content
    if isinstance(content, list):
         content = "".join([c['text'] if isinstance(c, dict) and 'text' in c else str(c) for c in content])
         
    raw_tickers = str(content).replace('\n', '').strip()
    tickers_list = [t.strip() for t in raw_tickers.split(',') if t.strip().endswith('.NS')]
    
    if not tickers_list:
        print("[Screener] Failed to discover valid .NS tickers.")
        return []
        
    print(f"[Screener] Found {len(tickers_list)} tickers: {tickers_list[:5]}...")
    
    # --- STEP 2: Bulk Fundamental Fetching ---
    print(f"[Screener] Fetching fundamentals for {len(tickers_list)} stocks...")
    tickers_str = " ".join(tickers_list)
    tickers_data = yf.Tickers(tickers_str)
    
    data = []
    for ticker_symbol in tickers_list:
        try:
            info = tickers_data.tickers[ticker_symbol].info
            if 'marketCap' not in info or not info['marketCap']:
                continue
                
            data.append({
                'Ticker': ticker_symbol,
                'Company': info.get('shortName', ticker_symbol.replace('.NS', '')),
                'MarketCap': info.get('marketCap', 0),
                'PE_Ratio': info.get('trailingPE', info.get('forwardPE', 0)),
                'DebtToEquity': info.get('debtToEquity', 0) / 100 if info.get('debtToEquity') else 0, # yfinance returns % sometimes
                'ROE': info.get('returnOnEquity', 0),
                'DividendYield': info.get('dividendYield', 0)
            })
        except Exception as e:
            # Skip invalid tickers
            continue
            
    df = pd.DataFrame(data)
    if df.empty:
        print("[Screener] No fundamental data recovered.")
        return []
        
    print(f"[Screener] Successfully fetched data for {len(df)} companies.")
    
    # --- STEP 3: Agentic Filtering ---
    if filter_prompt.strip():
        print(f"[Screener] Translating natural filter: '{filter_prompt}'...")
        query_prompt = f"""
        I have a Pandas DataFrame with the following columns: 'MarketCap', 'PE_Ratio', 'DebtToEquity', 'ROE', 'DividendYield'.
        The user wants to filter this dataframe using the following criteria: "{filter_prompt}"
        
        Write a valid Pandas `.query()` string that enforces these filters.
        RULES:
        - If the user says "no debt", use `DebtToEquity == 0` or `DebtToEquity < 0.1` (since absolute 0 is rare).
        - If the user says "low PE", use `PE_Ratio > 0 and PE_Ratio < 20`.
        - ONLY return the raw query string. No backticks, no code blocks, no explanations.
        
        Example outputs: 
        DebtToEquity < 0.1 and PE_Ratio < 20 and PE_Ratio > 0
        ROE > 0.15
        """
        
        q_response = executor.invoke({"messages": [("user", query_prompt)]})
        q_content = q_response["messages"][-1].content
        if isinstance(q_content, list):
             q_content = "".join([c['text'] if isinstance(c, dict) and 'text' in c else str(c) for c in q_content])
             
        query_string = str(q_content).strip().replace("`", "")
        print(f"[Screener] Applied Pandas Query: {query_string}")
        
        try:
            df = df.query(query_string)
            print(f"[Screener] {len(df)} companies passed the filter.")
        except Exception as e:
            print(f"[Screener] Failed to apply query '{query_string}': {e}. Proceeding without filter.")
            
    # --- STEP 4: Sort and Select Top 10 ---
    df = df.sort_values(by='MarketCap', ascending=False).head(10)
    final_companies = df['Company'].tolist()
    
    print(f"[Screener] Top {len(final_companies)} companies selected: {final_companies}")
    return final_companies
