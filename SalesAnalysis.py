import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

st.set_page_config(page_title="Superstore Sales Dashboard", layout="wide")
st.title("🛒 Sales Analysis Dashboard")

uploaded_file = st.file_uploader("Upload Superstore CSV file", type=["csv"])

if uploaded_file:
    try:
        # Read file safely
        try:
            df = pd.read_csv(uploaded_file)
        except UnicodeDecodeError:
            uploaded_file.seek(0)
            df = pd.read_csv(uploaded_file, encoding="ISO-8859-1")

        st.success("✅ Dataset Loaded Successfully")
        st.write("Original Columns:", df.columns.tolist())

        # ================= CLEAN COLUMN NAMES =================
        df.columns = df.columns.str.lower().str.strip()
        clean_cols = {c: c.replace(" ", "").replace("_", "").replace("-", "") for c in df.columns}

        def find_col_like(keys):
            for original, cleaned in clean_cols.items():
                for k in keys:
                    if k in cleaned:
                        return original
            return None

        # Auto detect columns
        date_col = find_col_like(["shipdate", "orderdate", "date"])
        sales_col = find_col_like(["sales", "revenue", "total"])
        profit_col = find_col_like(["profit"])
        region_col = find_col_like(["region"])
        category_col = find_col_like(["category"])
        product_col = find_col_like(["productname", "product"])
        postal_col = find_col_like(["postalcode", "zipcode"])

        st.write("Detected Date Column:", date_col)
        st.write("Detected Sales Column:", sales_col)
        st.write("Detected Profit Column:", profit_col)

        # ================= BASIC CLEANING =================
        if postal_col:
            df[postal_col] = df[postal_col].fillna(0)

        df = df.drop_duplicates()

        # Convert numeric columns
        if sales_col:
            df[sales_col] = pd.to_numeric(df[sales_col], errors="coerce")
        if profit_col:
            df[profit_col] = pd.to_numeric(df[profit_col], errors="coerce")

        # Profit Margin
        if sales_col and profit_col:
            df["profit_margin"] = (df[profit_col] / df[sales_col]) * 100

        # ================= DATE HANDLING (OPTIONAL) =================
        date_available = False
        if date_col:
            df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
            df["year"] = df[date_col].dt.year
            df["month"] = df[date_col].dt.month
            df["month_name"] = df[date_col].dt.strftime("%B")
            date_available = True
        else:
            st.warning("⚠ No Date Column Found → Year filter & Monthly Trend disabled")

        # ================= SIDEBAR FILTERS =================
        st.sidebar.header("📊 Filters")

        df_filtered = df.copy()

        # Year filter ONLY if date exists
        if date_available:
            year_list = sorted(df["year"].dropna().unique())
            selected_year = st.sidebar.multiselect("Select Year", year_list, default=year_list)
            df_filtered = df_filtered[df_filtered["year"].isin(selected_year)]

        # Region Filter
        if region_col:
            region_list = sorted(df[region_col].dropna().unique())
            selected_region = st.sidebar.multiselect("Select Region", region_list, default=region_list)
            df_filtered = df_filtered[df_filtered[region_col].isin(selected_region)]

        # Category Filter
        if category_col:
            category_list = sorted(df[category_col].dropna().unique())
            selected_category = st.sidebar.multiselect("Select Category", category_list, default=category_list)
            df_filtered = df_filtered[df_filtered[category_col].isin(selected_category)]

        # ================= KPIs =================
        st.subheader("📌 Key Metrics")
        c1, c2, c3, c4 = st.columns(4)

        if sales_col:
            total_sales = df_filtered[sales_col].sum()
            c1.metric("Total Sales", f"${total_sales:,.2f}")

        if profit_col:
            total_profit = df_filtered[profit_col].sum()
            c2.metric("Total Profit", f"${total_profit:,.2f}")

        if product_col:
            total_products = df_filtered[product_col].nunique()
            c3.metric("Total Products", total_products)

        if sales_col and profit_col:
            pm = (total_profit / total_sales) * 100 if total_sales > 0 else 0
            c4.metric("Profit Margin", f"{pm:.2f}%")

        sns.set_style("whitegrid")
        plt.rcParams["figure.figsize"] = (12,6)

        # ================= CHARTS =================

        # Monthly Trend ONLY if date exists
        if date_available and sales_col:
            st.subheader("📈 Monthly Sales Trend")
            monthly_sales = df_filtered.groupby(["year", "month"])[sales_col].sum().reset_index()
            fig, ax = plt.subplots()
            sns.lineplot(data=monthly_sales, x="month", y=sales_col, hue="year", marker="o", palette="tab10", ax=ax)
            ax.set_xlabel("Month")
            ax.set_ylabel("Total Sales")
            st.pyplot(fig)

        # Region Sales
        if region_col and sales_col:
            st.subheader("🌍 Region-wise Sales")
            region_sales = df_filtered.groupby(region_col)[sales_col].sum().sort_values(ascending=False)
            fig, ax = plt.subplots()
            region_sales.plot(kind="bar", ax=ax)
            ax.set_xlabel("Region")
            ax.set_ylabel("Total Sales")
            st.pyplot(fig)

        # Category Profit
        if category_col and profit_col:
            st.subheader("💰 Profit by Category")
            cat_profit = df_filtered.groupby(category_col)[profit_col].sum().sort_values(ascending=False)
            fig, ax = plt.subplots()
            cat_profit.plot(kind="bar", color="green", ax=ax)
            ax.set_xlabel("Category")
            ax.set_ylabel("Total Profit")
            st.pyplot(fig)

        # Top Products
        if product_col and sales_col:
            st.subheader("🏆 Top 10 Products by Sales")
            top_products = df_filtered.groupby(product_col)[sales_col].sum().sort_values(ascending=False).head(10)
            fig, ax = plt.subplots()
            sns.barplot(x=top_products.values, y=top_products.index, ax=ax)
            ax.set_xlabel("Total Sales")
            ax.set_ylabel("Product")
            st.pyplot(fig)

        # Sales vs Profit
        if sales_col and profit_col and category_col:
            st.subheader("📊 Sales vs Profit Distribution")
            fig, ax = plt.subplots()
            sns.scatterplot(data=df_filtered, x=sales_col, y=profit_col, hue=category_col, ax=ax)
            st.pyplot(fig)

        # Profit Margin Distribution
        if "profit_margin" in df_filtered.columns:
            st.subheader("📉 Profit Margin Distribution")
            fig, ax = plt.subplots()
            sns.histplot(df_filtered["profit_margin"], bins=30, kde=True, ax=ax)
            ax.set_xlabel("Profit Margin %")
            st.pyplot(fig)

    except Exception as e:
        st.error(f"❌ Error: {e}")
