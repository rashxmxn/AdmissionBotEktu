import sqlite3
import logging
from typing import List, Tuple, Optional
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class Database:
    """Database manager for educational programs and ciphers"""

    def __init__(self, db_path: str = "educational_programs.db"):
        self.db_path = db_path
        self.init_database()

    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Enable column access by name
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()

    def init_database(self):
        """Initialize database tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Create educational_programs table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS educational_programs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create ciphers table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ciphers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT NOT NULL UNIQUE,
                    name TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create junction table for many-to-many relationship
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS program_cipher_mapping (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    program_id INTEGER NOT NULL,
                    cipher_id INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (program_id) REFERENCES educational_programs(id) ON DELETE CASCADE,
                    FOREIGN KEY (cipher_id) REFERENCES ciphers(id) ON DELETE CASCADE,
                    UNIQUE(program_id, cipher_id)
                )
            """)

            # Create indexes for faster searches
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_cipher_code ON ciphers(code)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_program_code ON educational_programs(code)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_mapping_cipher ON program_cipher_mapping(cipher_id)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_mapping_program ON program_cipher_mapping(program_id)
            """)

            logger.info("Database initialized successfully")

    def add_educational_program(self, code: str, name: str) -> int:
        """
        Add an educational program to the database

        Args:
            code: Program code (e.g., "6B06101")
            name: Program name

        Returns:
            Program ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO educational_programs (code, name)
                VALUES (?, ?)
            """, (code, name))

            # Get the ID
            cursor.execute("SELECT id FROM educational_programs WHERE code = ?", (code,))
            return cursor.fetchone()[0]

    def add_cipher(self, code: str, name: str = "") -> int:
        """
        Add a cipher to the database

        Args:
            code: Cipher code (e.g., "070107 3")
            name: Cipher name/description

        Returns:
            Cipher ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO ciphers (code, name)
                VALUES (?, ?)
            """, (code, name))

            # Get the ID
            cursor.execute("SELECT id FROM ciphers WHERE code = ?", (code,))
            return cursor.fetchone()[0]

    def link_program_cipher(self, program_id: int, cipher_id: int):
        """
        Link an educational program with a cipher

        Args:
            program_id: Educational program ID
            cipher_id: Cipher ID
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR IGNORE INTO program_cipher_mapping (program_id, cipher_id)
                VALUES (?, ?)
            """, (program_id, cipher_id))

    def search_programs_by_cipher(self, cipher_code: str) -> Tuple[List[dict], str]:
        """
        Search for educational programs by cipher code

        Args:
            cipher_code: The cipher code to search for

        Returns:
            Tuple of (list of programs, cipher name)
        """
        cipher_code = cipher_code.strip()

        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Try exact match first
            cursor.execute("""
                SELECT DISTINCT ep.code, ep.name, c.name as cipher_name
                FROM educational_programs ep
                JOIN program_cipher_mapping pcm ON ep.id = pcm.program_id
                JOIN ciphers c ON c.id = pcm.cipher_id
                WHERE c.code = ?
                ORDER BY ep.code
            """, (cipher_code,))

            results = cursor.fetchall()

            if results:
                programs = [{"code": row["code"], "name": row["name"]} for row in results]
                cipher_name = results[0]["cipher_name"] if results[0]["cipher_name"] else ""
                return programs, cipher_name

            # Try partial match if no exact match
            cursor.execute("""
                SELECT DISTINCT ep.code, ep.name, c.name as cipher_name
                FROM educational_programs ep
                JOIN program_cipher_mapping pcm ON ep.id = pcm.program_id
                JOIN ciphers c ON c.id = pcm.cipher_id
                WHERE c.code LIKE ?
                ORDER BY ep.code
            """, (f"%{cipher_code}%",))

            results = cursor.fetchall()

            if results:
                programs = [{"code": row["code"], "name": row["name"]} for row in results]
                cipher_name = results[0]["cipher_name"] if results[0]["cipher_name"] else ""
                return programs, cipher_name

            return [], ""

    def get_statistics(self) -> dict:
        """Get database statistics"""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM educational_programs")
            program_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM ciphers")
            cipher_count = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM program_cipher_mapping")
            mapping_count = cursor.fetchone()[0]

            return {
                "programs": program_count,
                "ciphers": cipher_count,
                "mappings": mapping_count
            }

    def clear_all_data(self):
        """Clear all data from the database (use with caution!)"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM program_cipher_mapping")
            cursor.execute("DELETE FROM ciphers")
            cursor.execute("DELETE FROM educational_programs")
            logger.info("All data cleared from database")
