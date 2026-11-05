"""
Custom Vanna AI implementation using a local LLM via Ollama for inference.
"""

import re
import requests
from vanna.legacy.base import VannaBase
from vanna.legacy.chromadb import ChromaDB_VectorStore

# Marker prefix used internally to flag a canned (non-SQL) reply so the Flask UI
# renders it as plain text instead of trying to execute it as SQL.
CHITCHAT_MARKER = "\u200b"  # zero-width space, invisible to the user


class VannaOllama(ChromaDB_VectorStore, VannaBase):
    """
    Vanna AI implementation using a local Ollama model for text-to-SQL generation.
    """

    def __init__(self, config=None):
        """
        Initialize VannaOllama with configuration.

        Args:
            config: Configuration dictionary with:
                - ollama_host: Base URL of the Ollama server (e.g. http://localhost:11434)
                - ollama_model: Model name to use (e.g. qwen2.5-coder:7b-instruct)
                - model: ChromaDB collection name for RAG storage
        """
        ChromaDB_VectorStore.__init__(self, config=config)

        self.config = config or {}
        self.ollama_host = self.config.get("ollama_host", "http://localhost:11434").rstrip("/")
        self.model = self.config.get("ollama_model", "qwen2.5-coder:7b-instruct")

        # How long to wait for the local model to respond (seconds)
        self.request_timeout = self.config.get("ollama_timeout", 300)

        # RAG Configuration
        self.similarity_threshold = self.config.get("similarity_threshold", 0.7)
        self.n_results_sql = self.config.get("n_results_sql", 10)
        self.n_results_ddl = self.config.get("n_results_ddl", 10)
        self.n_results_doc = self.config.get("n_results_doc", 5)

        if not self.ollama_host or not self.model:
            raise ValueError("Missing Ollama configuration (ollama_host or ollama_model)")

        print(f"✓ VannaOllama initialized with model: {self.model} @ {self.ollama_host}")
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
        Submit a prompt to the local Ollama model and return the response text.

        Uses Ollama's /api/chat endpoint, which accepts a list of role/content
        messages directly (matching Vanna's prompt format).
        """
        try:
            # Normalize prompt into a list of chat messages.
            if isinstance(prompt, list):
                messages = prompt
            elif isinstance(prompt, str):
                messages = [self.user_message(prompt)]
            else:
                messages = [self.user_message(str(prompt))]

            payload = {
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {
                    # Low temperature for deterministic, correct SQL.
                    "temperature": kwargs.get("temperature", 0.1),
                },
            }

            response = requests.post(
                f"{self.ollama_host}/api/chat",
                json=payload,
                timeout=self.request_timeout,
            )
            response.raise_for_status()

            result = response.json()

            # Ollama /api/chat returns {"message": {"role": ..., "content": ...}, ...}
            if isinstance(result, dict):
                msg = result.get("message")
                if isinstance(msg, dict) and "content" in msg:
                    return msg["content"]
                # Fallback for /api/generate style responses
                if "response" in result:
                    return result["response"]

            return str(result)

        except Exception as e:
            print(f"❌ Error calling Ollama API: {e}")
            raise

    def _filter_results_by_similarity(self, results, threshold=None):
        """
        Filter RAG results by similarity score.

        Vanna's ChromaDB implementation returns results already sorted by
        relevance and limited by the 'n' parameter, so we simply pass them
        through here.
        """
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
        """
        system_msg = """You are a SQL expert. Generate a valid PostgreSQL query for the following question.
Return ONLY the SQL query. Do not include markdown formatting like ```sql or any explanations.
The query should be properly formatted and executable."""

        context_parts = []

        # Add DDL (Database Schema)
        if ddl_list:
            context_parts.append("=== Database Schema ===")
            context_parts.extend(ddl_list[:5])

        # Add example queries from RAG
        if question_sql_list:
            context_parts.append("\n=== Example Queries ===")
            for item in question_sql_list[:5]:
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
            context_parts.extend(doc_list[:3])

        context_text = "\n".join(context_parts)

        user_msg = f"{context_text}\n\n=== Question ===\n{question}\n\nSQL Query:"

        return [self.system_message(system_msg), self.user_message(user_msg)]

    # --- Greeting / small-talk layer -------------------------------------
    # Words/phrases that, when the message is *only* small talk, should get an
    # automated reply instead of hitting the LLM + database.
    GREETING_PATTERNS = [
        r"\bhi\b",
        r"\bhii+\b",
        r"\bhey+\b",
        r"\bhe+y\b",
        r"\bhello+\b",
        r"\bhlo+\b",
        r"\byo\b",
        r"\bhola\b",
        r"\bnamaste\b",
        r"\bnamaskar\b",
        r"\bgreetings\b",
        r"good\s+(morning|afternoon|evening|day|night)",
        r"what'?s\s+up",
        r"\bsup\b",
        r"how\s+are\s+you",
        r"how'?s\s+it\s+going",
        r"who\s+are\s+you",
        r"what\s+can\s+you\s+do",
        r"\bthank(s| you)\b",
        r"\bthanks\b",
        r"\bthx\b",
        r"\bbye+\b",
        r"\bgoodbye\b",
        r"\bgood\s+bye\b",
        r"\bok(ay)?\b",
    ]

    # Reply shown for a plain greeting / small-talk message.
    GREETING_REPLY = (
        "👋 Hello! I'm your data assistant. Ask me a question about your data "
        "and I'll pull the answer from the database for you.\n\n"
        "For example: \"How many orders were placed last month?\" or "
        "\"Show me the top 5 customers by revenue.\""
    )

    def _is_small_talk(self, question: str) -> bool:
        """
        Decide whether a message is just a greeting / small talk with no data
        intent. Returns True only when the message contains a greeting token and
        does NOT look like an actual data question.
        """
        if not question:
            return False

        text = question.strip().lower()

        # Strip surrounding punctuation/emoji/whitespace so "hello!!!", "hi?",
        # "...hey..." still match as plain greetings.
        normalized = text.strip(" \t\r\n!?.,;:~-*\"'()")

        # If the message is short and matches a greeting pattern, treat it as
        # small talk. Longer messages that merely start with "hi" are more
        # likely real questions (e.g. "hi, show me all users").
        matched_greeting = any(
            re.search(pattern, normalized) for pattern in self.GREETING_PATTERNS
        )
        if not matched_greeting:
            return False

        # If the message also contains data-question signals, let the LLM handle
        # it rather than returning the canned greeting.
        data_signals = [
            r"\bselect\b", r"\bshow\b", r"\blist\b", r"\bcount\b", r"\bhow many\b",
            r"\bhow much\b", r"\btotal\b", r"\bsum\b", r"\baverage\b", r"\bavg\b",
            r"\bwhat\s+is\s+the\b", r"\bwhich\b", r"\bwhen\b", r"\bwhere\b",
            r"\btop\b", r"\border(s)?\b", r"\bcustomer(s)?\b", r"\buser(s)?\b",
            r"\bsale(s)?\b", r"\brevenue\b", r"\bproduct(s)?\b", r"\btable\b",
            r"\bdata\b", r"\breport\b", r"\bbetween\b", r"\bgroup\b", r"\bfind\b",
            r"\bget\b",
        ]
        if any(re.search(sig, normalized) for sig in data_signals):
            return False

        # Short greeting-only messages (a handful of words) -> small talk.
        word_count = len(re.findall(r"\w+", normalized))
        return word_count <= 6

    def generate_sql(self, question: str, allow_llm_to_see_data=False, **kwargs) -> str:
        """
        Generate SQL using the local Ollama model with Vanna's RAG pipeline
        and self-correction logic.

        Before any LLM/RAG work, intercept plain greetings and small talk and
        return an automated reply so we don't waste an LLM call or a DB query.
        """
        # --- Greeting layer: short-circuit before touching the LLM ---------
        if self._is_small_talk(question):
            print("  ... Greeting detected, returning automated reply (no LLM call)")
            # Prefix with an invisible marker so is_sql_valid() returns False
            # and the Flask UI renders this as plain text instead of SQL.
            return CHITCHAT_MARKER + self.GREETING_REPLY

        n_results_sql = kwargs.get("n_results_sql", self.n_results_sql)
        n_results_ddl = kwargs.get("n_results_ddl", self.n_results_ddl)
        n_results_doc = kwargs.get("n_results_doc", self.n_results_doc)

        max_attempts = kwargs.get("max_attempts", 3)
        current_attempt = 1

        # Let Vanna's base class handle RAG retrieval
        question_sql_list = self.get_similar_question_sql(question, n=n_results_sql)
        ddl_list = self.get_related_ddl(question, n=n_results_ddl)
        doc_list = self.get_related_documentation(question, n=n_results_doc)

        prompt = self.get_sql_prompt(
            initial_prompt="",
            question=question,
            question_sql_list=question_sql_list,
            ddl_list=ddl_list,
            doc_list=doc_list,
            **kwargs,
        )

        history = prompt  # Conversation history for self-correction

        while current_attempt <= max_attempts:
            print(f"  ... Generating SQL (Attempt {current_attempt}/{max_attempts})")
            sql_response = self.submit_prompt(history, **kwargs)
            sql = self._clean_sql_response(sql_response)

            # If run_sql is not set (e.g. during training), just return the SQL
            if not getattr(self, "run_sql_is_set", False):
                return sql

            try:
                self.run_sql(sql)
                return sql
            except Exception as e:
                print(f"  ❌ SQL Execution Failed: {e}")

                if current_attempt < max_attempts:
                    if isinstance(history, list):
                        history.append(self.assistant_message(sql))
                        error_msg = (
                            f"The previous query failed with this error: {str(e)}. "
                            "Please correct the SQL query. Return ONLY the SQL."
                        )
                        history.append(self.user_message(error_msg))
                    else:
                        history = (
                            f"{history}\n\nAssistant: {sql}\n\n"
                            f"User: The previous query failed: {e}. Fix it."
                        )
                else:
                    print("  ⚠️ Max attempts reached. Returning last generated SQL.")
                    return sql

            current_attempt += 1

        return sql

    def _clean_sql_response(self, sql: str) -> str:
        """Clean up SQL response from the LLM."""
        sql = sql.strip()
        if "```" in sql:
            sql = sql.replace("```sql", "").replace("```", "")
        return sql.strip()

    def is_sql_valid(self, sql: str) -> bool:
        """
        Treat canned greeting/small-talk replies as non-SQL so the Flask UI
        renders them as plain text instead of trying to execute them.
        Falls back to the default SELECT-statement check for everything else.
        """
        if sql and sql.startswith(CHITCHAT_MARKER):
            return False
        return super().is_sql_valid(sql=sql)


if __name__ == "__main__":
    from config import Config

    print("Testing Ollama connection...")

    config = {
        "ollama_host": Config.OLLAMA_HOST,
        "ollama_model": Config.OLLAMA_MODEL,
        "model": Config.VANNA_MODEL_NAME,
    }

    vn = VannaOllama(config=config)
    try:
        res = vn.submit_prompt("Reply with the single word: OK")
        print(f"Response: {res}")
    except Exception as e:
        print(f"Test failed: {e}")
