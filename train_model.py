"""
Script to train Vanna AI with database schema, SQL examples, and Q&A pairs
"""

from vanna_pucho import VannaPucho
from config import Config
from db_connector import PostgresConnector
import os


def train_model():
    print("=== Training Vanna AI Model ===")

    # 1. Initialize Vanna
    print("\n1. Initializing Vanna...")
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

    # 2. Extract Schema from Database
    print("\n2. Connecting to Supabase to extract schema...")
    db = PostgresConnector(Config.SUPABASE_CONNECTION_STRING)
    if not db.connect():
        print("❌ Failed to connect to database. Aborting training.")
        return

    ddl_statements = db.get_all_ddl()
    db.disconnect()

    # 3. Train with Schema DDL
    print(f"\n3. Training model with {len(ddl_statements)} tables...")
    for i, ddl in enumerate(ddl_statements):
        try:
            vn.train(ddl=ddl)
            print(f"  ✓ Trained on table {i + 1}/{len(ddl_statements)}")
        except Exception as e:
            print(f"  ❌ Error training on DDL: {e}")

    # 4. Train with Manual Constraints (if file exists)
    if os.path.exists("schema_constraints.sql"):
        print("\n4. Training model with supplemental constraints...")
        with open("schema_constraints.sql", "r") as f:
            constraints = f.read()
        vn.train(ddl=constraints)
        print("  ✓ Trained on schema constraints")

    # ========================================================================
    # 5. TRAIN WITH CUSTOM SQL EXAMPLES
    # ========================================================================
    # Add your SQL query examples here. Each example helps Vanna learn patterns.
    # Format: vn.train(question="Your question", sql="Your SQL query")

    print("\n5. Training with custom SQL examples...")

    sql_examples = [
        {
            "question": "What percentage of our sales were cash sales versus credit sales?",
            "sql": "SELECT\n COALESCE(ROUND((SUM(CASE WHEN tv.party_name = 'Cash' THEN ta.amount ELSE 0 END) * 100.0) / NULLIF(SUM(CASE WHEN tv.party_name = 'Cash' THEN ta.amount ELSE 0 END) + SUM(CASE WHEN tv.party_name <> 'Cash' THEN ta.amount ELSE 0 END), 0), 2), 0.0) AS cash_sales_percentage,\n COALESCE(ROUND((SUM(CASE WHEN tv.party_name <> 'Cash' THEN ta.amount ELSE 0 END) * 100.0) / NULLIF(SUM(CASE WHEN tv.party_name = 'Cash' THEN ta.amount ELSE 0 END) + SUM(CASE WHEN tv.party_name <> 'Cash' THEN ta.amount ELSE 0 END), 0), 2), 0.0) AS credit_sales_percentage\nFROM trn_voucher AS tv\nJOIN trn_accounting AS ta ON tv.guid = ta.guid\nWHERE\n tv.voucher_type = 'Sales' -- Assuming 'Sales' is the voucher type name for sales transactions\n AND ta.amount > 0;",
        },
        {
            "question": "Party wise Products wise Sale report",
            "sql": "SELECT\n ml.name AS party_name,\n msi.name AS product_name,\n tv.voucher_type,\n SUM(ti.quantity) AS total_quantity,\n SUM(ti.amount) AS total_amount\nFROM trn_voucher AS tv\nJOIN trn_inventory AS ti\n ON tv.guid = ti.guid\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nJOIN mst_ledger AS ml\n ON tv._party_name = ml.guid\nWHERE\n tv.voucher_type IN ('Sales', 'Purchase')\nGROUP BY\n ml.name,\n msi.name,\n tv.voucher_type\nORDER BY\n ml.name,\n msi.name,\n tv.voucher_type;",
        },
        {
            "question": "Product wise Party wise Purchase Report",
            "sql": "SELECT\n ml.name AS party_name,\n msi.name AS product_name,\n mvt.name AS voucher_type,\n SUM(ti.quantity) AS total_quantity,\n SUM(ti.amount) AS total_amount\nFROM trn_voucher AS tv\nJOIN trn_inventory AS ti\n ON tv.guid = ti.guid\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nJOIN mst_ledger AS ml\n ON tv._party_name = ml.guid\nJOIN mst_vouchertype AS mvt\n ON tv._voucher_type = mvt.guid\nWHERE\n mvt.name IN ('Sales', 'Purchase')\nGROUP BY\n ml.name,\n msi.name,\n mvt.name\nORDER BY\n ml.name,\n msi.name,\n mvt.name;",
        },
        {
            "question": "Purchase history of DANT KANTI DENTAL CREAM(ADVANCE)-100-GM",
            "sql": "SELECT\n tv.date,\n tv.voucher_number,\n ti.quantity,\n ti.rate,\n ti.amount,\n ti.godown\nFROM trn_voucher AS tv\nJOIN trn_inventory AS ti\n ON tv.guid = ti.guid\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nWHERE\n msi.name = 'DANT KANTI DENTAL CREAM(ADVANCE)-100-GM' AND ti.quantity > 0 AND tv.voucher_type IN ('Purchase', 'Debit Note');",
        },
        {
            "question": "What are the total receivables and payables?",
            "sql": "SELECT\n SUM(CASE WHEN ml.closing_balance < 0 THEN ABS(ml.closing_balance) ELSE 0 END) AS total_receivables,\n SUM(CASE WHEN mg.name = 'Current Liabilities' AND ml.closing_balance > 0 THEN ml.closing_balance ELSE 0 END) AS total_payables\nFROM mst_ledger AS ml\nLEFT JOIN mst_group AS mg\n ON ml._parent = mg.guid;",
        },
        {
            "question": "What is the current fund position (cash & bank)?",
            "sql": "SELECT\n SUM(ml.closing_balance) AS current_fund_position\nFROM\n mst_ledger AS ml\nWHERE\n ml.parent IN ('Cash-in-Hand', 'Bank Accounts', 'Bank OD A/c', 'Bank Current A/c', 'Bank Savings A/c');",
        },
        {
            "question": "Which items are slow-moving or obsolete?",
            "sql": "SELECT\n T1.name\nFROM mst_stock_item AS T1\nWHERE\n T1.guid NOT IN (\n SELECT DISTINCT\n T2._item\n FROM trn_inventory AS T2\n JOIN trn_voucher AS T3\n ON T2.guid = T3.guid\n WHERE\n T3.date >= CURRENT_DATE - INTERVAL '180 days'\n );",
        },
        {
            "question": "What are the batch-wise and godown-wise stock summaries?",
            "sql": "WITH StockMovements AS (\n SELECT\n oba.name AS batch_name,\n COALESCE(oba._godown, '') AS godown_guid,\n oba.item AS item_name,\n oba.opening_balance AS quantity_change,\n oba.opening_value AS value_change\n FROM\n mst_opening_batch_allocation oba\n\n UNION ALL\n\n SELECT\n tb.name AS batch_name,\n COALESCE(tb._godown, '') AS godown_guid,\n tb.item AS item_name,\n tb.quantity AS quantity_change,\n tb.amount AS value_change\n FROM\n trn_batch tb\n)\nSELECT\n sm.batch_name,\n COALESCE(mg.name, 'Unspecified Godown') AS godown_name,\n sm.item_name,\n SUM(sm.quantity_change) AS total_stock_quantity,\n SUM(sm.value_change) AS total_stock_value\nFROM\n StockMovements sm\nLEFT JOIN\n mst_godown mg ON sm.godown_guid = mg.guid\nGROUP BY\n sm.batch_name,\n COALESCE(mg.name, 'Unspecified Godown'),\n sm.item_name\nORDER BY\n sm.batch_name,\n COALESCE(mg.name, 'Unspecified Godown'),\n sm.item_name;",
        },
        {
            "question": "What are the region-wise and product-wise sales trends?",
            "sql": "SELECT\n tv.date,\n tv.place_of_supply AS region,\n msi.name AS product_name,\n SUM(ABS(ti.quantity)) AS total_sales_quantity,\n SUM(ABS(ti.amount)) AS total_sales_amount\nFROM trn_voucher AS tv\nJOIN trn_inventory AS ti\n ON tv.guid = ti.guid\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nWHERE\n ti.quantity < 0 -- Outward movement indicates sales\nGROUP BY\n tv.date,\n tv.place_of_supply,\n msi.name\nORDER BY\n tv.date,\n tv.place_of_supply,\n msi.name;",
        },
        {
            "question": "What are the non-operating incomes and their sources?",
            "sql": "SELECT\n ml.name AS income_ledger_name,\n tv.party_name AS party_source,\n SUM(ta.amount) AS total_amount_received\nFROM trn_accounting AS ta\nJOIN mst_ledger AS ml\n ON ta._ledger = ml.guid\nJOIN mst_group AS mg\n ON ml._parent = mg.guid\nLEFT JOIN trn_voucher AS tv\n ON ta.guid = tv.guid\nWHERE\n mg.primary_group = 'Indirect Incomes' AND ta.amount > 0\nGROUP BY\n ml.name,\n tv.party_name\nORDER BY\n income_ledger_name,\n total_amount_received DESC;",
        },
        {
            "question": "What are the compressed air/diesel/steam usage summaries?",
            "sql": "WITH LedgerUsage AS (\n SELECT\n 'Financial Expense' AS usage_type,\n ml.name AS item_name,\n DATE_TRUNC('month', tv.date)::date AS usage_month,\n NULL::numeric(15,4) AS quantity,\n ABS(ta.amount) AS value_in_base_currency\n FROM\n trn_accounting ta\n JOIN\n mst_ledger ml ON ta._ledger = ml.guid\n JOIN\n trn_voucher tv ON ta.guid = tv.guid\n WHERE\n ml.name ILIKE '%Compressed Air%' OR\n ml.name ILIKE '%Diesel%' OR\n ml.name ILIKE '%Steam%'\n),\nInventoryUsage AS (\n SELECT\n 'Inventory Consumption' AS usage_type,\n msi.name AS item_name,\n DATE_TRUNC('month', tv.date)::date AS usage_month,\n ABS(ti.quantity) AS quantity,\n ABS(ti.amount) AS value_in_base_currency\n FROM\n trn_inventory ti\n JOIN\n mst_stock_item msi ON ti._item = msi.guid\n JOIN\n trn_voucher tv ON ti.guid = tv.guid\n WHERE\n msi.name ILIKE '%Compressed Air%' OR\n msi.name ILIKE '%Diesel%' OR\n msi.name ILIKE '%Steam%'\n)\nSELECT\n usage_type,\n item_name,\n usage_month,\n SUM(quantity) AS total_quantity_used,\n SUM(value_in_base_currency) AS total_value_of_usage\nFROM\n (\n SELECT * FROM LedgerUsage\n UNION ALL\n SELECT * FROM InventoryUsage\n ) AS AllUsage\nGROUP BY\n usage_type,\n item_name,\n usage_month\nORDER BY\n usage_month,\n item_name,\n usage_type;",
        },
        {
            "question": "What is the current account balance with each customer/supplier?",
            "sql": "SELECT\n name AS customer_supplier_name,\n closing_balance AS current_balance\nFROM\n mst_ledger\nWHERE\n parent IN ('Sundry Debtors', 'Sundry Creditors')\nORDER BY\n name;",
        },
        {
            "question": "What is the opening and closing balance of bank and cash accounts?",
            "sql": "SELECT\n name AS account_name,\n opening_balance,\n closing_balance\nFROM mst_ledger\nWHERE\n (\n bank_account_number IS NOT NULL\n AND bank_account_number != ''\n )\n OR (\n name ILIKE '%cash%'\n AND (\n bank_account_number IS NULL\n OR bank_account_number = ''\n )\n )\nORDER BY\n name;",
        },
        {
            "question": "What are the journal entries for non-cash expenses (e.g., depreciation, provisions)?",
            "sql": "SELECT\n tv.date AS voucher_date,\n tv.voucher_number,\n ta.ledger AS expense_ledger,\n ta.amount AS debit_amount\nFROM trn_voucher AS tv\nJOIN trn_accounting AS ta\n ON tv.guid = ta.guid\nWHERE\n tv.voucher_type = 'Journal' AND ta.amount < 0;",
        },
        {
            "question": "Are there any stock discrepancies or negative stock reports?",
            "sql": "SELECT\n name,\n closing_balance\nFROM mst_stock_item\nWHERE\n closing_balance < 0;",
        },
        {
            "question": "What are the stock transfers between godowns?",
            "sql": "WITH InventoryMovements AS (\n SELECT\n ti.guid,\n ti._item,\n ti.quantity,\n ti.godown\n FROM\n trn_inventory AS ti\n WHERE\n ti.godown IS NOT NULL AND ti.godown != ''\n),\nTransferCandidates AS (\n SELECT\n im1.guid,\n im1._item,\n im1.godown AS source_godown,\n im2.godown AS destination_godown,\n ABS(im1.quantity) AS transfer_quantity\n FROM\n InventoryMovements im1\n JOIN\n InventoryMovements im2\n ON im1.guid = im2.guid\n AND im1._item = im2._item\n WHERE\n im1.godown != im2.godown\n AND im1.quantity < 0 -- Outward movement from source godown\n AND im2.quantity > 0 -- Inward movement to destination godown\n AND ABS(im1.quantity) = im2.quantity -- Ensure the same quantity is transferred\n)\nSELECT\n tv.date,\n tv.voucher_number,\n msi.name AS item_name,\n tc.transfer_quantity,\n tc.source_godown,\n tc.destination_godown\nFROM\n TransferCandidates AS tc\nJOIN\n trn_voucher AS tv\n ON tc.guid = tv.guid\nJOIN\n mst_stock_item AS msi\n ON tc._item = msi.guid\nORDER BY\n tv.date,\n tv.voucher_number,\n item_name;",
        },
        {
            "question": "What are the daily, weekly, and monthly sales summaries in the year 2019?",
            "sql": "SELECT TO_CHAR(DATE_TRUNC('week', tv.date), 'DD Mon') || ' to ' || TO_CHAR(DATE_TRUNC('week', tv.date) + INTERVAL '6 days', 'DD Mon') AS week_range,COUNT(DISTINCT tv.guid) AS weekly_sales_count,SUM(ta.amount) AS weekly_sales_amount FROM trn_voucher tv JOIN trn_accounting ta ON tv.guid = ta.guid JOIN mst_ledger ml ON ta.ledger = ml.name JOIN mst_group mg ON ml.parent = mg.name WHERE tv.is_order_voucher = 0 AND tv.is_inventory_voucher = 0 AND (LOWER(tv.voucher_type) LIKE '%sales%' OR LOWER(tv.voucher_type) LIKE '%services%') AND mg.name LIKE '%Sales%' AND ta.amount > 0 AND tv.date BETWEEN '2019-04-01' AND '2020-03-31' GROUP BY week_range ORDER BY MIN(tv.date);",
        },
        {
            "question": "What are the sales returns recorded in 2020/07 ?",
            "sql": "SELECT\n SUM(ti.quantity) AS total_quantity,\n SUM(ti.amount) AS total_value\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv\n ON ti.guid = tv.guid\nWHERE\n ti.quantity > 0\n AND tv.date >= '2020-07-01'\n AND tv.date <= '2020-07-31';",
        },
        {
            "question": "How much outstanding is pending from each customer?",
            "sql": "SELECT\n ml.name AS customer_name,\n ABS(ml.closing_balance) AS outstanding_amount\nFROM mst_ledger AS ml\nJOIN mst_group AS mg\n ON ml._parent = mg.guid\nWHERE\n mg.name = 'Sundry Debtors' AND ml.closing_balance < 0;",
        },
        {
            "question": "What is the slow-moving item report?",
            "sql": "SELECT\n msi.name AS item_name,\n COALESCE(SUM(CASE\n WHEN tv.date >= (CURRENT_DATE - INTERVAL '6 months') AND ti.quantity < 0 THEN ABS(ti.quantity)\n ELSE 0\n END), 0) AS total_outward_quantity_last_6_months\nFROM\n mst_stock_item AS msi\nLEFT JOIN\n trn_inventory AS ti ON msi.guid = ti._item\nLEFT JOIN\n trn_voucher AS tv ON ti.guid = tv.guid\nGROUP BY\n msi.name\nORDER BY\n total_outward_quantity_last_6_months ASC;",
        },
        {
            "question": "Which suppliers are frequently used and at what terms?",
            "sql": "SELECT\n ml.name AS supplier_name,\n COUNT(tv.guid) AS number_of_transactions,\n ml.bill_credit_period AS default_ledger_credit_period,\n STRING_AGG(DISTINCT tb.bill_credit_period::text, ', ' ORDER BY tb.bill_credit_period::text) AS transaction_credit_periods_observed\nFROM\n trn_voucher tv\nJOIN\n mst_ledger ml ON tv._party_name = ml.guid\nLEFT JOIN\n trn_bill tb ON tv.guid = tb.guid AND tv._party_name = tb._ledger\nWHERE\n tv.voucher_type LIKE '%Purchase%' OR (tv.voucher_type LIKE '%Order%' AND tv.is_order_voucher = 1)\nGROUP BY\n ml.guid, ml.name, ml.bill_credit_period\nORDER BY\n number_of_transactions DESC;",
        },
        {
            "question": "Which suppliers gave the lowest rates historically?",
            "sql": "SELECT\n tv.party_name AS supplier_name,\n ti.item AS item_name,\n MIN(ti.rate) AS lowest_historical_rate\nFROM trn_voucher AS tv\nJOIN trn_inventory AS ti\n ON tv.guid = ti.guid\nWHERE\n tv.voucher_type = 'Purchase Order'\nGROUP BY\n tv.party_name,\n ti.item\nORDER BY\n lowest_historical_rate ASC;",
        },
        {
            "question": "What is the current financial position (Balance Sheet snapshot)?",
            "sql": "SELECT\n mg.primary_group,\n SUM(ml.closing_balance) AS total_closing_balance\nFROM mst_ledger AS ml\nJOIN mst_group AS mg\n ON ml._parent = mg.guid\nWHERE\n mg.is_revenue = 0\nGROUP BY\n mg.primary_group;",
        },
        {
            "question": "What is the trial balance for this financial year 2020?",
            "sql": 'WITH FinancialYearDates AS (\n SELECT\n value :: DATE AS period_from\n FROM config\n WHERE\n name = \'Period From\'\n), FinancialYearEndDates AS (\n SELECT\n value :: DATE AS period_to\n FROM config\n WHERE\n name = \'Period To\'\n)\nSELECT\n ml.name AS "Ledger Name",\n CASE\n WHEN (\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n ) <= 0\n THEN -(\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n )\n ELSE 0\n END AS "Debit",\n CASE\n WHEN (\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n ) > 0\n THEN (\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n )\n ELSE 0\n END AS "Credit"\nFROM mst_ledger AS ml\nLEFT JOIN trn_accounting AS ta\n ON ml.guid = ta._ledger\nLEFT JOIN trn_voucher AS tv\n ON ta.guid = tv.guid\nLEFT JOIN FinancialYearDates AS fyd\n ON TRUE\nLEFT JOIN FinancialYearEndDates AS fyed\n ON TRUE\nWHERE\n tv.date IS NULL OR (\n tv.date >= fyd.period_from AND tv.date <= fyed.period_to\n )\nGROUP BY\n ml.guid,\n ml.name,\n ml.opening_balance\nORDER BY\n ml.name;',
        },
        {
            "question": "What is the list of interest accrued from late payments?",
            "sql": "SELECT\n tv.date,\n ml.name AS interest_ledger_name,\n tv.party_name,\n ta.amount AS accrued_interest_amount\nFROM trn_accounting AS ta\nJOIN trn_voucher AS tv\n ON ta.guid = tv.guid\nJOIN mst_ledger AS ml\n ON ta._ledger = ml.guid\nWHERE\n (\n ml.name ILIKE '%Interest%' OR ml.name ILIKE '%Finance Charge%'\n ) -- Identify ledgers related to interest or finance charges\n AND ml.is_revenue = 1 -- Ensure the ledger is classified as a revenue account\n AND ta.amount > 0;",
        },
        {
            "question": "What is the total purchase value in 2019/05?",
            "sql": "SELECT\n SUM(-ti.amount)\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv\n ON ti.guid = tv.guid\nWHERE\n tv.voucher_type = 'Purchase' AND tv.date BETWEEN '2019-05-01' AND '2019-05-31';",
        },
        {
            "question": "What is the supplier-wise outstanding payment?",
            "sql": "SELECT\n ml.name AS supplier_name,\n ABS(ml.closing_balance) AS outstanding_payment_amount\nFROM mst_ledger AS ml\nJOIN mst_group AS mg\n ON ml._parent = mg.guid\nWHERE\n mg.primary_group = 'Sundry Creditors' AND ml.closing_balance < 0\nORDER BY\n supplier_name;",
        },
        {
            "question": "What is the statutory deduction (PF, ESI, PT) payable?",
            "sql": "SELECT\n SUM(ml.closing_balance) AS total_statutory_deductions_payable\nFROM\n mst_ledger AS ml\nWHERE\n ml.name ILIKE '%PF%'\n OR ml.name ILIKE '%ESI%'\n OR ml.name ILIKE '%Professional Tax%';",
        },
        {
            "question": "What is the average cost per item or batch?",
            "sql": "SELECT\n msi.name AS item_name,\n SUM(ABS(ti.amount)) AS total_value_of_inward_movements,\n SUM(ti.quantity) AS total_inward_quantity,\n CASE\n WHEN SUM(ti.quantity) = 0 THEN 0.0\n ELSE SUM(ABS(ti.amount)) / SUM(ti.quantity)\n END AS weighted_average_cost_per_unit\nFROM\n trn_inventory AS ti\nJOIN\n mst_stock_item AS msi ON ti._item = msi.guid\nWHERE\n ti.quantity > 0\nGROUP BY\n msi.name\nORDER BY\n msi.name;",
        },
        {
            "question": "What are the AMC contract costs and service visits recorded?",
            "sql": "SELECT\n tv.date,\n tv.voucher_number,\n ta.ledger AS amc_charge_ledger,\n ABS(ta.amount) AS amc_cost_amount,\n tc.costcentre AS associated_cost_centre\nFROM trn_voucher AS tv\nJOIN trn_accounting AS ta\n ON tv.guid = ta.guid\nLEFT JOIN trn_cost_centre AS tc\n ON tv.guid = tc.guid\n AND ta.ledger = tc.ledger -- Ensure the cost centre allocation is for the same ledger as the AMC charge\nWHERE\n ta.ledger = 'AMC Charges'\nORDER BY\n tv.date,\n tv.voucher_number;",
        },
        {
            "question": "What’s our total GST liability accumulated so far this year?",
            "sql": "SELECT SUM(CASE WHEN ml.name ILIKE '%output%' THEN ta.amount ELSE 0 END) AS total_liability, SUM(CASE WHEN ml.name ILIKE '%input%' THEN ABS(ta.amount) ELSE 0 END) AS total_itc, SUM(CASE WHEN ml.name ILIKE '%output%' THEN ta.amount ELSE 0 END) - SUM(CASE WHEN ml.name ILIKE '%input%' THEN ABS(ta.amount) ELSE 0 END) AS gst_liability FROM trn_accounting ta JOIN mst_ledger ml ON ta.ledger = ml.name JOIN trn_voucher tv ON ta.guid = tv.guid WHERE tv.date BETWEEN '2025-01-01' AND '2025-07-19' AND (ml.name ILIKE '%output%' OR ml.name ILIKE '%input%');",
        },
        {
            "question": "Monthly inventory turnover report",
            "sql": "SELECT\n EXTRACT(YEAR FROM tv.date) AS year,\n EXTRACT(MONTH FROM tv.date) AS month,\n msi.name AS item_name,\n SUM(CASE WHEN ti.quantity > 0 THEN ti.quantity ELSE 0 END) AS monthly_inflow_quantity,\n SUM(CASE WHEN ti.quantity > 0 THEN ti.amount ELSE 0 END) AS monthly_inflow_value,\n SUM(CASE WHEN ti.quantity < 0 THEN ti.quantity ELSE 0 END) AS monthly_outflow_quantity,\n SUM(CASE WHEN ti.quantity < 0 THEN ti.amount ELSE 0 END) AS monthly_outflow_value\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv\n ON ti.guid = tv.guid\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nWHERE\n tv.is_inventory_voucher = 1\nGROUP BY\n year,\n month,\n msi.name\nORDER BY\n year,\n month,\n msi.name;",
        },
        {
            "question": "Give me the account statement for the Cash ledger from 1st April 2020 to 31st March 2021 showing voucher date, voucher number, voucher type, related ledgers, debit, credit, and narration, considering only accounting vouchers and excluding order and inventory vouchers.",
            "sql": "WITH p AS (SELECT 'Cash'::varchar AS ledger, DATE '2020-04-01' AS f, DATE '2021-03-31' AS t), l AS (SELECT v.guid,v.date,v.voucher_number,v.voucher_type,v.narration,CASE WHEN a.amount<0 THEN -a.amount ELSE 0 END debit,CASE WHEN a.amount>0 THEN a.amount ELSE 0 END credit FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid JOIN p ON a.ledger=p.ledger WHERE v.is_accounting_voucher=1 AND v.date BETWEEN p.f AND p.t), e AS (SELECT v.guid,STRING_AGG(a.ledger,', ') ledgers FROM trn_voucher v JOIN trn_accounting a ON a.guid=v.guid JOIN p ON a.ledger<>p.ledger WHERE v.guid IN (SELECT guid FROM l) AND v.is_order_voucher=0 AND v.is_inventory_voucher=0 GROUP BY v.guid) SELECT l.date,l.voucher_number,l.voucher_type,e.ledgers,l.debit,l.credit,l.narration FROM l JOIN e ON e.guid=l.guid ORDER BY l.date;",
        },
        {
            "question": "Show a combined report of opening balances and accounting voucher transactions, including date, voucher type, voucher number, ledger name, amount, party name, primary group, and voucher category, excluding order and inventory vouchers.",
            "sql": "SELECT DATE '2000-01-01' AS date,'Opening Balance' AS voucher_type,'' AS voucher_number,l.name AS ledger,l.opening_balance AS amount,'' AS party_name,g.primary_group AS primary_group,'Opening Balance' AS voucher_category FROM mst_ledger l INNER JOIN mst_group g ON l.parent=g.name WHERE l.opening_balance<>0 UNION ALL SELECT v.date,v.voucher_type,v.voucher_number,a.ledger,a.amount,v.party_name,g.primary_group,t.parent AS voucher_category FROM trn_accounting a INNER JOIN trn_voucher v ON a.guid=v.guid INNER JOIN mst_vouchertype t ON v.voucher_type=t.name INNER JOIN mst_ledger l ON a.ledger=l.name INNER JOIN mst_group g ON l.parent=g.name WHERE v.is_order_voucher=0 AND v.is_inventory_voucher=0;",
        },
        {
            "question": "Show the outstanding bills report with bill date, reference number, party name, pending amount, due date, and overdue days, considering opening bills and voucher bills, and showing only pending outstanding amounts ordered by highest overdue days.",
            "sql": "WITH bill_combined AS (SELECT bill_date AS date,ledger,name,opening_balance AS amount,'New Ref' AS billtype,bill_credit_period FROM mst_opening_bill_allocation UNION ALL SELECT v.date,b.ledger,b.name,b.amount,b.billtype,b.bill_credit_period FROM trn_bill b JOIN trn_voucher v ON v.guid=b.guid), tbl_newref AS (SELECT * FROM bill_combined WHERE billtype IN ('New Ref','Advance')), tbl_agstref AS (SELECT * FROM bill_combined WHERE billtype IN ('Agst Ref')), tbl_outstanding AS (SELECT nr.ledger,nr.name,COALESCE(MAX(nr.amount),0) AS billed_amount,COALESCE(SUM(ar.amount),0) AS adjusted_amount,(COALESCE(MAX(nr.amount),0)+COALESCE(SUM(ar.amount),0)) AS outstanding_amount,(CURRENT_DATE - MAX(nr.date))::INTEGER - MAX(nr.bill_credit_period) AS overdue_days,MAX(nr.date) + (MAX(nr.bill_credit_period) || ' days')::INTERVAL AS overdue_date,(CURRENT_DATE - MAX(nr.date))::INTEGER AS oustanding_days,MAX(nr.date) AS bill_date,MAX(nr.bill_credit_period) AS bill_credit_period FROM tbl_newref nr LEFT JOIN tbl_agstref ar ON nr.ledger=ar.ledger AND nr.name=ar.name GROUP BY nr.ledger,nr.name) SELECT bill_date AS date,name AS ref_number,ledger AS party_name,outstanding_amount AS pending_amount,overdue_date AS due_on,overdue_days AS overdue_by_days FROM tbl_outstanding WHERE outstanding_amount>0 ORDER BY overdue_days DESC;",
        },
        {
            "question": "Show the outstanding advance bills report where excess payments exist, including bill date, reference number, party name, pending advance amount, due date, and overdue days, considering opening bills and voucher bills, and listing only negative outstanding amounts ordered by highest overdue days.",
            "sql": "WITH bill_combined AS (SELECT bill_date AS date,ledger,name,opening_balance AS amount,'New Ref' AS billtype,bill_credit_period FROM mst_opening_bill_allocation UNION ALL SELECT v.date,b.ledger,b.name,b.amount,b.billtype,b.bill_credit_period FROM trn_bill b JOIN trn_voucher v ON v.guid=b.guid), tbl_newref AS (SELECT * FROM bill_combined WHERE billtype IN ('New Ref','Advance')), tbl_agstref AS (SELECT * FROM bill_combined WHERE billtype IN ('Agst Ref')), tbl_outstanding AS (SELECT nr.ledger,nr.name,COALESCE(MAX(nr.amount),0) AS billed_amount,COALESCE(SUM(ar.amount),0) AS adjusted_amount,(COALESCE(MAX(nr.amount),0)+COALESCE(SUM(ar.amount),0)) AS outstanding_amount,(CURRENT_DATE - MAX(nr.date))::INTEGER - MAX(nr.bill_credit_period) AS overdue_days,MAX(nr.date) + (MAX(nr.bill_credit_period) || ' days')::INTERVAL AS overdue_date,(CURRENT_DATE - MAX(nr.date))::INTEGER AS oustanding_days,MAX(nr.date) AS bill_date,MAX(nr.bill_credit_period) AS bill_credit_period FROM tbl_newref nr LEFT JOIN tbl_agstref ar ON nr.ledger=ar.ledger AND nr.name=ar.name GROUP BY nr.ledger,nr.name) SELECT bill_date AS date,name AS ref_number,ledger AS party_name,-outstanding_amount AS pending_amount,overdue_date AS due_on,overdue_days AS overdue_by_days FROM tbl_outstanding WHERE outstanding_amount<0 ORDER BY overdue_days DESC;",
        },
        {
            "question": "Show a daily receipt and payment report for cash-in-hand accounts between 1st April 2020 and 31st March 2021, including contra vouchers, displaying receipt and payment amounts for each date even if there are no transactions.",
            "sql": "WITH tbl_date_list AS (SELECT generate_series(DATE '2020-04-01', DATE '2021-03-31', INTERVAL '1 day')::date AS value), tbl_cash_movement AS (SELECT v.date,SUM(CASE WHEN a.amount<0 THEN -a.amount ELSE 0 END) AS receipt,SUM(CASE WHEN a.amount>0 THEN a.amount ELSE 0 END) AS payment FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid JOIN mst_ledger l ON l.name=a.ledger JOIN mst_group g ON g.name=l.parent JOIN mst_vouchertype t ON t.name=v.voucher_type WHERE g.primary_group='cash-in-hand' AND t.parent IN ('receipt','payment','contra') GROUP BY v.date) SELECT d.value AS date,COALESCE(c.receipt,0) AS receipt,COALESCE(c.payment,0) AS payment FROM tbl_date_list d LEFT JOIN tbl_cash_movement c ON d.value=c.date ORDER BY d.value;",
        },
        {
            "question": "Show the group hierarchy by traversing from the given child group 'Loans & Advances (Asset)' up to its parent groups.",
            "sql": "WITH RECURSIVE cte AS (SELECT name,parent FROM mst_group WHERE name='Loans & Advances (Asset)' UNION ALL SELECT e.name,e.parent FROM mst_group e INNER JOIN cte ON cte.parent=e.name) SELECT * FROM cte;",
        },
        {
            "question": "Show the group hierarchy by traversing from the parent group 'Loans & Advances (Asset)' down to all its child groups.",
            "sql": "WITH RECURSIVE cte AS (SELECT name,parent FROM mst_group WHERE name='Loans & Advances (Asset)' UNION ALL SELECT e.name,e.parent FROM mst_group e INNER JOIN cte ON cte.name=e.parent) SELECT * FROM cte;",
        },
        {
            "question": "Calculate balances of all income and expenditure type ledgers, including opening stock and closing stock, showing primary group, ledger name, nature (income or expense), whether it affects gross profit, and the final balance, excluding order and inventory vouchers and stock-affecting voucher types.",
            "sql": "WITH tbl_opening_stock AS (SELECT 'Opening Stock' AS \"group\",'Opening Stock' AS ledger,'expense' AS nature,'Y' AS affects_gross_profit,SUM(opening_balance) AS balance FROM mst_ledger l JOIN mst_group g ON g.name=l.parent WHERE g.primary_group='Stock-in-hand'), tbl_closing_stock AS (SELECT 'Closing Stock' AS \"group\",'Closing Stock' AS ledger,'income' AS nature,'Y' AS affects_gross_profit,-SUM(t.stock_value) AS balance FROM (SELECT ledger,stock_value,ROW_NUMBER() OVER (PARTITION BY ledger ORDER BY stock_date DESC) ctr FROM trn_closingstock_ledger) t WHERE t.ctr=1), tbl_group_balance AS (SELECT g.primary_group AS \"group\",l.name AS ledger,CASE WHEN MAX(g.is_deemedpositive)=1 THEN 'expense' ELSE 'income' END AS nature,CASE WHEN MAX(g.affects_gross_profit)=1 THEN 'Y' ELSE 'N' END AS affects_gross_profit,SUM(a.amount) AS balance FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid JOIN mst_vouchertype t ON v.voucher_type=t.name JOIN mst_ledger l ON a.ledger=l.name JOIN mst_group g ON g.name=l.parent WHERE g.is_revenue=1 AND v.is_order_voucher=0 AND v.is_inventory_voucher=0 AND t.affects_stock=0 GROUP BY g.primary_group,l.name) SELECT * FROM tbl_group_balance UNION ALL SELECT * FROM tbl_opening_stock UNION ALL SELECT * FROM tbl_closing_stock;",
        },
        {
            "question": "Show a daily purchase amount report between 1st April 2020 and 31st March 2021, listing each date with the total purchase amount, including dates with no transactions.",
            "sql": "WITH tbl_date_list AS (SELECT generate_series(DATE '2020-04-01', DATE '2021-03-31', INTERVAL '1 day')::date AS value), tbl_daily_sales AS (SELECT v.date,SUM(a.amount) AS amount FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid JOIN mst_ledger l ON l.name=a.ledger JOIN mst_group g ON g.name=l.parent WHERE g.primary_group='Purchase Accounts' AND v.is_order_voucher=0 AND v.is_inventory_voucher=0 AND v.date BETWEEN DATE '2020-04-01' AND DATE '2021-03-31' GROUP BY v.date) SELECT d.value AS date,COALESCE(-c.amount,0) AS amount FROM tbl_date_list d LEFT JOIN tbl_daily_sales c ON d.value=c.date ORDER BY d.value;",
        },
        {
            "question": "Show a month-wise purchase summary between 1st April 2020 and 31st March 2021, displaying year, month, and total purchase amount, including months with no transactions.",
            "sql": "WITH tbl_date_list AS (SELECT generate_series(DATE '2020-04-01', DATE '2021-03-31', INTERVAL '1 day')::date AS value), tbl_year_month_list AS (SELECT EXTRACT(YEAR FROM value)::int AS year,EXTRACT(MONTH FROM value)::int AS month FROM tbl_date_list GROUP BY EXTRACT(YEAR FROM value),EXTRACT(MONTH FROM value)), tbl_daily_sales AS (SELECT EXTRACT(YEAR FROM v.date)::int AS year,EXTRACT(MONTH FROM v.date)::int AS month,SUM(a.amount) AS amount FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid JOIN mst_ledger l ON l.name=a.ledger JOIN mst_group g ON g.name=l.parent WHERE g.primary_group='Purchase Accounts' AND v.is_order_voucher=0 AND v.is_inventory_voucher=0 AND v.date BETWEEN DATE '2020-04-01' AND DATE '2021-03-31' GROUP BY EXTRACT(YEAR FROM v.date),EXTRACT(MONTH FROM v.date)) SELECT l.year,l.month,COALESCE(-s.amount,0) AS amount FROM tbl_year_month_list l LEFT JOIN tbl_daily_sales s ON l.year=s.year AND l.month=s.month ORDER BY l.year,l.month;",
        },
        {
            "question": "Show the purchase register with voucher date, voucher number, voucher type, party name, GST number, ledger, and purchase amount, considering only purchase vouchers and excluding party ledger entries, ordered by date and voucher.",
            "sql": "SELECT v.date,v.voucher_number,v.voucher_type,v.party_name,z.gstn,a.ledger,-a.amount AS amount FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid JOIN mst_vouchertype t ON v.voucher_type=t.name JOIN mst_ledger l ON a.ledger=l.name JOIN mst_ledger z ON v.party_name=z.name WHERE t.parent IN ('Purchase') AND a.ledger<>v.party_name ORDER BY v.date,v.guid,a.amount;",
        },
        {
            "question": "Show a daily sales amount report between 1st April 2020 and 31st March 2021, listing each date with the total sales amount, including dates with no transactions.",
            "sql": "WITH tbl_date_list AS (SELECT generate_series(DATE '2020-04-01', DATE '2021-03-31', INTERVAL '1 day')::date AS value), tbl_daily_sales AS (SELECT v.date,SUM(a.amount) AS amount FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid JOIN mst_ledger l ON l.name=a.ledger JOIN mst_group g ON g.name=l.parent WHERE g.primary_group='Sales Accounts' AND v.date BETWEEN DATE '2020-04-01' AND DATE '2021-03-31' GROUP BY v.date) SELECT d.value AS date,COALESCE(c.amount,0) AS amount FROM tbl_date_list d LEFT JOIN tbl_daily_sales c ON d.value=c.date ORDER BY d.value;",
        },
        {
            "question": "Show a month-wise sales summary between 1st April 2020 and 31st March 2021, displaying year, month, and total sales amount, including months with no sales.",
            "sql": "WITH tbl_date_list AS (SELECT generate_series(DATE '2020-04-01', DATE '2021-03-31', INTERVAL '1 day')::date AS value), tbl_year_month_list AS (SELECT EXTRACT(YEAR FROM value)::int AS year, EXTRACT(MONTH FROM value)::int AS month FROM tbl_date_list GROUP BY EXTRACT(YEAR FROM value), EXTRACT(MONTH FROM value)), tbl_daily_sales AS (SELECT EXTRACT(YEAR FROM v.date)::int AS year, EXTRACT(MONTH FROM v.date)::int AS month, SUM(a.amount) AS amount FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid JOIN mst_ledger l ON l.name=a.ledger JOIN mst_group g ON g.name=l.parent WHERE g.primary_group='Sales Accounts' AND v.date BETWEEN DATE '2020-04-01' AND DATE '2021-03-31' GROUP BY EXTRACT(YEAR FROM v.date), EXTRACT(MONTH FROM v.date)) SELECT l.year, l.month, COALESCE(s.amount,0) AS amount FROM tbl_year_month_list l LEFT JOIN tbl_daily_sales s ON l.year=s.year AND l.month=s.month ORDER BY l.year, l.month;",
        },
        {
            "question": "Show the sales register with voucher date, voucher number, voucher type, party name, GST number, ledger, and sales amount, considering only sales vouchers and excluding party ledger entries, ordered by date and voucher.",
            "sql": "SELECT v.date,v.voucher_number,v.voucher_type,v.party_name,z.gstn,a.ledger,a.amount FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid JOIN mst_vouchertype t ON v.voucher_type=t.name JOIN mst_ledger l ON a.ledger=l.name JOIN mst_ledger z ON v.party_name=z.name WHERE t.parent IN ('Sales') AND a.ledger<>v.party_name ORDER BY v.date,v.guid,a.amount DESC;",
        },
        {
            "question": "Show the stock item balance reconciliation by considering tracking numbers, receipts, deliveries, and invoices, calculating opening quantity, inward quantity, outward quantity, and closing balance for each stock item.",
            "sql": "WITH tbl_tracking_reco AS (SELECT i.item,i.tracking_number,SUM(CASE WHEN t.parent IN ('Receipt Note','Delivery Note') THEN ABS(i.quantity) ELSE 0 END) AS note,SUM(CASE WHEN t.parent NOT IN ('Receipt Note','Delivery Note') THEN ABS(i.quantity) ELSE 0 END) AS invoice FROM trn_inventory i JOIN trn_voucher v ON v.guid=i.guid JOIN mst_vouchertype t ON v.voucher_type=t.name WHERE i.tracking_number IS NOT NULL GROUP BY i.item,i.tracking_number), tbl_effects AS (SELECT i.item,SUM(CASE WHEN i.quantity>0 THEN i.quantity ELSE 0 END) AS in_qty,SUM(CASE WHEN i.quantity<0 THEN -i.quantity ELSE 0 END) AS out_qty FROM trn_inventory i JOIN trn_voucher v ON v.guid=i.guid JOIN mst_vouchertype t ON v.voucher_type=t.name LEFT JOIN tbl_tracking_reco r ON i.item=r.item AND i.tracking_number=r.tracking_number WHERE v.is_order_voucher=0 AND (i.tracking_number IS NULL OR (t.parent NOT IN ('Receipt Note','Delivery Note') AND (r.note=r.invoice)) OR (t.parent IN ('Receipt Note','Delivery Note') AND (r.note>r.invoice))) GROUP BY i.item) SELECT s.name,s.parent,s.uom,s.opening_balance AS op_qty,COALESCE(e.in_qty,0) AS in_qty,COALESCE(e.out_qty,0) AS out_qty,(s.opening_balance+COALESCE(e.in_qty,0)-COALESCE(e.out_qty,0)) AS clo_bal FROM mst_stock_item s LEFT JOIN tbl_effects e ON s.name=e.item;",
        },
        {
            "question": "Show a stock batch-wise transaction register including opening balances and inventory transactions, displaying date, voucher number, voucher type, item, quantity, amount, and godown, while ensuring duplicate tracking-number entries are considered only once.",
            "sql": "SELECT DATE '2000-01-01' AS date,'' AS voucher_number,'Opening Balance' AS voucher_type,b.item,b.opening_balance AS quantity,b.opening_value AS amount,b.godown FROM mst_opening_batch_allocation b UNION ALL SELECT t.date,t.voucher_number,t.voucher_type,t.item,t.quantity,t.amount,t.godown FROM (SELECT v.date,v.voucher_number,v.voucher_type,i.item,i.quantity,i.amount,i.godown,CASE WHEN i.tracking_number='' THEN 1 ELSE ROW_NUMBER() OVER (PARTITION BY i.tracking_number,i.item ORDER BY v.date) END AS repetition FROM trn_inventory i JOIN trn_voucher v ON v.guid=i.guid WHERE v.is_order_voucher=0) t WHERE t.repetition=1;",
        },
        {
            "question": "Show a ledger-wise trial balance between 1st April 2020 and 31st March 2021, displaying opening balance, total debit, total credit, and closing balance for each ledger, considering only non-order and non-inventory vouchers.",
            "sql": "WITH tblop AS (SELECT a.ledger AS ledger,SUM(a.amount) AS amount FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid WHERE v.is_order_voucher=0 AND v.is_inventory_voucher=0 AND v.date<DATE '2020-04-01' GROUP BY a.ledger), tblcurr AS (SELECT a.ledger AS ledger,SUM(CASE WHEN a.amount<0 THEN ABS(a.amount) ELSE 0 END) AS debit,SUM(CASE WHEN a.amount>0 THEN a.amount ELSE 0 END) AS credit FROM trn_accounting a JOIN trn_voucher v ON v.guid=a.guid WHERE v.is_order_voucher=0 AND v.is_inventory_voucher=0 AND v.date BETWEEN DATE '2020-04-01' AND DATE '2021-03-31' GROUP BY a.ledger) SELECT l.name,CASE WHEN l.is_revenue=0 THEN (l.opening_balance+COALESCE(op.amount,0)) ELSE 0 END AS opening,COALESCE(curr.debit,0) AS debit,COALESCE(curr.credit,0) AS credit,CASE WHEN l.is_revenue=0 THEN (l.opening_balance+COALESCE(op.amount,0))+COALESCE(curr.credit,0)-COALESCE(curr.debit,0) ELSE COALESCE(curr.credit,0)-COALESCE(curr.debit,0) END AS closing FROM mst_ledger l LEFT JOIN tblop op ON op.ledger=l.name LEFT JOIN tblcurr curr ON curr.ledger=l.name ORDER BY l.name;",
        },
        {
            "question": "Show me total income for this year.",
            "sql": "SELECT ml.parent AS group_name, COUNT(*) AS direct_ledgers, STRING_AGG(ml.name, ', ') AS ledger_names, SUM(closing_balance) AS total_closing_balance FROM mst_ledger ml LEFT JOIN (SELECT ta.ledger, SUM(ta.amount) AS net_amount FROM trn_accounting ta JOIN trn_voucher tv ON ta.guid = tv.guid WHERE tv.is_order_voucher = 0 AND tv.is_inventory_voucher = 0 AND EXTRACT(YEAR FROM tv.date) = 2021 GROUP BY ta.ledger) trans ON ml.name = trans.ledger WHERE ml.parent IN ('Sales Accounts', 'Direct Incomes', 'Indirect Incomes') GROUP BY ml.parent ORDER BY total_closing_balance DESC;",
        },
        {
            "question": "Which single customer invoice was the highest in value this year?",
            "sql": "SELECT tv.voucher_number, tv.date, tv.party_name, ABS(ta.amount) AS invoice_value FROM trn_voucher tv JOIN trn_accounting ta ON tv.guid = ta.guid WHERE tv.date BETWEEN (SELECT value::DATE FROM config WHERE name = 'Period From') AND (SELECT value::DATE FROM config WHERE name = 'Period To') AND tv.is_invoice = 1 AND ta.ledger = tv.party_name AND ta.amount < 0 ORDER BY ABS(ta.amount) DESC LIMIT 1;",
        },
        {
            "question": "What’s the total stock value we’re holding across all items right now?",
            "sql": "SELECT -SUM(closing_value) FROM mst_stock_item;",
        },
        {
            "question": "Which five items are our fastest-selling, and how much stock do we have of each?",
            "sql": "SELECT msi.name AS item_name, SUM(ABS(ti.quantity)) AS total_quantity_sold, msi.closing_balance AS current_stock FROM trn_inventory ti JOIN mst_stock_item msi ON ti._item = msi.guid WHERE ti.quantity < 0 GROUP BY msi.guid, msi.name, msi.closing_balance ORDER BY total_quantity_sold DESC LIMIT 5;",
        },
        {
            "question": "List of negative closing balance of Purchase Party",
            "sql": "SELECT name, closing_balance FROM mst_ledger WHERE parent = 'Sundry Creditors' AND closing_balance < 0;",
        },
        {
            "question": "Show me products with zero movement in last 2 years",
            "sql": "SELECT msi.name FROM mst_stock_item msi WHERE msi.guid NOT IN (SELECT DISTINCT ti._item FROM trn_inventory ti JOIN trn_voucher tv ON ti.guid = tv.guid WHERE tv.date BETWEEN '2020-04-01' AND '2021-03-31');",
        },
        {
            "question": "Recent transaction history of <ITEM_NAME>",
            "sql": "SELECT tv.date, tv.voucher_type, tv.voucher_number, tv.party_name, ti.quantity, ti.rate, ti.amount, ti.godown FROM trn_inventory ti JOIN trn_voucher tv ON ti.guid = tv.guid WHERE ti.item = 'INSTANT WHEAT DALIA 250GM-T' ORDER BY tv.date DESC;",
        },
        {
            "question": "Show me latest 5 sales of <ITEM_NAME>",
            "sql": "SELECT T2.date, T2.voucher_number, T1.name AS item_name, T3.quantity, T3.rate, T3.amount, T2.party_name FROM mst_stock_item T1 INNER JOIN trn_inventory T3 ON T1.guid = T3._item INNER JOIN trn_voucher T2 ON T3.guid = T2.guid WHERE T1.name = 'AASTHA AGARBATTI PATCHOULI - 75 GM' AND T3.quantity < 0 ORDER BY T2.date DESC LIMIT 5;",
        },
        {
            "question": "Display recent purchase entries for <ITEM_NAME>",
            "sql": "SELECT T1.date AS voucher_date, T1.voucher_type, T1.voucher_number, T1.party_name, T3.name AS item_name, T2.quantity, T2.rate, T2.amount, T2.godown FROM trn_voucher T1 JOIN trn_inventory T2 ON T1.guid = T2.guid JOIN mst_stock_item T3 ON T2._item = T3.guid WHERE T3.name = 'Kesh Kanti Hair Oil 120ml' AND T2.quantity > 0 ORDER BY T1.date DESC;",
        },
        {
            "question": "Stock position of <ITEM_NAME>",
            "sql": "SELECT closing_balance FROM mst_stock_item WHERE name = 'Mustard Oil 5 L (J)';",
        },
        {
            "question": "Daily cash collection from customers",
            "sql": "SELECT tv.date AS collection_date, SUM(ABS(ta.amount)) AS total_cash_collection FROM trn_voucher tv JOIN trn_accounting ta ON tv.guid = ta.guid JOIN mst_ledger ml ON ta._ledger = ml.guid JOIN mst_group mg ON ml._parent = mg.guid WHERE tv.voucher_type = 'Receipt' AND mg.name = 'Cash-in-hand' AND ta.amount < 0 GROUP BY tv.date ORDER BY tv.date;",
        },
        {
            "question": "List all suppliers with negative balance",
            "sql": "SELECT name, closing_balance FROM mst_ledger WHERE parent = 'Sundry Creditors' AND closing_balance < 0;",
        },
        {
            "question": "Show me customers with outstanding credit balance",
            "sql": "SELECT ml.name AS ledger_name, ABS(ml.closing_balance) AS credit_balance FROM mst_ledger ml JOIN mst_group mg ON ml._parent = mg.guid WHERE mg.primary_group = 'Sundry Debtors' AND ml.closing_balance > 0 ORDER BY ml.name;",
        },
        {
            "question": "Display party wise closing balance summary",
            "sql": "SELECT ml.name AS vendor_name, CASE WHEN ml.closing_balance > 0 THEN ABS(ml.closing_balance) ELSE 0 END AS credit_balance, CASE WHEN ml.closing_balance < 0 THEN ABS(ml.closing_balance) ELSE 0 END AS debit_balance FROM mst_ledger ml JOIN mst_group mg ON ml._parent = mg.guid WHERE mg.primary_group = 'Sundry Debtors' ORDER BY ml.name;",
        },
        {
            "question": "Show me vendor wise credit balance report",
            "sql": "SELECT ml.name AS vendor_name, CASE WHEN ml.closing_balance > 0 THEN ABS(ml.closing_balance) ELSE 0 END AS credit_balance, CASE WHEN ml.closing_balance < 0 THEN ABS(ml.closing_balance) ELSE 0 END AS debit_balance FROM mst_ledger ml JOIN mst_group mg ON ml._parent = mg.guid WHERE mg.primary_group = 'Sundry Creditors' ORDER BY ml.name;",
        },
        {
            "question": "Party wise Payment Performance Reports",
            "sql": "SELECT ml.name AS party_name, SUM(CASE WHEN mvt.name = 'Receipt' THEN -ta.amount ELSE 0 END) AS total_received, SUM(CASE WHEN mvt.name = 'Payment' THEN ta.amount ELSE 0 END) AS total_paid FROM trn_voucher tv JOIN trn_accounting ta ON tv.guid = ta.guid JOIN mst_ledger ml ON ta._ledger = ml.guid JOIN mst_vouchertype mvt ON tv._voucher_type = mvt.guid WHERE tv.date BETWEEN '2020-04-01' AND '2021-03-31' AND mvt.name IN ('Receipt', 'Payment') AND ta._ledger = tv._party_name GROUP BY ml.name ORDER BY ml.name;",
        },
        {
            "question": "Show me total income for this year.",
            "sql": "SELECT ml.parent as group_name,COUNT(*) as direct_ledgers,STRING_AGG(ml.name, ', ') as ledger_names,SUM(closing_balance) as total_closing_balance FROM mst_ledger ml LEFT JOIN (SELECT ta.ledger,SUM(ta.amount) as net_amount FROM trn_accounting ta JOIN trn_voucher tv ON ta.guid = tv.guid WHERE (tv.is_order_voucher = 0) AND (tv.is_inventory_voucher = 0) AND EXTRACT(YEAR FROM tv.date) = 2021 GROUP BY ta.ledger) trans ON ml.name = trans.ledger WHERE ml.parent IN ('Sales Accounts', 'Direct Incomes', 'Indirect Incomes') GROUP BY ml.parent ORDER BY total_closing_balance DESC;",
        },
        {
            "question": "Which single customer invoice was the highest in value this year?",
            "sql": "SELECT\n tv.voucher_number,\n tv.date,\n tv.party_name,\n ABS(ta.amount) AS invoice_value\nFROM trn_voucher AS tv\nJOIN trn_accounting AS ta\n ON tv.guid = ta.guid\nWHERE\n tv.date BETWEEN (\n SELECT\n value :: DATE\n FROM config\n WHERE\n name = 'Period From'\n ) AND (\n SELECT\n value :: DATE\n FROM config\n WHERE\n name = 'Period To'\n )\n AND tv.is_invoice = 1\n AND ta.ledger = tv.party_name\n AND ta.amount < 0\nORDER BY\n ABS(ta.amount) DESC\nLIMIT 1;",
        },
        {
            "question": "What’s the total stock value we’re holding across all items right now?",
            "sql": "SELECT -SUM(closing_value) FROM mst_stock_item;",
        },
        {
            "question": "Which five items are our fastest‑selling, and how much stock do we have of each?",
            "sql": "SELECT\n msi.name AS item_name,\n SUM(ABS(ti.quantity)) AS total_quantity_sold,\n msi.closing_balance AS current_stock\nFROM trn_inventory AS ti\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nWHERE\n ti.quantity < 0\nGROUP BY\n msi.guid,\n msi.name,\n msi.closing_balance\nORDER BY\n total_quantity_sold DESC\nLIMIT 5;",
        },
        {
            "question": "List of negative closing balance of Purchase Party",
            "sql": "SELECT\n name,\n closing_balance\nFROM mst_ledger\nWHERE\n parent = 'Sundry Creditors'\n AND closing_balance < 0;",
        },
        {
            "question": "Show me products with zero movement in last 2 years",
            "sql": "SELECT msi.name\nFROM mst_stock_item AS msi\nWHERE msi.guid NOT IN (\nSELECT DISTINCT ti._item\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv ON ti.guid = tv.guid\nWHERE tv.date BETWEEN '2020-04-01' AND '2021-03-31'\n);",
        },
        {
            "question": "Recent transaction history of <ITEM_NAME>",
            "sql": "SELECT\n tv.date,\n tv.voucher_type,\n tv.voucher_number,\n tv.party_name,\n ti.quantity,\n ti.rate,\n ti.amount,\n ti.godown\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv\n ON ti.guid = tv.guid\nWHERE\n ti.item = 'INSTANT WHEAT DALIA 250GM-T'\nORDER BY\n tv.date DESC;",
        },
        {
            "question": "Show me latest 5 sales of <ITEM_NAME>",
            "sql": "SELECT\n T2.date,\n T2.voucher_number,\n T1.name AS item_name,\n T3.quantity,\n T3.rate,\n T3.amount,\n T2.party_name\nFROM mst_stock_item AS T1\nINNER JOIN trn_inventory AS T3\n ON T1.guid = T3._item\nINNER JOIN trn_voucher AS T2\n ON T3.guid = T2.guid\nWHERE\n T1.name = 'AASTHA AGARBATTI PATCHOULI - 75 GM' AND T3.quantity < 0\nORDER BY\n T2.date DESC\nLIMIT 5;",
        },
        {
            "question": "Display recent purchase entries for <ITEM_NAME>",
            "sql": "SELECT\n T1.date AS voucher_date,\n T1.voucher_type,\n T1.voucher_number,\n T1.party_name,\n T3.name AS item_name,\n T2.quantity,\n T2.rate,\n T2.amount,\n T2.godown\nFROM trn_voucher AS T1\nJOIN trn_inventory AS T2\n ON T1.guid = T2.guid\nJOIN mst_stock_item AS T3\n ON T2._item = T3.guid\nWHERE\n T3.name = 'Kesh Kanti Hair Oil 120ml' AND T2.quantity > 0\nORDER BY\n T1.date DESC;",
        },
        {
            "question": "Stock position of <ITEM_NAME>",
            "sql": "SELECT\n closing_balance\nFROM mst_stock_item\nWHERE\n name = 'Mustard Oil 5 L (J)';",
        },
        {
            "question": "Daily cash collection from customers",
            "sql": "SELECT\n tv.date AS collection_date,\n SUM(ABS(ta.amount)) AS total_cash_collection\nFROM trn_voucher AS tv\nJOIN trn_accounting AS ta\n ON tv.guid = ta.guid\nJOIN mst_ledger AS ml\n ON ta._ledger = ml.guid\nJOIN mst_group AS mg\n ON ml._parent = mg.guid\nWHERE\n tv.voucher_type = 'Receipt' AND mg.name = 'Cash-in-hand' AND ta.amount < 0\nGROUP BY\n tv.date\nORDER BY\n tv.date;",
        },
        {
            "question": "Show me customers with outstanding credit balance",
            "sql": "SELECT\nml.name AS ledger_name,\nABS(ml.closing_balance) AS credit_balance\nFROM mst_ledger AS ml\nJOIN mst_group AS mg\nON ml._parent = mg.guid\nWHERE\nmg.primary_group = 'Sundry Debtors'\nAND ml.closing_balance > 0\nORDER BY ml.name;",
        },
        {
            "question": "Display party wise closing balance summary",
            "sql": "SELECT\nml.name AS vendor_name,\nCASE WHEN ml.closing_balance > 0 THEN ABS(ml.closing_balance) ELSE 0 END AS credit_balance,\nCASE WHEN ml.closing_balance < 0 THEN ABS(ml.closing_balance) ELSE 0 END AS debit_balance\nFROM mst_ledger AS ml\nJOIN mst_group AS mg\nON ml._parent = mg.guid\nWHERE\nmg.primary_group = 'Sundry Debtors'\nORDER BY\nml.name;",
        },
        {
            "question": "Show me vendor wise credit balance report",
            "sql": "SELECT\nml.name AS vendor_name,\nCASE WHEN ml.closing_balance > 0 THEN ABS(ml.closing_balance) ELSE 0 END AS credit_balance,\nCASE WHEN ml.closing_balance < 0 THEN ABS(ml.closing_balance) ELSE 0 END AS debit_balance\nFROM mst_ledger AS ml\nJOIN mst_group AS mg\nON ml._parent = mg.guid\nWHERE\nmg.primary_group = 'Sundry Creditors'\nORDER BY\nml.name;",
        },
        {
            "question": "Party wise Payment Performance Reports",
            "sql": "SELECT ml.name AS party_name,SUM(CASE WHEN mvt.name = 'Receipt' THEN -ta.amount ELSE 0 END) AS total_received,SUM(CASE WHEN mvt.name = 'Payment' THEN ta.amount ELSE 0 END) AS total_paid FROM trn_voucher AS tv JOIN trn_accounting AS ta ON tv.guid = ta.guid JOIN mst_ledger AS ml ON ta._ledger = ml.guid JOIN mst_vouchertype AS mvt ON tv._voucher_type = mvt.guid WHERE tv.date >= '2020-04-01' AND tv.date <= '2021-03-31' AND mvt.name IN ('Receipt', 'Payment') AND ta._ledger = tv._party_name GROUP BY ml.name ORDER BY ml.name;",
        },
        {
            "question": "Last Top 5 sales transaction of <ITEM_NAME>",
            "sql": "WITH raw_inv AS (\nSELECT\nv.date,\nv.voucher_number,\nv.voucher_type,\nv.party_name,\nsi.name AS item_name,\nti.tracking_number,\nti.quantity,\nti.rate\nFROM trn_inventory ti\nJOIN trn_voucher v ON ti.guid = v.guid\nJOIN mst_stock_item si ON ti._item = si.guid\nWHERE\nLOWER(v.voucher_type) LIKE '%sales%'\nAND v.is_order_voucher = 0\nAND ti.quantity < 0\nAND si.name = 'Betteru 100g Soap'\n)\nSELECT\ndate,\nvoucher_type,\nvoucher_number,\nparty_name,\nitem_name,\nSUM(quantity) AS total_quantity,\nROUND(SUM(quantity * rate), 2) AS total_amount\nFROM (\nSELECT DISTINCT\nvoucher_number,\ntracking_number,\ndate,\nvoucher_type,\nparty_name,\nitem_name,\nquantity,\nrate\nFROM raw_inv\n) deduped\nGROUP BY\ndate,\nvoucher_type,\nvoucher_number,\nparty_name,\nitem_name\nORDER BY date DESC\nLIMIT 5;",
        },
        {
            "question": "ALOEVERA KANTI BODY CLEANSER 150 G. STOCK wise Sale",
            "sql": "SELECT tv.date,ti.godown,SUM(ti.quantity) AS total_quantity_sold,SUM(ti.amount) AS total_sale_amount FROM trn_inventory AS ti JOIN trn_voucher AS tv ON ti.guid = tv.guid WHERE ti.item = 'ALOEVERA KANTI BODY CLEANSER 150 G.' AND ti.quantity < 0 GROUP BY tv.date,ti.godown ORDER BY tv.date,ti.godown;",
        },
        {
            "question": "AAMVATARI RAS-40 TAB purchase",
            "sql": "SELECT tv.date,tv.voucher_number,tv.party_name,msi.name AS item_name,ti.quantity,ti.rate,ti.amount FROM trn_inventory AS ti JOIN trn_voucher AS tv ON ti.guid = tv.guid JOIN mst_stock_item AS msi ON ti._item = msi.guid WHERE msi.name = 'AAMVATARI RAS-40 TAB' AND ti.quantity > 0;",
        },
        {
            "question": "Party wise Products wise Sale and Purchase report",
            "sql": "SELECT ml.name AS party_name,msi.name AS product_name,tv.voucher_type,SUM(ti.quantity) AS total_quantity,SUM(ti.amount) AS total_amount FROM trn_voucher AS tv JOIN trn_inventory AS ti ON tv.guid = ti.guid JOIN mst_stock_item AS msi ON ti._item = msi.guid JOIN mst_ledger AS ml ON tv._party_name = ml.guid GROUP BY ml.name,msi.name,tv.voucher_type ORDER BY ml.name,msi.name,tv.voucher_type;",
        },
        {
            "question": "Sundry debtors wise Products wise Sale",
            "sql": "SELECT ml.name AS debtor_name,msi.name AS product_name,SUM(ABS(ti.quantity)) AS total_quantity_sold,SUM(ti.amount) AS total_sales_amount FROM trn_inventory AS ti JOIN trn_voucher AS tv ON ti.guid = tv.guid JOIN mst_stock_item AS msi ON ti._item = msi.guid JOIN mst_ledger AS ml ON tv._party_name = ml.guid JOIN mst_group AS mg ON ml._parent = mg.guid WHERE mg.primary_group = 'Sundry Debtors' AND ti.quantity < 0 GROUP BY ml.name,msi.name ORDER BY ml.name,msi.name;",
        },
        {
            "question": "Not moving Inventory since last 1 year",
            "sql": "SELECT msi.name FROM mst_stock_item AS msi WHERE msi.guid NOT IN (SELECT DISTINCT ti._item FROM trn_inventory AS ti JOIN trn_voucher AS tv ON ti.guid = tv.guid WHERE tv.date >= '2024-06-09');",
        },
        {
            "question": "How much did we spend in April 2020?",
            "sql": "SELECT SUM(ABS(ta.amount)) FROM trn_accounting ta JOIN trn_voucher tv ON ta.guid = tv.guid WHERE tv.date >= '2020-04-01' AND tv.date <= '2020-04-30' AND tv.voucher_type IN ('Payment', 'Purchase') AND ta.amount < 0;",
        },
        {
            "question": "How much did we spend last month?",
            "sql": "SELECT SUM(ABS(ta.amount))\nFROM trn_accounting ta\nJOIN trn_voucher tv ON ta.guid = tv.guid\nWHERE tv.date >= '2025-05-01'\n AND tv.date <= '2025-05-31'\n AND tv.voucher_type IN ('Payment', 'Purchase')\n AND ta.amount < 0;",
        },
        {
            "question": "What are the top expenses this month?",
            "sql": "SELECT ml.name AS ledger_name, SUM(CASE WHEN ta.amount < 0 THEN ABS(ta.amount) ELSE 0 END) AS total_debit, SUM(CASE WHEN ta.amount > 0 THEN ta.amount ELSE 0 END) AS total_credit, SUM(ta.amount) AS net_amount FROM mst_ledger ml LEFT JOIN ( SELECT ta.ledger, ta.amount FROM trn_accounting ta JOIN trn_voucher tv ON ta.guid = tv.guid WHERE (tv.is_order_voucher = 0) AND (tv.is_inventory_voucher = 0) AND tv.date >= '2020-04-01' AND tv.date <= '2020-04-30' ) ta ON ml.name = ta.ledger WHERE ml.parent = 'Indirect Expenses' GROUP BY ml.name HAVING SUM(CASE WHEN ta.amount < 0 THEN ABS(ta.amount) ELSE 0 END) > 0 OR SUM(CASE WHEN ta.amount > 0 THEN ta.amount ELSE 0 END) > 0 ORDER BY total_debit DESC;",
        },
        {
            "question": "What is the balance in the Cash ledger?",
            "sql": "WITH monthly_cash AS (SELECT EXTRACT(YEAR FROM tv.date) as year, EXTRACT(MONTH FROM tv.date) as month, TO_CHAR(tv.date, 'Month') as month_name, SUM(ta.amount) as net_amount FROM trn_accounting ta JOIN trn_voucher tv ON ta.guid = tv.guid JOIN mst_ledger ml ON ta.ledger = ml.name WHERE (tv.is_order_voucher = 0) AND (tv.is_inventory_voucher = 0) AND ml.name = 'Cash' AND tv.date BETWEEN '2020-04-01' AND '2021-03-31' GROUP BY EXTRACT(YEAR FROM tv.date), EXTRACT(MONTH FROM tv.date), TO_CHAR(tv.date, 'Month')), opening_balance AS (SELECT opening_balance as cash_opening FROM mst_ledger WHERE name = 'Cash') SELECT month_name, year, month, net_amount, (SELECT cash_opening FROM opening_balance) + SUM(net_amount) OVER (ORDER BY year, month ROWS UNBOUNDED PRECEDING) as closing_balance FROM monthly_cash ORDER BY year, month;",
        },
        {
            "question": "How much do we owe to creditors?",
            "sql": "SELECT \n ml.name as creditor_name,\n ml.opening_balance,\n COALESCE(trans.net_amount, 0) as net_transactions,\n (ml.opening_balance + COALESCE(trans.net_amount, 0)) as outstanding_amount\nFROM mst_ledger ml\nLEFT JOIN (\n SELECT \n ta.ledger,\n SUM(ta.amount) as net_amount\n FROM trn_accounting ta\n JOIN trn_voucher tv ON ta.guid = tv.guid\n WHERE \n (tv.is_order_voucher = 0) \n AND (tv.is_inventory_voucher = 0)\n AND EXTRACT(YEAR FROM tv.date) = 2021\n GROUP BY ta.ledger\n) trans ON ml.name = trans.ledger\nWHERE ml.parent = 'Sundry Creditors'\nAND (ml.opening_balance + COALESCE(trans.net_amount, 0)) != 0 \nORDER BY outstanding_amount DESC;",
        },
        {
            "question": "Who are our debtors and how much do they owe?",
            "sql": "SELECT\n name,\n ABS(closing_balance) AS amount_owed\nFROM mst_ledger\nWHERE\n closing_balance < 0;",
        },
        {
            "question": "What's the closing balance for the Bank account?",
            "sql": "SELECT name, closing_balance\nFROM mst_ledger\nWHERE bank_account_number IS NOT NULL AND bank_account_number != '';",
        },
        {
            "question": "Give me a list of all ledger balances.",
            "sql": "SELECT\n name,\n closing_balance\nFROM mst_ledger;",
        },
        {
            "question": "Show me the Trial Balance for March.",
            "sql": 'SELECT\n ml.name AS "Ledger Name",\n CASE\n WHEN (\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n ) <= 0\n THEN -(\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n )\n ELSE 0\n END AS "Debit",\n CASE\n WHEN (\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n ) > 0\n THEN (\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n )\n ELSE 0\n END AS "Credit"\nFROM mst_ledger AS ml\nLEFT JOIN trn_accounting AS ta\n ON ml.guid = ta._ledger\nLEFT JOIN trn_voucher AS tv\n ON ta.guid = tv.guid\nWHERE\n tv.date IS NULL OR tv.date <= \'2021-03-31\'\nGROUP BY\n ml.guid,\n ml.name,\n ml.opening_balance\nORDER BY\n ml.name;',
        },
        {
            "question": "Which ledgers have negative balances?",
            "sql": "SELECT\n name,\n closing_balance\nFROM mst_ledger\nWHERE\n closing_balance < 0;",
        },
        {
            "question": "Show all vouchers for today.",
            "sql": "SELECT\n *\nFROM trn_voucher\nWHERE\n date = '2025-06-30';",
        },
        {
            "question": "List all purchase vouchers for April.",
            "sql": "SELECT\n guid, alterid, date, voucher_type, voucher_number, reference_number, party_name, is_invoice\nFROM trn_voucher\nWHERE\n voucher_type = 'Purchase' AND EXTRACT(MONTH FROM date) = 4;",
        },
        {
            "question": "Show me all journal entries made yesterday.",
            "sql": "SELECT\n tv.voucher_number,\n tv.date,\n tv.narration,\n tv.party_name\nFROM trn_voucher AS tv\nJOIN mst_vouchertype AS mv\n ON tv._voucher_type = mv.guid\nWHERE\n mv.name = 'Journal' AND tv.date = '2025-06-29';",
        },
        {
            "question": "Which inventory items currently have fewer than 10 units in stock?",
            "sql": "SELECT\n name,\n closing_balance\nFROM mst_stock_item\nWHERE\n closing_balance < 10;",
        },
        {
            "question": "What’s the total amount our customers owe us as of today?",
            "sql": "WITH CustomerLedgers AS (\n SELECT guid, opening_balance\n FROM mst_ledger\n WHERE parent = 'DISTRIBUTORS'\n),\nTransactionAmounts AS (\n SELECT ta._ledger, SUM(ta.amount) AS ledger_transaction_amount\n FROM trn_accounting ta\n JOIN trn_voucher tv ON ta.guid = tv.guid\n WHERE tv.date <= '2025-06-30'\n AND ta._ledger IN (SELECT guid FROM CustomerLedgers)\n GROUP BY ta._ledger\n)\nSELECT - SUM(COALESCE(cl.opening_balance, 0) + COALESCE(ta.ledger_transaction_amount, 0)) AS total_amount_owed\nFROM CustomerLedgers cl\nLEFT JOIN TransactionAmounts ta ON cl.guid = ta._ledger;",
        },
        {
            "question": "Which months experienced negative cash flow?",
            "sql": "SELECT\n EXTRACT(YEAR FROM tv.date) AS year,\n EXTRACT(MONTH FROM tv.date) AS month\nFROM trn_accounting AS ta\nJOIN trn_voucher AS tv\n ON ta.guid = tv.guid\nWHERE\n ta._ledger = (\n SELECT guid FROM mst_ledger WHERE name = 'Cash' LIMIT 1\n )\nGROUP BY\n EXTRACT(YEAR FROM tv.date),\n EXTRACT(MONTH FROM tv.date)\nHAVING\n SUM(ta.amount) > 0\nORDER BY\n year, month;",
        },
        {
            "question": "How much revenue have we booked in this financial year?",
            "sql": "WITH FinancialYear AS (\n SELECT value AS period_from FROM config WHERE name = 'Period From'\n), FinancialYearEnd AS (\n SELECT value AS period_to FROM config WHERE name = 'Period To'\n)\nSELECT\n SUM(ta.amount) AS total_revenue\nFROM trn_accounting AS ta\nJOIN trn_voucher AS tv\n ON ta.guid = tv.guid\nJOIN mst_ledger AS ml\n ON ta._ledger = ml.guid\nJOIN mst_group AS mg\n ON ml._parent = mg.guid\nJOIN FinancialYear AS fy ON tv.date >= fy.period_from :: DATE\nJOIN FinancialYearEnd AS fye ON tv.date <= fye.period_to :: DATE\nWHERE\n mg.is_revenue = 1\n AND ta.amount > 0;",
        },
        {
            "question": "What’s the total value of purchases we made this quarter?",
            "sql": "SELECT SUM(-ti.amount)\nFROM trn_inventory ti\nJOIN trn_voucher tv ON ti.guid = tv.guid\nWHERE tv.date BETWEEN '2025-04-01' AND '2025-06-30'\n AND tv.voucher_type = 'Purchase';",
        },
        {
            "question": "How many payment vouchers did we process last month?",
            "sql": "SELECT\n COUNT(*)\nFROM trn_voucher\nWHERE\n voucher_type = 'Payment' AND date >= DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month') AND date < DATE_TRUNC('month', CURRENT_DATE);",
        },
        {
            "question": "Show me all items that currently have zero stock on hand.",
            "sql": "SELECT\n name\nFROM mst_stock_item\nWHERE\n closing_balance = 0;",
        },
        {
            "question": "Which items have been sitting in stock for more than 180 days?",
            "sql": "SELECT T1.name FROM mst_stock_item AS T1 WHERE T1.guid NOT IN (SELECT DISTINCT T2._item FROM trn_inventory AS T2 INNER JOIN trn_voucher AS T3 ON T2.guid = T3.guid WHERE T3.date >= '2025-01-03');",
        },
        {
            "question": "What’s the total quantity of stock that came in this month?",
            "sql": "SELECT\n SUM(ti.quantity)\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv\n ON ti.guid = tv.guid\nWHERE\n tv.date >= DATE_TRUNC('month', CURRENT_DATE) AND tv.date < DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month' AND ti.quantity > 0;",
        },
        {
            "question": "What’s the total quantity of stock that went out (sales) this month?",
            "sql": "SELECT\n SUM(ABS(ti.quantity))\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv\n ON ti.guid = tv.guid\nWHERE\n tv.date >= DATE_TRUNC('month', CURRENT_DATE) AND tv.date < DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month' AND ti.quantity < 0;",
        },
        {
            "question": "What’s the total quantity and value of stock returns (sales returns) this year?",
            "sql": "SELECT\n SUM(ti.quantity) AS total_quantity,\n SUM(ti.amount) AS total_value\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv\n ON ti.guid = tv.guid\nWHERE\n ti.quantity > 0\n AND tv.date >= (SELECT value FROM config WHERE name = 'Period From') :: DATE\n AND tv.date <= (SELECT value FROM config WHERE name = 'Period To') :: DATE;",
        },
        {
            "question": "Top 10 Product Sales",
            "sql": "SELECT\n msi.name,\n SUM(ti.amount) AS total_sales_value\nFROM trn_inventory AS ti\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nWHERE\n ti.quantity < 0\nGROUP BY\n msi.name\nORDER BY\n total_sales_value DESC\nLIMIT 10;",
        },
        {
            "question": "Not moving Inventory since last 1 year.",
            "sql": "SELECT msi.name\nFROM mst_stock_item AS msi\nWHERE msi.guid NOT IN (\n SELECT DISTINCT ti._item\n FROM trn_inventory AS ti\n JOIN trn_voucher AS tv ON ti.guid = tv.guid\n WHERE tv.date >= '2024-07-01'\n);",
        },
        {
            "question": "Top 10 Customers Payment Performance Report",
            "sql": "SELECT\n ml.name AS customer_name,\n SUM(-ta.amount) AS total_payment_received\nFROM trn_voucher AS tv\nJOIN trn_accounting AS ta\n ON tv.guid = ta.guid\nJOIN mst_ledger AS ml\n ON ta._ledger = ml.guid\nJOIN mst_vouchertype AS mvt\n ON tv._voucher_type = mvt.guid\nWHERE\n tv.date >= '2020-04-01' AND tv.date <= '2021-03-31'\n AND mvt.name = 'Receipt'\n AND ta._ledger = tv._party_name\nGROUP BY\n ml.name\nORDER BY\n total_payment_received DESC\nLIMIT 10;",
        },
        {
            "question": "List of Customers No Transaction in Last 180 days",
            "sql": "SELECT\n L.name\nFROM mst_ledger AS L\nWHERE\n L.parent = 'DISTRIBUTORS'\n AND NOT EXISTS (\n SELECT 1 FROM trn_voucher AS T\n WHERE T._party_name = L.guid\n AND T.date >= CURRENT_DATE - INTERVAL '180 days'\n );",
        },
        {
            "question": "Generate monthly sales and purchase summary by vendor <VENDOR_NAME>",
            "sql": "SELECT\n TO_CHAR(tv.date, 'YYYY-MM') AS transaction_month,\n ml.name AS vendor_name,\n tv.voucher_type AS transaction_type,\n SUM(ta.amount) AS total_amount\nFROM trn_voucher AS tv\nJOIN trn_accounting AS ta\n ON tv.guid = ta.guid\nJOIN mst_ledger AS ml\n ON tv._party_name = ml.guid AND ta._ledger = ml.guid\nWHERE\n tv.voucher_type IN ('Sales', 'Purchase')\nGROUP BY\n transaction_month,\n vendor_name,\n transaction_type\nORDER BY\n transaction_month, vendor_name, transaction_type;",
        },
        {
            "question": "Find items with no sales activity since last quarter",
            "sql": "SELECT T1.name\nFROM mst_stock_item AS T1\nWHERE T1.guid NOT IN (\n SELECT T2._item\n FROM trn_inventory AS T2\n JOIN trn_voucher AS T3 ON T2.guid = T3.guid\n WHERE T3.date BETWEEN '2021-01-01' AND '2021-03-31'\n AND T2.quantity < 0\n);",
        },
        {
            "question": "Sales performance of <ITEM_NAME>",
            "sql": "SELECT\n T1.date,\n T1.voucher_number,\n T1.party_name,\n T2.name AS item_name,\n T3.quantity,\n T3.rate,\n T3.amount\nFROM trn_voucher AS T1\nJOIN trn_inventory AS T3\n ON T1.guid = T3.guid\nJOIN mst_stock_item AS T2\n ON T3._item = T2.guid\nWHERE\n T2.name = 'AASTHA AGARBATTI RAT KI RANI - 20 GM' AND T3.quantity < 0\nORDER BY\n T1.date;",
        },
        {
            "question": "Show me movement of <ITEM_NAME>",
            "sql": "SELECT\n T2.date,\n T2.voucher_type,\n T2.voucher_number,\n T1.godown,\n T1.quantity,\n T1.rate,\n T1.amount\nFROM trn_inventory AS T1\nINNER JOIN trn_voucher AS T2\n ON T1.guid = T2.guid\nINNER JOIN mst_stock_item AS T3\n ON T1._item = T3.guid\nWHERE\n T3.name = 'COWS GHEE 1 L'\nORDER BY\n T2.date,\n T2.voucher_number;",
        },
        {
            "question": "Find all accounts with negative purchase ledger balance",
            "sql": "SELECT\n name,\n closing_balance\nFROM mst_ledger\nWHERE\n parent = 'Sundry Creditors' AND closing_balance < 0;",
        },
        {
            "question": "What percentage of our sales were cash sales versus credit sales?",
            "sql": "SELECT\n COALESCE(ROUND((SUM(CASE WHEN tv.party_name = 'Cash' THEN ta.amount ELSE 0 END) * 100.0) / NULLIF(SUM(CASE WHEN tv.party_name = 'Cash' THEN ta.amount ELSE 0 END) + SUM(CASE WHEN tv.party_name <> 'Cash' THEN ta.amount ELSE 0 END), 0), 2), 0.0) AS cash_sales_percentage,\n COALESCE(ROUND((SUM(CASE WHEN tv.party_name <> 'Cash' THEN ta.amount ELSE 0 END) * 100.0) / NULLIF(SUM(CASE WHEN tv.party_name = 'Cash' THEN ta.amount ELSE 0 END) + SUM(CASE WHEN tv.party_name <> 'Cash' THEN ta.amount ELSE 0 END), 0), 2), 0.0) AS credit_sales_percentage\nFROM trn_voucher AS tv\nJOIN trn_accounting AS ta ON tv.guid = ta.guid\nWHERE\n tv.voucher_type = 'Sales'\n AND ta.amount > 0;",
        },
        {
            "question": "Party wise Products wise Sale report",
            "sql": "SELECT\n ml.name AS party_name,\n msi.name AS product_name,\n tv.voucher_type,\n SUM(ti.quantity) AS total_quantity,\n SUM(ti.amount) AS total_amount\nFROM trn_voucher AS tv\nJOIN trn_inventory AS ti\n ON tv.guid = ti.guid\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nJOIN mst_ledger AS ml\n ON tv._party_name = ml.guid\nWHERE\n tv.voucher_type IN ('Sales', 'Purchase')\nGROUP BY\n ml.name,\n msi.name,\n tv.voucher_type\nORDER BY\n ml.name,\n msi.name,\n tv.voucher_type;",
        },
        {
            "question": "Product wise Party wise Purchase Report",
            "sql": "SELECT\n ml.name AS party_name,\n msi.name AS product_name,\n mvt.name AS voucher_type,\n SUM(ti.quantity) AS total_quantity,\n SUM(ti.amount) AS total_amount\nFROM trn_voucher AS tv\nJOIN trn_inventory AS ti\n ON tv.guid = ti.guid\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nJOIN mst_ledger AS ml\n ON tv._party_name = ml.guid\nJOIN mst_vouchertype AS mvt\n ON tv._voucher_type = mvt.guid\nWHERE\n mvt.name IN ('Sales', 'Purchase')\nGROUP BY\n ml.name,\n msi.name,\n mvt.name\nORDER BY\n ml.name,\n msi.name,\n mvt.name;",
        },
        {
            "question": "Purchase history of DANT KANTI DENTAL CREAM(ADVANCE)-100-GM",
            "sql": "SELECT\n tv.date,\n tv.voucher_number,\n ti.quantity,\n ti.rate,\n ti.amount,\n ti.godown\nFROM trn_voucher AS tv\nJOIN trn_inventory AS ti\n ON tv.guid = ti.guid\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nWHERE\n msi.name = 'DANT KANTI DENTAL CREAM(ADVANCE)-100-GM' AND ti.quantity > 0 AND tv.voucher_type IN ('Purchase', 'Debit Note');",
        },
        {
            "question": "What are the total receivables and payables?",
            "sql": "SELECT\n SUM(CASE WHEN ml.closing_balance < 0 THEN ABS(ml.closing_balance) ELSE 0 END) AS total_receivables,\n SUM(CASE WHEN mg.name = 'Current Liabilities' AND ml.closing_balance > 0 THEN ml.closing_balance ELSE 0 END) AS total_payables\nFROM mst_ledger AS ml\nLEFT JOIN mst_group AS mg\n ON ml._parent = mg.guid;",
        },
        {
            "question": "What is the current fund position (cash & bank)?",
            "sql": "SELECT\n SUM(ml.closing_balance) AS current_fund_position\nFROM\n mst_ledger AS ml\nWHERE\n ml.parent IN ('Cash-in-Hand', 'Bank Accounts', 'Bank OD A/c', 'Bank Current A/c', 'Bank Savings A/c');",
        },
        {
            "question": "Which items are slow-moving or obsolete?",
            "sql": "SELECT\n T1.name\nFROM mst_stock_item AS T1\nWHERE\n T1.guid NOT IN (\n SELECT DISTINCT\n T2._item\n FROM trn_inventory AS T2\n JOIN trn_voucher AS T3\n ON T2.guid = T3.guid\n WHERE\n T3.date >= CURRENT_DATE - INTERVAL '180 days'\n );",
        },
        {
            "question": "What are the batch-wise and godown-wise stock summaries?",
            "sql": "WITH StockMovements AS (\n SELECT\n oba.name AS batch_name,\n COALESCE(oba._godown, '') AS godown_guid,\n oba.item AS item_name,\n oba.opening_balance AS quantity_change,\n oba.opening_value AS value_change\n FROM\n mst_opening_batch_allocation oba\n\n UNION ALL\n\n SELECT\n tb.name AS batch_name,\n COALESCE(tb._godown, '') AS godown_guid,\n tb.item AS item_name,\n tb.quantity AS quantity_change,\n tb.amount AS value_change\n FROM\n trn_batch tb\n)\nSELECT\n sm.batch_name,\n COALESCE(mg.name, 'Unspecified Godown') AS godown_name,\n sm.item_name,\n SUM(sm.quantity_change) AS total_stock_quantity,\n SUM(sm.value_change) AS total_stock_value\nFROM\n StockMovements sm\nLEFT JOIN\n mst_godown mg ON sm.godown_guid = mg.guid\nGROUP BY\n sm.batch_name,\n COALESCE(mg.name, 'Unspecified Godown'),\n sm.item_name\nORDER BY\n sm.batch_name,\n COALESCE(mg.name, 'Unspecified Godown'),\n sm.item_name;",
        },
        {
            "question": "What are the region-wise and product-wise sales trends?",
            "sql": "SELECT\n tv.date,\n tv.place_of_supply AS region,\n msi.name AS product_name,\n SUM(ABS(ti.quantity)) AS total_sales_quantity,\n SUM(ABS(ti.amount)) AS total_sales_amount\nFROM trn_voucher AS tv\nJOIN trn_inventory AS ti\n ON tv.guid = ti.guid\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nWHERE\n ti.quantity < 0\nGROUP BY\n tv.date,\n tv.place_of_supply,\n msi.name\nORDER BY\n tv.date,\n tv.place_of_supply,\n msi.name;",
        },
        {
            "question": "What are the non-operating incomes and their sources?",
            "sql": "SELECT\n ml.name AS income_ledger_name,\n tv.party_name AS party_source,\n SUM(ta.amount) AS total_amount_received\nFROM trn_accounting AS ta\nJOIN mst_ledger AS ml\n ON ta._ledger = ml.guid\nJOIN mst_group AS mg\n ON ml._parent = mg.guid\nLEFT JOIN trn_voucher AS tv\n ON ta.guid = tv.guid\nWHERE\n mg.primary_group = 'Indirect Incomes' AND ta.amount > 0\nGROUP BY\n ml.name,\n tv.party_name\nORDER BY\n income_ledger_name,\n total_amount_received DESC;",
        },
        {
            "question": "What are the compressed air/diesel/steam usage summaries?",
            "sql": "WITH LedgerUsage AS (\n SELECT\n 'Financial Expense' AS usage_type,\n ml.name AS item_name,\n DATE_TRUNC('month', tv.date)::date AS usage_month,\n NULL::numeric(15,4) AS quantity,\n ABS(ta.amount) AS value_in_base_currency\n FROM\n trn_accounting ta\n JOIN\n mst_ledger ml ON ta._ledger = ml.guid\n JOIN\n trn_voucher tv ON ta.guid = tv.guid\n WHERE\n ml.name ILIKE '%Compressed Air%' OR\n ml.name ILIKE '%Diesel%' OR\n ml.name ILIKE '%Steam%'\n),\nInventoryUsage AS (\n SELECT\n 'Inventory Consumption' AS usage_type,\n msi.name AS item_name,\n DATE_TRUNC('month', tv.date)::date AS usage_month,\n ABS(ti.quantity) AS quantity,\n ABS(ti.amount) AS value_in_base_currency\n FROM\n trn_inventory ti\n JOIN\n mst_stock_item msi ON ti._item = msi.guid\n JOIN\n trn_voucher tv ON ti.guid = tv.guid\n WHERE\n msi.name ILIKE '%Compressed Air%' OR\n msi.name ILIKE '%Diesel%' OR\n msi.name ILIKE '%Steam%'\n)\nSELECT\n usage_type,\n item_name,\n usage_month,\n SUM(quantity) AS total_quantity_used,\n SUM(value_in_base_currency) AS total_value_of_usage\nFROM\n (\n SELECT * FROM LedgerUsage\n UNION ALL\n SELECT * FROM InventoryUsage\n ) AS AllUsage\nGROUP BY\n usage_type,\n item_name,\n usage_month\nORDER BY\n usage_month,\n item_name,\n usage_type;",
        },
        {
            "question": "What is the current account balance with each customer/supplier?",
            "sql": "SELECT\n name AS customer_supplier_name,\n closing_balance AS current_balance\nFROM\n mst_ledger\nWHERE\n parent IN ('Sundry Debtors', 'Sundry Creditors')\nORDER BY\n name;",
        },
        {
            "question": "What is the opening and closing balance of bank and cash accounts?",
            "sql": "SELECT\n name AS account_name,\n opening_balance,\n closing_balance\nFROM mst_ledger\nWHERE\n (\n bank_account_number IS NOT NULL\n AND bank_account_number != ''\n )\n OR (\n name ILIKE '%cash%'\n AND (\n bank_account_number IS NULL\n OR bank_account_number = ''\n )\n )\nORDER BY\n name;",
        },
        {
            "question": "What are the journal entries for non-cash expenses (e.g., depreciation, provisions)?",
            "sql": "SELECT\n tv.date AS voucher_date,\n tv.voucher_number,\n ta.ledger AS expense_ledger,\n ta.amount AS debit_amount\nFROM trn_voucher AS tv\nJOIN trn_accounting AS ta\n ON tv.guid = ta.guid\nWHERE\n tv.voucher_type = 'Journal' AND ta.amount < 0;",
        },
        {
            "question": "Are there any stock discrepancies or negative stock reports?",
            "sql": "SELECT\n name,\n closing_balance\nFROM mst_stock_item\nWHERE\n closing_balance < 0;",
        },
        {
            "question": "What are the stock transfers between godowns?",
            "sql": "WITH InventoryMovements AS (\n SELECT\n ti.guid,\n ti._item,\n ti.quantity,\n ti.godown\n FROM\n trn_inventory AS ti\n WHERE\n ti.godown IS NOT NULL AND ti.godown != ''\n),\nTransferCandidates AS (\n SELECT\n im1.guid,\n im1._item,\n im1.godown AS source_godown,\n im2.godown AS destination_godown,\n ABS(im1.quantity) AS transfer_quantity\n FROM\n InventoryMovements im1\n JOIN\n InventoryMovements im2\n ON im1.guid = im2.guid\n AND im1._item = im2._item\n WHERE\n im1.godown != im2.godown\n AND im1.quantity < 0\n AND im2.quantity > 0\n AND ABS(im1.quantity) = im2.quantity\n)\nSELECT\n tv.date,\n tv.voucher_number,\n msi.name AS item_name,\n tc.transfer_quantity,\n tc.source_godown,\n tc.destination_godown\nFROM\n TransferCandidates AS tc\nJOIN\n trn_voucher AS tv\n ON tc.guid = tv.guid\nJOIN\n mst_stock_item AS msi\n ON tc._item = msi.guid\nORDER BY\n tv.date,\n tv.voucher_number,\n item_name;",
        },
        {
            "question": "What are the daily, weekly, and monthly sales summaries in the year 2019?",
            "sql": "SELECT TO_CHAR(DATE_TRUNC('week', tv.date), 'DD Mon') || ' to ' || TO_CHAR(DATE_TRUNC('week', tv.date) + INTERVAL '6 days', 'DD Mon') AS week_range,COUNT(DISTINCT tv.guid) AS weekly_sales_count,SUM(ta.amount) AS weekly_sales_amount FROM trn_voucher tv JOIN trn_accounting ta ON tv.guid = ta.guid JOIN mst_ledger ml ON ta.ledger = ml.name JOIN mst_group mg ON ml.parent = mg.name WHERE tv.is_order_voucher = 0 AND tv.is_inventory_voucher = 0 AND (LOWER(tv.voucher_type) LIKE '%sales%' OR LOWER(tv.voucher_type) LIKE '%services%') AND mg.name LIKE '%Sales%' AND ta.amount > 0 AND tv.date BETWEEN '2019-04-01' AND '2020-03-31' GROUP BY week_range ORDER BY MIN(tv.date);",
        },
        {
            "question": "What are the sales returns recorded in 2020/07 ?",
            "sql": "SELECT\n SUM(ti.quantity) AS total_quantity,\n SUM(ti.amount) AS total_value\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv\n ON ti.guid = tv.guid\nWHERE\n ti.quantity > 0\n AND tv.date >= '2020-07-01'\n AND tv.date <= '2020-07-31';",
        },
        {
            "question": "How much outstanding is pending from each customer?",
            "sql": "SELECT\n ml.name AS customer_name,\n ABS(ml.closing_balance) AS outstanding_amount\nFROM mst_ledger AS ml\nJOIN mst_group AS mg\n ON ml._parent = mg.guid\nWHERE\n mg.name = 'Sundry Debtors' AND ml.closing_balance < 0;",
        },
        {
            "question": "What is the slow-moving item report?",
            "sql": "SELECT\n msi.name AS item_name,\n COALESCE(SUM(CASE\n WHEN tv.date >= (CURRENT_DATE - INTERVAL '6 months') AND ti.quantity < 0 THEN ABS(ti.quantity)\n ELSE 0\n END), 0) AS total_outward_quantity_last_6_months\nFROM\n mst_stock_item AS msi\nLEFT JOIN\n trn_inventory AS ti ON msi.guid = ti._item\nLEFT JOIN\n trn_voucher AS tv ON ti.guid = tv.guid\nGROUP BY\n msi.name\nORDER BY\n total_outward_quantity_last_6_months ASC;",
        },
        {
            "question": "Which suppliers are frequently used and at what terms?",
            "sql": "SELECT\n ml.name AS supplier_name,\n COUNT(tv.guid) AS number_of_transactions,\n ml.bill_credit_period AS default_ledger_credit_period,\n STRING_AGG(DISTINCT tb.bill_credit_period::text, ', ' ORDER BY tb.bill_credit_period::text) AS transaction_credit_periods_observed\nFROM\n trn_voucher tv\nJOIN\n mst_ledger ml ON tv._party_name = ml.guid\nLEFT JOIN\n trn_bill tb ON tv.guid = tb.guid AND tv._party_name = tb._ledger\nWHERE\n tv.voucher_type LIKE '%Purchase%' OR (tv.voucher_type LIKE '%Order%' AND tv.is_order_voucher = 1)\nGROUP BY\n ml.guid, ml.name, ml.bill_credit_period\nORDER BY\n number_of_transactions DESC;",
        },
        {
            "question": "Which suppliers gave the lowest rates historically?",
            "sql": "SELECT\n tv.party_name AS supplier_name,\n ti.item AS item_name,\n MIN(ti.rate) AS lowest_historical_rate\nFROM trn_voucher AS tv\nJOIN trn_inventory AS ti\n ON tv.guid = ti.guid\nWHERE\n tv.voucher_type = 'Purchase Order'\nGROUP BY\n tv.party_name,\n ti.item\nORDER BY\n lowest_historical_rate ASC;",
        },
        {
            "question": "What is the current financial position (Balance Sheet snapshot)?",
            "sql": "SELECT\n mg.primary_group,\n SUM(ml.closing_balance) AS total_closing_balance\nFROM mst_ledger AS ml\nJOIN mst_group AS mg\n ON ml._parent = mg.guid\nWHERE\n mg.is_revenue = 0\nGROUP BY\n mg.primary_group;",
        },
        {
            "question": "What is the trial balance for this financial year 2020?",
            "sql": 'WITH FinancialYearDates AS (\n SELECT\n value :: DATE AS period_from\n FROM config\n WHERE\n name = \'Period From\'\n), FinancialYearEndDates AS (\n SELECT\n value :: DATE AS period_to\n FROM config\n WHERE\n name = \'Period To\'\n)\nSELECT\n ml.name AS "Ledger Name",\n CASE\n WHEN (\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n ) <= 0\n THEN -(\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n )\n ELSE 0\n END AS "Debit",\n CASE\n WHEN (\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n ) > 0\n THEN (\n ml.opening_balance + COALESCE(SUM(ta.amount), 0)\n )\n ELSE 0\n END AS "Credit"\nFROM mst_ledger AS ml\nLEFT JOIN trn_accounting AS ta\n ON ml.guid = ta._ledger\nLEFT JOIN trn_voucher AS tv\n ON ta.guid = tv.guid\nLEFT JOIN FinancialYearDates AS fyd\n ON TRUE\nLEFT JOIN FinancialYearEndDates AS fyed\n ON TRUE\nWHERE\n tv.date IS NULL OR (\n tv.date >= fyd.period_from AND tv.date <= fyed.period_to\n )\nGROUP BY\n ml.guid,\n ml.name,\n ml.opening_balance\nORDER BY\n ml.name;',
        },
        {
            "question": "What is the list of interest accrued from late payments?",
            "sql": "SELECT\n tv.date,\n ml.name AS interest_ledger_name,\n tv.party_name,\n ta.amount AS accrued_interest_amount\nFROM trn_accounting AS ta\nJOIN trn_voucher AS tv\n ON ta.guid = tv.guid\nJOIN mst_ledger AS ml\n ON ta._ledger = ml.guid\nWHERE\n (\n ml.name ILIKE '%Interest%' OR ml.name ILIKE '%Finance Charge%'\n )\n AND ml.is_revenue = 1\n AND ta.amount > 0;",
        },
        {
            "question": "What is the total purchase value in 2019/05?",
            "sql": "SELECT\n SUM(-ti.amount)\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv\n ON ti.guid = tv.guid\nWHERE\n tv.voucher_type = 'Purchase' AND tv.date BETWEEN '2019-05-01' AND '2019-05-31';",
        },
        {
            "question": "What is the supplier-wise outstanding payment?",
            "sql": "SELECT\n ml.name AS supplier_name,\n ABS(ml.closing_balance) AS outstanding_payment_amount\nFROM mst_ledger AS ml\nJOIN mst_group AS mg\n ON ml._parent = mg.guid\nWHERE\n mg.primary_group = 'Sundry Creditors' AND ml.closing_balance < 0\nORDER BY\n supplier_name;",
        },
        {
            "question": "What is the statutory deduction (PF, ESI, PT) payable?",
            "sql": "SELECT\n SUM(ml.closing_balance) AS total_statutory_deductions_payable\nFROM\n mst_ledger AS ml\nWHERE\n ml.name ILIKE '%PF%'\n OR ml.name ILIKE '%ESI%'\n OR ml.name ILIKE '%Professional Tax%';",
        },
        {
            "question": "What is the average cost per item or batch?",
            "sql": "SELECT\n msi.name AS item_name,\n SUM(ABS(ti.amount)) AS total_value_of_inward_movements,\n SUM(ti.quantity) AS total_inward_quantity,\n CASE\n WHEN SUM(ti.quantity) = 0 THEN 0.0\n ELSE SUM(ABS(ti.amount)) / SUM(ti.quantity)\n END AS weighted_average_cost_per_unit\nFROM\n trn_inventory AS ti\nJOIN\n mst_stock_item AS msi ON ti._item = msi.guid\nWHERE\n ti.quantity > 0\nGROUP BY\n msi.name\nORDER BY\n msi.name;",
        },
        {
            "question": "What are the AMC contract costs and service visits recorded?",
            "sql": "SELECT\n tv.date,\n tv.voucher_number,\n ta.ledger AS amc_charge_ledger,\n ABS(ta.amount) AS amc_cost_amount,\n tc.costcentre AS associated_cost_centre\nFROM trn_voucher AS tv\nJOIN trn_accounting AS ta\n ON tv.guid = ta.guid\nLEFT JOIN trn_cost_centre AS tc\n ON tv.guid = tc.guid\n AND ta.ledger = tc.ledger\nWHERE\n ta.ledger = 'AMC Charges'\nORDER BY\n tv.date,\n tv.voucher_number;",
        },
        {
            "question": "What’s our total GST liability accumulated so far this year?",
            "sql": "SELECT SUM(CASE WHEN ml.name ILIKE '%output%' THEN ta.amount ELSE 0 END) AS total_liability, SUM(CASE WHEN ml.name ILIKE '%input%' THEN ABS(ta.amount) ELSE 0 END) AS total_itc, SUM(CASE WHEN ml.name ILIKE '%output%' THEN ta.amount ELSE 0 END) - SUM(CASE WHEN ml.name ILIKE '%input%' THEN ABS(ta.amount) ELSE 0 END) AS gst_liability FROM trn_accounting ta JOIN mst_ledger ml ON ta.ledger = ml.name JOIN trn_voucher tv ON ta.guid = tv.guid WHERE tv.date BETWEEN '2025-01-01' AND '2025-07-19' AND (ml.name ILIKE '%output%' OR ml.name ILIKE '%input%');",
        },
        {
            "question": "Monthly inventory turnover report",
            "sql": "SELECT\n EXTRACT(YEAR FROM tv.date) AS year,\n EXTRACT(MONTH FROM tv.date) AS month,\n msi.name AS item_name,\n SUM(CASE WHEN ti.quantity > 0 THEN ti.quantity ELSE 0 END) AS monthly_inflow_quantity,\n SUM(CASE WHEN ti.quantity > 0 THEN ti.amount ELSE 0 END) AS monthly_inflow_value,\n SUM(CASE WHEN ti.quantity < 0 THEN ti.quantity ELSE 0 END) AS monthly_outflow_quantity,\n SUM(CASE WHEN ti.quantity < 0 THEN ti.amount ELSE 0 END) AS monthly_outflow_value\nFROM trn_inventory AS ti\nJOIN trn_voucher AS tv\n ON ti.guid = tv.guid\nJOIN mst_stock_item AS msi\n ON ti._item = msi.guid\nWHERE\n tv.is_inventory_voucher = 1\nGROUP BY\n year,\n month,\n msi.name\nORDER BY\n year,\n month,\n msi.name;",
        },
    ]

    # Train with SQL examples
    for i, example in enumerate(sql_examples):
        try:
            vn.train(question=example["question"], sql=example["sql"])
            print(
                f"  ✓ Trained SQL example {i + 1}/{len(sql_examples)}: {example['question'][:50]}..."
            )
        except Exception as e:
            print(f"  ❌ Error training SQL example {i + 1}: {e}")

    # ========================================================================
    # 6. TRAIN WITH DOCUMENTATION / BUSINESS CONTEXT
    # ========================================================================
    # Add documentation to help Vanna understand your business domain
    # Format: vn.train(documentation="Your documentation text")

    print("\n6. Training with documentation...")
    documentation_items = [
        "A 'Voucher' represents a transaction. 'Sales' and 'Purchase' are types of vouchers.",
        "Ledgers with parent 'Sundry Debtors' are Customers. 'Sundry Creditors' are Suppliers.",
        "Negative amount in 'trn_accounting' and ledgers typically represents a Credit (Payable/Income), positive is Debit (Receivable/Expense), but always verify context.",
        "To find outstanding balance, check 'closing_balance' in 'mst_ledger'. Negative closing balance for Sundry Creditors means we owe them.",
        "GST Liability is calculated as Output Tax (Credit) - Input Tax (Debit).",
        "Stock items are linked via 'trn_inventory'. 'quantity' < 0 means Outward (Sales), 'quantity' > 0 means Inward (Purchase).",
    ]

    for i, doc in enumerate(documentation_items):
        try:
            vn.train(documentation=doc)
            print(f"  ✓ Trained documentation item {i + 1}/{len(documentation_items)}")
        except Exception as e:
            print(f"  ❌ Error training documentation: {e}")

    # ========================================================================
    # 7. SUMMARY
    # ========================================================================
    print("\n" + "=" * 60)
    print("✅ Training Complete!")
    print("=" * 60)
    print(f"  • Database Schema: {len(ddl_statements)} tables")
    print(f"  • SQL Examples: {len(sql_examples)} queries")
    # print(f"  • Documentation: {len(documentation_items)} items")
    print("\nThe model is now ready to generate SQL queries!")
    print("=" * 60)


if __name__ == "__main__":
    train_model()
