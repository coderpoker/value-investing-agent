import sqlite3
import time
from datetime import datetime
import agent as my_agent

# Initialize SQLite database
def init_db():
    conn = sqlite3.connect('trading.db')
    c = conn.cursor()
    # Trades table
    c.execute('''
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME,
            company_name TEXT,
            ticker TEXT,
            action TEXT,
            reasoning TEXT,
            hypothesis TEXT,
            buy_target TEXT,
            sell_target TEXT,
            strategy TEXT
        )
    ''')
    # Analyst Logs table
    c.execute('''
        CREATE TABLE IF NOT EXISTS analyst_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME,
            source_url TEXT,
            company TEXT,
            recommendation_type TEXT,
            rationale TEXT
        )
    ''')
    conn.commit()
    conn.close()

def log_trade(company_name, ticker, action, reasoning, hypothesis, buy_target="N/A", sell_target="N/A", strategy="N/A"):
    conn = sqlite3.connect('trading.db')
    c = conn.cursor()
    c.execute('''
        INSERT INTO trades (timestamp, company_name, ticker, action, reasoning, hypothesis, buy_target, sell_target, strategy)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (datetime.now(), company_name, ticker, action, reasoning, hypothesis, buy_target, sell_target, strategy))
    conn.commit()
    conn.close()

def log_analyst_call(source_url, company, recommendation_type, rationale):
    conn = sqlite3.connect('trading.db')
    c = conn.cursor()
    c.execute('''
        INSERT INTO analyst_logs (timestamp, source_url, company, recommendation_type, rationale)
        VALUES (?, ?, ?, ?, ?)
    ''', (datetime.now(), source_url, company, recommendation_type, rationale))
    conn.commit()
    conn.close()

def run_trading_cycle(api_key, provider, companies, hypothesis):
    """Runs one cycle of the autonomous paper trading simulator."""
    init_db()
    executor, system_prompt = my_agent.build_agent(api_key, provider)
    
    results = []
    for company in companies:
        prompt = f"Hypothesis: {hypothesis}\n\nAnalyze {company} based on the hypothesis. Provide a detailed risk analysis and end with a definitive recommendation (STRONG BUY, BUY, HOLD, SELL, or STRONG SELL)."
        
        try:
            print(f"[{datetime.now()}] Analyzing {company}...")
            response = executor.invoke({"messages": [
                ("system", system_prompt),
                ("user", prompt)
            ]})
            content = response["messages"][-1].content
            
            # Clean up content
            if isinstance(content, list):
                text_parts = []
                for c in content:
                    if isinstance(c, dict) and 'text' in c:
                        text_parts.append(c['text'])
                    elif isinstance(c, str):
                        text_parts.append(c)
                answer = "\n".join(text_parts)
            else:
                answer = str(content)
            
            # Simple heuristic to determine the action from text
            action = "HOLD"
            upper_answer = answer.upper()
            if "STRONG BUY" in upper_answer:
                action = "STRONG BUY"
            elif "BUY" in upper_answer and "STRONG BUY" not in upper_answer:
                action = "BUY"
            elif "STRONG SELL" in upper_answer:
                action = "STRONG SELL"
            elif "SELL" in upper_answer and "STRONG SELL" not in upper_answer:
                action = "SELL"
            elif "AVOID" in upper_answer:
                action = "SELL" # Map avoid to sell for paper trading
                
            # Parse out targets and strategy if present
            buy_target = "N/A"
            sell_target = "N/A"
            strategy = "N/A"
            
            lines = answer.split('\n')
            for i, line in enumerate(lines):
                line_upper = line.upper()
                if "BUY TARGET" in line_upper:
                    buy_target = line.split(":", 1)[-1].strip() if ":" in line else line
                elif "SELL TARGET" in line_upper:
                    sell_target = line.split(":", 1)[-1].strip() if ":" in line else line
                elif "STRATEGY" in line_upper:
                    strategy = line.split(":", 1)[-1].strip() if ":" in line else line
                    
            # Log the trade
            log_trade(company, "RESOLVED_BY_AGENT", action, answer, hypothesis, buy_target, sell_target, strategy)
            print(f"[{datetime.now()}] Decision for {company}: {action}")
            results.append({"company": company, "action": action, "reasoning": answer, "buy_target": buy_target, "sell_target": sell_target, "strategy": strategy})
            
            # Sleep briefly to be nice to rate limits
            time.sleep(5)
            
        except Exception as e:
            error_msg = str(e)
            print(f"[{datetime.now()}] Error analyzing {company}: {error_msg}")
            
            # If rate limit hit (429), explicitly wait out the limit
            if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                print(f"[{datetime.now()}] Rate limit hit! Sleeping for 60 seconds...")
                time.sleep(60)
            
            log_trade(company, "ERROR", "ERROR", f"Failed: {error_msg}", hypothesis)
            results.append({"company": company, "action": "ERROR", "reasoning": error_msg, "buy_target": "N/A", "sell_target": "N/A", "strategy": "N/A"})

    return results

if __name__ == "__main__":
    init_db()
    print("Database initialized.")
