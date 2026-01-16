"""
Migration script to convert Excel data to SQLite database
"""
import pandas as pd
import logging
from database import Database

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


def migrate_excel_to_database(excel_file_path: str, db_path: str = "educational_programs.db"):
    """
    Migrate data from Excel file to SQLite database

    Args:
        excel_file_path: Path to the Excel file
        db_path: Path to the SQLite database file
    """
    logger.info(f"Starting migration from {excel_file_path} to {db_path}")

    # Initialize database
    db = Database(db_path)

    # Clear existing data
    logger.info("Clearing existing data...")
    db.clear_all_data()

    # Read Excel file
    logger.info("Reading Excel file...")
    data = pd.read_excel(excel_file_path, header=None)

    if len(data.columns) < 4:
        logger.error(f"Excel file has only {len(data.columns)} columns, expected at least 4")
        return

    # Rename columns for easier access
    data.columns = ['ep_code', 'ep_name', 'cipher_code', 'cipher_name']

    # Process the data
    logger.info("Processing Excel data...")
    current_ep_code = None
    current_ep_name = None
    current_program_id = None
    records_processed = 0

    for index, row in data.iterrows():
        # Check if this row has EP code and name (main educational program row)
        if pd.notna(row['ep_code']) and pd.notna(row['ep_name']):
            current_ep_code = str(row['ep_code']).strip()
            current_ep_name = str(row['ep_name']).strip()

            # Add the educational program
            current_program_id = db.add_educational_program(current_ep_code, current_ep_name)
            logger.info(f"Added program: {current_ep_code} - {current_ep_name}")

            # If this row also has a cipher code, add it
            if pd.notna(row['cipher_code']):
                cipher_code = str(row['cipher_code']).strip()
                cipher_name = str(row['cipher_name']).strip() if pd.notna(row['cipher_name']) else ""

                if cipher_code not in ['nan', '', 'None']:
                    cipher_id = db.add_cipher(cipher_code, cipher_name)
                    db.link_program_cipher(current_program_id, cipher_id)
                    records_processed += 1
                    logger.debug(f"  Linked cipher: {cipher_code}")

        # If this row only has cipher code (continuation of previous EP)
        elif pd.notna(row['cipher_code']) and current_program_id:
            cipher_code = str(row['cipher_code']).strip()
            cipher_name = str(row['cipher_name']).strip() if pd.notna(row['cipher_name']) else ""

            if cipher_code not in ['nan', '', 'None']:
                cipher_id = db.add_cipher(cipher_code, cipher_name)
                db.link_program_cipher(current_program_id, cipher_id)
                records_processed += 1
                logger.debug(f"  Linked cipher: {cipher_code}")

    # Get statistics
    stats = db.get_statistics()
    logger.info("=" * 60)
    logger.info("Migration completed successfully!")
    logger.info(f"Educational Programs: {stats['programs']}")
    logger.info(f"Ciphers: {stats['ciphers']}")
    logger.info(f"Mappings: {stats['mappings']}")
    logger.info("=" * 60)

    # Test a search
    logger.info("\nTesting search functionality...")
    # Get a sample cipher from the database
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT code FROM ciphers LIMIT 1")
        result = cursor.fetchone()
        if result:
            test_cipher = result["code"]
            programs, cipher_name = db.search_programs_by_cipher(test_cipher)
            logger.info(f"Test search for cipher '{test_cipher}':")
            logger.info(f"  Cipher name: {cipher_name}")
            logger.info(f"  Found {len(programs)} programs:")
            for prog in programs[:3]:  # Show first 3
                logger.info(f"    - {prog['code']} - {prog['name']}")


if __name__ == "__main__":
    EXCEL_FILE = "./educational_programs.xlsx"
    DB_FILE = "./educational_programs.db"

    try:
        migrate_excel_to_database(EXCEL_FILE, DB_FILE)
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        raise
