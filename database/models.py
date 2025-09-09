#!/usr/bin/env python
"""
Simple SQLite database models for user-specific company research data
"""

import os
import sqlite3
from contextlib import contextmanager
from typing import Dict, List, Optional
import json
from datetime import datetime

class DatabaseConnection:
    """SQLite database connection manager"""
    
    def __init__(self):
        # SQLite database path
        self.db_path = os.path.join(os.path.dirname(__file__), 'research_data.db')
    
    @contextmanager
    def get_connection(self):
        """Get database connection with context manager"""
        conn = None
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # Enable dict-like access
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            raise e
        finally:
            if conn:
                conn.close()

# Global database instance
db = DatabaseConnection()

class Company:
    """Company research data model"""
    
    @staticmethod
    def create_or_update_company(user_id: int, research_data: Dict) -> int:
        """Create or update company research data for specific user"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Check if company already exists for this user
            cursor.execute("""
                SELECT id FROM companies 
                WHERE user_id = ? AND company_name = ?
            """, (user_id, research_data.get('company_name')))
            
            existing = cursor.fetchone()
            
            if existing:
                # Update existing company
                cursor.execute("""
                    UPDATE companies SET
                        sales_report = ?,
                        narrative_report = ?,
                        research_data = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (
                    research_data.get('sales_insight', ''),
                    research_data.get('narrative_report', ''),
                    json.dumps(research_data),
                    existing['id']
                ))
                company_id = existing['id']
            else:
                # Insert new company
                cursor.execute("""
                    INSERT INTO companies (
                        user_id, company_name, sales_report, narrative_report, research_data
                    ) VALUES (?, ?, ?, ?, ?)
                """, (
                    user_id,
                    research_data.get('company_name'),
                    research_data.get('sales_insight', ''),
                    research_data.get('narrative_report', ''),
                    json.dumps(research_data)
                ))
                company_id = cursor.lastrowid
            
            conn.commit()
            return company_id
    
    @staticmethod
    def get_user_companies(user_id: int) -> List[Dict]:
        """Get all companies researched by specific user"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM companies
                WHERE user_id = ?
                ORDER BY updated_at DESC
            """, (user_id,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    @staticmethod
    def get_company(user_id: int, company_id: int) -> Optional[Dict]:
        """Get specific company data for user"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM companies
                WHERE id = ? AND user_id = ?
            """, (company_id, user_id))
            
            result = cursor.fetchone()
            return dict(result) if result else None

# Database initialization
def init_database():
    """Initialize database with schema"""
    schema_sql = """
    -- Companies table for user-specific research data
    CREATE TABLE IF NOT EXISTS companies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        company_name TEXT NOT NULL,
        sales_report TEXT,
        narrative_report TEXT,
        research_data TEXT, -- JSON object with all research data
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (user_id, company_name)
    );

    -- Create indexes for better performance
    CREATE INDEX IF NOT EXISTS idx_companies_user_id ON companies(user_id);
    CREATE INDEX IF NOT EXISTS idx_companies_user_company ON companies(user_id, company_name);
    """
    
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.executescript(schema_sql)
        conn.commit()
        print("SQLite database schema initialized successfully!")

if __name__ == "__main__":
    # Test database connection
    try:
        init_database()
        print(f"Database initialized at: {db.db_path}")
    except Exception as e:
        print(f"Database initialization failed: {e}")