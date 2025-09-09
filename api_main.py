#!/usr/bin/env python
# api_main.py - Modified version of main.py for API integration

import os
import sys
import json
from dotenv import load_dotenv
from agent_graph import compile_agent_graph

# Import SQLite database models
try:
    from database.models import Company, init_database
    DB_AVAILABLE = True
    # Initialize database on startup
    init_database()
except ImportError as e:
    print(f"Database not available: {e}", file=sys.stderr)
    DB_AVAILABLE = False

# Load environment variables at startup
load_dotenv()

def run_research(company_name: str, user_id: int) -> dict:
    """
    Run the agent research for a given company name and return structured results
    """
    # Check for required API keys
    required_keys = ["TAVILY_API_KEY", "OPENAI_API_KEY"]
    if not all(os.getenv(key) for key in required_keys):
        return {
            "error": "Required API keys missing in .env file",
            "required_keys": required_keys
        }

    try:
        # Compile agent graph
        app = compile_agent_graph()

        # Run the agent
        initial_state = {
            "company_name": company_name, 
            "intermediate_steps": [],
            "data_sources": [],
            # 새로운 워크플로우 필드들
            "data_gaps": [],
            "collection_iteration": 0,
            "targeted_search_queries": []
        }
        final_state = app.invoke(initial_state)
        
        # Prepare research data for database
        research_data = {
            'company_name': company_name,
            'sales_insight': final_state.get('final_insight', ''),
            'narrative_report': final_state.get('narrative_report', ''),
            'industry_report': final_state.get('industry_report', ''),
            'financial_report': final_state.get('financial_report', ''),
            'hr_report': final_state.get('hr_report', ''),
            'intermediate_steps': final_state.get('intermediate_steps', []),
            'data_sources': final_state.get('data_sources', [])
        }
        
        # Save to database if available
        company_id = None
        if DB_AVAILABLE:
            try:
                company_id = Company.create_or_update_company(user_id, research_data)
                print(f"Saved to database with company_id: {company_id}", file=sys.stderr)
            except Exception as db_error:
                print(f"Database save error: {db_error}", file=sys.stderr)
                company_id = None
        else:
            print("Database not available, skipping save", file=sys.stderr)
        
        result = {
            "success": True,
            "company_id": company_id,
            "company_name": company_name,
            "sales_report": final_state.get("final_insight", ""),
            "narrative_report": final_state.get("narrative_report", ""),
            "intermediate_steps": final_state.get("intermediate_steps", []),
            "data_sources": final_state.get("data_sources", [])
        }
        
        # Output JSON for API parsing
        print(f"\n__JSON_RESULT__{json.dumps(result)}__JSON_RESULT__", file=sys.stderr)
        
        return result
        
    except Exception as e:
        return {
            "error": f"Agent execution failed: {str(e)}",
            "success": False
        }

if __name__ == "__main__":
    if len(sys.argv) > 2:
        company_name = sys.argv[1]
        user_id = int(sys.argv[2])
    elif len(sys.argv) > 1:
        company_name = sys.argv[1]
        user_id = 1  # fallback for testing
    else:
        company_name = input().strip()
        user_id = 1  # fallback for testing
    
    result = run_research(company_name, user_id)
    
    if result.get("success"):
        # Print formatted output for the web interface to parse
        print("🔍 Starting multi-agent research for:", result["company_name"])
        print("=" * 60)
        
        # Print intermediate steps
        print("\n--- 각 전문가의 중간 분석 과정 ---")
        for step in result["intermediate_steps"]:
            print(f"✔️ {step}")
        print("--------------------------------\n")
        
        # Print sales strategy report
        print("=" * 60)
        print("📋 SALES STRATEGY REPORT (Quick Briefing)")
        print("=" * 60)
        print(result["sales_report"])
        
        # Print comprehensive narrative report
        print("\n" + "=" * 60)
        print("📚 COMPREHENSIVE NARRATIVE REPORT (Deep Dive)")
        print("=" * 60)
        print(result["narrative_report"])
        print("=" * 60 + "\n")
        
    else:
        print(f"Error: {result['error']}", file=sys.stderr)
        sys.exit(1)