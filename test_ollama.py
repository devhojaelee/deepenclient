#!/usr/bin/env python3
"""
Ollama 연결 테스트 스크립트
"""

import os
from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()

def test_ollama():
    try:
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:15000")
        model_name = os.getenv("OLLAMA_MODEL", "deepseek-r1:8b")
        api_key = os.getenv("OLLAMA_API_KEY")
        
        print(f"🧪 Testing Ollama connection...")
        print(f"   Base URL: {base_url}")
        print(f"   Model: {model_name}")
        print(f"   API Key: {'***' + api_key[-8:] if api_key else 'None'}")
        
        # ChatOllama 인스턴스 생성
        ollama_kwargs = {
            "model": model_name,
            "base_url": base_url,
            "temperature": 0.1
        }
        
        if api_key:
            ollama_kwargs["client_kwargs"] = {
                "headers": {"Authorization": f"Bearer {api_key}"}
            }
        
        llm = ChatOllama(**ollama_kwargs)
        
        # 간단한 테스트 메시지
        print("🦙 Sending test message...")
        response = llm.invoke("안녕하세요! 간단한 테스트입니다.")
        print(f"✅ Response: {response.content[:100]}...")
        
        # JSON 출력 테스트
        print("\n🧪 Testing JSON output...")
        json_prompt = """다음 정보를 JSON 형식으로 응답해주세요:

{
    "company_type": "스타트업",
    "industry": "IT서비스",
    "business_model": "B2B"
}

위와 같은 형식으로 네이버에 대한 정보를 작성해주세요."""
        
        json_response = llm.invoke(json_prompt)
        print("📝 JSON Response:")
        print("=" * 50)
        print(json_response.content)
        print("=" * 50)
        
        # JSON 추출 함수 테스트
        print("\n🔧 Testing JSON extraction...")
        try:
            from agent_graph import extract_json_from_text
            extracted = extract_json_from_text(json_response.content)
            print(f"✅ Extracted JSON: {extracted}")
            print(f"Company type: {extracted.get('company_type')}")
        except Exception as e:
            print(f"❌ JSON extraction failed: {e}")
        
        # 실제 LLM 기반 회사 분석 함수 테스트
        print("\n🏢 Testing company analysis function...")
        try:
            from agent_graph import analyze_company_with_llm
            test_data = "네이버는 한국의 대표적인 IT 기업입니다. 검색 포털 서비스를 제공하며..."
            result = analyze_company_with_llm(test_data, "네이버")
            print(f"✅ Company analysis result: {result}")
        except Exception as e:
            print(f"❌ Company analysis failed: {e}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = test_ollama()
    if success:
        print("🎉 Ollama connection successful!")
    else:
        print("💥 Ollama connection failed!")