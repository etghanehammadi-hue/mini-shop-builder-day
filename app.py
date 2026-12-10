import streamlit as st
from supabase import create_client


st.set_page_config(
    page_title="Mini Shop",
    page_icon="🛍️",
    layout="wide",
)

st.markdown(
    """
    <style>
    .shop-header { padding: 1.25rem 0 0.5rem; }
    .product-emoji { font-size: 3.25rem; line-height: 1.2; }
    .product-price { color: #16835d; font-size: 1.2rem; font-weight: 700; }
    </style>
    """,
    unsafe_allow_html=True,
)

if "cart" not in st.session_state:
    st.session_state.cart = {}

order_confirmation = st.session_state.pop("order_confirmation", None)
if order_confirmation:
    st.success(order_confirmation)

st.markdown(
    '<div class="shop-header"><h1>🛍️ Mini Shop</h1>'
    "<p>Find something you love and add it to your cart.</p></div>",
    unsafe_allow_html=True,
)

try:
    supabase = create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"],
    )
except Exception as exc:
    st.error(f"Could not connect to Supabase. Check your app secrets: {exc}")
    st.stop()

try:
    products = []
    page_size = 1000
    offset = 0
    while True:
        page = (
            supabase.table("products")
            .select("id, name, price, emoji")
            .range(offset, offset + page_size - 1)
            .execute()
            .data
        )
        products.extend(page)
        if len(page) < page_size:
            break
        offset += page_size
except Exception as exc:
    st.error(f"Could not load products: {exc}")
    products = []


def add_to_cart(product):
    product_key = str(product["id"])
    if product_key in st.session_state.cart:
        st.session_state.cart[product_key]["quantity"] += 1
    else:
        st.session_state.cart[product_key] = {
            "product": product,
            "quantity": 1,
        }


with st.sidebar:
    st.header("Your cart")
    cart = st.session_state.cart
    if cart:
        total = 0.0
        for item in cart.values():
            product = item["product"]
            quantity = item["quantity"]
            price = float(product["price"])
            total += price * quantity
            st.write(f"**{product['name']}** × {quantity} — ${price * quantity:.2f}")
        st.markdown(f"### Total: ${total:.2f}")
    else:
        st.caption("Your cart is empty.")

    customer_name = st.text_input("Customer name", key="customer_name")
    if st.button("Place order", type="primary", use_container_width=True):
        if not cart:
            st.warning("Add an item to your cart before placing an order.")
        elif not customer_name.strip():
            st.warning("Enter your name before placing an order.")
        else:
            order_rows = [
                {"product_id": item["product"]["id"], "customer": customer_name.strip()}
                for item in cart.values()
                for _ in range(item["quantity"])
            ]
            try:
                supabase.table("orders").insert(order_rows).execute()
            except Exception as exc:
                st.error(f"Could not place your order: {exc}")
            else:
                item_count = sum(item["quantity"] for item in cart.values())
                st.session_state.cart = {}
                st.session_state.order_confirmation = (
                    f"Thanks, {customer_name.strip()}! Your order "
                    f"({item_count} item{'s' if item_count != 1 else ''}) was placed."
                )
                st.rerun()

st.subheader("Shop products")
if products:
    for row_start in range(0, len(products), 3):
        columns = st.columns(3)
        for column, product in zip(columns, products[row_start : row_start + 3]):
            with column:
                with st.container(border=True):
                    st.markdown(
                        f'<div class="product-emoji">{product.get("emoji", "🛍️")}</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"### {product['name']}")
                    st.markdown(
                        f'<div class="product-price">${float(product["price"]):.2f}</div>',
                        unsafe_allow_html=True,
                    )
                    if st.button(
                        "Add to cart",
                        key=f"add-{product['id']}",
                        use_container_width=True,
                    ):
                        add_to_cart(product)
                        st.rerun()
else:
    st.info("There are no products to show yet.")

st.divider()
st.subheader("Recent orders")
try:
    recent_orders = (
        supabase.table("orders")
        .select("customer, created_at, products(name)")
        .order("created_at", desc=True)
        .limit(10)
        .execute()
        .data
    )
except Exception as exc:
    st.error(f"Could not load recent orders: {exc}")
else:
    if recent_orders:
        for order in recent_orders:
            related_product = order.get("products")
            if isinstance(related_product, list):
                related_product = related_product[0] if related_product else {}
            product_name = (
                related_product.get("name", "Unknown product")
                if isinstance(related_product, dict)
                else "Unknown product"
            )
            st.write(
                f"**{order.get('customer', 'Guest')}** ordered **{product_name}** "
                f"· {order.get('created_at', 'Time unavailable')}"
            )
    else:
        st.caption("No recent orders yet.")
