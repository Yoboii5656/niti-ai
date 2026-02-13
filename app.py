"""
Vanna AI Web UI Application
Uses Vanna's built-in Flask UI to provide a web interface
"""

from vanna.legacy.flask import VannaFlaskApp
from vanna_pucho import VannaPucho
from config import Config
from db_connector import PostgresConnector


class NoChartVannaFlaskApp(VannaFlaskApp):
    """Custom VannaFlaskApp with chart generation completely disabled"""
    
    def __init__(self, *args, **kwargs):
        # Force disable charts regardless of what's passed
        kwargs['chart'] = False
        kwargs['redraw_chart'] = False
        super().__init__(*args, **kwargs)
        # Ensure chart is disabled after initialization
        self.chart = False
        self.redraw_chart = False
        
        # Override any chart-related routes if they exist
        if hasattr(self, 'app'):
            # Remove chart routes if they exist
            routes_to_remove = []
            for rule in self.app.url_map.iter_rules():
                if 'chart' in rule.rule.lower():
                    routes_to_remove.append(rule)
            # Note: We can't easily remove routes, but we can override them
            # Instead, we'll ensure chart=False is always respected


# Initialize Vanna
print("Initializing Vanna AI with Pucho...")
vanna_config = {
    "pucho_api_key": Config.PUCHO_API_KEY,
    "pucho_api_url": Config.PUCHO_API_URL,
    "pucho_user_id": Config.PUCHO_USER_ID,
    "pucho_model": Config.PUCHO_MODEL,
    "model": Config.VANNA_MODEL_NAME,
    "similarity_threshold": Config.SIMILARITY_THRESHOLD,
    "n_results_sql": Config.N_RESULTS_SQL,
    "n_results_ddl": Config.N_RESULTS_DDL,
    "n_results_doc": Config.N_RESULTS_DOC,
}

vn = VannaPucho(config=vanna_config)

# Create persistent database connection
db = PostgresConnector(Config.SUPABASE_CONNECTION_STRING)
db.connect()


def run_sql_postgres(sql: str):
    """Execute SQL on Supabase PostgreSQL database"""
    # Allow exceptions to bubble up for Vanna self-correction
    return db.execute_query(sql)


# Bind the run_sql method to the vn object
vn.run_sql = run_sql_postgres
vn.run_sql_is_set = True

    # Initialize Flask App with chart generation disabled
print("Starting Vanna Web UI (charts disabled)...")
app = NoChartVannaFlaskApp(vn, allow_llm_to_see_data=True)

if __name__ == "__main__":
    # Run the app
    app.run(port=8084)
