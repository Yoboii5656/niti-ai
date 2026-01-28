"""
Script to train Vanna AI with database schema, SQL examples, and Q&A pairs
"""

from vanna_ollama import VannaOllama
from config import Config
from db_connector import PostgresConnector
import os


def train_model():
    print("=== Training Vanna AI Model ===")

    # 1. Initialize Vanna
    print("\n1. Initializing Vanna...")
    vanna_config = {
        "ollama_api_url": Config.OLLAMA_API_URL,
        "ollama_model": Config.OLLAMA_MODEL,
        "model": Config.VANNA_MODEL_NAME,
    }
    vn = VannaOllama(config=vanna_config)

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
