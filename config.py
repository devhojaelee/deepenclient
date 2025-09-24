"""
Configuration settings for DeepenClient multi-agent system

Centralized configuration management for all agents and utilities.
"""

import os
from typing import Dict, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Centralized configuration for DeepenClient system"""

    # OpenAI Configuration
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-5')
    OPENAI_TEMPERATURE = float(os.getenv('OPENAI_TEMPERATURE', '0.0'))

    # Web Research Configuration
    WEB_SEARCH_MAX_RESULTS = int(os.getenv('WEB_SEARCH_MAX_RESULTS', '10'))
    WEB_SEARCH_RATE_LIMIT = float(os.getenv('WEB_SEARCH_RATE_LIMIT', '1.0'))

    # Phase 1 Agent Configuration
    PHASE1_ANALYSIS_INTERVAL = int(os.getenv('PHASE1_ANALYSIS_INTERVAL', '30'))
    PHASE1_MAX_RETRIES = int(os.getenv('PHASE1_MAX_RETRIES', '3'))

    # Phase 2 Agent Configuration (Meeting Intelligence)
    PHASE2_ANALYSIS_INTERVAL = int(os.getenv('PHASE2_ANALYSIS_INTERVAL', '30'))
    PHASE2_MAX_RETRIES = int(os.getenv('PHASE2_MAX_RETRIES', '3'))

    # Database Configuration
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'database/research_data.db')

    # API Server Configuration
    API_HOST = os.getenv('API_HOST', '0.0.0.0')
    API_PORT = int(os.getenv('API_PORT', '8000'))
    API_DEBUG = os.getenv('API_DEBUG', 'False').lower() == 'true'

    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'logs/deepenclient.log')

    @classmethod
    def validate_config(cls) -> bool:
        """
        Validate essential configuration settings

        Returns:
            True if configuration is valid, False otherwise
        """
        required_settings = [
            ('OPENAI_API_KEY', cls.OPENAI_API_KEY)
        ]

        for setting_name, setting_value in required_settings:
            if not setting_value:
                print(f"❌ Missing required configuration: {setting_name}")
                return False

        print("✅ Configuration validation passed")
        return True

    @classmethod
    def get_llm_config(cls) -> Dict[str, Any]:
        """Get LLM configuration dictionary"""
        return {
            'model': cls.OPENAI_MODEL,
            'temperature': cls.OPENAI_TEMPERATURE,
            'api_key': cls.OPENAI_API_KEY
        }

    @classmethod
    def get_web_research_config(cls) -> Dict[str, Any]:
        """Get web research configuration dictionary"""
        return {
            'max_results': cls.WEB_SEARCH_MAX_RESULTS,
            'rate_limit_delay': cls.WEB_SEARCH_RATE_LIMIT
        }

    @classmethod
    def get_phase1_config(cls) -> Dict[str, Any]:
        """Get Phase 1 agent configuration dictionary"""
        return {
            'analysis_interval': cls.PHASE1_ANALYSIS_INTERVAL,
            'max_retries': cls.PHASE1_MAX_RETRIES,
            'llm_config': cls.get_llm_config(),
            'web_research_config': cls.get_web_research_config()
        }

    @classmethod
    def get_phase2_config(cls) -> Dict[str, Any]:
        """Get Phase 2 agent configuration dictionary"""
        return {
            'analysis_interval': cls.PHASE2_ANALYSIS_INTERVAL,
            'max_retries': cls.PHASE2_MAX_RETRIES,
            'llm_config': cls.get_llm_config()
        }

    @classmethod
    def get_api_config(cls) -> Dict[str, Any]:
        """Get API server configuration dictionary"""
        return {
            'host': cls.API_HOST,
            'port': cls.API_PORT,
            'debug': cls.API_DEBUG
        }

    @classmethod
    def print_config_summary(cls):
        """Print a summary of current configuration"""
        print("🔧 DeepenClient Configuration Summary")
        print("=" * 40)
        print(f"OpenAI Model: {cls.OPENAI_MODEL}")
        print(f"OpenAI Temperature: {cls.OPENAI_TEMPERATURE}")
        print(f"Web Search Max Results: {cls.WEB_SEARCH_MAX_RESULTS}")
        print(f"Web Search Rate Limit: {cls.WEB_SEARCH_RATE_LIMIT}s")
        print(f"Phase 1 Analysis Interval: {cls.PHASE1_ANALYSIS_INTERVAL}s")
        print(f"Phase 2 Analysis Interval: {cls.PHASE2_ANALYSIS_INTERVAL}s")
        print(f"Database Path: {cls.DATABASE_PATH}")
        print(f"API Host: {cls.API_HOST}")
        print(f"API Port: {cls.API_PORT}")
        print(f"Log Level: {cls.LOG_LEVEL}")
        print("=" * 40)


# Agent-specific configurations
class Phase1Config:
    """Phase 1 (Prospect Research) specific configuration"""

    # Data Collection Configuration
    DATA_COLLECTION_QUERIES_PER_CATEGORY = 3
    DATA_COLLECTION_MIN_RESULTS = 5

    # Industry Analysis Configuration
    INDUSTRY_ANALYSIS_MIN_KEYWORDS = 3
    INDUSTRY_ANALYSIS_MAX_KEYWORDS = 10

    # Business Analysis Configuration
    BUSINESS_ANALYSIS_MIN_REVENUE_STREAMS = 1
    BUSINESS_ANALYSIS_MAX_COMPETITORS = 5

    # Evaluation Configuration
    EVALUATION_MIN_COMPLETENESS_SCORE = 0.7
    EVALUATION_REQUIRED_CATEGORIES = [
        'industry_analysis',
        'business_analysis',
        'competitor_data'
    ]


class Phase2Config:
    """Phase 2 (Meeting Intelligence) specific configuration"""

    # Meeting Log Processing
    MEETING_LOG_MIN_LENGTH = 10
    MEETING_LOG_MAX_BATCH_SIZE = 50

    # Analysis Configuration
    ANALYSIS_MIN_PAIN_POINTS = 1
    ANALYSIS_MAX_QUESTIONS = 10

    # Question Generation
    QUESTION_LEVELS = [1, 2, 3]  # Question complexity levels
    QUESTIONS_PER_LEVEL = 3


class Phase3Config:
    """Phase 3 (Sales Briefing) specific configuration"""

    # Report Generation
    REPORT_SECTIONS = [
        'executive_summary',
        'company_overview',
        'meeting_insights',
        'technical_assessment',
        'next_steps'
    ]

    # Export Configuration
    EXPORT_FORMATS = ['pdf', 'docx', 'html']
    EXPORT_DEFAULT_FORMAT = 'pdf'


# Environment-specific configurations
class DevelopmentConfig(Config):
    """Development environment configuration"""
    API_DEBUG = True
    LOG_LEVEL = 'DEBUG'
    WEB_SEARCH_RATE_LIMIT = 0.5  # Faster for development


class ProductionConfig(Config):
    """Production environment configuration"""
    API_DEBUG = False
    LOG_LEVEL = 'INFO'
    WEB_SEARCH_RATE_LIMIT = 2.0  # More conservative for production


# Configuration factory
def get_config(environment: str = None) -> Config:
    """
    Get configuration based on environment

    Args:
        environment: Environment name ('development', 'production', or None for default)

    Returns:
        Configuration class instance
    """
    if environment is None:
        environment = os.getenv('ENVIRONMENT', 'development')

    config_map = {
        'development': DevelopmentConfig,
        'production': ProductionConfig,
        'default': Config
    }

    return config_map.get(environment, Config)


if __name__ == "__main__":
    # Test configuration
    config = get_config()

    print("Testing configuration...")
    config.print_config_summary()

    if config.validate_config():
        print("\n✅ Configuration test passed!")
    else:
        print("\n❌ Configuration test failed!")

    # Test environment-specific config
    print("\n--- Development Config ---")
    dev_config = get_config('development')
    print(f"Debug mode: {dev_config.API_DEBUG}")
    print(f"Rate limit: {dev_config.WEB_SEARCH_RATE_LIMIT}")

    print("\n--- Production Config ---")
    prod_config = get_config('production')
    print(f"Debug mode: {prod_config.API_DEBUG}")
    print(f"Rate limit: {prod_config.WEB_SEARCH_RATE_LIMIT}")