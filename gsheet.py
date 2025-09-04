from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import httpx
from mcp.server.fastmcp import FastMCP
import pandas as pd
from functools import lru_cache

mcp = FastMCP("gsheet")
SERVICE_ACCOUNT_FILE = "token.json"

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]

SPREADSHEET_ID = "1KtX3z2mCxdVZBBs83Wan-A-flHLsZ_cxdFN6KzbqKzU"
RANGE = "example data"

creds = service_account.Credentials.from_service_account_file(
    SERVICE_ACCOUNT_FILE, scopes=SCOPES
)
service = build("sheets", "v4", credentials=creds)

@lru_cache()
def get_data():
    """
    Fetches data from Google Sheets and returns it as a pandas DataFrame.
    
    Returns:
        pd.DataFrame: A DataFrame containing cleaned and typed sales data.
    """
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=SPREADSHEET_ID, range=RANGE)
        .execute()
    )
    
    data = result.get("values", [])
    data = pd.DataFrame(data[1:], columns=data[0])

    for col in ["Revenue (USD)", "Cost (USD)", "Units Sold", "Profit (USD)"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")

    data["Month"] = pd.to_datetime(data["Month"], errors="coerce")

    return data

@mcp.tool()
def refresh_data_cache():
    """
    Clears the cached Google Sheets data.
    The next call to get_data() will fetch fresh data from the sheet.
    
    Returns:
        dict: Status message confirming the cache was cleared.
    """
    get_data.cache_clear()
    return {"status": "success", "message": "Data cache cleared. Next call will fetch fresh data."}

@mcp.tool()
def get_total_sales_by_state(state: str):
    """
    Returns total revenue, units sold, and cost for a given state.
    
    Args:
        state (str): The state to filter sales data by.
    
    Returns:
        dict: Aggregated sales values for the state.
    """
    data = get_data()
    revenue = data[data["State"] == state]["Revenue (USD)"].sum()
    units_sold = data[data["State"] == state]["Units Sold"].sum()
    cost = data[data["State"] == state]["Cost (USD)"].sum()
    return {
        "state": state,
        "total_revenue": revenue,
        "total_units_sold": units_sold,
        "total_cost": cost
    }

@mcp.tool()
def get_total_sales_by_product_category(product: str):
    """
    Returns total revenue, units sold, cost, and profit for a given product category.
    
    Args:
        product (str): The product category to filter by.
    
    Returns:
        dict: Aggregated sales values for the product category.
    """
    data = get_data()
    revenue = data[data["Product Category"] == product]["Revenue (USD)"].sum()
    units_sold = data[data["Product Category"] == product]["Units Sold"].sum()
    cost = data[data["Product Category"] == product]["Cost (USD)"].sum()
    profit = data[data["Product Category"] == product]["Profit (USD)"].sum()
    return {
        "product_category": product,
        "total_revenue": revenue,
        "total_units_sold": units_sold,
        "total_cost": cost,
        "total_profit": profit
    }

@mcp.tool()
def get_total_profit_by_state():
    """
    Returns total profit grouped by state.
    
    Returns:
        dict: List of states with their corresponding total profit.
    """
    data = get_data()
    grouped = data.groupby("State")[["Profit (USD)"]].sum().reset_index()
    return {"state_wise_profit": grouped.to_dict(orient="records")}

@mcp.tool()
def get_sales_records_by_state(state: str):
    """
    Returns all sales records for a given state.
    
    Args:
        state (str): The state to filter by.
    
    Returns:
        dict: All sales records for the state.
    """
    data = get_data()
    data = data[data["State"] == state]
    return {
        "state": state,
        "records": data.to_dict(orient="records")
    }

@mcp.tool()
def get_sales_records_by_product_category(product: str):
    """
    Returns all sales records for a given product category.
    
    Args:
        product (str): The product category to filter by.
    
    Returns:
        dict: All sales records for the product category.
    """
    data = get_data()
    data = data[data["Product Category"] == product]
    return {
        "product_category": product,
        "records": data.to_dict(orient="records")
    }

@mcp.tool()
def get_top_n_products_by_revenue(n: int, state: str = None):
    """
    Returns the top N product categories ranked by total revenue.
    Optionally filter by a specific state.
    
    Args:
        n (int): Number of top product categories to return.
        state (str, optional): If provided, filters data to a specific state.
    
    Returns:
        dict: Top N products by revenue.
    """
    data = get_data()
    if state:
        data = data[data["State"] == state]
    grouped = (
        data.groupby("Product Category")["Revenue (USD)"]
        .sum()
        .reset_index()
        .nlargest(n, "Revenue (USD)")
    )
    return {
        "state": state if state else "All States",
        f"top_{n}_products_by_revenue": grouped.to_dict(orient="records")
    }

@mcp.tool()
def get_top_n_states_by_revenue(n: int, product: str = None):
    """
    Returns the top N states ranked by total revenue.
    Optionally filter by product category.
    
    Args:
        n (int): Number of top states to return.
        product (str, optional): If provided, filters data to a specific product category.
    
    Returns:
        dict: Top N states by revenue.
    """
    data = get_data()
    if product:
        data = data[data["Product Category"] == product]
    grouped = (
        data.groupby("State")["Revenue (USD)"]
        .sum()
        .reset_index()
        .nlargest(n, "Revenue (USD)")
    )
    return {
        "product_category": product if product else "All Products",
        f"top_{n}_states_by_revenue": grouped.to_dict(orient="records")
    }

@mcp.tool()
def get_monthly_sales_trend(state: str = None, product: str = None):
    """
    Returns monthly aggregated sales (Revenue, Profit, Units Sold, Cost).
    Can be filtered by state and/or product category.
    
    Args:
        state (str, optional): If provided, filters data to a specific state.
        product (str, optional): If provided, filters data to a specific product category.
    
    Returns:
        dict: Monthly sales trend with applied filters.
    """
    data = get_data()
    if state:
        data = data[data["State"] == state]
    if product:
        data = data[data["Product Category"] == product]
    grouped = (
        data.groupby("Month")[["Revenue (USD)", "Profit (USD)", "Units Sold", "Cost (USD)"]]
        .sum()
        .reset_index()
        .sort_values("Month")
    )
    grouped["Month"] = grouped["Month"].dt.strftime("%b-%Y")
    return {
        "filters": {
            "state": state if state else "All States",
            "product_category": product if product else "All Products"
        },
        "monthly_trend": grouped.to_dict(orient="records")
    }

if __name__ == "__main__":
    mcp.run(transport="stdio")
