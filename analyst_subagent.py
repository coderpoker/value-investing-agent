import agent as my_agent
from ddgs import DDGS
import requests
from bs4 import BeautifulSoup
import PyPDF2
from io import BytesIO
import autonomous

def extract_text_from_url(url):
    """Downloads and extracts text from an HTML page or PDF."""
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        if url.lower().endswith('.pdf') or 'application/pdf' in response.headers.get('Content-Type', ''):
            pdf_file = BytesIO(response.content)
            reader = PyPDF2.PdfReader(pdf_file)
            text = ""
            for i in range(min(5, len(reader.pages))):
                text += reader.pages[i].extract_text() + "\n"
            return text
        else:
            soup = BeautifulSoup(response.text, 'html.parser')
            paragraphs = soup.find_all('p')
            text = "\n".join([p.get_text() for p in paragraphs])
            return text[:10000] 
            
    except Exception as e:
        print(f"Failed to fetch/parse {url}: {e}")
        return ""

def get_analyst_calls(api_key: str, provider: str, companies_list: list):
    """
    1. Receives a list of highly-filtered top companies.
    2. Scrapes analyst calls for EACH company.
    3. Reads content, logs to DB, returns final list.
    """
    try:
        executor, _ = my_agent.build_agent(api_key, provider)
        
        if not companies_list:
            return "Tata Motors, Reliance Industries, TCS"
            
        candidate_companies = []
        
        # --- Targeted Search and Deep Read ---
        with DDGS() as ddgs:
            for company in companies_list[:10]: # Limit to 10
                print(f"\nStep 2: Searching analyst calls for {company}...")
                search_query = f"{company} stock buy sell analyst recommendation target price india"
                
                # Get top 2 URLs per company
                results = ddgs.text(search_query, max_results=2)
                urls = [r.get('href') for r in results if r.get('href')]
                
                for url in urls:
                    print(f"Step 3: Downloading and reading: {url}")
                    content_text = extract_text_from_url(url)
                    
                    if len(content_text) < 100:
                        continue 
                        
                    read_prompt = f"""
                    Read the following excerpt from a financial article/report about the Indian stock '{company}'.
                    Extract the analyst recommendation for this specific company.
                    
                    Format your response exactly like this:
                    COMPANY: {company}
                    RECOMMENDATION: <Buy/Hold/Sell/Outperform/Neutral/Etc>
                    RATIONALE: <Brief reason why, including any target price mentioned>
                    ---
                    
                    If no specific recommendation is given for {company}, return 'NO RECOMMENDATIONS FOUND'.
                    
                    Article Content:
                    {content_text[:6000]}
                    """
                    
                    try:
                        read_response = executor.invoke({"messages": [("user", read_prompt)]})
                        answer = read_response["messages"][-1].content
                        if isinstance(answer, list):
                            answer = "".join([c['text'] if isinstance(c, dict) and 'text' in c else str(c) for c in answer])
                        answer = str(answer).strip()
                        
                        if "NO RECOMMENDATIONS FOUND" in answer.upper():
                            continue
                            
                        # Parse the response and log it
                        rec = ""
                        rationale = ""
                        
                        for line in answer.split('\n'):
                            line_upper = line.upper()
                            if "RECOMMENDATION:" in line_upper:
                                rec = line.split(":", 1)[-1].strip()
                            elif "RATIONALE:" in line_upper:
                                rationale = line.split(":", 1)[-1].strip()
                                
                        if rec:
                            candidate_companies.append(company)
                            autonomous.log_analyst_call(url, company, rec, rationale)
                            print(f"Logged recommendation for {company}: {rec}")
                            
                    except Exception as e:
                         print(f"LLM parsing failed for {url}: {e}")
                         
        if not candidate_companies:
             return ", ".join(companies_list) # Fallback to the screened list
             
        # Deduplicate and return
        unique_companies = list(set(candidate_companies))
        return ", ".join(unique_companies)
        
    except Exception as e:
        print(f"Error in multi-step sub-agent: {e}")
        return ", ".join(companies_list) if companies_list else "Tata Motors, Reliance Industries, TCS"
