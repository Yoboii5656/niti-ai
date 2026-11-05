# Niti AI — Text-to-SQL Accounting Assistant

> A natural-language-to-SQL web application. Ask a question in plain English and
> Niti AI generates, self-corrects, and executes a PostgreSQL query against a
> Tally-style accounting database, then shows you the result.

![Niti AI web interface](./docs/ui-mockup.png)

<p align="center"><em>The custom dark-themed chat UI — ask a question, see the generated SQL, and the result table.</em></p>

---

## Table of Contents

1. [Overview](#1-overview)
2. [Screenshots](#2-screenshots)
3. [Tech Stack](#3-tech-stack)
4. [High-Level Architecture](#4-high-level-architecture)
5. [Request Workflow (End to End)](#5-request-workflow-end-to-end)
6. [Training Workflow (RAG Knowledge Base)](#6-training-workflow-rag-knowledge-base)
7. [Project Structure](#7-project-structure)
8. [Module Reference](#8-module-reference)
9. [Database](#9-database)
10. [Configuration](#10-configuration)
11. [Setup & Running](#11-setup--running)
12. [Key Behaviors & Design Notes](#12-key-behaviors--design-notes)
13. [Known Discrepancies & Gotchas](#13-known-discrepancies--gotchas)

---

## 1. Overview

Niti AI is an intelligent **Text-to-SQL** assistant built on top of the
[Vanna AI](https://vanna.ai) framework. It lets a non-technical user ask
accounting and inventory questions in natural language. The system:

- Retrieves relevant database schema, example queries, and documentation using
  **Retrieval-Augmented Generation (RAG)** powered by a local **ChromaDB**
  vector store.
- Sends that context plus the user's question to a **local LLM served by
  Ollama** (default model `qwen2.5-coder:7b-instruct`).
- **Self-corrects** the generated SQL — if a query fails, the error is fed back
  to the model for up to 3 attempts.
- **Executes** the final SQL against a **Supabase / PostgreSQL** database and
  renders the result table in a custom dark-themed web UI.

The database follows a **Tally ERP export schema** — master tables (`mst_*`) for
ledgers, groups, stock items, etc., and transaction tables (`trn_*`) for
vouchers, accounting entries, and inventory movements.

---

## 2. Screenshots

### Web interface

![Niti AI chat interface](./docs/ui-mockup.png)

The front end (`templates/ui.html`) is a single-file, dependency-free HTML/CSS/JS
app styled after modern AI chat tools:

- **Left sidebar** — brand, "New chat", conversation search, chat history, a
  "Check training data" modal trigger, and a dark/light theme toggle.
- **Main thread** — your question, the **generated SQL** (syntax-highlighted),
  and the **result table** rendered as raw rows (charts are intentionally off).
- **Composer** — the input box at the bottom with keyboard-submit support.
- Served at `/` and `/ui`; the original bundled Vanna interface stays at `/classic`.

### Architecture diagram

![Niti AI architecture diagram](./docs/architecture.png)

<p align="center"><em>Figure: Niti AI high-level architecture — natural language → RAG → local LLM → self-correcting SQL → PostgreSQL.</em></p>

---

## 3. Tech Stack

| Layer            | Technology                                              |
| ---------------- | ------------------------------------------------------- |
| Language         | Python 3.8+ (tested on 3.14 on Windows)                 |
| Core framework   | Vanna AI (`vanna.legacy`) — RAG + Text-to-SQL           |
| LLM inference    | **Ollama** local server (`qwen2.5-coder:7b-instruct`)   |
| Vector store     | **ChromaDB** (local, persisted in `chroma.sqlite3`)     |
| Web framework    | Flask (via Vanna's bundled `VannaFlaskApp`)             |
| Database         | PostgreSQL hosted on **Supabase**                       |
| DB driver        | `psycopg2-binary` + `pandas` for result frames          |
| Frontend         | Custom single-file HTML/CSS/JS (`templates/ui.html`)    |
| Config           | `python-dotenv` reading a `.env` file                   |

---

## 4. High-Level Architecture

![Niti AI architecture diagram](./docs/architecture.png)

The diagram above is also available as a Mermaid flowchart below (renders on
GitHub and in Markdown previewers with Mermaid support):

```mermaid
flowchart TB
    User([👤 User])

    subgraph Browser["🌐 Browser"]
        UI["Custom Dark UI<br/>templates/ui.html<br/>served at / and /ui"]
    end

    subgraph Flask["🐍 Flask Web App — app.py"]
        FlaskApp["NoChartVannaFlaskApp<br/>(charts disabled)"]
        API["Vanna REST API<br/>/api/v0/*"]
    end

    subgraph Core["🧠 Vanna Core — vanna_ollama.py"]
        VN["VannaOllama<br/>(ChromaDB_VectorStore + VannaBase)"]
        Greeting["Small-talk / greeting<br/>short-circuit layer"]
        SelfCorrect["Self-correction loop<br/>(max 3 attempts)"]
    end

    subgraph Stores["💾 Data Stores"]
        Chroma[("ChromaDB<br/>chroma.sqlite3 + UUID dirs<br/>DDL / examples / docs")]
        PG[("Supabase PostgreSQL<br/>Tally-style accounting DB")]
    end

    Ollama["🦙 Ollama LLM Server<br/>localhost:11434<br/>qwen2.5-coder:7b-instruct"]

    User --> UI
    UI <--> API
    API --> FlaskApp
    FlaskApp --> VN
    VN --> Greeting
    VN -->|RAG retrieve| Chroma
    VN -->|prompt + context| Ollama
    Ollama -->|generated SQL| VN
    VN --> SelfCorrect
    SelfCorrect -->|execute SQL| PG
    PG -->|rows / error| SelfCorrect
    SelfCorrect -->|results| API
```

**Core idea:** `app.py` wires three things together at startup — the Vanna core
(`VannaOllama`), the PostgreSQL connector (`PostgresConnector`), and Vanna's
Flask UI. It overrides `vn.run_sql` so every query Vanna generates runs against
Supabase.

---

## 5. Request Workflow (End to End)

What happens when a user types a question:

```mermaid
sequenceDiagram
    actor U as User
    participant UI as Web UI
    participant F as Flask / Vanna API
    participant V as VannaOllama
    participant C as ChromaDB
    participant L as Ollama LLM
    participant DB as PostgreSQL

    U->>UI: Type question ("Top 10 product sales")
    UI->>F: POST /api/v0/generate_sql
    F->>V: generate_sql(question)

    alt Message is just a greeting / small talk
        V-->>F: Canned reply (zero-width marker → rendered as text)
        F-->>UI: Plain-text answer
    else Real data question
        V->>C: Retrieve similar Q→SQL, DDL, docs (RAG)
        C-->>V: Top-N context chunks
        V->>L: system + user prompt (context + question)
        L-->>V: Generated SQL

        loop Up to 3 attempts (self-correction)
            V->>DB: Execute SQL
            alt Success
                DB-->>V: Result rows
            else Failure
                DB-->>V: Error message
                V->>L: Re-prompt with error, "fix the SQL"
                L-->>V: Corrected SQL
            end
        end

        V-->>F: Final SQL + DataFrame
        F-->>UI: SQL + result table
        UI-->>U: Rendered answer
    end
```

**Steps in words:**

1. **Greeting filter** — `_is_small_talk()` checks for plain greetings ("hi",
   "thanks", "who are you"). If matched and there is no data intent, a canned
   reply is returned immediately, skipping the LLM and DB entirely. The reply is
   prefixed with a zero-width space marker so `is_sql_valid()` returns `False`
   and the UI renders it as text rather than trying to run it as SQL.
2. **RAG retrieval** — `get_similar_question_sql`, `get_related_ddl`, and
   `get_related_documentation` pull the most relevant training examples, table
   DDLs, and docs from ChromaDB.
3. **Prompt build** — `get_sql_prompt()` assembles a system message ("You are a
   SQL expert… return ONLY the SQL") plus a user message containing the schema,
   example queries, docs, and the question.
4. **LLM call** — `submit_prompt()` POSTs to Ollama's `/api/chat` endpoint with
   `temperature=0.1` for deterministic SQL.
5. **Self-correction** — the SQL is executed against Postgres. On failure the
   error is appended to the conversation and the model is asked to fix it, up to
   3 attempts total.
6. **Result** — the final SQL and its result `DataFrame` are returned to the UI.

---

## 6. Training Workflow (RAG Knowledge Base)

Before answering, the model must learn the schema and example queries. This is a
one-time (or on-demand) step run via `train_model.py`.

```mermaid
flowchart LR
    subgraph Sources["📥 Training Sources"]
        DDL["Live schema<br/>(introspected from Postgres)"]
        Examples["~45+ curated<br/>question → SQL pairs<br/>in train_model.py"]
        Files["skima.sql / tp.sql<br/>training_data.csv"]
    end

    Train["train_model.py<br/>vn.train(...)"]
    Embed["Embed & vectorize"]
    Chroma[("ChromaDB<br/>chroma.sqlite3")]

    DDL --> Train
    Examples --> Train
    Files --> Train
    Train --> Embed --> Chroma

    Reset["reset_training_data.py"] -. "wipes" .-> Chroma
```

- `train_model.py` connects to Postgres, calls `db.get_all_ddl()` to
  reconstruct `CREATE TABLE` statements for every table, and trains Vanna on
  each one.
- It then trains on a large curated list of **question → SQL** example pairs
  (sales reports, trial balance, outstanding bills, stock summaries, GST
  liability, etc.). These examples are the backbone of accurate generation for
  this accounting domain.
- `Train_model1.py` is an alternate/variant training script.
- `reset_training_data.py` deletes `chroma.sqlite3` and the ChromaDB UUID
  vector-index directories so you can retrain from scratch. **The app must be
  stopped first**, otherwise the SQLite file is locked.

The UUID-named folders at the project root (e.g. `0ebfd3f6-…`) are **ChromaDB
collection vector indexes** (`data_level0.bin`, `header.bin`, `length.bin`,
`link_lists.bin`). They are generated artifacts, not source code.

---

## 7. Project Structure

```
niti-ai/
├── app.py                     # Flask entry point — wires Vanna + DB + UI, serves on :8084
├── vanna_ollama.py            # Custom VannaOllama class (LLM calls, RAG, self-correction, greetings)
├── config.py                  # Loads .env into a Config class; validates required vars
├── db_connector.py            # PostgresConnector: connect, execute, schema/DDL extraction
├── train_model.py             # Trains ChromaDB with DDL + example Q→SQL pairs
├── Train_model1.py            # Alternate training script
├── reset_training_data.py     # Wipes ChromaDB vector store for a clean retrain
├── requirements.txt           # Python dependencies
├── .env / .env.example        # Environment configuration (secrets, DB, model)
├── skima.sql                  # Reference schema (Tally-style, context only)
├── tp.sql                     # Additional SQL dump
├── training_data.csv          # Tabular training data
├── training_questions.txt     # Catalog of ~100 example questions the model is trained for
├── chroma.sqlite3             # ChromaDB persistence (vector store metadata)
├── <uuid>/                    # ChromaDB per-collection vector index binaries (generated)
├── docs/
│   ├── architecture.png/.svg  # Architecture diagram (embedded in this doc)
│   ├── ui-mockup.png/.svg     # Web UI screenshot/mockup (embedded in this doc)
│   └── _make_docx.py          # Builds PROJECT.docx from this file
├── templates/
│   └── ui.html                # Custom dark-themed single-file web UI
├── PROJECT.md                 # This document
└── PROJECT.docx               # Word export of this document
```

---

## 8. Module Reference

### `app.py` — Application entry point
- Defines `NoChartVannaFlaskApp`, a subclass of `VannaFlaskApp` that **force-disables
  chart generation** (`chart=False`, `redraw_chart=False`) to keep the focus on
  raw data.
- Instantiates `VannaOllama` with config from `Config`.
- Creates a persistent `PostgresConnector` and binds `vn.run_sql =
  run_sql_postgres`, so all generated SQL executes against Supabase.
- Serves a **custom UI** (`templates/ui.html`) at `/` and `/ui`; the original
  bundled Vanna UI stays reachable at `/classic`.
- Runs on **port 8084**.

### `vanna_ollama.py` — Custom Vanna core
- `VannaOllama` extends `ChromaDB_VectorStore` (RAG) and `VannaBase` (core).
- `submit_prompt()` — calls Ollama's `/api/chat` with low temperature.
- `get_sql_prompt()` — builds the schema/examples/docs prompt.
- `generate_sql()` — orchestrates greeting filter → RAG → LLM → self-correction.
- `_is_small_talk()` / greeting patterns — short-circuits chit-chat.
- `is_sql_valid()` — treats the zero-width-marked canned replies as non-SQL.

### `config.py` — Configuration
- `Config` reads environment variables (Supabase connection string, Ollama host
  and model, Vanna model name, RAG tuning params).
- `validate_config()` warns on any missing required variable.

### `db_connector.py` — Database access
- `PostgresConnector` — `connect()`, `disconnect()`, `execute_query()` (returns
  a pandas `DataFrame`), `get_all_tables()`, `get_table_ddl()` /
  `get_all_ddl()` (reconstructs `CREATE TABLE` from `information_schema`),
  `test_connection()`.

### `train_model.py` / `reset_training_data.py` — Knowledge base lifecycle
- Train: introspect schema + feed curated Q→SQL examples into ChromaDB.
- Reset: delete `chroma.sqlite3` and UUID vector-index dirs.

---

## 9. Database

The database is a **Tally ERP accounting export** hosted on Supabase/PostgreSQL,
using two naming conventions:

- `mst_*` — **Master** (reference) tables: ledgers, groups, stock items, etc.
- `trn_*` — **Transaction** tables: vouchers and their accounting / inventory
  line entries, all keyed by a voucher `guid`.
- A `_` prefix on a column (e.g. `_ledger`, `_item`, `_party_name`) denotes a
  **GUID foreign key** to the referenced master table, while the un-prefixed
  version (e.g. `ledger`, `item`) stores the human-readable **name**.

### 9.1 Entity Relationship Diagram (core tables)

```mermaid
erDiagram
    mst_group ||--o{ mst_group : "parent"
    mst_group ||--o{ mst_ledger : "groups"
    mst_ledger ||--o{ trn_accounting : "_ledger"
    mst_ledger ||--o{ trn_bill : "_ledger"
    mst_ledger ||--o{ trn_bank : "_ledger"
    mst_stock_group ||--o{ mst_stock_item : "parent"
    mst_uom ||--o{ mst_stock_item : "unit"
    mst_stock_item ||--o{ trn_inventory : "_item"
    mst_stock_item ||--o{ trn_batch : "_item"
    mst_godown ||--o{ trn_inventory : "_godown"
    mst_godown ||--o{ trn_batch : "_godown"
    mst_vouchertype ||--o{ trn_voucher : "type"
    mst_ledger ||--o{ trn_voucher : "_party_name"

    trn_voucher ||--o{ trn_accounting : "guid"
    trn_voucher ||--o{ trn_inventory : "guid"
    trn_voucher ||--o{ trn_batch : "guid"
    trn_voucher ||--o{ trn_bill : "guid"
    trn_voucher ||--o{ trn_bank : "guid"
    trn_voucher ||--o{ trn_cost_centre : "guid"

    trn_voucher {
        varchar guid PK
        date date
        varchar voucher_type
        varchar voucher_number
        varchar party_name
        smallint is_accounting_voucher
        smallint is_inventory_voucher
        smallint is_order_voucher
    }
    mst_ledger {
        varchar guid PK
        varchar name
        varchar parent
        numeric opening_balance
        numeric closing_balance
    }
    mst_group {
        varchar guid PK
        varchar name
        varchar primary_group
        smallint is_revenue
    }
    mst_stock_item {
        varchar guid PK
        varchar name
        numeric closing_balance
        numeric closing_value
    }
    trn_accounting {
        varchar guid FK
        varchar ledger
        numeric amount
    }
    trn_inventory {
        varchar guid FK
        varchar item
        numeric quantity
        numeric rate
        numeric amount
    }
```

> `trn_voucher.guid` is the hub: `trn_accounting`, `trn_inventory`, `trn_batch`,
> `trn_bill`, `trn_bank`, and the cost-centre tables all join back to it on
> `guid`.

### 9.2 Table catalog

**Master tables (`mst_*`)**

| Table | Purpose |
| ----- | ------- |
| `mst_group` | Chart-of-accounts groups (self-referential hierarchy, `primary_group`, revenue flags) |
| `mst_ledger` | Ledger accounts (debtors, creditors, cash, bank…) with opening/closing balances, GST, bank details |
| `mst_stock_item` | Inventory items with UoM, costing method, opening/closing stock & value, GST/HSN |
| `mst_stock_group` | Stock item grouping (hierarchical) |
| `mst_godown` | Warehouses / storage locations |
| `mst_uom` | Units of measure (with conversions) |
| `mst_vouchertype` | Voucher type definitions (Sales, Purchase, Journal…) |
| `mst_cost_category` / `mst_cost_centre` | Cost allocation dimensions |
| `mst_employee` / `mst_payhead` / `mst_attendance_type` | Payroll & HR masters |
| `mst_gst_effective_rate` | GST/HSN effective rates per item |
| `mst_opening_batch_allocation` | Opening stock by batch/godown |
| `mst_opening_bill_allocation` | Opening outstanding bills by ledger |
| `mst_stockitem_standard_cost` / `_standard_price` | Standard cost/price history per item |

**Transaction tables (`trn_*`)**

| Table | Purpose |
| ----- | ------- |
| `trn_voucher` | The central voucher header (date, type, number, party, flags) |
| `trn_accounting` | Accounting (debit/credit) line entries per voucher |
| `trn_inventory` | Inventory line entries (item, qty, rate, amount, godown) |
| `trn_inventory_accounting` | Inventory-related accounting allocations |
| `trn_batch` | Batch-wise inventory movement (incl. godown transfers) |
| `trn_bill` | Bill-wise references (New Ref / Agst Ref / Advance) for outstandings |
| `trn_bank` | Bank transaction / instrument details |
| `trn_closingstock_ledger` | Closing stock value snapshots per ledger |
| `trn_cost_centre` / `trn_cost_category_centre` / `trn_cost_inventory_category_centre` | Cost-centre allocations |
| `trn_attendance` / `trn_employee` / `trn_payhead` | Payroll transactions |

**System / housekeeping tables**

| Table | Purpose |
| ----- | ------- |
| `config` | Key/value settings (e.g. financial year `Period From` / `Period To`) |
| `_delete` / `_diff` / `_vchnumber` | Tally sync bookkeeping |

> The authoritative reference schema lives in [`skima.sql`](./skima.sql). It is
> marked "context only" — not meant to be executed directly.

### 9.3 Common query patterns (from training examples)

The model is trained on real accounting reports, including:

- Cash vs credit sales split, party/product-wise sales & purchase reports
- Receivables / payables, fund position, supplier outstandings
- Trial balance, balance-sheet snapshot, P&L-style income/expense balances
- Stock summaries (batch/godown-wise), slow-moving & negative-stock reports
- Daily/weekly/monthly sales & purchase summaries, inventory turnover
- GST liability, statutory deductions, group-hierarchy traversal (recursive CTEs)

See [`training_questions.txt`](./training_questions.txt) for the full ~100-question catalog.

---

## 10. Configuration

All configuration comes from a `.env` file (see `.env.example`):

| Variable | Default | Purpose |
| -------- | ------- | ------- |
| `SUPABASE_CONNECTION_STRING` | — (required) | Postgres connection string (URL-encode special chars in the password) |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server base URL |
| `OLLAMA_MODEL` | `qwen2.5-coder:7b-instruct` | Local LLM for SQL generation |
| `VANNA_MODEL_NAME` | `accounting_vanna_model` | ChromaDB collection name |
| `SIMILARITY_THRESHOLD` | `0.7` | RAG similarity cutoff |
| `N_RESULTS_SQL` | `10` | Max example Q→SQL pairs retrieved |
| `N_RESULTS_DDL` | `10` | Max DDL chunks retrieved |
| `N_RESULTS_DOC` | `5` | Max doc chunks retrieved |

---

## 11. Setup & Running

```bash
# 1. Install dependencies (use `python -m pip` on the locked-down Windows box)
python -m pip install -r requirements.txt
python -m pip install flasgger flask-sock kaleido   # Vanna legacy web-UI extras

# 2. Configure environment
copy .env.example .env        # Windows (cp on macOS/Linux)
#   fill in SUPABASE_CONNECTION_STRING, confirm OLLAMA_HOST / OLLAMA_MODEL
python config.py              # verify configuration

# 3. Make sure Ollama is running and the model is pulled
ollama serve
ollama pull qwen2.5-coder:7b-instruct

# 4. Train the RAG knowledge base (schema + examples → ChromaDB)
python train_model.py

# 5. Start the web app
python app.py
#   → Niti AI UI:      http://localhost:8084/
#   → Classic Vanna:   http://localhost:8084/classic
```

> Development servers like `python app.py` and `ollama serve` are long-running —
> run them in your own terminal, not inside an automated one-shot command.

---

## 12. Key Behaviors & Design Notes

- **Local-first LLM.** Inference runs on a local Ollama model, so no query text
  leaves the machine to a hosted LLM provider.
- **Self-correcting SQL.** Failed queries are retried up to 3 times with the DB
  error fed back to the model — this meaningfully raises success rates on a
  complex Tally schema.
- **Greeting short-circuit.** Pure small talk never touches the LLM or DB,
  saving a round trip and avoiding nonsense SQL for "hi"/"thanks".
- **Charts disabled.** `NoChartVannaFlaskApp` forces chart generation off to
  keep answers as raw tabular data.
- **RAG over a curated example set.** The ~45+ hand-written Q→SQL pairs in
  `train_model.py` are the biggest lever on accuracy for this domain.

---

## 13. Known Discrepancies & Gotchas

- **README vs code mismatch.** `README.md` refers to a `vanna_pucho.py` module
  and a hosted "Pucho.ai" LLM API (`z-ai/glm-4.7`). The actual running code uses
  **`vanna_ollama.py` with a local Ollama model** (`qwen2.5-coder:7b-instruct`).
  Trust the code (`app.py` imports `VannaOllama` from `vanna_ollama`).
- **ChromaDB gRPC DLL block (Windows).** On the locked-down machine, importing
  `chromadb` can fail with `ImportError: DLL load failed while importing cygrpc`.
  The fix (per README) wraps the `OTLPSpanExporter` import in `site-packages` in
  a `try/except`. This edit is lost if ChromaDB is reinstalled — re-apply if so.
- **`pip` blocked.** Use `python -m pip`; the standalone `pip.exe` is blocked by
  Application Control policy.
- **Reset requires the app to be stopped.** `reset_training_data.py` cannot
  delete `chroma.sqlite3` while `app.py` holds it open.
- **Schema file is reference-only.** `skima.sql` is not guaranteed to run in
  order; it documents structure for context.
