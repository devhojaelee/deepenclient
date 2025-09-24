"""
DeepenClient Agents Package

Multi-agent system for B2B sales intelligence:
- prospect_research: Phase 1 pre-meeting company research
- meeting_intelligence: Phase 2 real-time meeting analysis
- sales_briefing: Phase 3 post-meeting report generation
"""

from .prospect_research import ProspectResearchOrchestrator

__all__ = [
    'ProspectResearchOrchestrator'
]