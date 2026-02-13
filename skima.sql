-- WARNING: This schema is for context only and is not meant to be run.
-- Table order and constraints may not be valid for execution.

CREATE TABLE public._delete (
  guid character varying NOT NULL
);
CREATE TABLE public._diff (
  guid character varying NOT NULL,
  alterid integer NOT NULL
);
CREATE TABLE public._vchnumber (
  guid character varying NOT NULL,
  voucher_number character varying NOT NULL
);
CREATE TABLE public.config (
  name character varying NOT NULL,
  value character varying
);
CREATE TABLE public.mst_attendance_type (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  parent character varying NOT NULL DEFAULT ''::character varying,
  _parent character varying NOT NULL DEFAULT ''::character varying,
  uom character varying NOT NULL DEFAULT ''::character varying,
  _uom character varying NOT NULL DEFAULT ''::character varying,
  attendance_type character varying NOT NULL DEFAULT ''::character varying,
  attendance_period character varying NOT NULL DEFAULT ''::character varying,
  CONSTRAINT mst_attendance_type_pkey PRIMARY KEY (guid)
);
CREATE TABLE public.mst_cost_category (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  allocate_revenue smallint,
  allocate_non_revenue smallint,
  CONSTRAINT mst_cost_category_pkey PRIMARY KEY (guid)
);
CREATE TABLE public.mst_cost_centre (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  parent character varying NOT NULL DEFAULT ''::character varying,
  _parent character varying DEFAULT ''::character varying,
  category character varying NOT NULL DEFAULT ''::character varying,
  _ledger character varying NOT NULL,
  CONSTRAINT mst_cost_centre_pkey PRIMARY KEY (guid)
);
CREATE TABLE public.mst_employee (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  parent character varying NOT NULL DEFAULT ''::character varying,
  _parent character varying DEFAULT ''::character varying,
  id_number character varying NOT NULL DEFAULT ''::character varying,
  date_of_joining date,
  date_of_release date,
  designation character varying NOT NULL DEFAULT ''::character varying,
  function_role character varying NOT NULL DEFAULT ''::character varying,
  location character varying NOT NULL DEFAULT ''::character varying,
  gender character varying NOT NULL DEFAULT ''::character varying,
  date_of_birth date,
  blood_group character varying NOT NULL DEFAULT ''::character varying,
  father_mother_name character varying NOT NULL DEFAULT ''::character varying,
  spouse_name character varying NOT NULL DEFAULT ''::character varying,
  address character varying NOT NULL DEFAULT ''::character varying,
  mobile character varying NOT NULL DEFAULT ''::character varying,
  email character varying NOT NULL DEFAULT ''::character varying,
  pan character varying NOT NULL DEFAULT ''::character varying,
  aadhar character varying NOT NULL DEFAULT ''::character varying,
  uan character varying NOT NULL DEFAULT ''::character varying,
  pf_number character varying NOT NULL DEFAULT ''::character varying,
  pf_joining_date date,
  pf_relieving_date date,
  pr_account_number character varying NOT NULL DEFAULT ''::character varying,
  CONSTRAINT mst_employee_pkey PRIMARY KEY (guid)
);
CREATE TABLE public.mst_godown (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  parent character varying NOT NULL DEFAULT ''::character varying,
  _parent character varying DEFAULT ''::character varying,
  address character varying NOT NULL DEFAULT ''::character varying,
  CONSTRAINT mst_godown_pkey PRIMARY KEY (guid)
);
CREATE TABLE public.mst_group (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  parent character varying NOT NULL DEFAULT ''::character varying,
  _parent character varying DEFAULT ''::character varying,
  primary_group character varying NOT NULL DEFAULT ''::character varying,
  is_revenue smallint,
  is_deemedpositive smallint,
  is_reserved smallint,
  affects_gross_profit smallint,
  sort_position integer,
  CONSTRAINT mst_group_pkey PRIMARY KEY (guid),
  CONSTRAINT fk_mst_group__parent_mst_group FOREIGN KEY (_parent) REFERENCES public.mst_group(guid)
);
CREATE TABLE public.mst_gst_effective_rate (
  item character varying NOT NULL DEFAULT ''::character varying,
  _item character varying NOT NULL DEFAULT ''::character varying,
  applicable_from date,
  hsn_description character varying NOT NULL DEFAULT ''::character varying,
  hsn_code character varying NOT NULL DEFAULT ''::character varying,
  rate numeric DEFAULT 0,
  is_rcm_applicable smallint,
  nature_of_transaction character varying NOT NULL DEFAULT ''::character varying,
  nature_of_goods character varying NOT NULL DEFAULT ''::character varying,
  supply_type character varying NOT NULL DEFAULT ''::character varying,
  taxability character varying NOT NULL DEFAULT ''::character varying,
  CONSTRAINT fk_mst_gst_effective_rate__item FOREIGN KEY (_item) REFERENCES public.mst_stock_item(guid)
);
CREATE TABLE public.mst_ledger (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  parent character varying NOT NULL DEFAULT ''::character varying,
  _parent character varying DEFAULT ''::character varying,
  alias character varying NOT NULL DEFAULT ''::character varying,
  description character varying NOT NULL DEFAULT ''::character varying,
  notes character varying NOT NULL DEFAULT ''::character varying,
  is_revenue smallint,
  is_deemedpositive smallint,
  opening_balance numeric DEFAULT 0,
  closing_balance numeric DEFAULT 0,
  mailing_name character varying NOT NULL DEFAULT ''::character varying,
  mailing_address character varying NOT NULL DEFAULT ''::character varying,
  mailing_state character varying NOT NULL DEFAULT ''::character varying,
  mailing_country character varying NOT NULL DEFAULT ''::character varying,
  mailing_pincode character varying NOT NULL DEFAULT ''::character varying,
  email character varying NOT NULL DEFAULT ''::character varying,
  it_pan character varying NOT NULL DEFAULT ''::character varying,
  gstn character varying NOT NULL DEFAULT ''::character varying,
  gst_registration_type character varying NOT NULL DEFAULT ''::character varying,
  gst_supply_type character varying NOT NULL DEFAULT ''::character varying,
  gst_duty_head character varying NOT NULL DEFAULT ''::character varying,
  tax_rate numeric DEFAULT 0,
  bank_account_holder character varying NOT NULL DEFAULT ''::character varying,
  bank_account_number character varying NOT NULL DEFAULT ''::character varying,
  bank_ifsc character varying NOT NULL DEFAULT ''::character varying,
  bank_swift character varying NOT NULL DEFAULT ''::character varying,
  bank_name character varying NOT NULL DEFAULT ''::character varying,
  bank_branch character varying NOT NULL DEFAULT ''::character varying,
  bill_credit_period integer NOT NULL DEFAULT 0,
  CONSTRAINT mst_ledger_pkey PRIMARY KEY (guid),
  CONSTRAINT fk_mst_ledger__parent_mst_group FOREIGN KEY (_parent) REFERENCES public.mst_group(guid)
);
CREATE TABLE public.mst_opening_batch_allocation (
  name character varying NOT NULL DEFAULT ''::character varying,
  item character varying NOT NULL DEFAULT ''::character varying,
  _item character varying NOT NULL DEFAULT ''::character varying,
  opening_balance numeric DEFAULT 0,
  opening_rate numeric DEFAULT 0,
  opening_value numeric DEFAULT 0,
  godown character varying NOT NULL DEFAULT ''::character varying,
  _godown character varying NOT NULL DEFAULT ''::character varying,
  manufactured_on date,
  CONSTRAINT fk_mst_opening_batch_allocation__item FOREIGN KEY (_item) REFERENCES public.mst_stock_item(guid),
  CONSTRAINT fk_mst_opening_batch_allocation__godown FOREIGN KEY (_godown) REFERENCES public.mst_godown(guid)
);
CREATE TABLE public.mst_opening_bill_allocation (
  ledger character varying NOT NULL DEFAULT ''::character varying,
  _ledger character varying NOT NULL DEFAULT ''::character varying,
  opening_balance numeric DEFAULT 0,
  bill_date date,
  name character varying NOT NULL DEFAULT ''::character varying,
  bill_credit_period integer NOT NULL DEFAULT 0,
  is_advance smallint,
  CONSTRAINT fk_mst_opening_bill_allocation__ledger FOREIGN KEY (_ledger) REFERENCES public.mst_ledger(guid)
);
CREATE TABLE public.mst_payhead (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  parent character varying NOT NULL DEFAULT ''::character varying,
  _parent character varying NOT NULL DEFAULT ''::character varying,
  payslip_name character varying NOT NULL DEFAULT ''::character varying,
  pay_type character varying NOT NULL DEFAULT ''::character varying,
  income_type character varying NOT NULL DEFAULT ''::character varying,
  calculation_type character varying NOT NULL DEFAULT ''::character varying,
  leave_type character varying NOT NULL DEFAULT ''::character varying,
  calculation_period character varying NOT NULL DEFAULT ''::character varying,
  CONSTRAINT mst_payhead_pkey PRIMARY KEY (guid)
);
CREATE TABLE public.mst_stock_group (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  parent character varying NOT NULL DEFAULT ''::character varying,
  _parent character varying DEFAULT ''::character varying,
  CONSTRAINT mst_stock_group_pkey PRIMARY KEY (guid)
);
CREATE TABLE public.mst_stock_item (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  parent character varying NOT NULL DEFAULT ''::character varying,
  _parent character varying DEFAULT ''::character varying,
  alias character varying NOT NULL DEFAULT ''::character varying,
  description character varying NOT NULL DEFAULT ''::character varying,
  notes character varying NOT NULL DEFAULT ''::character varying,
  part_number character varying NOT NULL DEFAULT ''::character varying,
  uom character varying NOT NULL DEFAULT ''::character varying,
  _uom character varying DEFAULT ''::character varying,
  alternate_uom character varying NOT NULL DEFAULT ''::character varying,
  _alternate_uom character varying DEFAULT ''::character varying,
  conversion numeric NOT NULL DEFAULT 0,
  opening_balance numeric DEFAULT 0,
  opening_rate numeric DEFAULT 0,
  opening_value numeric DEFAULT 0,
  closing_balance numeric DEFAULT 0,
  closing_rate numeric DEFAULT 0,
  closing_value numeric DEFAULT 0,
  costing_method character varying NOT NULL DEFAULT ''::character varying,
  gst_type_of_supply character varying DEFAULT ''::character varying,
  gst_hsn_code character varying DEFAULT ''::character varying,
  gst_hsn_description character varying DEFAULT ''::character varying,
  gst_rate numeric DEFAULT 0,
  gst_taxability character varying DEFAULT ''::character varying,
  CONSTRAINT mst_stock_item_pkey PRIMARY KEY (guid),
  CONSTRAINT fk_mst_stock_item__parent_mst_stock_group FOREIGN KEY (_parent) REFERENCES public.mst_stock_group(guid),
  CONSTRAINT fk_mst_stock_item__uom_mst_uom FOREIGN KEY (_uom) REFERENCES public.mst_uom(guid),
  CONSTRAINT fk_mst_stock_item__alternate_uom_mst_uom FOREIGN KEY (_alternate_uom) REFERENCES public.mst_uom(guid)
);
CREATE TABLE public.mst_stockitem_standard_cost (
  item character varying NOT NULL DEFAULT ''::character varying,
  _item character varying NOT NULL DEFAULT ''::character varying,
  date date,
  rate numeric DEFAULT 0,
  CONSTRAINT fk_mst_stockitem_standard_cost__item FOREIGN KEY (_item) REFERENCES public.mst_stock_item(guid)
);
CREATE TABLE public.mst_stockitem_standard_price (
  item character varying NOT NULL DEFAULT ''::character varying,
  _item character varying NOT NULL DEFAULT ''::character varying,
  date date,
  rate numeric DEFAULT 0,
  CONSTRAINT fk_mst_stockitem_standard_price__item FOREIGN KEY (_item) REFERENCES public.mst_stock_item(guid)
);
CREATE TABLE public.mst_uom (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  formalname character varying NOT NULL DEFAULT ''::character varying,
  is_simple_unit smallint NOT NULL,
  base_units character varying NOT NULL,
  additional_units character varying NOT NULL,
  conversion numeric NOT NULL DEFAULT 0,
  CONSTRAINT mst_uom_pkey PRIMARY KEY (guid)
);
CREATE TABLE public.mst_vouchertype (
  guid character varying NOT NULL,
  alterid integer NOT NULL DEFAULT 0,
  name character varying NOT NULL DEFAULT ''::character varying,
  parent character varying NOT NULL DEFAULT ''::character varying,
  _parent character varying DEFAULT ''::character varying,
  numbering_method character varying NOT NULL DEFAULT ''::character varying,
  is_deemedpositive smallint,
  affects_stock smallint,
  CONSTRAINT mst_vouchertype_pkey PRIMARY KEY (guid)
);
CREATE TABLE public.trn_accounting (
  guid character varying NOT NULL DEFAULT ''::character varying,
  ledger character varying NOT NULL DEFAULT ''::character varying,
  _ledger character varying DEFAULT ''::character varying,
  amount numeric NOT NULL DEFAULT 0,
  amount_forex numeric NOT NULL DEFAULT 0,
  currency character varying NOT NULL DEFAULT ''::character varying,
  CONSTRAINT fk_trn_accounting_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_accounting__ledger_mstledger FOREIGN KEY (_ledger) REFERENCES public.mst_ledger(guid)
);
CREATE TABLE public.trn_attendance (
  guid character varying NOT NULL DEFAULT ''::character varying,
  employee_name character varying NOT NULL DEFAULT ''::character varying,
  _employee_name character varying NOT NULL DEFAULT ''::character varying,
  attendancetype_name character varying NOT NULL DEFAULT ''::character varying,
  _attendancetype_name character varying NOT NULL DEFAULT ''::character varying,
  time_value numeric NOT NULL DEFAULT 0,
  type_value numeric NOT NULL DEFAULT 0,
  CONSTRAINT fk_trn_attendance_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_attendance__employee_name_mst_employee FOREIGN KEY (_employee_name) REFERENCES public.mst_employee(guid),
  CONSTRAINT fk_trn_attendance__attendancetype_name_mst_attendance_type FOREIGN KEY (_attendancetype_name) REFERENCES public.mst_attendance_type(guid)
);
CREATE TABLE public.trn_bank (
  guid character varying NOT NULL DEFAULT ''::character varying,
  ledger character varying NOT NULL DEFAULT ''::character varying,
  _ledger character varying DEFAULT ''::character varying,
  transaction_type character varying NOT NULL DEFAULT ''::character varying,
  instrument_date date,
  instrument_number character varying NOT NULL DEFAULT ''::character varying,
  bank_name character varying NOT NULL DEFAULT ''::character varying,
  amount numeric NOT NULL DEFAULT 0,
  bankers_date date,
  CONSTRAINT fk_trn_bank_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_bank__ledger_mstledger FOREIGN KEY (_ledger) REFERENCES public.mst_ledger(guid)
);
CREATE TABLE public.trn_batch (
  guid character varying NOT NULL DEFAULT ''::character varying,
  item character varying NOT NULL DEFAULT ''::character varying,
  _item character varying NOT NULL DEFAULT ''::character varying,
  name character varying NOT NULL DEFAULT ''::character varying,
  quantity numeric NOT NULL DEFAULT 0,
  amount numeric NOT NULL DEFAULT 0,
  godown character varying,
  _godown character varying NOT NULL DEFAULT ''::character varying,
  destination_godown character varying,
  _destination_godown character varying NOT NULL DEFAULT ''::character varying,
  tracking_number character varying,
  CONSTRAINT fk_trn_batch_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_batch__item_mst_stock_item FOREIGN KEY (_item) REFERENCES public.mst_stock_item(guid),
  CONSTRAINT fk_trn_batch__godown_mst_godown FOREIGN KEY (_godown) REFERENCES public.mst_godown(guid),
  CONSTRAINT fk_trn_batch__destination_godown_mst_godown FOREIGN KEY (_destination_godown) REFERENCES public.mst_godown(guid)
);
CREATE TABLE public.trn_bill (
  guid character varying NOT NULL DEFAULT ''::character varying,
  ledger character varying NOT NULL DEFAULT ''::character varying,
  _ledger character varying DEFAULT ''::character varying,
  name character varying NOT NULL DEFAULT ''::character varying,
  amount numeric NOT NULL DEFAULT 0,
  billtype character varying NOT NULL DEFAULT ''::character varying,
  bill_credit_period integer NOT NULL DEFAULT 0,
  CONSTRAINT fk_trn_bill_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_bill__ledger_mstledger FOREIGN KEY (_ledger) REFERENCES public.mst_ledger(guid)
);
CREATE TABLE public.trn_closingstock_ledger (
  ledger character varying NOT NULL DEFAULT ''::character varying,
  _ledger character varying NOT NULL DEFAULT ''::character varying,
  stock_date date,
  stock_value numeric NOT NULL DEFAULT 0,
  CONSTRAINT trn_closingstock_ledger__ledger_fkey FOREIGN KEY (_ledger) REFERENCES public.mst_ledger(guid),
  CONSTRAINT fk_trn_closingstock_ledger_ledger FOREIGN KEY (_ledger) REFERENCES public.mst_ledger(guid)
);
CREATE TABLE public.trn_cost_category_centre (
  guid character varying NOT NULL DEFAULT ''::character varying,
  ledger character varying NOT NULL DEFAULT ''::character varying,
  _ledger character varying NOT NULL DEFAULT ''::character varying,
  costcategory character varying NOT NULL DEFAULT ''::character varying,
  _costcategory character varying NOT NULL DEFAULT ''::character varying,
  costcentre character varying NOT NULL DEFAULT ''::character varying,
  _costcentre character varying NOT NULL DEFAULT ''::character varying,
  amount numeric NOT NULL DEFAULT 0,
  CONSTRAINT fk_trn_cost_category_centre_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_cost_category_centre__costcategory_mst_cost_category FOREIGN KEY (_costcategory) REFERENCES public.mst_cost_category(guid),
  CONSTRAINT fk_trn_cost_category_centre__costcentre_mst_cost_centre FOREIGN KEY (_costcentre) REFERENCES public.mst_cost_centre(guid)
);
CREATE TABLE public.trn_cost_centre (
  guid character varying NOT NULL DEFAULT ''::character varying,
  ledger character varying NOT NULL DEFAULT ''::character varying,
  _ledger character varying NOT NULL DEFAULT ''::character varying,
  costcentre character varying NOT NULL DEFAULT ''::character varying,
  _costcentre character varying NOT NULL DEFAULT ''::character varying,
  amount numeric NOT NULL DEFAULT 0,
  CONSTRAINT fk_trn_cost_centre_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_cost_centre__costcentre_mst_cost_centre FOREIGN KEY (_costcentre) REFERENCES public.mst_cost_centre(guid)
);
CREATE TABLE public.trn_cost_inventory_category_centre (
  guid character varying NOT NULL DEFAULT ''::character varying,
  ledger character varying NOT NULL DEFAULT ''::character varying,
  _ledger character varying NOT NULL DEFAULT ''::character varying,
  item character varying NOT NULL DEFAULT ''::character varying,
  _item character varying NOT NULL DEFAULT ''::character varying,
  costcategory character varying NOT NULL DEFAULT ''::character varying,
  _costcategory character varying NOT NULL DEFAULT ''::character varying,
  costcentre character varying NOT NULL DEFAULT ''::character varying,
  _costcentre character varying NOT NULL DEFAULT ''::character varying,
  amount numeric NOT NULL DEFAULT 0,
  CONSTRAINT fk_trn_cost_inventory_category_centre_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_cost_inventory_category_centre__item_mst_stock_item FOREIGN KEY (_item) REFERENCES public.mst_stock_item(guid),
  CONSTRAINT fk_trn_cost_inventory_category_centre__costcategory_mst_cost_ca FOREIGN KEY (_costcategory) REFERENCES public.mst_cost_category(guid),
  CONSTRAINT fk_trn_cost_inventory_category_centre__costcentre_mst_cost_cent FOREIGN KEY (_costcentre) REFERENCES public.mst_cost_centre(guid)
);
CREATE TABLE public.trn_employee (
  guid character varying NOT NULL DEFAULT ''::character varying,
  category character varying NOT NULL DEFAULT ''::character varying,
  _category character varying NOT NULL DEFAULT ''::character varying,
  employee_name character varying NOT NULL DEFAULT ''::character varying,
  _employee_name character varying NOT NULL DEFAULT ''::character varying,
  amount numeric NOT NULL DEFAULT 0,
  employee_sort_order integer NOT NULL DEFAULT 0,
  CONSTRAINT fk_trn_employee_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_employee__employee_name_mst_employee FOREIGN KEY (_employee_name) REFERENCES public.mst_employee(guid)
);
CREATE TABLE public.trn_inventory (
  guid character varying NOT NULL DEFAULT ''::character varying,
  item character varying NOT NULL DEFAULT ''::character varying,
  _item character varying DEFAULT ''::character varying,
  quantity numeric NOT NULL DEFAULT 0,
  rate numeric NOT NULL DEFAULT 0,
  amount numeric NOT NULL DEFAULT 0,
  additional_amount numeric NOT NULL DEFAULT 0,
  discount_amount numeric NOT NULL DEFAULT 0,
  godown character varying,
  _godown character varying DEFAULT ''::character varying,
  tracking_number character varying,
  order_number character varying,
  order_duedate date,
  CONSTRAINT fk_trn_inventory_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_inventory__item_mst_stock_item FOREIGN KEY (_item) REFERENCES public.mst_stock_item(guid),
  CONSTRAINT fk_trn_inventory__godown_mst_godown FOREIGN KEY (_godown) REFERENCES public.mst_godown(guid)
);
CREATE TABLE public.trn_inventory_accounting (
  guid character varying NOT NULL DEFAULT ''::character varying,
  ledger character varying NOT NULL DEFAULT ''::character varying,
  _ledger character varying NOT NULL DEFAULT ''::character varying,
  amount numeric NOT NULL DEFAULT 0,
  additional_allocation_type character varying NOT NULL DEFAULT ''::character varying,
  CONSTRAINT fk_trn_inventory_accounting_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
  CONSTRAINT fk_trn_inventory_accounting__ledger_mstledger FOREIGN KEY (_ledger) REFERENCES public.mst_ledger(guid)
);    
    CREATE TABLE public.trn_payhead (
    guid character varying NOT NULL DEFAULT ''::character varying,
    category character varying NOT NULL DEFAULT ''::character varying,
    _category character varying NOT NULL DEFAULT ''::character varying,
    employee_name character varying NOT NULL DEFAULT ''::character varying,
    _employee_name character varying NOT NULL DEFAULT ''::character varying,
    employee_sort_order integer NOT NULL DEFAULT 0,
    payhead_name character varying NOT NULL DEFAULT ''::character varying,
    _payhead_name character varying NOT NULL DEFAULT ''::character varying,
    payhead_sort_order integer NOT NULL DEFAULT 0,
    amount numeric NOT NULL DEFAULT 0,
    CONSTRAINT fk_trn_payhead_voucher FOREIGN KEY (guid) REFERENCES public.trn_voucher(guid),
    CONSTRAINT fk_trn_payhead__employee_name_mst_employee FOREIGN KEY (_employee_name) REFERENCES public.mst_employee(guid),
    CONSTRAINT fk_trn_payhead__payhead_name_mst_payhead FOREIGN KEY (_payhead_name) REFERENCES public.mst_payhead(guid)
    );
    CREATE TABLE public.trn_voucher (
    guid character varying NOT NULL,
    alterid integer NOT NULL DEFAULT 0,
    date date NOT NULL,
    voucher_type character varying NOT NULL,
    _voucher_type character varying DEFAULT ''::character varying,
    voucher_number character varying NOT NULL DEFAULT ''::character varying,
    reference_number character varying NOT NULL DEFAULT ''::character varying,
    reference_date date,
    narration text NOT NULL DEFAULT ''::text,
    party_name character varying NOT NULL,
    _party_name character varying DEFAULT ''::character varying,
    place_of_supply character varying NOT NULL,
    is_invoice smallint,
    is_accounting_voucher smallint,
    is_inventory_voucher smallint,
    is_order_voucher smallint,
    CONSTRAINT trn_voucher_pkey PRIMARY KEY (guid),
    CONSTRAINT fk_trn_voucher_vouchertype FOREIGN KEY (_voucher_type) REFERENCES public.mst_vouchertype(guid),
    CONSTRAINT fk_trn_voucher_partyname_ledger FOREIGN KEY (_party_name) REFERENCES public.mst_ledger(guid)
    );