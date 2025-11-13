# servers/mcp_nova/tools/account_tool.py
# ==========================================================
# Purpose:
#   Implements the MCP tool for account lookup.
#   Returns account details by account_id or company name.
# ==========================================================
import pandas as pd
from pathlib import Path

DATA = Path("data") / "accounts.csv"

def account_lookup_impl(account_id: str = None, company: str = None):
    """
    Returns matching account details.

    Args:
        account_id (str): Account ID to filter (optional)
        company (str): Company name to filter (optional)

    Returns:
        dict with results, explanation, source
    """
    try:
        df = pd.read_csv(DATA)
    except Exception as e:
        return {"error": f"Could not load accounts file: {e}"}

    # Apply filters
    if account_id:
        df = df[df["account_id"].astype(str).str.contains(account_id, case=False, na=False)]
    elif company:
        df = df[df["company"].astype(str).str.contains(company, case=False, na=False)]
    else:
        return {"error": "Please provide either account_id or company."}

    if df.empty:
        return {
            "results": [],
            "explanation": f"No matching account found for account_id={account_id} or company={company}.",
            "source": f"{DATA.name}, rows="
        }

    results = df.to_dict(orient="records")
    explanation = f"Found {len(results)} matching account(s) with plan, renewal, and CSM details."
    source = f"{DATA.name}, rows={','.join(map(str, df.index.tolist()))}"

    return {"results": results, "explanation": explanation, "source": source}