"""
Vanna AI Web UI Application
Uses Vanna's built-in Flask UI to provide a web interface
"""

from vanna.legacy.flask import VannaFlaskApp
from vanna_pucho import VannaPucho
from config import Config
from db_connector import PostgresConnector

# Initialize Vanna
print("Initializing Vanna AI with Pucho...")
vanna_config = {
    "pucho_api_key": Config.PUCHO_API_KEY,
    "pucho_api_url": Config.PUCHO_API_URL,
    "pucho_user_id": Config.PUCHO_USER_ID,
    "pucho_model": Config.PUCHO_MODEL,
    "model": Config.VANNA_MODEL_NAME,
}

vn = VannaPucho(config=vanna_config)

# Create persistent database connection
db = PostgresConnector(Config.SUPABASE_CONNECTION_STRING)
db.connect()


def run_sql_postgres(sql: str):
    """Execute SQL on Supabase PostgreSQL database"""
    try:
        df = db.execute_query(sql)
        return df
    except Exception as e:
        print(f"Error executing SQL: {e}")
        import pandas as pd

        return pd.DataFrame()


# Bind the run_sql method to the vn object
vn.run_sql = run_sql_postgres
vn.run_sql_is_set = True

# Initialize Flask App
print("Starting Vanna Web UI...")
app = VannaFlaskApp(vn, allow_llm_to_see_data=True)

if __name__ == "__main__":
    # Run the app
    app.run(port=8084)
