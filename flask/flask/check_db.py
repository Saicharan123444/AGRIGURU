import sqlite3

def check_database():
    conn = sqlite3.connect('smart_farming.db')
    cursor = conn.cursor()
    
    # Get all table names
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    print("All database tables:")
    for table in tables:
        print(f"  - {table[0]}")
    
    # Check weekend farming specific tables
    weekend_tables = [t[0] for t in tables if 'weekend' in t[0].lower() or 'farm' in t[0].lower()]
    print(f"\nWeekend farming related tables:")
    for table in weekend_tables:
        print(f"  - {table}")
        
        # Get table schema
        cursor.execute(f"PRAGMA table_info({table});")
        columns = cursor.fetchall()
        print(f"    Columns: {[col[1] for col in columns]}")
    
    conn.close()

if __name__ == "__main__":
    check_database()
