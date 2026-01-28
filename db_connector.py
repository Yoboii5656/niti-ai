"""
PostgreSQL Database Connector for Vanna AI
Handles database connections, schema extraction, and query execution for Supabase
"""

import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List, Dict, Any, Optional
import pandas as pd
import os


class PostgresConnector:
    """PostgreSQL database connector (Supabase)"""
    
    def __init__(self, connection_string: str):
        """
        Initialize Postgres connector
        
        Args:
            connection_string: PostgreSQL connection string
        """
        self.connection_string = connection_string
        self.connection = None
    
    def connect(self) -> bool:
        """
        Establish connection to PostgreSQL database
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            self.connection = psycopg2.connect(self.connection_string)
            print(f"✓ Connected to Supabase PostgreSQL")
            return True
        except Exception as e:
            print(f"❌ Failed to connect to PostgreSQL: {e}")
            return False
    
    def disconnect(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            print("✓ Disconnected from PostgreSQL")
    
    def execute_query(self, query: str) -> pd.DataFrame:
        """
        Execute SQL query and return results as DataFrame
        
        Args:
            query: SQL query to execute
            
        Returns:
            DataFrame with query results or empty DataFrame if error
        """
        try:
            if not self.connection or self.connection.closed:
                self.connect()
            
            # Use pandas read_sql_query which handles the cursor and conversion
            df = pd.read_sql_query(query, self.connection)
            return df
        except Exception as e:
            print(f"❌ Error executing query: {e}")
            return pd.DataFrame()
    
    def get_all_tables(self) -> List[str]:
        """
        Get list of all tables in the public schema
        
        Returns:
            List of table names
        """
        try:
            if not self.connection or self.connection.closed:
                self.connect()
            
            query = """
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_type = 'BASE TABLE'
                ORDER BY table_name;
            """
            cursor = self.connection.cursor()
            cursor.execute(query)
            results = cursor.fetchall()
            tables = [row[0] for row in results]
            cursor.close()
            return tables
        except Exception as e:
            print(f"❌ Error getting tables: {e}")
            return []
    
    def get_table_ddl(self, table_name: str) -> Optional[str]:
        """
        Get CREATE TABLE statement (simplified reconstruction) for a table
        Note: True DDL is hard to get in Postgres without pg_dump, 
        so we reconstruct basic schema info.
        """
        try:
            return self._generate_create_table_statement(table_name)
        except Exception as e:
            print(f"❌ Error getting DDL for {table_name}: {e}")
            return None
    
    def _generate_create_table_statement(self, table_name: str) -> str:
        """Generates a CREATE TABLE statement for a given table."""
        if not self.connection or self.connection.closed:
            self.connect()
            
        cursor = self.connection.cursor()
        
        # Get column details
        cursor.execute(f"""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_name = '{table_name}'
            ORDER BY ordinal_position
        """)
        columns = cursor.fetchall()
        
        # Get primary keys
        cursor.execute(f"""
            SELECT kcu.column_name
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
              ON tc.constraint_name = kcu.constraint_name
              AND tc.table_schema = kcu.table_schema
            WHERE tc.constraint_type = 'PRIMARY KEY'
            AND tc.table_name = '{table_name}'
        """)
        pks = [row[0] for row in cursor.fetchall()]
        cursor.close()
        
        # Construct DDL
        ddl = f"CREATE TABLE {table_name} (\n"
        col_defs = []
        for col in columns:
            name, dtype, nullable, default = col
            line = f"    {name} {dtype}"
            if nullable == 'NO':
                line += " NOT NULL"
            if default:
                line += f" DEFAULT {default}"
            col_defs.append(line)
        
        if pks:
            col_defs.append(f"    PRIMARY KEY ({', '.join(pks)})")
            
        ddl += ",\n".join(col_defs)
        ddl += "\n);"
        
        return ddl

    def get_all_ddl(self) -> List[str]:
        """
        Get CREATE TABLE statements for all tables
        """
        tables = self.get_all_tables()
        ddl_statements = []
        
        print(f"\nExtracting DDL for {len(tables)} tables...")
        for table in tables:
            ddl = self.get_table_ddl(table)
            if ddl:
                ddl_statements.append(ddl)
                print(f"  ✓ {table}")
        
        return ddl_statements
    
    def test_connection(self) -> bool:
        """Test database connection"""
        if self.connect():
            # Simply passing the connection string in print might expose passwords
            # So masking the password if possible or just saying connected
            print(f"✓ Connected to Supabase")
            tables = self.get_all_tables()
            print(f"✓ Tables found: {len(tables)}")
            self.disconnect()
            return True
        return False


if __name__ == "__main__":
    from config import Config
    
    # Test database connection
    print("Testing Supabase connection...")
    
    if not Config.SUPABASE_CONNECTION_STRING:
        print("❌ Supabase connection string not found in config/env")
    else:
        db = PostgresConnector(Config.SUPABASE_CONNECTION_STRING)
        if db.test_connection():
            print("\n✅ Database connection successful!")
        else:
            print("\n❌ Database connection failed.")
