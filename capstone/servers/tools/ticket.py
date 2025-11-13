# servers/mcp_nova/tools/ticket_tool.py
# ==========================================================
# Purpose:
#   Implements the MCP tool for summarizing support tickets.
#   Returns top N recent open or pending tickets, along with
#   SLA risk detection based on window_days.
# ==========================================================
import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta

DATA = Path("data") / "tickets.csv"

def ticket_summary_impl(account_id: str, window_days: int = 90, top_n: int = 10):
    """
    Returns a JSON summary of open/pending tickets within a given window.

    Args:
        account_id (str): Account ID to filter
        window_days (int): SLA threshold in days (default=90).
        top_n (int): Max number of tickets to return (default=10).

    Returns:
        dict: {
            "results": [...],
            "explanation": str,
            "source": str
        }
    """

    try:
        df = pd.read_csv(DATA, parse_dates=["opened_on"])
    except Exception as e:
        return {"error": f"Could not load tickets file: {e}"}

    # Optional filtering by account
    if account_id:
        df = df[df["account_id"].astype(str).str.contains(account_id, case=False, na=False)]

    if df.empty:
        return {
            "results": [],
            "explanation": f"No tickets found for account '{account_id}'.",
            "source": f"{DATA.name}, rows="
        }

    # Compute ticket age and SLA risk
    today = datetime.utcnow().date()
    df["age_days"] = (today - df["opened_on"].dt.date).apply(lambda x: x.days)
    df["sla_risk"] = df.apply(
        lambda r: r["status"].lower() in ["open", "pending"] and r["age_days"] > window_days,
        axis=1
    )

    # Keep open & pending tickets only
    df_active = df[df["status"].str.lower().isin(["open", "pending"])].copy()
    if df_active.empty:
        return {
            "results": [],
            "explanation": "No open or pending tickets currently.",
            "source": f"{DATA.name}, rows="
        }

    # Sort by priority (High→Low), then by opened_on (newest first)
    priority_order = {"High": 1, "Medium": 2, "Low": 3}
    df_active["priority_rank"] = df_active["priority"].map(priority_order)
    df_active = df_active.sort_values(by=["priority_rank", "opened_on"], ascending=[True, False])

    # Limit top N
    top = df_active.head(top_n)

    # Build results
    results = top.apply(
        lambda r: {
            "ticket_id": r["ticket_id"],
            "account_id": r["account_id"],
            "opened_on": r["opened_on"].strftime("%Y-%m-%d"),
            "priority": r["priority"],
            "status": r["status"],
            "subject": r["subject"],
            "owner": r["owner"],
            "age_days": int(r["age_days"]),
            "sla_risk": bool(r["sla_risk"]),
        },
        axis=1
    ).to_list()

    # Overview counts
    total = len(df)
    open_count = int((df["status"].str.lower() == "open").sum())
    pending_count = int((df["status"].str.lower() == "pending").sum())
    sla_risks = int(df["sla_risk"].sum())

    explanation = (
        f"Found {len(results)} active tickets for account '{account_id}'. "
        f"{open_count} open, {pending_count} pending, {sla_risks} tickets exceeding SLA threshold ({window_days} days)."
    )

    source = f"{DATA.name}, rows={','.join(map(str, top.index.tolist()))}"

    return {
        "results": results,
        "explanation": explanation,
        "source": source
    }