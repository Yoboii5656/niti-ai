"""
Vanna AI Web UI Application
Uses Vanna's built-in Flask UI to provide a web interface
"""

import os

from flask import render_template
from vanna.legacy.flask import VannaFlaskApp
from vanna_ollama import VannaOllama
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
print("Initializing Vanna AI with local Ollama model...")
vanna_config = {
    "ollama_host": Config.OLLAMA_HOST,
    "ollama_model": Config.OLLAMA_MODEL,
    "model": Config.VANNA_MODEL_NAME,
    "similarity_threshold": Config.SIMILARITY_THRESHOLD,
    "n_results_sql": Config.N_RESULTS_SQL,
    "n_results_ddl": Config.N_RESULTS_DDL,
    "n_results_doc": Config.N_RESULTS_DOC,
}

vn = VannaOllama(config=vanna_config)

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

# ---------------------------------------------------------------------------
# Custom Vercel-style UI
# This UI becomes the DEFAULT landing page ("/" and "/ui"). It reuses Vanna's
# existing /api/v0/* endpoints. The classic bundled interface stays reachable
# at "/classic".
# ---------------------------------------------------------------------------
_templates_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
app.flask_app.template_folder = _templates_dir


@app.flask_app.route("/ui")
def custom_ui():
    return render_template("ui.html")


@app.flask_app.before_request
def serve_custom_home():
    """Serve the custom UI at the root path before Vanna's catch-all handles it.

    Only the exact root path "/" is intercepted. Everything else (the API,
    assets, and "/classic") falls through to Vanna's own routing.
    """
    from flask import request

    if request.path == "/":
        return render_template("ui.html")
    # Let people still reach the original bundled UI explicitly.
    if request.path == "/classic":
        request.environ["PATH_INFO"] = "/"
    return None


if __name__ == "__main__":
    # Run the app
    print("\n→ Niti AI (new black UI):  http://localhost:8084/")
    print("→ Classic Vanna UI:        http://localhost:8084/classic\n")
    app.run(port=8084)
