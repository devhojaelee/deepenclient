# main.py (최종 버전)

import os
import sys
from dotenv import load_dotenv
from agent_graph import compile_agent_graph

# 프로그램 시작과 동시에 .env 파일 로드
load_dotenv()

def main():
    """
    메인 실행 함수
    """
    print("=== Multi-Agent Research System ===")
    print("This system uses specialist agents to gather comprehensive company insights.\n")
    
    # API 키 존재 여부 확인
    required_keys = ["TAVILY_API_KEY", "OPENAI_API_KEY"]
    if not all(os.getenv(key) for key in required_keys):
        print("오류: .env 파일에 필요한 API 키 중 하나 이상이 없습니다.")
        return

    # 에이전트 그래프 컴파일
    app = compile_agent_graph()

    # 회사명 받기 (명령줄 인자 또는 입력)
    if len(sys.argv) > 1:
        company_name = sys.argv[1]
    else:
        try:
            company_name = input("Enter the company name you want to research : ")
        except (EOFError, KeyboardInterrupt):
            print("\n프로그램을 종료합니다.")
            return
    
    print("\n" + "="*60)
    print(f"🔍 Starting multi-agent research for: {company_name}")
    print("="*60)

    if company_name:
        try:
            # 에이전트 실행
            initial_state = {
                "company_name": company_name, 
                "intermediate_steps": [],
                "data_sources": []
            }
            final_state = app.invoke(initial_state)
            
            # 중간 분석 과정 출력
            print("\n--- 각 전문가의 중간 분석 과정 ---")
            for step in final_state.get("intermediate_steps", []):
                print(f"✔️ {step}")
            print("--------------------------------\n")
            
            # 영문명 확인 결과 출력
            if final_state.get("official_names"):
                official_names = final_state["official_names"]
                if official_names.get('official_english_name'):
                    print(f"✅ 공식 영문명 확인: {official_names['official_english_name']}")
                    print(f"   신뢰도: {official_names.get('confidence', 'unknown')}")
                    print(f"   출처: {official_names.get('source', 'unknown')}")
                else:
                    print("⚠️  정확한 영문명을 찾지 못했습니다")
                print()
            
            # 각 전문가의 분석 결과 출력
            print("=" * 60)
            print("📊 DETAILED ANALYSIS BY SPECIALISTS")
            print("=" * 60)
            
            # 1. 산업 분석가 결과
            if final_state.get("industry_report"):
                print("\n🏭 산업 분석가 (Industry Analyst) 분석 결과:")
                print("-" * 50)
                industry = final_state["industry_report"]
                if industry.get("industry_classification"):
                    print(f"• 산업 분류: {industry['industry_classification']}")
                if industry.get("business_model"):
                    print(f"• 비즈니스 모델: {industry['business_model']}")
                if industry.get("competitive_landscape"):
                    print(f"• 경쟁 환경: {industry['competitive_landscape']}")
                if industry.get("recent_strategic_moves"):
                    print(f"• 최근 전략적 움직임: {industry['recent_strategic_moves']}")
                if industry.get("summary"):
                    print(f"• 종합 요약: {industry['summary']}")
            
            # 2. 재무 분석가 결과
            if final_state.get("financial_report"):
                print("\n💰 재무 분석가 (Financial Analyst) 분석 결과:")
                print("-" * 50)
                financial = final_state["financial_report"]
                if financial.get("financial_health_summary"):
                    print(f"• 재무 건전성 요약: {financial['financial_health_summary']}")
                if financial.get("revenue_signal"):
                    print(f"• 매출 신호: {financial['revenue_signal']}")
                if financial.get("investment_signal"):
                    print(f"• 투자 신호: {financial['investment_signal']}")
                if financial.get("major_investors"):
                    print(f"• 주요 투자자: {', '.join(financial['major_investors']) if financial['major_investors'] else '정보 없음'}")
            
            # 3. HR 분석가 결과
            if final_state.get("hr_report"):
                print("\n👥 HR 분석가 (HR Analyst) 분석 결과:")
                print("-" * 50)
                hr = final_state["hr_report"]
                if hr.get("organization_size"):
                    print(f"• 조직 규모: {hr['organization_size']}")
                if hr.get("key_hiring_areas"):
                    print(f"• 주요 채용 분야: {', '.join(hr['key_hiring_areas']) if hr['key_hiring_areas'] else '정보 없음'}")
                if hr.get("leadership_focus"):
                    print(f"• 리더십 포커스: {hr['leadership_focus']}")
                if hr.get("organizational_change_signal"):
                    print(f"• 조직 변화 신호: {hr['organizational_change_signal']}")
            
            print("\n" + "=" * 60)
            
            ## MODIFIED ## - 두 종류의 최종 보고서를 모두 출력
            
            # 1. 영업 전략 보고서 출력
            print("="*60)
            print("📋 SALES STRATEGY REPORT (Quick Briefing)")
            print("="*60)
            print(final_state.get("final_insight", "영업 전략 보고서를 생성하지 못했습니다."))
            
            # 2. 종합 내러티브 보고서 출력
            print("\n" + "="*60)
            print("📚 COMPREHENSIVE NARRATIVE REPORT (Deep Dive)")
            print("="*60)
            print(final_state.get("narrative_report", "종합 내러티브 보고서를 생성하지 못했습니다."))
            print("="*60 + "\n")

        except Exception as e:
            print(f"\n에이전트 실행 중 오류가 발생했습니다: {e}")

if __name__ == "__main__":
    main()