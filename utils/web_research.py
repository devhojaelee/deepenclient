"""
Web Research Utilities using DuckDuckGo API

Provides web search capabilities for company and industry research.
"""

import time
import re
from typing import Dict, List, Optional, Any
import logging
from ddgs import DDGS
import json

# Import progress tracking function
try:
    from api_server import update_research_progress
except ImportError:
    # Fallback function for when running standalone
    def update_research_progress(company_name: str, status: str, details: str = "", keywords: list = None):
        print(f"📊 {status}: {details}")
        if keywords:
            print(f"🔑 Keywords: {', '.join(keywords)}")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WebResearcher:
    """DuckDuckGo-based web research engine for company intelligence"""

    def __init__(self, rate_limit_delay: float = 1.0, max_results: int = 10):
        """
        Initialize WebResearcher

        Args:
            rate_limit_delay: Delay between searches to respect rate limits
            max_results: Maximum number of search results per query
        """
        self.rate_limit_delay = rate_limit_delay
        self.max_results = max_results
        self.ddgs = DDGS()


    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL for progress display"""
        try:
            if not url:
                return ""
            # Remove protocol
            if "://" in url:
                url = url.split("://", 1)[1]
            # Get domain part
            domain = url.split("/")[0]
            # Remove www prefix
            if domain.startswith("www."):
                domain = domain[4:]
            return domain
        except:
            return ""

    def _perform_search(self, query: str) -> List[Dict[str, Any]]:
        """
        Perform a single DuckDuckGo search with quality filtering

        Args:
            query: Search query string

        Returns:
            List of filtered search result dictionaries
        """
        try:
            logger.info(f"Searching: {query}")
            results = list(self.ddgs.text(query, max_results=self.max_results * 2))  # Get more results for filtering

            # Filter out low-quality sources
            filtered_results = self._filter_search_results(results)

            # Add delay to respect rate limits
            time.sleep(self.rate_limit_delay)

            return filtered_results[:self.max_results]  # Return only requested amount

        except Exception as e:
            logger.error(f"Search failed for query '{query}': {str(e)}")
            return []

    def _filter_search_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Filter search results to improve quality by removing low-quality sources

        Args:
            results: Raw search results from DuckDuckGo

        Returns:
            Filtered list of high-quality search results
        """
        # Low-quality domains to exclude
        excluded_domains = [
            'mojeek.com',
            'yandex.com',
            'yandex.ru',
            'ask.com',
            'aol.com',
            'dogpile.com'
        ]

        # High-quality domains to prioritize
        priority_domains = [
            'wikipedia.org',
            'naver.com',
            'daum.net',
            'joins.com',
            'chosun.com',
            'donga.com',
            'samsung.com',
            'lg.com',
            'hankyung.com',
            'mk.co.kr',
            'edaily.co.kr',
            'etnews.com',
            'mt.co.kr',
            'yna.co.kr',
            'newsis.com',
            'dart.fss.or.kr',  # 금융감독원 전자공시
            'kind.krx.co.kr'   # 한국거래소
        ]

        filtered_results = []

        for result in results:
            url = result.get('href', '') or result.get('url', '')

            # Skip results from excluded domains
            if any(domain in url.lower() for domain in excluded_domains):
                continue

            # Skip results with poor quality indicators
            title = result.get('title', '')
            description = result.get('body', '') or result.get('description', '')

            # Skip very short or empty content
            if len(title) < 10 or len(description) < 30:
                continue

            # Skip obvious spam/irrelevant content
            spam_indicators = ['click here', 'free download', 'casino', 'dating', 'porn']
            content_text = (title + ' ' + description).lower()
            if any(indicator in content_text for indicator in spam_indicators):
                continue

            filtered_results.append(result)

        # Sort by domain priority (high-quality domains first)
        def priority_score(result):
            url = result.get('href', '') or result.get('url', '')
            for i, domain in enumerate(priority_domains):
                if domain in url.lower():
                    return i  # Lower score = higher priority
            return len(priority_domains)  # Non-priority domains get lower priority

        filtered_results.sort(key=priority_score)

        return filtered_results

    def search_query(self, query: str, max_results: int = None) -> List[Dict[str, Any]]:
        """
        Public method to perform a search query with custom max_results

        Args:
            query: Search query string
            max_results: Maximum number of results (overrides default if provided)

        Returns:
            List of search result dictionaries
        """
        if max_results is not None:
            original_max = self.max_results
            self.max_results = max_results
            try:
                results = self._perform_search(query)
            finally:
                self.max_results = original_max
            return results
        else:
            return self._perform_search(query)

    def search_company_industry(self, company_name: str) -> List[Dict[str, Any]]:
        """
        Search for company's industry information

        Args:
            company_name: Name of the company to research

        Returns:
            List of search results about company's industry
        """
        queries = [
            f"{company_name} 산업 업종 사업분야",
            f"{company_name} 어떤 업종 회사 사업영역",
            f"{company_name} 시장 분야 분석"
        ]

        all_results = []
        for query in queries:
            # Show specific search query being executed
            update_research_progress(company_name, "🔍 검색 실행 중", f'"{query}" 검색 중...')
            results = self._perform_search(query)
            all_results.extend(results)
            if results:
                # Extract domains from results for display
                domains = list(set([self._extract_domain(result.get('href', '')) for result in results[:3]]))
                domains = [d for d in domains if d]  # Remove empty domains
                if domains:
                    update_research_progress(company_name, "📍 검색 결과", f'{", ".join(domains[:3])} 등에서 {len(results)}개 결과 발견')

        return all_results

    def search_business_model(self, company_name: str) -> List[Dict[str, Any]]:
        """
        Search for company's business model and revenue streams

        Args:
            company_name: Name of the company to research

        Returns:
            List of search results about company's business model
        """
        queries = [
            f"{company_name} 비즈니스 모델 수익구조 사업방식",
            f"{company_name} 제품 서비스 사업영역",
            f"{company_name} 가치제안 사업전략"
        ]

        all_results = []
        for query in queries:
            update_research_progress(company_name, "🔍 비즈니스 검색 중", f'"{query}" 검색 중...')
            results = self._perform_search(query)
            all_results.extend(results)
            if results:
                domains = list(set([self._extract_domain(result.get('href', '')) for result in results[:3]]))
                domains = [d for d in domains if d]
                if domains:
                    update_research_progress(company_name, "📍 비즈니스 결과", f'{", ".join(domains[:3])} 등에서 {len(results)}개 결과 발견')

        return all_results

    def search_competitors(self, company_name: str) -> List[Dict[str, Any]]:
        """
        Search for company's competitors and competitive landscape

        Args:
            company_name: Name of the company to research

        Returns:
            List of search results about company's competitors
        """
        queries = [
            f"{company_name} 경쟁사 경쟁업체 분석",
            f"{company_name} 경쟁구도 시장점유율",
            f"{company_name} 주요 라이벌 업계 선두기업"
        ]

        all_results = []
        for query in queries:
            update_research_progress(company_name, "🔍 경쟁사 검색 중", f'"{query}" 검색 중...')
            results = self._perform_search(query)
            all_results.extend(results)
            if results:
                domains = list(set([self._extract_domain(result.get('href', '')) for result in results[:3]]))
                domains = [d for d in domains if d]
                if domains:
                    update_research_progress(company_name, "📍 경쟁사 결과", f'{", ".join(domains[:3])} 등에서 {len(results)}개 결과 발견')

        return all_results

    def search_revenue_sources(self, company_name: str) -> List[Dict[str, Any]]:
        """
        Search for how the company makes money

        Args:
            company_name: Name of the company to research

        Returns:
            List of search results about company's revenue sources
        """
        queries = [
            f"{company_name} 수익구조 매출원 돈 벌어들이는 방법",
            f"{company_name} 재무모델 수입원 수익원",
            f"{company_name} 수익화전략 이익구조"
        ]

        all_results = []
        for query in queries:
            update_research_progress(company_name, "🔍 수익 정보 검색 중", f'"{query}" 검색 중...')
            results = self._perform_search(query)
            all_results.extend(results)
            if results:
                domains = list(set([self._extract_domain(result.get('href', '')) for result in results[:3]]))
                domains = [d for d in domains if d]
                if domains:
                    update_research_progress(company_name, "📍 수익 정보 결과", f'{", ".join(domains[:3])} 등에서 {len(results)}개 결과 발견')

        return all_results

    def simple_duplicate_filter(self, candidates: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Simple duplicate filtering based on URL uniqueness

        Args:
            candidates: List of company candidates

        Returns:
            List of unique candidates by URL
        """
        seen_urls = set()
        unique_candidates = []

        for candidate in candidates:
            url = candidate.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_candidates.append(candidate)
            elif not url:  # Include candidates without URLs
                unique_candidates.append(candidate)

        return unique_candidates

    def find_company_candidates(self, company_name: str) -> List[Dict[str, str]]:
        """
        Find potential company candidates with similar names

        Args:
            company_name: Name of the company to search for

        Returns:
            List of company candidates with name and description
        """
        try:
            # Simple search for company information
            query = f'"{company_name}" company information'
            results = self._perform_search(query)

            candidates = []
            for result in results[:5]:  # Top 5 results
                title = result.get('title', '')
                body = result.get('body', '')[:200]  # First 200 chars

                # Check if this looks like a company
                company_indicators = ['회사', '기업', '법인', 'company', 'corp', 'inc', 'ltd', 'co.']
                if any(indicator in (title + body).lower() for indicator in company_indicators):
                    candidates.append({
                        'name': title,
                        'description': body,
                        'summary': f"{company_name} 관련 기업 정보",
                        'url': result.get('href', '')
                    })

            # Simple duplicate filtering
            unique_candidates = self.simple_duplicate_filter(candidates)

            return unique_candidates[:3]  # Return top 3 candidates

        except Exception as e:
            logger.error(f"Failed to find company candidates: {str(e)}")
            return []


    def _extract_domain(self, url: str) -> str:
        """Extract clean domain name from URL"""
        if not url:
            return "알 수 없음"

        try:
            # Extract domain from URL
            if '//' in url:
                domain = url.split('//')[1].split('/')[0]
            else:
                domain = url.split('/')[0]

            # Clean up common prefixes
            domain = re.sub(r'^www\.', '', domain)
            return domain

        except:
            return "알 수 없음"

    def comprehensive_company_research(self, company_name: str) -> Dict[str, List[Dict[str, Any]]]:
        """
        Perform comprehensive research on a company

        Args:
            company_name: Name of the company to research

        Returns:
            Dictionary containing all research results organized by category
        """
        logger.info(f"Starting comprehensive research for: {company_name}")
        update_research_progress(company_name, "🔍 웹 검색 시작", "다양한 출처에서 데이터 수집을 시작합니다")

        research_results = {}

        # Industry data collection
        update_research_progress(company_name, "🏭 산업 정보 검색 중", f"{company_name}의 산업 및 시장 정보를 검색합니다")
        research_results["industry_data"] = self.search_company_industry(company_name)
        update_research_progress(company_name, "✅ 산업 정보 수집 완료", f"{len(research_results['industry_data'])}개 산업 데이터 수집")

        # Business model data collection
        update_research_progress(company_name, "💼 비즈니스 모델 검색 중", f"{company_name}의 사업 모델 및 제품 정보를 검색합니다")
        research_results["business_model_data"] = self.search_business_model(company_name)
        update_research_progress(company_name, "✅ 비즈니스 모델 수집 완료", f"{len(research_results['business_model_data'])}개 비즈니스 데이터 수집")

        # Competitor data collection
        update_research_progress(company_name, "🏆 경쟁사 정보 검색 중", f"{company_name}의 경쟁사 및 시장 포지션을 검색합니다")
        research_results["competitor_data"] = self.search_competitors(company_name)
        update_research_progress(company_name, "✅ 경쟁사 정보 수집 완료", f"{len(research_results['competitor_data'])}개 경쟁사 데이터 수집")

        # Revenue data collection
        update_research_progress(company_name, "💰 수익 정보 검색 중", f"{company_name}의 재무 및 수익 구조를 검색합니다")
        research_results["revenue_data"] = self.search_revenue_sources(company_name)
        update_research_progress(company_name, "✅ 수익 정보 수집 완료", f"{len(research_results['revenue_data'])}개 재무 데이터 수집")

        # Log summary
        total_results = sum(len(results) for results in research_results.values())
        logger.info(f"Research completed for {company_name}. Total results: {total_results}")

        return research_results

    def extract_search_text(self, search_results: List[Dict[str, Any]]) -> str:
        """
        Extract and combine text content from search results

        Args:
            search_results: List of search result dictionaries

        Returns:
            Combined text content from all search results
        """
        combined_text = []

        for result in search_results:
            title = result.get('title', '')
            body = result.get('body', '')

            if title:
                combined_text.append(f"Title: {title}")
            if body:
                combined_text.append(f"Content: {body}")

            combined_text.append("---")

        return "\n".join(combined_text)

    def get_research_summary(self, company_name: str) -> Dict[str, str]:
        """
        Get a structured text summary of company research

        Args:
            company_name: Name of the company to research

        Returns:
            Dictionary containing text summaries for each research category
        """
        research_data = self.comprehensive_company_research(company_name)

        summary = {}
        for category, results in research_data.items():
            summary[category] = self.extract_search_text(results)

        return summary


# Convenience function for quick research
def quick_company_research(company_name: str) -> Dict[str, str]:
    """
    Quick function to perform company research and get text summaries

    Args:
        company_name: Name of the company to research

    Returns:
        Dictionary containing text summaries for each research category
    """
    researcher = WebResearcher()
    return researcher.get_research_summary(company_name)


if __name__ == "__main__":
    # Test the WebResearcher
    researcher = WebResearcher()

    # Test with a sample company
    test_company = "삼성전자"
    print(f"Testing research for: {test_company}")

    results = researcher.get_research_summary(test_company)

    for category, content in results.items():
        print(f"\n=== {category.upper()} ===")
        print(content[:500] + "..." if len(content) > 500 else content)