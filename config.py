"""
Configuration module for Vanna AI with SQLite
Loads environment variables and provides configuration settings
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Configuration class for Vanna AI setup"""

    # Supabase Configuration
    SUPABASE_CONNECTION_STRING = os.getenv("SUPABASE_CONNECTION_STRING")


    # Pucho Configuration
    PUCHO_API_KEY = os.getenv("PUCHO_API_KEY")
    PUCHO_API_URL = os.getenv(
        "PUCHO_API_URL", "https://devapi.pucho.ai/api/v1/pucho_piece/ask_llm/chat"
    )
    PUCHO_USER_ID = os.getenv("PUCHO_USER_ID")
    PUCHO_MODEL = os.getenv("PUCHO_MODEL", "z-ai/glm-4.7")

    # Vanna Configuration
    VANNA_MODEL_NAME = os.getenv("VANNA_MODEL_NAME", "accounting_vanna_model")

    # RAG Configuration
    SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.7"))
    N_RESULTS_SQL = int(os.getenv("N_RESULTS_SQL", "10"))
    N_RESULTS_DDL = int(os.getenv("N_RESULTS_DDL", "10"))
    N_RESULTS_DOC = int(os.getenv("N_RESULTS_DOC", "5"))

    @classmethod
    def validate_config(cls):
        """Validate that all required configuration is set"""
        # We now require Pucho config instead of Ollama (or both, but let's check Pucho)
        required_vars = [
            ("SUPABASE_CONNECTION_STRING", cls.SUPABASE_CONNECTION_STRING),
            ("PUCHO_API_KEY", cls.PUCHO_API_KEY),
            ("PUCHO_USER_ID", cls.PUCHO_USER_ID),
        ]

        missing = []
        for var_name, var_value in required_vars:
            if not var_value:
                missing.append(var_name)

        if missing:
            print(f"⚠️  Warning: The following configuration variables need to be set:")
            for var in missing:
                print(f"   - {var}")
            return False
        return True


if __name__ == "__main__":
    # Test configuration
    print("=== Vanna AI Configuration ===")
    print(f"Supabase Connection: {Config.SUPABASE_CONNECTION_STRING}")
    print(f"Pucho API URL: {Config.PUCHO_API_URL}")
    print(f"Pucho Model: {Config.PUCHO_MODEL}")
    print(f"Vanna Model Name: {Config.VANNA_MODEL_NAME}")
    print("\nConfiguration Valid:", Config.validate_config())
