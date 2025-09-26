#!/usr/bin/env python
"""
Simple SQLite database models for user-specific company research data
"""

import os
import sqlite3
from contextlib import contextmanager
from typing import Dict, List, Optional
import json
import uuid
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

class User:
    """User authentication and management model"""

    @staticmethod
    def create_user(email: str, password_hash: str, name: str) -> Optional[int]:
        """Create a new user"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("""
                    INSERT INTO users (email, password_hash, name)
                    VALUES (?, ?, ?)
                """, (email, password_hash, name))
                conn.commit()
                return cursor.lastrowid
            except sqlite3.IntegrityError:
                # Email already exists
                return None

    @staticmethod
    def get_user_by_email(email: str) -> Optional[Dict]:
        """Get user by email address"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM users WHERE email = ?
            """, (email,))
            result = cursor.fetchone()
            return dict(result) if result else None

    @staticmethod
    def get_user_by_id(user_id: int) -> Optional[Dict]:
        """Get user by ID"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM users WHERE id = ?
            """, (user_id,))
            result = cursor.fetchone()
            return dict(result) if result else None

    @staticmethod
    def update_user(user_id: int, name: str = None, email: str = None) -> bool:
        """Update user information"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            try:
                if name and email:
                    cursor.execute("""
                        UPDATE users SET name = ?, email = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (name, email, user_id))
                elif name:
                    cursor.execute("""
                        UPDATE users SET name = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (name, user_id))
                elif email:
                    cursor.execute("""
                        UPDATE users SET email = ?, updated_at = CURRENT_TIMESTAMP
                        WHERE id = ?
                    """, (email, user_id))
                conn.commit()
                return cursor.rowcount > 0
            except sqlite3.IntegrityError:
                return False

class Client:
    """Client (customer company) management model"""

    @staticmethod
    def create_client(user_id: int, name: str, industry: str = None,
                     website: str = None, location: str = None,
                     description: str = None) -> Optional[int]:
        """Create a new client for a user"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO clients (user_id, name, industry, website, location, description)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (user_id, name, industry, website, location, description))
            conn.commit()
            return cursor.lastrowid

    @staticmethod
    def get_clients_by_user(user_id: int) -> List[Dict]:
        """Get all clients for a specific user with meeting count"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT c.*, COALESCE(meeting_count.count, 0) as meeting_count
                FROM clients c
                LEFT JOIN (
                    SELECT client_id, COUNT(*) as count
                    FROM meetings
                    GROUP BY client_id
                ) meeting_count ON c.id = meeting_count.client_id
                WHERE c.user_id = ?
                ORDER BY c.updated_at DESC
            """, (user_id,))
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_client(client_id: int, user_id: int) -> Optional[Dict]:
        """Get specific client (with user permission check)"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM clients
                WHERE id = ? AND user_id = ?
            """, (client_id, user_id))
            result = cursor.fetchone()
            return dict(result) if result else None

    @staticmethod
    def update_client(client_id: int, user_id: int, name: str = None,
                     industry: str = None, website: str = None,
                     location: str = None, description: str = None) -> bool:
        """Update client information (with user permission check)"""
        with db.get_connection() as conn:
            cursor = conn.cursor()

            # Build dynamic update query
            update_fields = []
            params = []

            if name is not None:
                update_fields.append("name = ?")
                params.append(name)
            if industry is not None:
                update_fields.append("industry = ?")
                params.append(industry)
            if website is not None:
                update_fields.append("website = ?")
                params.append(website)
            if location is not None:
                update_fields.append("location = ?")
                params.append(location)
            if description is not None:
                update_fields.append("description = ?")
                params.append(description)

            if not update_fields:
                return False

            update_fields.append("updated_at = CURRENT_TIMESTAMP")
            params.extend([client_id, user_id])

            query = f"""
                UPDATE clients SET {', '.join(update_fields)}
                WHERE id = ? AND user_id = ?
            """

            cursor.execute(query, params)
            conn.commit()
            return cursor.rowcount > 0

    @staticmethod
    def delete_client(client_id: int, user_id: int) -> bool:
        """Delete a client (with user permission check)"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM clients
                WHERE id = ? AND user_id = ?
            """, (client_id, user_id))
            conn.commit()
            return cursor.rowcount > 0

class Meeting:
    """Meeting management model"""

    @staticmethod
    def create_meeting(client_id: int, user_id: int, title: str,
                      meeting_date: str = None, description: str = None) -> Optional[int]:
        """Create a new meeting"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO meetings (client_id, user_id, title, meeting_date, description)
                VALUES (?, ?, ?, ?, ?)
            """, (client_id, user_id, title, meeting_date, description))
            conn.commit()
            return cursor.lastrowid

    @staticmethod
    def get_meetings_by_client(client_id: int, user_id: int) -> List[Dict]:
        """Get all meetings for a specific client (with user permission check)"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT m.*, c.name as client_name
                FROM meetings m
                JOIN clients c ON m.client_id = c.id
                WHERE m.client_id = ? AND m.user_id = ?
                ORDER BY m.meeting_date DESC, m.created_at DESC
            """, (client_id, user_id))
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_meetings_by_user(user_id: int) -> List[Dict]:
        """Get all meetings for a specific user"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT m.*, c.name as client_name
                FROM meetings m
                JOIN clients c ON m.client_id = c.id
                WHERE m.user_id = ?
                ORDER BY m.meeting_date DESC, m.created_at DESC
            """, (user_id,))
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_recent_meetings(user_id: int, limit: int = 5) -> List[Dict]:
        """Get recent meetings for a user with meeting data count"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT m.*, c.name as client_name,
                       COALESCE(md_count.log_count, 0) as meeting_data_count
                FROM meetings m
                JOIN clients c ON m.client_id = c.id
                LEFT JOIN (
                    SELECT meeting_id,
                           JSON_ARRAY_LENGTH(COALESCE(meeting_logs, '[]')) as log_count
                    FROM meeting_data
                ) md_count ON m.id = md_count.meeting_id
                WHERE m.user_id = ?
                ORDER BY m.meeting_date DESC, m.created_at DESC
                LIMIT ?
            """, (user_id, limit))
            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_meeting(meeting_id: int, user_id: int) -> Optional[Dict]:
        """Get specific meeting (with user permission check)"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT m.*, c.name as client_name
                FROM meetings m
                JOIN clients c ON m.client_id = c.id
                WHERE m.id = ? AND m.user_id = ?
            """, (meeting_id, user_id))
            result = cursor.fetchone()
            return dict(result) if result else None

    @staticmethod
    def update_meeting(meeting_id: int, user_id: int, title: str = None,
                      meeting_date: str = None, status: str = None,
                      description: str = None) -> bool:
        """Update meeting information (with user permission check)"""
        with db.get_connection() as conn:
            cursor = conn.cursor()

            # Build dynamic update query
            update_fields = []
            params = []

            if title is not None:
                update_fields.append("title = ?")
                params.append(title)
            if meeting_date is not None:
                update_fields.append("meeting_date = ?")
                params.append(meeting_date)
            if status is not None:
                update_fields.append("status = ?")
                params.append(status)
            if description is not None:
                update_fields.append("description = ?")
                params.append(description)

            if not update_fields:
                return False

            update_fields.append("updated_at = CURRENT_TIMESTAMP")
            params.extend([meeting_id, user_id])

            query = f"""
                UPDATE meetings SET {', '.join(update_fields)}
                WHERE id = ? AND user_id = ?
            """

            cursor.execute(query, params)
            conn.commit()
            return cursor.rowcount > 0

    @staticmethod
    def delete_meeting(meeting_id: int, user_id: int) -> bool:
        """Delete a meeting (with user permission check)"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM meetings
                WHERE id = ? AND user_id = ?
            """, (meeting_id, user_id))
            conn.commit()
            return cursor.rowcount > 0

class MeetingData:
    """Meeting data model for storing meeting analysis and logs"""

    @staticmethod
    def create_or_update_meeting_data(meeting_id: int, session_id: str, meeting_logs: List[Dict],
                                    meeting_summary: str = "", captured_context: Dict = None,
                                    strategic_questions: List[str] = None) -> None:
        """Create or update meeting data (meeting-based)"""
        with db.get_connection() as conn:
            cursor = conn.cursor()

            # Check if meeting data exists for this meeting
            cursor.execute("SELECT id FROM meeting_data WHERE meeting_id = ?", (meeting_id,))
            existing = cursor.fetchone()

            if existing:
                # Update existing meeting data
                cursor.execute("""
                    UPDATE meeting_data SET
                        session_id = ?,
                        meeting_logs = ?,
                        meeting_summary = ?,
                        captured_context = ?,
                        strategic_questions = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE meeting_id = ?
                """, (
                    session_id,
                    json.dumps(meeting_logs),
                    meeting_summary,
                    json.dumps(captured_context or {}),
                    json.dumps(strategic_questions or []),
                    meeting_id
                ))
            else:
                # Insert new meeting data
                cursor.execute("""
                    INSERT INTO meeting_data (
                        meeting_id, session_id, meeting_logs, meeting_summary, captured_context, strategic_questions
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    meeting_id,
                    session_id,
                    json.dumps(meeting_logs),
                    meeting_summary,
                    json.dumps(captured_context or {}),
                    json.dumps(strategic_questions or [])
                ))

            conn.commit()

    @staticmethod
    def get_session(session_id: str) -> Optional[Dict]:
        """Get meeting session data"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM meeting_data
                WHERE session_id = ?
            """, (session_id,))

            result = cursor.fetchone()
            if result:
                data = dict(result)
                # Parse JSON fields
                data['meeting_logs'] = json.loads(data['meeting_logs']) if data['meeting_logs'] else []
                data['captured_context'] = json.loads(data['captured_context']) if data['captured_context'] else {}
                data['strategic_questions'] = json.loads(data['strategic_questions']) if data['strategic_questions'] else []
                return data
            return None

    @staticmethod
    def get_all_sessions() -> List[Dict]:
        """Get all meeting sessions"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT session_id, created_at, updated_at FROM meeting_data
                ORDER BY updated_at DESC
            """)

            return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_meeting_data(meeting_id: int, user_id: int) -> Optional[Dict]:
        """Get meeting data by meeting ID (with user permission check)"""
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT md.* FROM meeting_data md
                JOIN meetings m ON md.meeting_id = m.id
                WHERE md.meeting_id = ? AND m.user_id = ?
            """, (meeting_id, user_id))

            result = cursor.fetchone()
            if result:
                data = dict(result)
                # Parse JSON fields
                data['meeting_logs'] = json.loads(data['meeting_logs']) if data['meeting_logs'] else []
                data['captured_context'] = json.loads(data['captured_context']) if data['captured_context'] else {}
                data['strategic_questions'] = json.loads(data['strategic_questions']) if data['strategic_questions'] else []
                return data
            return None

    @staticmethod
    def add_meeting_log(meeting_id: int, user_id: int, session_id: str, log_content: str) -> bool:
        """Add a new log entry to meeting data"""
        # First verify meeting belongs to user
        meeting = Meeting.get_meeting(meeting_id, user_id)
        if not meeting:
            return False

        with db.get_connection() as conn:
            cursor = conn.cursor()

            # Get existing meeting data
            existing_data = MeetingData.get_meeting_data(meeting_id, user_id)

            # Prepare new log entry
            new_log = {
                "id": str(uuid.uuid4()),
                "content": log_content,
                "timestamp": datetime.now().isoformat(),
                "session_id": session_id
            }

            # Add to existing logs or create new list
            if existing_data:
                meeting_logs = existing_data.get('meeting_logs', [])
                meeting_logs.append(new_log)

                # Update existing data
                cursor.execute("""
                    UPDATE meeting_data SET
                        meeting_logs = ?,
                        session_id = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE meeting_id = ?
                """, (
                    json.dumps(meeting_logs),
                    session_id,
                    meeting_id
                ))
            else:
                # Create new meeting data
                cursor.execute("""
                    INSERT INTO meeting_data (
                        meeting_id, session_id, meeting_logs, meeting_summary, captured_context, strategic_questions
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    meeting_id,
                    session_id,
                    json.dumps([new_log]),
                    "",
                    json.dumps({}),
                    json.dumps([])
                ))

            conn.commit()
            return True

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
    with db.get_connection() as conn:
        # Enable foreign key constraints in SQLite
        conn.execute("PRAGMA foreign_keys = ON")
        conn.commit()

    schema_sql = """
    -- Users table for authentication and user management
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        name TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    -- Meetings table for meeting management
    CREATE TABLE IF NOT EXISTS meetings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        client_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        meeting_date TIMESTAMP,
        status TEXT DEFAULT 'scheduled', -- scheduled, in_progress, completed
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (client_id) REFERENCES clients(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    );

    -- Meeting data table for persistent meeting analysis data
    CREATE TABLE IF NOT EXISTS meeting_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        meeting_id INTEGER NOT NULL,
        session_id TEXT NOT NULL UNIQUE,
        meeting_logs TEXT, -- JSON array of meeting logs
        meeting_summary TEXT,
        captured_context TEXT, -- JSON object with captured context
        strategic_questions TEXT, -- JSON array of strategic questions
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (meeting_id) REFERENCES meetings(id)
    );

    -- Clients table for customer company management
    CREATE TABLE IF NOT EXISTS clients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        industry TEXT,
        website TEXT,
        location TEXT,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    );

    -- Companies table for user-specific research data (legacy - will be deprecated)
    CREATE TABLE IF NOT EXISTS companies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        company_name TEXT NOT NULL,
        sales_report TEXT,
        narrative_report TEXT,
        research_data TEXT, -- JSON object with all research data
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE (user_id, company_name),
        FOREIGN KEY (user_id) REFERENCES users(id)
    );

    -- Create indexes for better performance
    CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
    CREATE INDEX IF NOT EXISTS idx_meetings_client_id ON meetings(client_id);
    CREATE INDEX IF NOT EXISTS idx_meetings_user_id ON meetings(user_id);
    CREATE INDEX IF NOT EXISTS idx_meetings_status ON meetings(status);
    CREATE INDEX IF NOT EXISTS idx_meetings_date ON meetings(meeting_date);
    CREATE INDEX IF NOT EXISTS idx_meetings_client_user ON meetings(client_id, user_id);
    CREATE INDEX IF NOT EXISTS idx_meeting_data_session_id ON meeting_data(session_id);
    CREATE INDEX IF NOT EXISTS idx_meeting_data_meeting_id ON meeting_data(meeting_id);
    CREATE INDEX IF NOT EXISTS idx_clients_user_id ON clients(user_id);
    CREATE INDEX IF NOT EXISTS idx_clients_name ON clients(name);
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