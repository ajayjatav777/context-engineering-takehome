import os
from dotenv import load_dotenv

load_dotenv()

print("Checking OpenAI API configuration...")
api_key = os.getenv('GROQ_API_KEY')
print(f"OPENAI_API_KEY: {'Set' if api_key else 'NOT SET'}")

if not api_key:
    print("\nERROR: GROQ_API_KEY not found!")
    
    exit(1)
else:
    print("\n API key found!")
    
    # Try a simple test
    try:
        from src.gm_agent import get_llm
        llm = get_llm()
        print("OpenAI LLM initialized successfully")
        print(f"Model: {os.getenv('LLM_MODEL', 'gpt-4o-mini')}")
    except Exception as e:
        print(f" Error initializing LLM: {e}")
        exit(1)

