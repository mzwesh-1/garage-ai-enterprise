import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import datetime, date, timedelta
import hashlib
import random
import os

# ======================================================
# CONFIG
# ======================================================

st.set_page_config(
    page_title="Garage AI Enterprise",
    page_icon="⛽",
    layout="wide"
)

DB_NAME = "garage_ai_enterprise.db"

# ======================================================
# DATABASE
# ======================================================


def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)


conn = get_connection()
c = conn.cursor()


# ======================================================
# CREATE TABLES
# ======================================================


def create_tables():
    c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT
    )
    ''')

    c.execute('''
    CREATE TABLE IF NOT EXISTS employees (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        role TEXT,
        phone TEXT,
        salary REAL,
        status TEXT
    )
    ''')

    c.execute('''
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        category TEXT,
        stock INTEGER,
        cost_price REAL,
        selling_price REAL,
        reorder_level INTEGER
    )
    ''')

    c.execute('''
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_name TEXT,
        quantity INTEGER,
        revenue REAL,
        sale_date TEXT,
        shift TEXT
    )
    ''')

    c.execute('''
    CREATE TABLE IF NOT EXISTS fuel (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fuel_type TEXT,
        capacity REAL,
        current_level REAL,
        litres_sold REAL,
        litres_pumped REAL
    )
    ''')

    conn.commit()


create_tables()

# ======================================================
# DEFAULT ADMIN
# ======================================================


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


c.execute("SELECT * FROM users WHERE username='admin'")
admin = c.fetchone()

if not admin:
    c.execute(
        "INSERT INTO users (username,password,role) VALUES (?,?,?)",
        (
            "admin",
            hash_password("admin123"),
            "Administrator"
        )
    )
    conn.commit()

# ======================================================
# SIDEBAR
# ======================================================

st.sidebar.title("⛽ Garage AI Enterprise")

# ======================================================
# LOGIN SYSTEM
# ======================================================

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False


if not st.session_state.logged_in:

    st.title("🔐 Garage AI Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):

        hashed = hash_password(password)

        c.execute(
            "SELECT * FROM users WHERE username=? AND password=?",
            (username, hashed)
        )

        user = c.fetchone()

        if user:
            st.session_state.logged_in = True
            st.session_state.username = username
            st.success("Login successful")
            st.rerun()
        else:
            st.error("Invalid username or password")

    st.info("Default Login → admin / admin123")

else:

    # ======================================================
    # NAVIGATION
    # ======================================================

    menu = st.sidebar.radio(
        "Navigation",
        [
            "Dashboard",
            "Employees",
            "Inventory",
            "Sales",
            "Fuel Management",
            "Fraud Detection",
            "AI Insights"
        ]
    )

    # ======================================================
    # DASHBOARD
    # ======================================================

    if menu == "Dashboard":

        st.title("📊 Executive Dashboard")

        sales_df = pd.read_sql_query("SELECT * FROM sales", conn)
        products_df = pd.read_sql_query("SELECT * FROM products", conn)
        employees_df = pd.read_sql_query("SELECT * FROM employees", conn)
        fuel_df = pd.read_sql_query("SELECT * FROM fuel", conn)

        total_revenue = 0

        if not sales_df.empty:
            total_revenue = sales_df["revenue"].sum()

        total_stock = 0

        if not products_df.empty:
            total_stock = products_df["stock"].sum()

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric("Revenue", f"R{total_revenue:,.2f}")

        with col2:
            st.metric("Products", len(products_df))

        with col3:
            st.metric("Employees", len(employees_df))

        with col4:
            st.metric("Stock Units", total_stock)

        st.divider()

        if not sales_df.empty:

            chart = px.bar(
                sales_df,
                x="product_name",
                y="revenue",
                title="Sales Revenue"
            )

            st.plotly_chart(chart, use_container_width=True)

        st.subheader("⛽ Fuel Levels")

        if not fuel_df.empty:
            for _, row in fuel_df.iterrows():
                pct = row["current_level"] / row["capacity"]
                st.progress(pct, text=f'{row["fuel_type"]}: {row["current_level"]}L')

    # ======================================================
    # EMPLOYEES
    # ======================================================

    elif menu == "Employees":

        st.title("👥 Employee Management")

        tab1, tab2 = st.tabs(["Employee List", "Add Employee"])

        with tab1:

            employees_df = pd.read_sql_query(
                "SELECT * FROM employees",
                conn
            )

            st.dataframe(employees_df, use_container_width=True)

        with tab2:

            with st.form("employee_form"):

                name = st.text_input("Employee Name")
                role = st.selectbox(
                    "Role",
                    [
                        "Manager",
                        "Cashier",
                        "Pump Attendant",
                        "Supervisor"
                    ]
                )
                phone = st.text_input("Phone")
                salary = st.number_input("Salary", min_value=0.0)

                if st.form_submit_button("Add Employee"):

                    c.execute(
                        "INSERT INTO employees (name,role,phone,salary,status) VALUES (?,?,?,?,?)",
                        (name, role, phone, salary, "Active")
                    )

                    conn.commit()

                    st.success("Employee added successfully")
                    st.rerun()

    # ======================================================
    # INVENTORY
    # ======================================================

    elif menu == "Inventory":

        st.title("🛒 Inventory Management")

        tab1, tab2 = st.tabs(["Inventory List", "Add Product"])

        with tab1:

            products_df = pd.read_sql_query(
                "SELECT * FROM products",
                conn
            )

            st.dataframe(products_df, use_container_width=True)

            st.subheader("⚠️ Low Stock Alerts")

            if not products_df.empty:

                low_stock = products_df[
                    products_df["stock"] <= products_df["reorder_level"]
                ]

                if not low_stock.empty:
                    st.warning(low_stock[["name", "stock"]])
                else:
                    st.success("No low stock detected")

        with tab2:

            with st.form("product_form"):

                name = st.text_input("Product Name")
                category = st.selectbox(
                    "Category",
                    [
                        "Beverages",
                        "Snacks",
                        "Oil",
                        "Accessories"
                    ]
                )

                stock = st.number_input("Stock", min_value=0)
                cost_price = st.number_input("Cost Price", min_value=0.0)
                selling_price = st.number_input("Selling Price", min_value=0.0)
                reorder = st.number_input("Reorder Level", min_value=1)

                if st.form_submit_button("Add Product"):

                    c.execute(
                        "INSERT INTO products (name,category,stock,cost_price,selling_price,reorder_level) VALUES (?,?,?,?,?,?)",
                        (
                            name,
                            category,
                            stock,
                            cost_price,
                            selling_price,
                            reorder
                        )
                    )

                    conn.commit()

                    st.success("Product added successfully")
                    st.rerun()

    # ======================================================
    # SALES
    # ======================================================

    elif menu == "Sales":

        st.title("💰 Sales Management")

        products_df = pd.read_sql_query("SELECT * FROM products", conn)

        if products_df.empty:
            st.warning("Add products first")

        else:

            product_names = products_df["name"].tolist()

            with st.form("sales_form"):

                selected = st.selectbox("Product", product_names)
                quantity = st.number_input("Quantity", min_value=1)
                shift = st.selectbox(
                    "Shift",
                    ["Morning", "Afternoon", "Night"]
                )

                if st.form_submit_button("Record Sale"):

                    row = products_df[
                        products_df["name"] == selected
                    ].iloc[0]

                    revenue = quantity * row["selling_price"]

                    new_stock = row["stock"] - quantity

                    if new_stock < 0:
                        st.error("Not enough stock")

                    else:

                        c.execute(
                            "INSERT INTO sales (product_name,quantity,revenue,sale_date,shift) VALUES (?,?,?,?,?)",
                            (
                                selected,
                                quantity,
                                revenue,
                                str(date.today()),
                                shift
                            )
                        )

                        c.execute(
                            "UPDATE products SET stock=? WHERE id=?",
                            (new_stock, row["id"])
                        )

                        conn.commit()

                        st.success(f"Sale recorded → R{revenue:.2f}")
                        st.rerun()

        st.divider()

        sales_df = pd.read_sql_query("SELECT * FROM sales", conn)

        st.dataframe(sales_df, use_container_width=True)

    # ======================================================
    # FUEL MANAGEMENT
    # ======================================================

    elif menu == "Fuel Management":

        st.title("⛽ Fuel Management")

        tab1, tab2 = st.tabs(["Fuel Tanks", "Add Fuel Tank"])

        with tab1:

            fuel_df = pd.read_sql_query("SELECT * FROM fuel", conn)

            st.dataframe(fuel_df, use_container_width=True)

            if not fuel_df.empty:

                for _, row in fuel_df.iterrows():

                    st.subheader(row["fuel_type"])

                    pct = row["current_level"] / row["capacity"]

                    st.progress(pct)

        with tab2:

            with st.form("fuel_form"):

                fuel_type = st.selectbox(
                    "Fuel Type",
                    ["Petrol 93", "Petrol 95", "Diesel"]
                )

                capacity = st.number_input("Capacity", min_value=1000.0)
                current = st.number_input("Current Level", min_value=0.0)
                sold = st.number_input("Litres Sold", min_value=0.0)
                pumped = st.number_input("Litres Pumped", min_value=0.0)

                if st.form_submit_button("Save Fuel Data"):

                    c.execute(
                        "INSERT INTO fuel (fuel_type,capacity,current_level,litres_sold,litres_pumped) VALUES (?,?,?,?,?)",
                        (
                            fuel_type,
                            capacity,
                            current,
                            sold,
                            pumped
                        )
                    )

                    conn.commit()

                    st.success("Fuel data saved")
                    st.rerun()

    # ======================================================
    # FRAUD DETECTION
    # ======================================================

    elif menu == "Fraud Detection":

        st.title("🚨 Fraud Detection")

        fuel_df = pd.read_sql_query("SELECT * FROM fuel", conn)

        if fuel_df.empty:
            st.warning("No fuel data available")

        else:

            alerts = []

            for _, row in fuel_df.iterrows():

                loss = row["litres_pumped"] - row["litres_sold"]

                if loss > 100:

                    alerts.append(
                        {
                            "Fuel": row["fuel_type"],
                            "Loss": loss,
                            "Risk": "HIGH"
                        }
                    )

            if alerts:

                st.error("Possible fuel theft detected")

                alert_df = pd.DataFrame(alerts)
                st.dataframe(alert_df, use_container_width=True)

            else:
                st.success("No fraud detected")

    # ======================================================
    # AI INSIGHTS
    # ======================================================

    elif menu == "AI Insights":

        st.title("🤖 AI Business Intelligence")

        sales_df = pd.read_sql_query("SELECT * FROM sales", conn)
        products_df = pd.read_sql_query("SELECT * FROM products", conn)

        insights = []

        if not products_df.empty:

            low_stock = products_df[
                products_df["stock"] <= products_df["reorder_level"]
            ]

            for _, row in low_stock.iterrows():
                insights.append(
                    f"⚠️ Reorder {row['name']} immediately"
                )

        if not sales_df.empty:

            revenue = sales_df["revenue"].sum()

            if revenue > 50000:
                insights.append(
                    "📈 Sales performance is strong this month"
                )
            else:
                insights.append(
                    "📉 Sales are below target"
                )

        if insights:

            for item in insights:
                st.info(item)

        else:
            st.info("No insights available")

        st.divider()

        st.subheader("AI Daily Summary")

        summary = f'''
        Daily Garage Summary

        - Revenue records analyzed
        - Inventory levels checked
        - Fraud scan completed
        - Fuel levels monitored

        Recommendation:
        Increase stock monitoring during night shifts.
        '''

        st.success(summary)

    # ======================================================
    # LOGOUT
    # ======================================================

    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()

# ======================================================
# RUN COMMAND
# ======================================================

# Save this file as app.py
#
# Install:
# pip install streamlit pandas plotly
#
# Run:
# streamlit run app.py
