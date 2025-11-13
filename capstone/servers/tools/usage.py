# servers/mcp_nova/tools/usage_tool.py
# ==========================================================
# Purpose:
#   Implements the MCP tool for usage reporting.
#   Returns API/email/storage usage vs plan limits.
# ==========================================================
import pandas as pd
from pathlib import Path

DATA = Path("data") / "usage.csv"

def usage_report_impl(account_id: str, month: str):
    """
    Returns usage report for the given account and month.

    Args:
        account_id (str): Account ID (required)
        month (str): Month (required) e.g: 2025-08

    Returns:
        dict with results, explanation, source
    """
    try:
        df = pd.read_csv(DATA)
    except Exception as e:
        return {"error": f"Could not load usage file: {e}"}

    if not account_id:
        return {"error": "Please provide account_id."}

    df = df[df["account_id"].astype(str).str.contains(account_id, case=False, na=False)]
    if month:
        df = df[df["month"].astype(str).str.contains(month, case=False, na=False)]

    if df.empty:
        return {
            "results": [],
            "explanation": f"No usage data found for account {account_id} (month={month}).",
            "source": f"{DATA.name}, rows="
        }

    results = df.to_dict(orient="records")
    explanation = f"Usage data for account {account_id} in month {month or '(all months)'} retrieved successfully."
    source = f"{DATA.name}, rows={','.join(map(str, df.index.tolist()))}"

    return {"results": results, "explanation": explanation, "source": source}


