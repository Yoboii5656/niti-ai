"""
Custom Vanna AI implementation using Pucho API for LLM inference
"""

import requests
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

        # RAG Configuration
        self.similarity_threshold = self.config.get("similarity_threshold", 0.7)
        self.n_results_sql = self.config.get("n_results_sql", 10)
        self.n_results_ddl = self.config.get("n_results_ddl", 10)
        self.n_results_doc = self.config.get("n_results_doc", 5)

        if not self.api_key or not self.api_url or not self.user_id:
            raise ValueError(
                "Missing Pucho API configuration (api_key, api_url, or user_id)"
            )

        print(f"✓ VannaPucho initialized with model: {self.model}")
        print(
            f"✓ RAG config: similarity_threshold={self.similarity_threshold}, n_results_sql={self.n_results_sql}"
        )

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
                self.api_url, headers=headers, json=payload, timeout=240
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

    def _filter_results_by_similarity(self, results, threshold=None):
        """
        Filter RAG results by similarity score

        Args:
            results: List of results from ChromaDB (can be strings or dicts)
            threshold: Minimum similarity score (0-1), uses self.similarity_threshold if not provided

        Returns:
            Filtered list of results
        """
        if threshold is None:
            threshold = self.similarity_threshold

        # ChromaDB results come in various formats
        # Sometimes they include metadata with scores, sometimes just strings
        # For now, we'll keep all results as ChromaDB's get_similar_* methods
        # already return the most relevant ones sorted by similarity
        # If we had access to scores, we could filter here

        # Note: Vanna's ChromaDB implementation doesn't expose similarity scores by default
        # The results are already sorted by relevance, so we just limit the count
        # which we're already doing with the 'n' parameter

        return results

    def get_sql_prompt(
        self,
        initial_prompt: str,
        question: str,
        question_sql_list: list,
        ddl_list: list,
        doc_list: list,
        **kwargs,
    ):
        """
        Override Vanna's built-in prompt builder to customize SQL generation prompts.

        Args:
            initial_prompt: Base system prompt
            question: User's natural language question
            question_sql_list: List of relevant question-SQL pairs from RAG
            ddl_list: List of relevant DDL statements from RAG
            doc_list: List of relevant documentation from RAG

        Returns:
            List of message dicts for the LLM
        """
        # System message with SQL generation instructions
        system_msg = """You are a SQL expert. Generate a valid SQL query for the following question.
Return ONLY the SQL query. Do not include markdown formatting like ```sql or any explanations.
The query should be properly formatted and executable."""

        # Build context section
        context_parts = []

        # Add DDL (Database Schema)
        if ddl_list:
            context_parts.append("=== Database Schema ===")
            context_parts.extend(ddl_list[:5])  # Limit to 5 most relevant

        # Add example queries from RAG
        if question_sql_list:
            context_parts.append("\n=== Example Queries ===")
            for item in question_sql_list[:5]:  # Limit to 5 most relevant
                if isinstance(item, dict):
                    q = item.get("question", "")
                    sql = item.get("sql", "")
                    if q and sql:
                        context_parts.append(f"Q: {q}\nSQL: {sql}")
                elif isinstance(item, str):
                    context_parts.append(item)

        # Add documentation if available
        if doc_list:
            context_parts.append("\n=== Additional Documentation ===")
            context_parts.extend(doc_list[:3])  # Limit to 3 most relevant

        # Combine context
        context_text = "\n".join(context_parts)

        # User message with question
        user_msg = f"{context_text}\n\n=== Question ===\n{question}\n\nSQL Query:"

        return [self.system_message(system_msg), self.user_message(user_msg)]

    def generate_sql(self, question: str, allow_llm_to_see_data=False, **kwargs) -> str:
        """
        Generate SQL using Pucho API with Vanna's RAG pipeline and Self-Correction Logic
        """
        # Get configurable parameters
        n_results_sql = kwargs.get("n_results_sql", self.n_results_sql)
        n_results_ddl = kwargs.get("n_results_ddl", self.n_results_ddl)
        n_results_doc = kwargs.get("n_results_doc", self.n_results_doc)

        # Self-correction parameters
        max_attempts = kwargs.get("max_attempts", 3)
        current_attempt = 1

        # Let Vanna's base class handle RAG retrieval
        question_sql_list = self.get_similar_question_sql(question, n=n_results_sql)
        ddl_list = self.get_related_ddl(question, n=n_results_ddl)
        doc_list = self.get_related_documentation(question, n=n_results_doc)

        # Build prompt using our custom prompt builder
        prompt = self.get_sql_prompt(
            initial_prompt="",
            question=question,
            question_sql_list=question_sql_list,
            ddl_list=ddl_list,
            doc_list=doc_list,
            **kwargs,
        )

        history = prompt  # Initialize conversation history

        while current_attempt <= max_attempts:
            # Submit to Pucho API
            print(f"  ... Generating SQL (Attempt {current_attempt}/{max_attempts})")
            sql_response = self.submit_prompt(history, **kwargs)
            sql = self._clean_sql_response(sql_response)

            # If run_sql is not set (e.g. during training), simply return the SQL
            if not getattr(self, "run_sql_is_set", False):
                return sql

            # Execute & Repair Loop
            try:
                # Execution dry-run
                # Note: This executes the query. For SELECTs this is fine.
                # For non-SELECTs, user should be careful (or we can wrap in transaction/rollback if engine supports)
                # Here we assume read-only/reporting queries primarily.
                self.run_sql(sql)

                # If success, return logic
                return sql

            except Exception as e:
                print(f"  ❌ SQL Execution Failed: {e}")

                if current_attempt < max_attempts:
                    # Append error to history for self-correction
                    # Pucho API format handling (assuming list of dicts for chat)
                    if isinstance(history, list):
                        # Add assistant's wrong answer
                        history.append(self.assistant_message(sql))
                        # Add user's error correction request
                        error_msg = f"The previous query failed with this error: {str(e)}. Please correct the SQL query. Return ONLY the SQL."
                        history.append(self.user_message(error_msg))
                    else:
                        # Fallback if prompt is string (should not happen with get_sql_prompt)
                        history = f"{history}\n\nAssistant: {sql}\n\nUser: The previous query failed: {e}. Fix it."
                else:
                    print("  ⚠️ Max attempts reached. Returning last generated SQL.")
                    return sql

            current_attempt += 1

        return sql

    def _clean_sql_response(self, sql: str) -> str:
        """Clean up SQL response from LLM"""
        sql = sql.strip()
        if "```" in sql:
            # Remove markdown code blocks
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
