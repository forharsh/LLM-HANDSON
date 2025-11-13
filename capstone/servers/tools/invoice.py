# servers/mcp_nova/tools/invoice_tool.py
# ==========================================================
# Purpose:
#   Implements the MCP tool for invoice status lookup.
#   Returns invoice details filtered by account_id, period, or invoice_id.
# ==========================================================
import pandas as pd
from pathlib import Path

DATA = Path("data") / "invoices.csv"

def invoice_status_impl(account_id: str, period: str = None, invoice_id: str = None):
    """
    Returns invoice details by account, period, or invoice ID.

    Args:
        account_id (str): Account ID
        period (str): Billing period (e.g. '2025-10')
        invoice_id (str): Invoice ID

    Returns:
        dict with results, explanation, source
    """
    try:
        df = pd.read_csv(DATA)
    except Exception as e:
        return {"error": f"Could not load invoices file: {e}"}

    # Filter logic
    if invoice_id:
        df = df[df["invoice_id"].astype(str).str.contains(invoice_id, case=False, na=False)]
    elif account_id:
        df = df[df["account_id"].astype(str).str.contains(account_id, case=False, na=False)]
        if period:
            df = df[df["period"].astype(str).str.contains(period, case=False, na=False)]
    else:
        return {"error": "Please provide at least account_id or invoice_id."}

    if df.empty:
        return {
            "results": [],
            "explanation": "No invoices found matching the given criteria.",
            "source": f"{DATA.name}, rows="
        }

    results = df.to_dict(orient="records")
    explanation = f"Found {len(results)} invoice(s) matching the given criteria."
    source = f"{DATA.name}, rows={','.join(map(str, df.index.tolist()))}"

    return {"results": results, "explanation": explanation, "source": source}


