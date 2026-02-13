-- === voucher children reference: child.guid -> trn_voucher.guid (cascade delete) ===
ALTER TABLE trn_accounting
  ADD CONSTRAINT fk_trn_accounting_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_inventory
  ADD CONSTRAINT fk_trn_inventory_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_cost_centre
  ADD CONSTRAINT fk_trn_cost_centre_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_cost_category_centre
  ADD CONSTRAINT fk_trn_cost_category_centre_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_cost_inventory_category_centre
  ADD CONSTRAINT fk_trn_cost_inventory_category_centre_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_bill
  ADD CONSTRAINT fk_trn_bill_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_bank
  ADD CONSTRAINT fk_trn_bank_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_batch
  ADD CONSTRAINT fk_trn_batch_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_inventory_accounting
  ADD CONSTRAINT fk_trn_inventory_accounting_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_employee
  ADD CONSTRAINT fk_trn_employee_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_payhead
  ADD CONSTRAINT fk_trn_payhead_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;

ALTER TABLE trn_attendance
  ADD CONSTRAINT fk_trn_attendance_voucher
  FOREIGN KEY (guid) REFERENCES trn_voucher(guid)
  ON UPDATE CASCADE ON DELETE CASCADE NOT VALID;


-- === trn_voucher -> mst_vouchertype, mst_ledger (voucher type and party) ===
ALTER TABLE trn_voucher
  ADD CONSTRAINT fk_trn_voucher_vouchertype
  FOREIGN KEY (_voucher_type) REFERENCES mst_vouchertype(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_voucher
  ADD CONSTRAINT fk_trn_voucher_partyname_ledger
  FOREIGN KEY (_party_name) REFERENCES mst_ledger(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;


-- === ledger references from transaction rows ===
ALTER TABLE trn_accounting
  ADD CONSTRAINT fk_trn_accounting__ledger_mstledger
  FOREIGN KEY (_ledger) REFERENCES mst_ledger(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_bill
  ADD CONSTRAINT fk_trn_bill__ledger_mstledger
  FOREIGN KEY (_ledger) REFERENCES mst_ledger(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_bank
  ADD CONSTRAINT fk_trn_bank__ledger_mstledger
  FOREIGN KEY (_ledger) REFERENCES mst_ledger(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_inventory_accounting
  ADD CONSTRAINT fk_trn_inventory_accounting__ledger_mstledger
  FOREIGN KEY (_ledger) REFERENCES mst_ledger(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;


-- === stock item & godown references ===
ALTER TABLE trn_inventory
  ADD CONSTRAINT fk_trn_inventory__item_mst_stock_item
  FOREIGN KEY (_item) REFERENCES mst_stock_item(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_inventory
  ADD CONSTRAINT fk_trn_inventory__godown_mst_godown
  FOREIGN KEY (_godown) REFERENCES mst_godown(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_batch
  ADD CONSTRAINT fk_trn_batch__item_mst_stock_item
  FOREIGN KEY (_item) REFERENCES mst_stock_item(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_batch
  ADD CONSTRAINT fk_trn_batch__godown_mst_godown
  FOREIGN KEY (_godown) REFERENCES mst_godown(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_batch
  ADD CONSTRAINT fk_trn_batch__destination_godown_mst_godown
  FOREIGN KEY (_destination_godown) REFERENCES mst_godown(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;


-- === cost / cost-centre / cost-category references ===
ALTER TABLE trn_cost_centre
  ADD CONSTRAINT fk_trn_cost_centre__costcentre_mst_cost_centre
  FOREIGN KEY (_costcentre) REFERENCES mst_cost_centre(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_cost_category_centre
  ADD CONSTRAINT fk_trn_cost_category_centre__costcategory_mst_cost_category
  FOREIGN KEY (_costcategory) REFERENCES mst_cost_category(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_cost_category_centre
  ADD CONSTRAINT fk_trn_cost_category_centre__costcentre_mst_cost_centre
  FOREIGN KEY (_costcentre) REFERENCES mst_cost_centre(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_cost_inventory_category_centre
  ADD CONSTRAINT fk_trn_cost_inventory_category_centre__item_mst_stock_item
  FOREIGN KEY (_item) REFERENCES mst_stock_item(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_cost_inventory_category_centre
  ADD CONSTRAINT fk_trn_cost_inventory_category_centre__costcategory_mst_cost_category
  FOREIGN KEY (_costcategory) REFERENCES mst_cost_category(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_cost_inventory_category_centre
  ADD CONSTRAINT fk_trn_cost_inventory_category_centre__costcentre_mst_cost_centre
  FOREIGN KEY (_costcentre) REFERENCES mst_cost_centre(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;


-- === employee / payhead / attendance references ===
ALTER TABLE trn_employee
  ADD CONSTRAINT fk_trn_employee__employee_name_mst_employee
  FOREIGN KEY (_employee_name) REFERENCES mst_employee(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_payhead
  ADD CONSTRAINT fk_trn_payhead__employee_name_mst_employee
  FOREIGN KEY (_employee_name) REFERENCES mst_employee(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_payhead
  ADD CONSTRAINT fk_trn_payhead__payhead_name_mst_payhead
  FOREIGN KEY (_payhead_name) REFERENCES mst_payhead(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_attendance
  ADD CONSTRAINT fk_trn_attendance__employee_name_mst_employee
  FOREIGN KEY (_employee_name) REFERENCES mst_employee(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE trn_attendance
  ADD CONSTRAINT fk_trn_attendance__attendancetype_name_mst_attendance_type
  FOREIGN KEY (_attendancetype_name) REFERENCES mst_attendance_type(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;


-- === master table parent links and UOMs, stock groups ===
ALTER TABLE mst_ledger
  ADD CONSTRAINT fk_mst_ledger__parent_mst_group
  FOREIGN KEY (_parent) REFERENCES mst_group(guid)
  ON UPDATE CASCADE ON DELETE SET NULL NOT VALID;

ALTER TABLE mst_group
  ADD CONSTRAINT fk_mst_group__parent_mst_group
  FOREIGN KEY (_parent) REFERENCES mst_group(guid)
  ON UPDATE CASCADE ON DELETE SET NULL NOT VALID;

ALTER TABLE mst_stock_item
  ADD CONSTRAINT fk_mst_stock_item__parent_mst_stock_group
  FOREIGN KEY (_parent) REFERENCES mst_stock_group(guid)
  ON UPDATE CASCADE ON DELETE SET NULL NOT VALID;

ALTER TABLE mst_stock_item
  ADD CONSTRAINT fk_mst_stock_item__uom_mst_uom
  FOREIGN KEY (_uom) REFERENCES mst_uom(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE mst_stock_item
  ADD CONSTRAINT fk_mst_stock_item__alternate_uom_mst_uom
  FOREIGN KEY (_alternate_uom) REFERENCES mst_uom(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;


-- === opening / standard rate tables referencing stock / godown / ledger ===
ALTER TABLE mst_opening_batch_allocation
  ADD CONSTRAINT fk_mst_opening_batch_allocation__item
  FOREIGN KEY (_item) REFERENCES mst_stock_item(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE mst_opening_batch_allocation
  ADD CONSTRAINT fk_mst_opening_batch_allocation__godown
  FOREIGN KEY (_godown) REFERENCES mst_godown(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE mst_opening_bill_allocation
  ADD CONSTRAINT fk_mst_opening_bill_allocation__ledger
  FOREIGN KEY (_ledger) REFERENCES mst_ledger(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE mst_stockitem_standard_cost
  ADD CONSTRAINT fk_mst_stockitem_standard_cost__item
  FOREIGN KEY (_item) REFERENCES mst_stock_item(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE mst_stockitem_standard_price
  ADD CONSTRAINT fk_mst_stockitem_standard_price__item
  FOREIGN KEY (_item) REFERENCES mst_stock_item(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;

ALTER TABLE mst_gst_effective_rate
  ADD CONSTRAINT fk_mst_gst_effective_rate__item
  FOREIGN KEY (_item) REFERENCES mst_stock_item(guid)
  ON UPDATE CASCADE ON DELETE RESTRICT NOT VALID;





--nw
ALTER TABLE trn_closingstock_ledger
ADD CONSTRAINT fk_trn_closingstock_ledger_ledger
FOREIGN KEY (_ledger)
REFERENCES mst_ledger(guid)
ON UPDATE CASCADE
ON DELETE RESTRICT;
