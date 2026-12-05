"""Session-scoped Streamlit demo port of the ShopLedger workshop app."""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="ShopLedger", page_icon="🧾", layout="wide")


ROOT = Path(__file__).parent
DB_PATH = ROOT / "data" / "db.json"
GST = {
    "1006": 5, "0713": 5, "1104": 5, "1512": 5, "1508": 5, "1701": 5,
    "0405": 12, "0904": 12, "0902": 18, "0901": 18, "2106": 18,
}
COUPONS = {
    "SAVE10": ("percent", 10, 500, 150),
    "FLAT50": ("flat", 50, 300, 50),
    "WELCOME": ("percent", 5, 0, 100),
    "WHOLESALE15": ("percent", 15, 2000, 400),
}


def money(value: float) -> str:
    return f"₹{value:,.2f}"


def load_demo_db() -> dict:
    with DB_PATH.open(encoding="utf-8") as source:
        db = json.load(source)
    # The workshop fixture contains personal-looking names, phone numbers, and
    # payment notes. Replace those before displaying anything in a public demo.
    customer_names = {}
    for customer in db.get("customers", []):
        customer["name"] = f"Demo Customer {customer['id']}"
        customer["phone"] = ""
        customer["gstin"] = ""
        customer_names[customer["id"]] = customer["name"]
    for order in db.get("orders", []):
        order["customer"] = customer_names.get(order.get("customerId"), "Walk-in")
    for settlement in db.get("settlements", []):
        settlement["customerName"] = customer_names.get(settlement.get("customerId"), "Demo Customer")
        settlement["note"] = "Demo settlement"
    for event in db.get("auditLog", []):
        event["details"] = "Demo activity"
    return db


if "shopledger_db" not in st.session_state:
    st.session_state.shopledger_db = load_demo_db()
db = st.session_state.shopledger_db

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
.stApp { background:#f1f5f9; color:#0f172a; }
[data-testid="stHeader"], [data-testid="stToolbar"] { background:transparent; height:0; visibility:hidden; }
.stMainBlockContainer { max-width:1380px !important; padding:0 24px 48px !important; }
section.main > div { padding-top:0 !important; }
.shop-topbar { width:100vw; margin-left:calc(50% - 50vw); min-height:70px; background:#0f172a; color:#f8fafc; border-bottom:1px solid #1e293b; display:flex; align-items:center; }
.shop-topbar-inner { width:min(1320px,calc(100% - 48px)); margin:auto; display:flex; justify-content:space-between; align-items:center; gap:16px; }
.shop-brand { display:flex; align-items:center; gap:12px; }
.shop-logo { width:40px; height:40px; display:grid; place-items:center; border-radius:9px; background:linear-gradient(135deg,#2563eb,#1d4ed8); font-weight:800; box-shadow:0 2px 6px #2563eb59; }
.shop-title { font-size:18px; font-weight:700; line-height:1.3; }
.shop-version { font-size:11px; font-weight:600; color:#94a3b8; background:#1e293b; padding:2px 7px; border-radius:4px; border:1px solid #334155; margin-left:5px; }
.shop-subtitle { color:#94a3b8; font-size:12px; }
.shop-topbar-meta { display:flex; align-items:center; gap:12px; }
.shop-chip { border:1px solid #334155; border-radius:6px; background:#1e293b; color:#cbd5e1; padding:7px 10px; font-size:12px; white-space:nowrap; }
.shop-chip.ok { color:#a7f3d0; border-color:#059669; background:#064e3b; font-weight:600; }
.shop-kpis { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:16px; margin:20px 0; }
.shop-kpi { min-height:118px; padding:16px 18px; background:#fff; border:1px solid #e2e8f0; border-radius:10px; box-shadow:0 1px 2px #0f172a0a; }
.shop-kpi-label { margin-bottom:7px; color:#64748b; font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:.04em; }
.shop-kpi-value { margin-bottom:4px; color:#0f172a; font-size:24px; font-weight:750; letter-spacing:-.02em; }
.shop-kpi-foot { color:#64748b; font-size:12px; }
.stTabs [data-baseweb="tab-list"] { gap:6px; border-bottom:1px solid #cbd5e1; }
.stTabs [data-baseweb="tab"] { height:52px; padding:0 18px; color:#475569; font-size:14px; font-weight:600; }
.stTabs [aria-selected="true"] { color:#2563eb !important; background:#fff !important; border-bottom:2px solid #2563eb !important; }
.stTabs [data-baseweb="tab-panel"] { padding:0; }
.panel-head { min-height:72px; display:flex; align-items:center; gap:16px; padding:0 0 12px; border-bottom:1px solid #e2e8f0; margin-bottom:12px; }
.panel-head h3 { margin:0 0 3px; font-size:16px; font-weight:700; }
.panel-head p { margin:0; color:#64748b; font-size:12px; }
.section-head { margin:14px 0 4px; font-size:18px; font-weight:700; }
[data-testid="stVerticalBlockBorderWrapper"] { border-color:#e2e8f0 !important; border-radius:10px !important; background:#fff; box-shadow:0 1px 3px #0f172a0a; }
[data-testid="stDataFrame"], [data-testid="stDataEditor"] { border:0 !important; }
[data-testid="stTextInput"] input, [data-testid="stSelectbox"] > div, [data-testid="stNumberInput"] input { border-radius:6px !important; }
[data-testid="stButton"] button[kind="primary"], [data-testid="stFormSubmitButton"] button { background:#2563eb; border-color:#2563eb; }
@media(max-width:900px) { .shop-kpis {grid-template-columns:repeat(2,minmax(0,1fr));} .shop-topbar-meta {display:none;} }
@media(max-width:620px) { .stMainBlockContainer {padding:0 12px 30px !important;} .shop-kpis {gap:8px;} .shop-kpi {padding:12px;min-height:100px;} .shop-kpi-value {font-size:20px;} .stTabs [data-baseweb="tab"] {padding:0 9px;font-size:12px;} }
</style>
""", unsafe_allow_html=True)


def rate(product: dict) -> int:
    return GST.get(str(product.get("hsn", "")), 18)


def calculate(items: list[dict], coupon: str = "") -> dict:
    subtotal = round(sum(float(item["price"]) * int(item["qty"]) for item in items), 2)
    discount = 0.0
    code = coupon.strip().upper()
    if code in COUPONS:
        kind, value, minimum, maximum = COUPONS[code]
        if subtotal >= minimum:
            discount = min(subtotal * value / 100 if kind == "percent" else value, maximum)
    ratio = discount / subtotal if subtotal else 0
    tax = 0.0
    for item in items:
        taxable = float(item["price"]) * int(item["qty"]) * (1 - ratio)
        tax += round(taxable * rate(item) / 100, 2)
    tax = round(tax, 2)
    return {"subtotal": subtotal, "discount": round(discount, 2), "tax": tax,
            "total": round(subtotal - discount + tax, 2)}


def customer_balance(customer: dict) -> float:
    return round(float(customer.get("openingBalance", 0)) + float(customer.get("totalBilled", 0))
                 - float(customer.get("totalSettled", 0)), 2)


def clear_pos_cart() -> None:
    st.session_state["pos_quantities"] = {}
    st.session_state.pop("pos_catalog_editor", None)


def set_coupon(code: str) -> None:
    st.session_state["coupon_code"] = code


orders = db.get("orders", [])
active_orders = [o for o in orders if o.get("status") != "cancelled"]
customers = db.get("customers", [])
products = db.get("products", [])
revenue = sum(float(o.get("total", 0)) for o in active_orders)
tax_total = sum(float(o.get("tax", 0)) for o in active_orders)
discount_total = sum(float(o.get("discount", 0)) for o in active_orders)
pending_count = sum(o.get("status") == "pending" for o in active_orders)
cancelled_count = len(orders) - len(active_orders)
khata_due = sum(customer_balance(c) for c in customers)
sellable = [max(0, p.get("stock", 0) - p.get("reserved", 0)) for p in products]
out_of_stock = sum(value == 0 for value in sellable)
low_stock = sum(0 < value <= p.get("reorderLevel", 10) for value, p in zip(sellable, products))

st.markdown("""
<div class="shop-topbar"><div class="shop-topbar-inner">
  <div class="shop-brand"><div class="shop-logo">SL</div><div>
    <div class="shop-title">ShopLedger <span class="shop-version">v0.8.4</span></div>
    <div class="shop-subtitle">Corner Shop Kirana &amp; Wholesale · Sadashiv Peth, Pune</div>
  </div></div>
  <div class="shop-topbar-meta"><span class="shop-chip">GSTIN: DEMO</span><span class="shop-chip ok">● &nbsp;Invoices &amp; Ledger Balanced</span></div>
</div></div>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="shop-kpis">
  <div class="shop-kpi"><div class="shop-kpi-label">Gross Order Revenue</div><div class="shop-kpi-value">{money(revenue)}</div><div class="shop-kpi-foot">GST Collected: {money(tax_total)} · Discounts: {money(discount_total)}</div></div>
  <div class="shop-kpi"><div class="shop-kpi-label">Orders Desk</div><div class="shop-kpi-value">{len(orders)} Orders</div><div class="shop-kpi-foot">{len(active_orders)} active · {pending_count} pending · {cancelled_count} cancelled</div></div>
  <div class="shop-kpi"><div class="shop-kpi-label">Khata Receivables (Credit Due)</div><div class="shop-kpi-value">{money(khata_due)}</div><div class="shop-kpi-foot">Across registered retail &amp; wholesale accounts</div></div>
  <div class="shop-kpi"><div class="shop-kpi-label">Stock &amp; Invoice Audit</div><div class="shop-kpi-value">{len(products)} SKUs</div><div class="shop-kpi-foot">{out_of_stock} out of stock · {low_stock} low stock</div></div>
</div>
""", unsafe_allow_html=True)

pos_tab, orders_tab, khata_tab, audit_tab = st.tabs([
    "New Order (POS)", f"Order History  {len(orders)}", "Customer Khata (Credit)", "Inventory & GST Audit  ·  OK"
])

with pos_tab:
    col_a, col_b = st.columns([2.05, 0.95], gap="medium")
    with col_a:
        with st.container(border=True):
            st.markdown('<div class="panel-head"><div><h3>Product Catalog &amp; Stock</h3><p>Select quantities to add items to the current bill. GST is calculated per HSN slab.</p></div></div>', unsafe_allow_html=True)
            search_col, _ = st.columns([1, 1.1])
            with search_col:
                search = st.text_input("", placeholder="Search item, SKU, or HSN…", label_visibility="collapsed", key="pos_search")
            category_options = ["All Items"] + sorted({p.get("category", "General") for p in products})
            category = st.radio("Category", category_options, horizontal=True, label_visibility="collapsed", key="pos_category")
            category_value = "All" if category == "All Items" else category
            visible = [p for p in products if (category_value == "All" or p.get("category") == category_value)
                       and search.casefold() in (p.get("name", "") + p.get("sku", "") + str(p.get("hsn", ""))).casefold()]
            qty_key = "pos_quantities"
            if qty_key not in st.session_state:
                st.session_state[qty_key] = {}
            rows = [{"SKU / Product": p.get("sku", "") + "  " + p["name"],
                     "HSN & GST": f"HSN {p.get('hsn', '')} · {rate(p)}% GST",
                     "Rate": p["price"],
                     "Sellable Stock": max(0, p.get("stock", 0) - p.get("reserved", 0)),
                     "Order Qty": int(st.session_state[qty_key].get(str(p["id"]), 0))}
                    for p in visible]
            edited = st.data_editor(pd.DataFrame(rows), hide_index=True, use_container_width=True,
                                    key="pos_catalog_editor", height=440,
                                    disabled=["SKU / Product", "HSN & GST", "Rate", "Sellable Stock"],
                                    column_config={
                                        "SKU / Product": st.column_config.TextColumn("SKU / PRODUCT", width="large"),
                                        "HSN & GST": st.column_config.TextColumn("HSN & GST", width="medium"),
                                        "Rate": st.column_config.NumberColumn("RATE", format="₹%.2f", width="small"),
                                        "Sellable Stock": st.column_config.NumberColumn("SELLABLE STOCK", width="small"),
                                        "Order Qty": st.column_config.NumberColumn("ORDER QTY", min_value=0, step=1, width="small")})
            selected = []
            for row in edited.to_dict("records"):
                sku = str(row.get("SKU / Product", "")).split("  ", 1)[0]
                original = next((p for p in visible if p["sku"] == sku), None)
                qty = int(row.get("Order Qty", 0) or 0)
                if original:
                    st.session_state[qty_key][str(original["id"])] = qty
                if original and qty > 0:
                    selected.append({"id": original["id"], "sku": original["sku"], "name": original["name"],
                                     "hsn": original.get("hsn", ""), "price": original["price"], "qty": qty})
    with col_b:
        with st.container(border=True):
            heading, clear = st.columns([5, 1])
            heading.markdown('<div class="panel-head"><div><h3>Current Bill Desk</h3><p>Configure customer, promo code, and payment mode</p></div></div>', unsafe_allow_html=True)
            clear.button("Clear", key="clear_cart", on_click=clear_pos_cart)
            customer_choices = {"-- Walk-in / Custom Name --": None} | {c["name"]: c["id"] for c in customers}
            customer_name = st.selectbox("Customer Account (Khata Directory)", list(customer_choices), key="pos_customer")
            walkin_name = st.text_input("Customer Name", placeholder="Walk-in Customer", key="walkin_name")
            form_a, form_b = st.columns(2)
            with form_a:
                payment = st.selectbox("Payment Mode", ["cash", "upi", "khata"],
                    format_func=lambda x: {"cash": "Cash Counter", "upi": "UPI / QR Scan", "khata": "Khata (Customer Credit)"}[x])
            with form_b:
                fulfillment = st.selectbox("Fulfillment Status", ["completed", "pending"],
                    format_func=lambda x: "Completed (Immediate)" if x == "completed" else "Pending Dispatch")
            coupon = st.text_input("Promo / Coupon Code", placeholder="e.g. SAVE10, FLAT50", key="coupon_code")
            promo_cols = st.columns(4)
            for promo_col, promo_code in zip(promo_cols, ["SAVE10", "FLAT50", "WELCOME", "WHOLESALE15"]):
                promo_col.button(promo_code, key=f"promo_{promo_code}", use_container_width=True,
                                 on_click=set_coupon, args=(promo_code,))
            totals = calculate(selected, coupon)
            st.markdown('<div class="section-head">Selected Line Items</div>', unsafe_allow_html=True)
            if selected:
                for item in selected:
                    st.write(f"{item['name']} × {item['qty']} · **{money(item['price'] * item['qty'])}**")
            else:
                st.caption("No items selected yet. Adjust quantities in the catalog table.")
            st.markdown('<div class="section-head">Bill Summary</div>', unsafe_allow_html=True)
            left, right = st.columns([1.2, 1])
            left.write("Gross Subtotal")
            right.write(money(totals["subtotal"]))
            left.write("Coupon Discount")
            right.write(f"−{money(totals['discount'])}")
            left.write("GST (CGST + SGST)")
            right.write(money(totals["tax"]))
            st.markdown(f"### Net Payable Total · {money(totals['total'])}")
            if coupon.strip():
                if coupon.strip().upper() not in COUPONS:
                    st.warning("That coupon code is not active.")
                elif totals["discount"] == 0:
                    st.info("Coupon minimum order amount has not been reached.")
            if st.button("Place Order & Commit Stock", type="primary", disabled=not selected, use_container_width=True):
                shortage = next((p["name"] for item in selected for p in products if p["id"] == item["id"]
                                and item["qty"] > p.get("stock", 0) - p.get("reserved", 0)), None)
                customer_id = customer_choices[customer_name]
                customer = next((c for c in customers if c["id"] == customer_id), None)
                final_customer_name = customer_name if customer_id else (walkin_name.strip() or "Walk-in")
                if shortage:
                    st.error(f"Not enough sellable stock for {shortage}.")
                elif payment == "khata" and not customer:
                    st.error("Choose a registered customer to bill to khata.")
                elif payment == "khata" and customer_balance(customer) + totals["total"] > customer.get("creditLimit", 5000):
                    st.error("This order would exceed the customer's credit limit.")
                else:
                    if payment == "khata":
                        customer["totalBilled"] = round(customer.get("totalBilled", 0) + totals["total"], 2)
                    for item in selected:
                        product = next(p for p in products if p["id"] == item["id"])
                        product["stock"] -= item["qty"]
                    order = {"id": db["nextOrderId"], "date": date.today().strftime("%d/%m/%Y"),
                             "customer": final_customer_name, "customerId": customer_id, "paymentMode": payment,
                             "status": fulfillment, "items": selected, "coupon": coupon.strip().upper(), **totals}
                    db["nextOrderId"] += 1
                    db["orders"].append(order)
                    st.success(f"Order #{order['id']} saved for this session.")
                    st.rerun()

with orders_tab:
    st.subheader("Order history")
    filters = st.columns([2, 1, 1])
    query = filters[0].text_input("Search orders", key="order_search")
    status = filters[1].selectbox("Status", ["all", "completed", "pending", "cancelled"])
    sorted_orders = list(reversed(orders))
    if status != "all":
        sorted_orders = [o for o in sorted_orders if o.get("status", "completed") == status]
    if query:
        sorted_orders = [o for o in sorted_orders if query.casefold() in str(o.get("id", "")).casefold()
                         or query.casefold() in o.get("customer", "").casefold()]
    if sorted_orders:
        for order in sorted_orders:
            label = f"Order #{order['id']} · {order.get('date', '')} · {order.get('customer', 'Walk-in')} · {money(order.get('total', 0))} · {order.get('status', 'completed')}"
            with st.expander(label):
                st.dataframe(pd.DataFrame(order.get("items", [])), hide_index=True, use_container_width=True)
                st.write(f"Subtotal {money(order.get('subtotal', 0))} · Discount {money(order.get('discount', 0))} · GST {money(order.get('tax', 0))}")
                if order.get("status") != "cancelled" and st.button("Cancel order", key=f"cancel_{order['id']}"):
                    order["status"] = "cancelled"
                    for item in order.get("items", []):
                        product = next((p for p in products if p["id"] == item["id"]), None)
                        if product:
                            product["stock"] += item["qty"]
                    if order.get("paymentMode") == "khata" and order.get("customerId"):
                        customer = next((c for c in customers if c["id"] == order["customerId"]), None)
                        if customer:
                            customer["totalBilled"] = max(0, customer.get("totalBilled", 0) - order["total"])
                    st.success("Order cancelled and stock restored.")
                    st.rerun()
    else:
        st.caption("No orders match these filters.")

with khata_tab:
    st.subheader("Customer balances")
    customer_rows = [{"Customer": c["name"], "Type": c.get("type", "Retail"),
                      "Credit limit": money(c.get("creditLimit", 0)),
                      "Billed": money(c.get("totalBilled", 0)),
                      "Settled": money(c.get("totalSettled", 0)),
                      "Balance due": money(customer_balance(c))} for c in customers]
    st.dataframe(pd.DataFrame(customer_rows), hide_index=True, use_container_width=True)
    st.markdown("#### Record a settlement")
    with st.form("settlement"):
        selected_customer = st.selectbox("Customer", customers, format_func=lambda c: c["name"])
        amount = st.number_input("Amount", min_value=0.01, step=100.0)
        mode = st.selectbox("Method", ["upi", "cash", "neft", "card"])
        note = st.text_input("Note")
        submitted = st.form_submit_button("Record settlement")
    if submitted:
        selected_customer["totalSettled"] = round(selected_customer.get("totalSettled", 0) + amount, 2)
        db.setdefault("settlements", []).insert(0, {"id": db.get("nextSettlementId", 501),
            "customerId": selected_customer["id"], "customerName": selected_customer["name"],
            "date": date.today().strftime("%d/%m/%Y"), "amount": amount, "mode": mode,
            "note": "Demo settlement"})
        db["nextSettlementId"] = db.get("nextSettlementId", 501) + 1
        st.success("Settlement recorded for this session.")
        st.rerun()
    st.markdown("#### Recent settlements")
    st.dataframe(pd.DataFrame(db.get("settlements", [])[:20]), hide_index=True, use_container_width=True)

with audit_tab:
    st.subheader("Inventory")
    inventory_rows = [{"SKU": p.get("sku", ""), "Product": p["name"], "Category": p.get("category", "General"),
                       "HSN": p.get("hsn", ""), "GST %": rate(p), "Price": money(p["price"]),
                       "Physical stock": p.get("stock", 0), "Reserved": p.get("reserved", 0),
                       "Sellable": max(0, p.get("stock", 0) - p.get("reserved", 0)),
                       "Reorder at": p.get("reorderLevel", 10)} for p in products]
    st.dataframe(pd.DataFrame(inventory_rows), hide_index=True, use_container_width=True)
    st.subheader("GST summary")
    gst_rows = [{"Order": o["id"], "Date": o.get("date", ""), "Customer": o.get("customer", "Walk-in"),
                 "Ledger subtotal": money(o.get("subtotal", 0)), "Discount": money(o.get("discount", 0)),
                 "GST": money(o.get("tax", 0)), "Total": money(o.get("total", 0)),
                 "Status": o.get("status", "completed")} for o in orders]
    if gst_rows:
        st.dataframe(pd.DataFrame(gst_rows), hide_index=True, use_container_width=True)
        st.metric("GST recorded on active orders", money(tax_total))
    else:
        st.caption("No order data yet.")

st.caption("ShopLedger legacy workshop · Streamlit port · Session-only demo data")
