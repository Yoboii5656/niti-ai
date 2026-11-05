"""
Configuration module for Vanna AI with a local LLM (Ollama)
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

    # Ollama (local LLM) Configuration
    OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5-coder:7b-instruct")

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
        required_vars = [
            ("SUPABASE_CONNECTION_STRING", cls.SUPABASE_CONNECTION_STRING),
            ("OLLAMA_HOST", cls.OLLAMA_HOST),
            ("OLLAMA_MODEL", cls.OLLAMA_MODEL),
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
    print(f"Ollama Host: {Config.OLLAMA_HOST}")
    print(f"Ollama Model: {Config.OLLAMA_MODEL}")
    print(f"Vanna Model Name: {Config.VANNA_MODEL_NAME}")
    print("\nConfiguration Valid:", Config.validate_config())
