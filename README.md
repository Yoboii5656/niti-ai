# NITI.ai - Text-to-SQL with Vanna AI & Pucho API

NITI.ai is an intelligent Text-to-SQL web application that leverages **Vanna AI** alongside a custom LLM integration via the **Pucho API**. It allows users to ask natural language questions about their database and automatically generates, corrects, and executes SQL queries to provide accurate data.

The project is built with a Flask-based web UI and uses ChromaDB for Retrieval-Augmented Generation (RAG) to provide context-aware SQL generation based on your database schema and prior training data.

## 🚀 Features

- **Natural Language to SQL:** Ask questions in plain English and get SQL queries instantly.
- **Custom LLM Integration:** Uses the Pucho API (`z-ai/glm-4.7`) for powerful and accurate SQL inference.
- **Self-Correcting Queries:** Built-in self-correction logic that validates SQL syntax and re-prompts the LLM upon failure.
- **RAG-powered:** Uses **ChromaDB** to store and retrieve database DDLs, documentation, and example queries to improve SQL generation accuracy.
- **Web UI:** Interactive web interface powered by Vanna's built-in Flask app (with charts disabled for raw data focus).
- **PostgreSQL / Supabase:** Pre-configured connectors to run generated queries against a Supabase-hosted PostgreSQL instance.

---

## 🛠️ Tech Stack

- **Python 3.8+**
- **Vanna AI** (Core RAG & Text-to-SQL logic)
- **Flask** (Web Application UI)
- **ChromaDB** (Local Vector Database for RAG)
- **Pucho API** (LLM Provider)
- **Postgres / Supabase** (Database engine)

---

## 📋 Prerequisites

Ensure you have the following installed on your local machine:
- Python 3.8 or higher
- `pip` package manager
- Git

---

## ⚙️ Setup Instructions

**1. Clone the repository** (if you haven't already):
```bash
git clone https://github.com/Yoboii5656/VANNA-AI.git
cd NITI.ai
```

**2. Create a virtual environment** (Optional but recommended):
```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

**3. Install Dependencies:**
Ensure your dependencies are installed. (If you have a `requirements.txt`, run `pip install -r requirements.txt`). Otherwise, install the core packages:
```bash
pip install vanna flask chromadb psycopg2-binary requests python-dotenv
```

**4. Set up Environment Variables:**
Create a `.env` file in the root directory (or update the existing one) with your API keys and database credentials:

```env
# Pucho API Configuration
PUCHO_API_KEY=your_pucho_api_key
PUCHO_API_URL=your_pucho_api_url
PUCHO_USER_ID=your_pucho_user_id
PUCHO_MODEL=z-ai/glm-4.7

# Vanna Configuration
VANNA_MODEL_NAME=your_chromadb_collection_name
SIMILARITY_THRESHOLD=0.7
N_RESULTS_SQL=10
N_RESULTS_DDL=10
N_RESULTS_DOC=5

# Database Configuration (Supabase/Postgres)
SUPABASE_CONNECTION_STRING=postgresql://user:password@host:port/dbname
```

---

## 🚀 How to Run

### 1. Train the Model (RAG Knowledge Base)
Before asking questions, the AI needs to understand your database schema and previous examples. You can train the model using provided scripts (`train_model.py` or `Train_model1.py`).
This step reads your SQL dumps (`skima.sql`, `tp.sql`) and CSVs (`training_data.csv`) and vectorizes them into the local ChromaDB.

```bash
python train_model.py
```
*(You may also use `reset_training_data.py` to clear the ChromaDB vector store if you need to start fresh.)*

### 2. Start the Web UI
Once the vector database is trained/populated, you can launch the Vanna Web UI.

```bash
python app.py
```

### 3. Access the Application
Open your web browser and navigate to:
**http://localhost:8084**

You can now type natural language questions in the interface. The application will retrieve relevant schema info from ChromaDB, query the Pucho LLM, execute the resulting SQL against your Postgres database, and display the results!

---

## 📂 Project Structure

- `app.py`: Main Flask application entry point. Initializes Vanna, connects the DB, and starts the web server.
- `vanna_pucho.py`: Custom Vanna class overwriting the default LLM behavior to integrate the Pucho API for SQL generation.
- `config.py`: Loads environment configurations.
- `db_connector.py`: PostgreSQL connection handler (Supabase).
- `train_model.py` / `Train_model1.py`: Scripts to feed database schemas, documentation, and example queries into the vector store.
- `reset_training_data.py`: Utility to wipe current training data from Chroma.
- `*.sql` / `*.csv`: Sample training data and database schemas.
- `chroma.sqlite3`: The local SQLite file used by ChromaDB to store vector embeddings.

---

## 🤝 Contributing
Feel free to open issues or submit pull requests if you want to improve NITI.ai.
