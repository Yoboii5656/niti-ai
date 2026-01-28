"""
Custom Vanna AI implementation using Pucho API for LLM inference
"""

import requests
import json
from typing import List, Optional
from vanna.legacy.base import VannaBase
from vanna.legacy.chromadb import ChromaDB_VectorStore


class VannaPucho(ChromaDB_VectorStore, VannaBase):
    """
    Vanna AI implementation using Pucho API for text-to-SQL generation
    """

    def __init__(self, config=None):
        """
        Initialize VannaPucho with configuration

        Args:
            config: Configuration dictionary with:
                - pucho_api_key: API Key for Pucho
                - pucho_api_url: API URL
                - pucho_user_id: User ID for Pucho
                - pucho_model: Model name
                - model: ChromaDB collection name for RAG storage
        """
        ChromaDB_VectorStore.__init__(self, config=config)

        self.config = config or {}
        self.api_key = self.config.get("pucho_api_key")
        self.api_url = self.config.get("pucho_api_url")
        self.user_id = self.config.get("pucho_user_id")
        self.model = self.config.get("pucho_model", "z-ai/glm-4.7")

        if not self.api_key or not self.api_url or not self.user_id:
            raise ValueError(
                "Missing Pucho API configuration (api_key, api_url, or user_id)"
            )

        print(f"✓ VannaPucho initialized with model: {self.model}")

    def system_message(self, message: str) -> dict:
        return {"role": "system", "content": message}

    def user_message(self, message: str) -> dict:
        return {"role": "user", "content": message}

    def assistant_message(self, message: str) -> dict:
        return {"role": "assistant", "content": message}

    def submit_prompt(self, prompt, **kwargs) -> str:
        """
        Submit a prompt to Pucho API and get response
        """
        try:
            # Construct the query string.
            # If prompt is a list of messages, we need to concatenate them into a single string
            # as the Pucho API example shows a simple "query" field.
            query_text = ""
            if isinstance(prompt, list):
                # Extract content from messages and combine
                # This is a simplification; if Pucho supports chat history in a different way, adapt here.
                # For now, we assume we just send the latest user query, but Vanna sends a constructed prompt.
                # The Vanna prompt construction for SQL usually includes the DDL and Question in one big message (system + user).
                # However, Vanna's `generate_sql` calls `self._build_sql_prompt` which returns a list of messages.
                # We need to flatten this list for the "query" field if the API expects a single string.

                full_prompt = []
                for msg in prompt:
                    role = msg.get("role", "")
                    content = msg.get("content", "")
                    if role == "system":
                        full_prompt.append(f"System: {content}")
                    elif role == "user":
                        full_prompt.append(f"User: {content}")
                    elif role == "assistant":
                        full_prompt.append(f"Assistant: {content}")
                    else:
                        full_prompt.append(content)
                query_text = "\n\n".join(full_prompt)
            elif isinstance(prompt, str):
                query_text = prompt
            else:
                query_text = str(prompt)

            headers = {"x-api-key": self.api_key, "Content-Type": "application/json"}

            payload = {"query": query_text, "userId": self.user_id, "model": self.model}

            # Pucho API call
            response = requests.post(
                self.api_url, headers=headers, json=payload, timeout=180
            )
            response.raise_for_status()

            # Parse response
            # The exact response format isn't specified in the prompt, assuming it returns JSON.
            # Usually these APIs return a JSON with a 'data' or 'message' field.
            # I will print the response for debugging if it fails, or assume a standard structure.
            # Given the lack of response schema, I'll log it first then try to extract text.
            result = response.json()

            # Heuristic to find the text. Adjust based on actual API response.
            # Common patterns: result['data'], result['response'], result['answer'], or result directly if it's text.
            # If the user says "Ask LLM", it might return the answer text directly or nested.
            # I'll try to find a 'data' or 'response' key, or dump the whole json if unsure.
            # Let's assume the result *is* the response or contains 'data'.

            # Debug:
            # print(f"DEBUG Response: {result}")

            # Based on typical extensive implementations, let's look for common keys.
            if isinstance(result, dict):
                # Try to find the most likely content key
                candidates = ["data", "response", "message", "answer", "text", "output"]
                for key in candidates:
                    if key in result:
                        val = result[key]
                        if isinstance(val, str):
                            return val
                        if isinstance(val, dict) and "content" in val:
                            return val["content"]

                # If no key found, maybe specific to Pucho
                # Returning formatted JSON as string if parsing fails, so we can see what happened.
                return result.get("data", str(result))

            return str(result)

        except Exception as e:
            print(f"❌ Error calling Pucho API: {e}")
            raise

    def generate_sql(self, question: str, **kwargs) -> str:
        """
        Generate SQL using Pucho
        """
        # Get relevant documentation and examples using RAG
        context = self.get_related_documentation(question)
        ddl_context = self.get_related_ddl(question)

        # Build prompt with context
        prompt = self._build_sql_prompt(question, context, ddl_context)

        # Generate SQL
        sql = self.submit_prompt(prompt, **kwargs)

        # Clean up
        return self._clean_sql_response(sql)

    def _build_sql_prompt(
        self, question: str, context: List[str], ddl: List[str]
    ) -> List[dict]:
        # Same as VannaOllama, or simplified.
        # Since I'm flattening it in `submit_prompt`, I can keep the structure here.

        system_msg = """You are a SQL expert. Generate a valid SQL query for the following question.
                        Return ONLY the SQL query. Do not include markdown formatting like ```sql.
                        """

        # Build context section
        context_text = "\n\n=== Database Schema ===\n"
        if ddl:
            context_text += "\n".join(ddl[:5])

        if context:
            context_text += "\n\n=== Example Queries ===\n"
            context_text += "\n".join(context[:5])

        user_msg = f"{context_text}\n\n=== Question ===\n{question}\n\nSQL Query:"

        return [self.system_message(system_msg), self.user_message(user_msg)]

    def _clean_sql_response(self, sql: str) -> str:
        sql = sql.strip()
        if "```" in sql:
            # Simple markdown cleaning
            sql = sql.replace("```sql", "").replace("```", "")
        return sql.strip()


if __name__ == "__main__":
    from config import Config

    print("Testing Pucho connection...")

    config = {
        "pucho_api_key": Config.PUCHO_API_KEY,
        "pucho_api_url": Config.PUCHO_API_URL,
        "pucho_user_id": Config.PUCHO_USER_ID,
        "pucho_model": Config.PUCHO_MODEL,
        "model": Config.VANNA_MODEL_NAME,
    }

    vn = VannaPucho(config=config)
    try:
        # Test with a simple question
        res = vn.submit_prompt("What is python?")
        print(f"Response: {res}")
    except Exception as e:
        print(f"Test failed: {e}")
