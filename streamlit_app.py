"""Session-scoped Streamlit demo port of the ShopLedger workshop app."""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="ShopLedger Demo", page_icon="🧾", layout="wide")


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

st.title("ShopLedger")
st.caption("Billing, inventory, and customer ledger · Streamlit demo")
st.info("Demo mode: customer details are anonymized. Changes stay in this browser session and reset when it ends.", icon="🔒")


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


orders = db.get("orders", [])
active_orders = [o for o in orders if o.get("status") != "cancelled"]
customers = db.get("customers", [])
products = db.get("products", [])
revenue = sum(float(o.get("total", 0)) for o in active_orders)
tax_total = sum(float(o.get("tax", 0)) for o in active_orders)
khata_due = sum(customer_balance(c) for c in customers)
low_stock = sum(max(0, p.get("stock", 0) - p.get("reserved", 0)) <= p.get("reorderLevel", 10) for p in products)

metric_cols = st.columns(4)
metric_cols[0].metric("Gross revenue", money(revenue))
metric_cols[1].metric("Orders", len(orders), f"{len(active_orders)} active")
metric_cols[2].metric("Khata receivable", money(khata_due))
metric_cols[3].metric("Products / low stock", f"{len(products)} / {low_stock}")

pos_tab, orders_tab, khata_tab, audit_tab = st.tabs(["New order", "Order history", "Customer khata", "Inventory & GST audit"])

with pos_tab:
    st.subheader("Create an order")
    col_a, col_b = st.columns([3, 2])
    with col_a:
        category_options = ["All"] + sorted({p.get("category", "General") for p in products})
        category = st.selectbox("Category", category_options)
        search = st.text_input("Search products", placeholder="Name, SKU, or HSN")
        visible = [p for p in products if (category == "All" or p.get("category") == category)
                   and search.casefold() in (p.get("name", "") + p.get("sku", "") + str(p.get("hsn", ""))).casefold()]
        rows = [{"Select": False, "SKU": p.get("sku", ""), "Product": p["name"],
                 "Category": p.get("category", "General"), "HSN": p.get("hsn", ""),
                 "GST %": rate(p), "Price": p["price"],
                 "Available": max(0, p.get("stock", 0) - p.get("reserved", 0)), "Qty": 0}
                for p in visible]
        edited = st.data_editor(pd.DataFrame(rows), hide_index=True, use_container_width=True,
                                disabled=["SKU", "Product", "Category", "HSN", "GST %", "Price", "Available"],
                                column_config={"Select": st.column_config.CheckboxColumn(),
                                               "Qty": st.column_config.NumberColumn(min_value=0, step=1)})
        selected = []
        for row in edited.to_dict("records"):
            if row.get("Select") and row.get("Qty", 0) > 0:
                original = next(p for p in visible if p["sku"] == row["SKU"])
                selected.append({"id": original["id"], "sku": original["sku"], "name": original["name"],
                                 "hsn": original.get("hsn", ""), "price": original["price"], "qty": int(row["Qty"])})
    with col_b:
        coupon = st.text_input("Coupon code", placeholder="Optional")
        totals = calculate(selected, coupon)
        st.markdown("#### Bill preview")
        st.write(f"Subtotal: **{money(totals['subtotal'])}**")
        st.write(f"Discount: **−{money(totals['discount'])}**")
        st.write(f"GST: **{money(totals['tax'])}**")
        st.subheader(f"Total: {money(totals['total'])}")
        if coupon.strip():
            if coupon.strip().upper() not in COUPONS:
                st.warning("That coupon code is not active.")
            elif totals["discount"] == 0:
                st.info("Coupon minimum order amount has not been reached.")
        customer_choices = {"Walk-in": None} | {c["name"]: c["id"] for c in customers}
        customer_name = st.selectbox("Customer", list(customer_choices))
        payment = st.selectbox("Payment method", ["cash", "upi", "card", "khata"])
        if st.button("Place order", type="primary", disabled=not selected):
            shortage = next((p["name"] for item in selected for p in products if p["id"] == item["id"]
                            and item["qty"] > p.get("stock", 0) - p.get("reserved", 0)), None)
            customer_id = customer_choices[customer_name]
            customer = next((c for c in customers if c["id"] == customer_id), None)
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
                         "customer": customer_name, "customerId": customer_id, "paymentMode": payment,
                         "status": "completed", "items": selected, "coupon": coupon.strip().upper(), **totals}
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
