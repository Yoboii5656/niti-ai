"""
Vanna AI Training Script - Complete Training Data
==================================================
This script contains all cleaned SQL examples ready to train your Vanna AI model.

Usage:
1. Update database connection details
2. Update OpenAI API key
3. Run this script to train your model
"""

from vanna_pucho import VannaPucho
from config import Config
import sys
from db_connector import PostgresConnector

# ==============================================================================
# STEP 1: Initialize Vanna
# ==============================================================================

# Initialize with Pucho API configuration from Config class
vanna_config = {
    "pucho_api_key": Config.PUCHO_API_KEY,
    "pucho_api_url": Config.PUCHO_API_URL,
    "pucho_user_id": Config.PUCHO_USER_ID,
    "pucho_model": Config.PUCHO_MODEL,
    "model": Config.VANNA_MODEL_NAME,
}
vn = VannaPucho(config=vanna_config)

# Connect to your PostgreSQL (Supabase) database
# Credentials extracted from SUPABASE_CONNECTION_STRING
vn.connect_to_postgres(
    host="db.qzgqsrkyhoxccfzaelkr.supabase.co",
    dbname="postgres",
    user="postgres",
    password="Manav553655",
    port=5432,
)

# ==============================================================================
# STEP 2: Train with DDL (Automatic)
# ==============================================================================
print("\n2. Connecting to Supabase to extract schema...")
db = PostgresConnector(Config.SUPABASE_CONNECTION_STRING)
if not db.connect():
    print("❌ Failed to connect to database. Aborting training.")
    sys.exit(1)

ddl_statements = db.get_all_ddl()
db.disconnect()

print(f"Training with {len(ddl_statements)} database tables...")
for i, ddl in enumerate(ddl_statements):
    try:
        vn.train(ddl=ddl)
        print(f"✓ Trained table {i + 1}/{len(ddl_statements)}")
    except Exception as e:
        print(f"❌ Error training on DDL: {str(e)}")

# ==============================================================================
# STEP 3: Train with Business Documentation
# ==============================================================================

print("\nTraining with business documentation...")

vn.train(
    documentation="""
This is an ERP (Enterprise Resource Planning) database for accounting, 
inventory management, payroll, and GST compliance.

Key concepts:
- Master tables (mst_*) contain reference data
- Transaction tables (trn_*) contain business events
- All transactions start with trn_voucher as the header
- The system follows double-entry accounting principles
- GST (Goods and Services Tax) compliance for Indian taxation
"""
)

vn.train(
    documentation="""
Important table relationships:
- mst_ledger belongs to mst_group (via _parent)
- mst_stock_item belongs to mst_stock_group (via _parent)
- trn_voucher is the parent of all transaction tables
- trn_accounting contains ledger entries (debits/credits)
- trn_inventory contains stock movements
- Positive quantity in trn_inventory = purchase/inward
- Negative quantity in trn_inventory = sale/outward
"""
)

vn.train(
    documentation="""
Key business terms:
- Sundry Debtors = Customers who owe money (receivables)
- Sundry Creditors = Suppliers we owe money to (payables)
- voucher_type examples: Sales, Purchase, Receipt, Payment, Journal
- is_invoice = 1 means it's a GST invoice
- closing_balance: Current balance of ledger or stock item
- party_name: Customer or supplier name in a transaction
"""
)

# ==============================================================================
# STEP 4: Train with Question-SQL Pairs (Main Training Data)
# ==============================================================================

print("\nTraining with question-SQL pairs...")
vn.train(
    documentation="""
Key business terms and table structure:

VOUCHER TYPE FLAGS (trn_voucher table):
- is_invoice = 1: Sales Invoice or Purchase Invoice (billing document for goods/services sold or purchased)
- is_invoice = 0: Not an invoice (payment, receipt, delivery note, or order)

- is_accounting_voucher = 1: Accounting entry affecting ledger (Journal Entry, Payment, Receipt, Contra)
- is_accounting_voucher = 0: No direct accounting impact (inventory-only or order document)

- is_inventory_voucher = 1: Affects physical stock (Delivery Note, Goods Receipt, Stock Transfer, Stock Journal)
- is_inventory_voucher = 0: No inventory impact (purely financial transaction or order)

- is_order_voucher = 1: Order or Quotation (Sales Order, Purchase Order, Sales Quotation, Purchase Quotation)
- is_order_voucher = 0: Actual completed transaction (invoice, payment, delivery)

COMMON VOUCHER COMBINATIONS:
- Sales Invoice: is_invoice=1, is_accounting_voucher=1, is_inventory_voucher=0, is_order_voucher=0
- Delivery Note: is_invoice=0, is_accounting_voucher=0, is_inventory_voucher=1, is_order_voucher=0
- Payment Voucher: is_invoice=0, is_accounting_voucher=1, is_inventory_voucher=0, is_order_voucher=0
- Sales Order: is_invoice=0, is_accounting_voucher=0, is_inventory_voucher=0, is_order_voucher=1
- Complete Sales (invoice+inventory): is_invoice=1, is_accounting_voucher=1, is_inventory_voucher=1, is_order_voucher=0

LEDGER GROUPS (mst_ledger.parent):
- Sundry Debtors = Customers who owe money (accounts receivable)
- Sundry Creditors = Suppliers we owe money to (accounts payable)
- Cash-in-Hand = Cash accounts
- Bank Accounts = Bank accounts
- Direct Expenses = Direct operating expenses
- Indirect Expenses = Overhead and indirect expenses
- Direct Incomes = Revenue from primary business operations
- Indirect Incomes = Other income sources
- Fixed Assets = Long-term assets
- Current Assets = Short-term assets
- Current Liabilities = Short-term liabilities
- Loans (Liability) = Borrowed funds

OTHER KEY FIELDS:
- closing_balance: Current balance of ledger or stock item
- _party_name: Customer or supplier GUID in transaction (references mst_ledger.guid)
- quantity < 0 in trn_inventory: Sales/outward movement
- quantity > 0 in trn_inventory: Purchase/inward movement
- ti._item: Product/stock item GUID (references mst_stock_item.guid)
"""
)
# Complete list of training examples
training_data = [
    # Sales Analysis
    {
        "question": "What percentage of our sales were cash sales versus credit sales?",
        "sql": """
SELECT
    COALESCE(ROUND((SUM(CASE WHEN tv.party_name = 'Cash' THEN ta.amount ELSE 0 END) * 100.0) / 
        NULLIF(SUM(CASE WHEN tv.party_name = 'Cash' THEN ta.amount ELSE 0 END) + 
        SUM(CASE WHEN tv.party_name <> 'Cash' THEN ta.amount ELSE 0 END), 0), 2), 0.0) AS cash_sales_percentage,
    COALESCE(ROUND((SUM(CASE WHEN tv.party_name <> 'Cash' THEN ta.amount ELSE 0 END) * 100.0) / 
        NULLIF(SUM(CASE WHEN tv.party_name = 'Cash' THEN ta.amount ELSE 0 END) + 
        SUM(CASE WHEN tv.party_name <> 'Cash' THEN ta.amount ELSE 0 END), 0), 2), 0.0) AS credit_sales_percentage
FROM trn_voucher tv
JOIN trn_accounting ta ON tv.guid = ta.guid
WHERE tv.voucher_type = 'Sales' AND ta.amount > 0
""",
    },
    {
        "question": "Party wise Products wise Sale report",
        "sql": """
SELECT
    ml.name AS party_name,
    msi.name AS product_name,
    tv.voucher_type,
    SUM(ti.quantity) AS total_quantity,
    SUM(ti.amount) AS total_amount
FROM trn_voucher tv
JOIN trn_inventory ti ON tv.guid = ti.guid
JOIN mst_stock_item msi ON ti._item = msi.guid
JOIN mst_ledger ml ON tv._party_name = ml.guid
WHERE tv.voucher_type IN ('Sales', 'Purchase')
GROUP BY ml.name, msi.name, tv.voucher_type
ORDER BY ml.name, msi.name, tv.voucher_type
""",
    },
    {
        "question": "Product wise Party wise Purchase Report",
        "sql": """
SELECT
    ml.name AS party_name,
    msi.name AS product_name,
    mvt.name AS voucher_type,
    SUM(ti.quantity) AS total_quantity,
    SUM(ti.amount) AS total_amount
FROM trn_voucher tv
JOIN trn_inventory ti ON tv.guid = ti.guid
JOIN mst_stock_item msi ON ti._item = msi.guid
JOIN mst_ledger ml ON tv._party_name = ml.guid
JOIN mst_vouchertype mvt ON tv._voucher_type = mvt.guid
WHERE mvt.name IN ('Sales', 'Purchase')
GROUP BY ml.name, msi.name, mvt.name
ORDER BY ml.name, msi.name, mvt.name
""",
    },
    # Stock/Inventory Queries
    {
        "question": "What's the total stock value we're holding across all items right now?",
        "sql": "SELECT -SUM(closing_value) FROM mst_stock_item",
    },
    {
        "question": "Which five items are our fastest-selling, and how much stock do we have of each?",
        "sql": """
SELECT
    msi.name AS item_name,
    SUM(ABS(ti.quantity)) AS total_quantity_sold,
    msi.closing_balance AS current_stock
FROM trn_inventory ti
JOIN mst_stock_item msi ON ti._item = msi.guid
WHERE ti.quantity < 0
GROUP BY msi.guid, msi.name, msi.closing_balance
ORDER BY total_quantity_sold DESC
LIMIT 5
""",
    },
    {
        "question": "Which items are slow-moving or obsolete?",
        "sql": """
SELECT name
FROM mst_stock_item
WHERE guid NOT IN (
    SELECT DISTINCT _item
    FROM trn_inventory ti
    JOIN trn_voucher tv ON ti.guid = tv.guid
    WHERE tv.date >= CURRENT_DATE - INTERVAL '180 days'
)
""",
    },
    {
        "question": "Show me products with zero movement in last 2 years",
        "sql": """
SELECT msi.name
FROM mst_stock_item msi
WHERE msi.guid NOT IN (
    SELECT DISTINCT ti._item
    FROM trn_inventory ti
    JOIN trn_voucher tv ON ti.guid = tv.guid
    WHERE tv.date BETWEEN '2020-04-01' AND '2021-03-31'
)
""",
    },
    {
        "question": "Are there any stock discrepancies or negative stock reports?",
        "sql": """
SELECT name, closing_balance
FROM mst_stock_item
WHERE closing_balance < 0
""",
    },
    {
        "question": "Which inventory items currently have fewer than 10 units in stock?",
        "sql": """
SELECT name, closing_balance
FROM mst_stock_item
WHERE closing_balance < 10
""",
    },
    {
        "question": "Show me all items that currently have zero stock on hand",
        "sql": """
SELECT name
FROM mst_stock_item
WHERE closing_balance = 0
""",
    },
    # Customer/Debtor Queries
    {
        "question": "How much outstanding is pending from each customer?",
        "sql": """
SELECT
    ml.name AS customer_name,
    ABS(ml.closing_balance) AS outstanding_amount
FROM mst_ledger ml
JOIN mst_group mg ON ml._parent = mg.guid
WHERE mg.name = 'Sundry Debtors' AND ml.closing_balance < 0
""",
    },
    {
        "question": "Show me customers with outstanding credit balance",
        "sql": """
SELECT
    ml.name AS ledger_name,
    ABS(ml.closing_balance) AS credit_balance
FROM mst_ledger ml
JOIN mst_group mg ON ml._parent = mg.guid
WHERE mg.primary_group = 'Sundry Debtors' AND ml.closing_balance > 0
ORDER BY ml.name
""",
    },
    {
        "question": "What's the total amount our customers owe us as of today?",
        "sql": """
WITH CustomerLedgers AS (
    SELECT guid, opening_balance
    FROM mst_ledger
    WHERE parent = 'DISTRIBUTORS'
),
TransactionAmounts AS (
    SELECT ta._ledger, SUM(ta.amount) AS ledger_transaction_amount
    FROM trn_accounting ta
    JOIN trn_voucher tv ON ta.guid = tv.guid
    WHERE tv.date <= CURRENT_DATE
    AND ta._ledger IN (SELECT guid FROM CustomerLedgers)
    GROUP BY ta._ledger
)
SELECT -SUM(COALESCE(cl.opening_balance, 0) + COALESCE(ta.ledger_transaction_amount, 0)) AS total_amount_owed
FROM CustomerLedgers cl
LEFT JOIN TransactionAmounts ta ON cl.guid = ta._ledger
""",
    },
    {
        "question": "List of Customers No Transaction in Last 180 days",
        "sql": """
SELECT L.name
FROM mst_ledger L
WHERE L.parent = 'DISTRIBUTORS'
AND NOT EXISTS (
    SELECT 1 FROM trn_voucher T
    WHERE T._party_name = L.guid
    AND T.date >= CURRENT_DATE - INTERVAL '180 days'
)
""",
    },
    # Supplier/Creditor Queries
    {
        "question": "What is the supplier-wise outstanding payment?",
        "sql": """
SELECT
    ml.name AS supplier_name,
    ABS(ml.closing_balance) AS outstanding_payment_amount
FROM mst_ledger ml
JOIN mst_group mg ON ml._parent = mg.guid
WHERE mg.primary_group = 'Sundry Creditors' AND ml.closing_balance < 0
ORDER BY supplier_name
""",
    },
    {
        "question": "List all suppliers with negative balance",
        "sql": """
SELECT name, closing_balance
FROM mst_ledger
WHERE parent = 'Sundry Creditors' AND closing_balance < 0
""",
    },
    {
        "question": "How much do we owe to creditors?",
        "sql": """
SELECT 
    ml.name as creditor_name,
    ml.opening_balance,
    COALESCE(trans.net_amount, 0) as net_transactions,
    (ml.opening_balance + COALESCE(trans.net_amount, 0)) as outstanding_amount
FROM mst_ledger ml
LEFT JOIN (
    SELECT 
        ta.ledger,
        SUM(ta.amount) as net_amount
    FROM trn_accounting ta
    JOIN trn_voucher tv ON ta.guid = tv.guid
    WHERE tv.is_order_voucher = 0 
    AND tv.is_inventory_voucher = 0
    AND EXTRACT(YEAR FROM tv.date) = 2021
    GROUP BY ta.ledger
) trans ON ml.name = trans.ledger
WHERE ml.parent = 'Sundry Creditors'
AND (ml.opening_balance + COALESCE(trans.net_amount, 0)) != 0 
ORDER BY outstanding_amount DESC
""",
    },
    {
        "question": "Which suppliers are frequently used and at what terms?",
        "sql": """
SELECT
    ml.name AS supplier_name,
    COUNT(tv.guid) AS number_of_transactions,
    ml.bill_credit_period AS default_ledger_credit_period,
    STRING_AGG(DISTINCT tb.bill_credit_period::text, ', ' ORDER BY tb.bill_credit_period::text) AS transaction_credit_periods_observed
FROM trn_voucher tv
JOIN mst_ledger ml ON tv._party_name = ml.guid
LEFT JOIN trn_bill tb ON tv.guid = tb.guid AND tv._party_name = tb._ledger
WHERE tv.voucher_type LIKE '%Purchase%' 
   OR (tv.voucher_type LIKE '%Order%' AND tv.is_order_voucher = 1)
GROUP BY ml.guid, ml.name, ml.bill_credit_period
ORDER BY number_of_transactions DESC
""",
    },
    {
        "question": "Which suppliers gave the lowest rates historically?",
        "sql": """
SELECT
    tv.party_name AS supplier_name,
    ti.item AS item_name,
    MIN(ti.rate) AS lowest_historical_rate
FROM trn_voucher tv
JOIN trn_inventory ti ON tv.guid = ti.guid
WHERE tv.voucher_type = 'Purchase Order'
GROUP BY tv.party_name, ti.item
ORDER BY lowest_historical_rate ASC
""",
    },
    # Financial/Ledger Queries
    {
        "question": "What are the total receivables and payables?",
        "sql": """
SELECT
    SUM(CASE WHEN ml.closing_balance < 0 THEN ABS(ml.closing_balance) ELSE 0 END) AS total_receivables,
    SUM(CASE WHEN mg.name = 'Current Liabilities' AND ml.closing_balance > 0 THEN ml.closing_balance ELSE 0 END) AS total_payables
FROM mst_ledger ml
LEFT JOIN mst_group mg ON ml._parent = mg.guid
""",
    },
    {
        "question": "What is the current fund position (cash & bank)?",
        "sql": """
SELECT SUM(ml.closing_balance) AS current_fund_position
FROM mst_ledger ml
WHERE ml.parent IN ('Cash-in-Hand', 'Bank Accounts', 'Bank OD A/c', 'Bank Current A/c', 'Bank Savings A/c')
""",
    },
    {
        "question": "What is the balance in the Cash ledger?",
        "sql": """
WITH monthly_cash AS (
    SELECT 
        EXTRACT(YEAR FROM tv.date) as year, 
        EXTRACT(MONTH FROM tv.date) as month, 
        TO_CHAR(tv.date, 'Month') as month_name, 
        SUM(ta.amount) as net_amount
    FROM trn_accounting ta
    JOIN trn_voucher tv ON ta.guid = tv.guid
    JOIN mst_ledger ml ON ta.ledger = ml.name
    WHERE tv.is_order_voucher = 0
    AND tv.is_inventory_voucher = 0
    AND ml.name = 'Cash'
    AND tv.date BETWEEN '2020-04-01' AND '2021-03-31'
    GROUP BY EXTRACT(YEAR FROM tv.date), EXTRACT(MONTH FROM tv.date), TO_CHAR(tv.date, 'Month')
), 
opening_balance AS (
    SELECT opening_balance as cash_opening 
    FROM mst_ledger 
    WHERE name = 'Cash'
)
SELECT 
    month_name, 
    year, 
    month, 
    net_amount, 
    (SELECT cash_opening FROM opening_balance) + 
    SUM(net_amount) OVER (ORDER BY year, month ROWS UNBOUNDED PRECEDING) as closing_balance
FROM monthly_cash
ORDER BY year, month
""",
    },
    {
        "question": "What's the closing balance for the Bank account?",
        "sql": """
SELECT name, closing_balance
FROM mst_ledger
WHERE bank_account_number IS NOT NULL AND bank_account_number != ''
""",
    },
    {
        "question": "Give me a list of all ledger balances",
        "sql": """
SELECT name, closing_balance
FROM mst_ledger
""",
    },
    {
        "question": "Which ledgers have negative balances?",
        "sql": """
SELECT name, closing_balance
FROM mst_ledger
WHERE closing_balance < 0
""",
    },
    {
        "question": "What is the opening and closing balance of bank and cash accounts?",
        "sql": """
SELECT
    name AS account_name,
    opening_balance,
    closing_balance
FROM mst_ledger
WHERE (bank_account_number IS NOT NULL AND bank_account_number != '')
   OR (name ILIKE '%cash%' AND (bank_account_number IS NULL OR bank_account_number = ''))
ORDER BY name
""",
    },
    # Financial Reports
    {
        "question": "Show me the Trial Balance for March",
        "sql": """
SELECT
    ml.name AS "Ledger Name",
    CASE 
        WHEN (ml.opening_balance + COALESCE(SUM(ta.amount), 0)) <= 0 
        THEN -(ml.opening_balance + COALESCE(SUM(ta.amount), 0))
        ELSE 0
    END AS "Debit",
    CASE 
        WHEN (ml.opening_balance + COALESCE(SUM(ta.amount), 0)) > 0 
        THEN (ml.opening_balance + COALESCE(SUM(ta.amount), 0))
        ELSE 0
    END AS "Credit"
FROM mst_ledger ml
LEFT JOIN trn_accounting ta ON ml.guid = ta._ledger
LEFT JOIN trn_voucher tv ON ta.guid = tv.guid
WHERE tv.date IS NULL OR tv.date <= '2021-03-31'
GROUP BY ml.guid, ml.name, ml.opening_balance
ORDER BY ml.name
""",
    },
    {
        "question": "What is the current financial position (Balance Sheet snapshot)?",
        "sql": """
SELECT
    mg.primary_group,
    SUM(ml.closing_balance) AS total_closing_balance
FROM mst_ledger ml
JOIN mst_group mg ON ml._parent = mg.guid
WHERE mg.is_revenue = 0
GROUP BY mg.primary_group
""",
    },
    {
        "question": "Show me total income for this year",
        "sql": """
SELECT 
    ml.parent as group_name,
    COUNT(*) as direct_ledgers,
    STRING_AGG(ml.name, ', ') as ledger_names,
    SUM(closing_balance) as total_closing_balance
FROM mst_ledger ml
LEFT JOIN (
    SELECT 
        ta.ledger,
        SUM(ta.amount) as net_amount
    FROM trn_accounting ta
    JOIN trn_voucher tv ON ta.guid = tv.guid
    WHERE tv.is_order_voucher = 0
    AND tv.is_inventory_voucher = 0
    AND EXTRACT(YEAR FROM tv.date) = 2021
    GROUP BY ta.ledger
) trans ON ml.name = trans.ledger
WHERE ml.parent IN ('Sales Accounts', 'Direct Incomes', 'Indirect Incomes')
GROUP BY ml.parent
ORDER BY total_closing_balance DESC
""",
    },
    {
        "question": "How much revenue have we booked in this financial year?",
        "sql": """
WITH FinancialYear AS (
    SELECT value AS period_from FROM config WHERE name = 'Period From'
), 
FinancialYearEnd AS (
    SELECT value AS period_to FROM config WHERE name = 'Period To'
)
SELECT SUM(ta.amount) AS total_revenue
FROM trn_accounting ta
JOIN trn_voucher tv ON ta.guid = tv.guid
JOIN mst_ledger ml ON ta._ledger = ml.guid
JOIN mst_group mg ON ml._parent = mg.guid
JOIN FinancialYear fy ON tv.date >= fy.period_from::DATE
JOIN FinancialYearEnd fye ON tv.date <= fye.period_to::DATE
WHERE mg.is_revenue = 1 AND ta.amount > 0
""",
    },
    # Expense Queries
    {
        "question": "How much did we spend last month?",
        "sql": """
SELECT SUM(ABS(ta.amount))
FROM trn_accounting ta
JOIN trn_voucher tv ON ta.guid = tv.guid
WHERE tv.date >= DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month')
AND tv.date < DATE_TRUNC('month', CURRENT_DATE)
AND tv.voucher_type IN ('Payment', 'Purchase')
AND ta.amount < 0
""",
    },
    {
        "question": "What are the top expenses this month?",
        "sql": """
SELECT 
    ml.name AS ledger_name, 
    SUM(CASE WHEN ta.amount < 0 THEN ABS(ta.amount) ELSE 0 END) AS total_debit, 
    SUM(CASE WHEN ta.amount > 0 THEN ta.amount ELSE 0 END) AS total_credit, 
    SUM(ta.amount) AS net_amount
FROM mst_ledger ml
LEFT JOIN (
    SELECT ta.ledger, ta.amount
    FROM trn_accounting ta
    JOIN trn_voucher tv ON ta.guid = tv.guid
    WHERE tv.is_order_voucher = 0
    AND tv.is_inventory_voucher = 0
    AND tv.date >= DATE_TRUNC('month', CURRENT_DATE)
    AND tv.date < DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month'
) ta ON ml.name = ta.ledger
WHERE ml.parent = 'Indirect Expenses'
GROUP BY ml.name
HAVING SUM(CASE WHEN ta.amount < 0 THEN ABS(ta.amount) ELSE 0 END) > 0 
    OR SUM(CASE WHEN ta.amount > 0 THEN ta.amount ELSE 0 END) > 0
ORDER BY total_debit DESC
""",
    },
    # Voucher Queries
    {
        "question": "Show all vouchers for today",
        "sql": """
SELECT *
FROM trn_voucher
WHERE date = CURRENT_DATE
""",
    },
    {
        "question": "List all purchase vouchers for April",
        "sql": """
SELECT guid, alterid, date, voucher_type, voucher_number, reference_number, party_name, is_invoice
FROM trn_voucher
WHERE voucher_type = 'Purchase' AND EXTRACT(MONTH FROM date) = 4
""",
    },
    {
        "question": "Show me all journal entries made yesterday",
        "sql": """
SELECT
    tv.voucher_number,
    tv.date,
    tv.narration,
    tv.party_name
FROM trn_voucher tv
JOIN mst_vouchertype mv ON tv._voucher_type = mv.guid
WHERE mv.name = 'Journal' AND tv.date = CURRENT_DATE - INTERVAL '1 day'
""",
    },
    {
        "question": "How many payment vouchers did we process last month?",
        "sql": """
SELECT COUNT(*)
FROM trn_voucher
WHERE voucher_type = 'Payment' 
AND date >= DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month') 
AND date < DATE_TRUNC('month', CURRENT_DATE)
""",
    },
    {
        "question": "Which single customer invoice was the highest in value this year?",
        "sql": """
SELECT
    tv.voucher_number,
    tv.date,
    tv.party_name,
    ABS(ta.amount) AS invoice_value
FROM trn_voucher tv
JOIN trn_accounting ta ON tv.guid = ta.guid
WHERE tv.date BETWEEN (SELECT value::DATE FROM config WHERE name = 'Period From') 
    AND (SELECT value::DATE FROM config WHERE name = 'Period To')
AND tv.is_invoice = 1
AND ta.ledger = tv.party_name
AND ta.amount < 0
ORDER BY ABS(ta.amount) DESC
LIMIT 1
""",
    },
    # Daily/Monthly Reports
    {
        "question": "Daily cash collection from customers",
        "sql": """
SELECT
    tv.date AS collection_date,
    SUM(ABS(ta.amount)) AS total_cash_collection
FROM trn_voucher tv
JOIN trn_accounting ta ON tv.guid = ta.guid
JOIN mst_ledger ml ON ta._ledger = ml.guid
JOIN mst_group mg ON ml._parent = mg.guid
WHERE tv.voucher_type = 'Receipt' 
AND mg.name = 'Cash-in-hand' 
AND ta.amount < 0
GROUP BY tv.date
ORDER BY tv.date
""",
    },
    {
        "question": "Show a month-wise sales summary between 1st April 2020 and 31st March 2021",
        "sql": """
WITH tbl_date_list AS (
    SELECT generate_series(DATE '2020-04-01', DATE '2021-03-31', INTERVAL '1 day')::date AS value
), 
tbl_year_month_list AS (
    SELECT 
        EXTRACT(YEAR FROM value)::int AS year, 
        EXTRACT(MONTH FROM value)::int AS month
    FROM tbl_date_list
    GROUP BY EXTRACT(YEAR FROM value), EXTRACT(MONTH FROM value)
), 
tbl_daily_sales AS (
    SELECT 
        EXTRACT(YEAR FROM v.date)::int AS year, 
        EXTRACT(MONTH FROM v.date)::int AS month, 
        SUM(a.amount) AS amount
    FROM trn_accounting a
    JOIN trn_voucher v ON v.guid = a.guid
    JOIN mst_ledger l ON l.name = a.ledger
    JOIN mst_group g ON g.name = l.parent
    WHERE g.primary_group = 'Sales Accounts'
    AND v.date BETWEEN DATE '2020-04-01' AND DATE '2021-03-31'
    GROUP BY EXTRACT(YEAR FROM v.date), EXTRACT(MONTH FROM v.date)
)
SELECT 
    l.year, 
    l.month, 
    COALESCE(s.amount,0) AS amount
FROM tbl_year_month_list l
LEFT JOIN tbl_daily_sales s ON l.year=s.year AND l.month=s.month
ORDER BY l.year, l.month
""",
    },
    {
        "question": "Monthly inventory turnover report",
        "sql": """
SELECT
    EXTRACT(YEAR FROM tv.date) AS year,
    EXTRACT(MONTH FROM tv.date) AS month,
    msi.name AS item_name,
    SUM(CASE WHEN ti.quantity > 0 THEN ti.quantity ELSE 0 END) AS monthly_inflow_quantity,
    SUM(CASE WHEN ti.quantity > 0 THEN ti.amount ELSE 0 END) AS monthly_inflow_value,
    SUM(CASE WHEN ti.quantity < 0 THEN ti.quantity ELSE 0 END) AS monthly_outflow_quantity,
    SUM(CASE WHEN ti.quantity < 0 THEN ti.amount ELSE 0 END) AS monthly_outflow_value
FROM trn_inventory ti
JOIN trn_voucher tv ON ti.guid = tv.guid
JOIN mst_stock_item msi ON ti._item = msi.guid
WHERE tv.is_inventory_voucher = 1
GROUP BY year, month, msi.name
ORDER BY year, month, msi.name
""",
    },
    # GST Queries
    {
        "question": "What's our total GST liability accumulated so far this year?",
        "sql": """
SELECT 
    SUM(CASE WHEN ml.name ILIKE '%output%' THEN ta.amount ELSE 0 END) AS total_liability, 
    SUM(CASE WHEN ml.name ILIKE '%input%' THEN ABS(ta.amount) ELSE 0 END) AS total_itc, 
    SUM(CASE WHEN ml.name ILIKE '%output%' THEN ta.amount ELSE 0 END) - 
    SUM(CASE WHEN ml.name ILIKE '%input%' THEN ABS(ta.amount) ELSE 0 END) AS gst_liability
FROM trn_accounting ta
JOIN mst_ledger ml ON ta.ledger = ml.name
JOIN trn_voucher tv ON ta.guid = tv.guid
WHERE tv.date BETWEEN DATE_TRUNC('year', CURRENT_DATE) AND CURRENT_DATE
AND (ml.name ILIKE '%output%' OR ml.name ILIKE '%input%')
""",
    },
    # Item-Specific Queries
    {
        "question": "Stock position of a specific item",
        "sql": """
SELECT closing_balance
FROM mst_stock_item
WHERE name = 'Mustard Oil 5 L (J)'
""",
    },
    {
        "question": "Recent transaction history of an item",
        "sql": """
SELECT
    tv.date,
    tv.voucher_type,
    tv.voucher_number,
    tv.party_name,
    ti.quantity,
    ti.rate,
    ti.amount,
    ti.godown
FROM trn_inventory ti
JOIN trn_voucher tv ON ti.guid = tv.guid
WHERE ti.item = 'INSTANT WHEAT DALIA 250GM-T'
ORDER BY tv.date DESC
""",
    },
    {
        "question": "Show me latest 5 sales of an item",
        "sql": """
SELECT
    tv.date,
    tv.voucher_number,
    msi.name AS item_name,
    ti.quantity,
    ti.rate,
    ti.amount,
    tv.party_name
FROM mst_stock_item msi
INNER JOIN trn_inventory ti ON msi.guid = ti._item
INNER JOIN trn_voucher tv ON ti.guid = tv.guid
WHERE msi.name = 'AASTHA AGARBATTI PATCHOULI - 75 GM' 
AND ti.quantity < 0
ORDER BY tv.date DESC
LIMIT 5
""",
    },
    {
        "question": "Display recent purchase entries for an item",
        "sql": """
SELECT
    tv.date AS voucher_date,
    tv.voucher_type,
    tv.voucher_number,
    tv.party_name,
    msi.name AS item_name,
    ti.quantity,
    ti.rate,
    ti.amount,
    ti.godown
FROM trn_voucher tv
JOIN trn_inventory ti ON tv.guid = ti.guid
JOIN mst_stock_item msi ON ti._item = msi.guid
WHERE msi.name = 'Kesh Kanti Hair Oil 120ml' 
AND ti.quantity > 0
ORDER BY tv.date DESC
""",
    },
    {
        "question": "Top 10 Product Sales",
        "sql": """
SELECT
    msi.name,
    SUM(ti.amount) AS total_sales_value
FROM trn_inventory ti
JOIN mst_stock_item msi ON ti._item = msi.guid
WHERE ti.quantity < 0
GROUP BY msi.name
ORDER BY total_sales_value DESC
LIMIT 10
""",
    },
    # Payment Performance
    {
        "question": "Party wise Payment Performance Reports",
        "sql": """
SELECT 
    ml.name AS party_name,
    SUM(CASE WHEN mvt.name = 'Receipt' THEN -ta.amount ELSE 0 END) AS total_received,
    SUM(CASE WHEN mvt.name = 'Payment' THEN ta.amount ELSE 0 END) AS total_paid
FROM trn_voucher tv
JOIN trn_accounting ta ON tv.guid = ta.guid
JOIN mst_ledger ml ON ta._ledger = ml.guid
JOIN mst_vouchertype mvt ON tv._voucher_type = mvt.guid
WHERE tv.date >= '2020-04-01' AND tv.date <= '2021-03-31'
AND mvt.name IN ('Receipt', 'Payment')
AND ta._ledger = tv._party_name
GROUP BY ml.name
ORDER BY ml.name
""",
    },
    {
        "question": "Top 10 Customers Payment Performance Report",
        "sql": """
SELECT
    ml.name AS customer_name,
    SUM(-ta.amount) AS total_payment_received
FROM trn_voucher tv
JOIN trn_accounting ta ON tv.guid = ta.guid
JOIN mst_ledger ml ON ta._ledger = ml.guid
JOIN mst_vouchertype mvt ON tv._voucher_type = mvt.guid
WHERE tv.date >= '2020-04-01' AND tv.date <= '2021-03-31'
AND mvt.name = 'Receipt'
AND ta._ledger = tv._party_name
GROUP BY ml.name
ORDER BY total_payment_received DESC
LIMIT 10
""",
    },
    # Stock Movement Queries
    {
        "question": "What's the total quantity of stock that came in this month?",
        "sql": """
SELECT SUM(ti.quantity)
FROM trn_inventory ti
JOIN trn_voucher tv ON ti.guid = tv.guid
WHERE tv.date >= DATE_TRUNC('month', CURRENT_DATE) 
AND tv.date < DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month' 
AND ti.quantity > 0
""",
    },
    {
        "question": "What's the total quantity of stock that went out (sales) this month?",
        "sql": """
SELECT SUM(ABS(ti.quantity))
FROM trn_inventory ti
JOIN trn_voucher tv ON ti.guid = tv.guid
WHERE tv.date >= DATE_TRUNC('month', CURRENT_DATE) 
AND tv.date < DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month' 
AND ti.quantity < 0
""",
    },
    {
        "question": "What are the stock transfers between godowns?",
        "sql": """
WITH InventoryMovements AS (
    SELECT
        ti.guid,
        ti._item,
        ti.quantity,
        ti.godown
    FROM trn_inventory ti
    WHERE ti.godown IS NOT NULL AND ti.godown != ''
),
TransferCandidates AS (
    SELECT
        im1.guid,
        im1._item,
        im1.godown AS source_godown,
        im2.godown AS destination_godown,
        ABS(im1.quantity) AS transfer_quantity
    FROM InventoryMovements im1
    JOIN InventoryMovements im2 
        ON im1.guid = im2.guid
        AND im1._item = im2._item
    WHERE im1.godown != im2.godown
    AND im1.quantity < 0
    AND im2.quantity > 0
    AND ABS(im1.quantity) = im2.quantity
)
SELECT
    tv.date,
    tv.voucher_number,
    msi.name AS item_name,
    tc.transfer_quantity,
    tc.source_godown,
    tc.destination_godown
FROM TransferCandidates tc
JOIN trn_voucher tv ON tc.guid = tv.guid
JOIN mst_stock_item msi ON tc._item = msi.guid
ORDER BY tv.date, tv.voucher_number, item_name
""",
    },
    # Outstanding Bills
    {
        "question": "Show the outstanding bills report with overdue days",
        "sql": """
WITH bill_combined AS (
    SELECT 
        bill_date AS date,
        ledger,
        name,
        opening_balance AS amount,
        'New Ref' AS billtype,
        bill_credit_period
    FROM mst_opening_bill_allocation
    UNION ALL
    SELECT 
        v.date,
        b.ledger,
        b.name,
        b.amount,
        b.billtype,
        b.bill_credit_period
    FROM trn_bill b
    JOIN trn_voucher v ON v.guid = b.guid
), 
tbl_newref AS (
    SELECT * FROM bill_combined WHERE billtype IN ('New Ref','Advance')
), 
tbl_agstref AS (
    SELECT * FROM bill_combined WHERE billtype IN ('Agst Ref')
), 
tbl_outstanding AS (
    SELECT 
        nr.ledger,
        nr.name,
        COALESCE(MAX(nr.amount),0) AS billed_amount,
        COALESCE(SUM(ar.amount),0) AS adjusted_amount,
        (COALESCE(MAX(nr.amount),0)+COALESCE(SUM(ar.amount),0)) AS outstanding_amount,
        (CURRENT_DATE - MAX(nr.date))::INTEGER - MAX(nr.bill_credit_period) AS overdue_days,
        MAX(nr.date) + (MAX(nr.bill_credit_period) || ' days')::INTERVAL AS overdue_date,
        (CURRENT_DATE - MAX(nr.date))::INTEGER AS oustanding_days,
        MAX(nr.date) AS bill_date,
        MAX(nr.bill_credit_period) AS bill_credit_period
    FROM tbl_newref nr
    LEFT JOIN tbl_agstref ar ON nr.ledger=ar.ledger AND nr.name=ar.name
    GROUP BY nr.ledger,nr.name
)
SELECT 
    bill_date AS date,
    name AS ref_number,
    ledger AS party_name,
    outstanding_amount AS pending_amount,
    overdue_date AS due_on,
    overdue_days AS overdue_by_days
FROM tbl_outstanding
WHERE outstanding_amount>0
ORDER BY overdue_days DESC
""",
    },
    # Cash Flow
    {
        "question": "Which months experienced negative cash flow?",
        "sql": """
SELECT
    EXTRACT(YEAR FROM tv.date) AS year,
    EXTRACT(MONTH FROM tv.date) AS month
FROM trn_accounting ta
JOIN trn_voucher tv ON ta.guid = tv.guid
WHERE ta._ledger = (SELECT guid FROM mst_ledger WHERE name = 'Cash' LIMIT 1)
GROUP BY EXTRACT(YEAR FROM tv.date), EXTRACT(MONTH FROM tv.date)
HAVING SUM(ta.amount) > 0
ORDER BY year, month
""",
    },
]

# Train with all examples
print(f"Training with {len(training_data)} question-SQL pairs...")
for i, example in enumerate(training_data, 1):
    try:
        vn.train(question=example["question"], sql=example["sql"])
        print(f"✓ {i}/{len(training_data)}: {example['question'][:60]}...")
    except Exception as e:
        print(f"✗ Error on question {i}: {str(e)}")

# ==============================================================================
# STEP 5: Test Your Model
# ==============================================================================

print("\n" + "=" * 80)
print("TRAINING COMPLETE!")
print("=" * 80)

# Test queries
test_questions = [
    "What is the total sales for this month?",
    "Show me items with low stock",
    "Which customers owe us money?",
    "What is the balance in Cash ledger?",
    "Top 10 selling products",
]

print("\nTesting with sample questions:")
for question in test_questions:
    try:
        print(f"\nQ: {question}")
        sql = vn.generate_sql(question)
        print(f"Generated SQL: {sql[:100]}...")
    except Exception as e:
        print(f"Error: {str(e)}")

print("\n" + "=" * 80)
print("You can now use vn.ask('your question') to query your database!")
print("=" * 80)

# ==============================================================================
# STEP 6: Save Training Summary
# ==============================================================================

training_summary = vn.get_training_data()
print(f"\nTotal training examples in database: {len(training_summary)}")

print("""
Next Steps:
1. Test with more questions
2. Add more training examples for queries that don't work well
3. Remove bad training examples using: vn.remove_training_data(id='...')
4. Create a simple web interface using Streamlit or Flask
""")
