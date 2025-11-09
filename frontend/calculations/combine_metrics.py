# calculations/combine_metrics.py
from typing import List, Dict, Any, Optional
from calculations.chroma_insghts import fetch_metric_value
from calculations.calcuate_metrics import compute_monthly_kpis as compute_structured_monthly
import os

# Define Category -> Metric -> Allowed sources (priority list)
# Use the matrix you provided: only include sources marked 'Y'
CATEGORY_METRICS = {
    "Sales & Commercial Performance": {
        "Total Sales": ["structured"],
        "Average Transaction Value": ["structured"],
        "Items per Basket": ["structured"],
        "Unique Customer Count": ["structured"],
        "New Customer Count": ["structured"],
    },
    "Customer Experience & Sentiment": {
        "Google Review Rating": ["review"],
        "NLP Sentiment Score of Reviews": ["structured", "review"],  # you marked both
        "Queue Length (Avg / P95)": ["image", "review"],
        "Queue Length per Open Checkout Lanes": ["image"],
    },
    "Operational Excellence": {
        "Sales per Labor Hour": ["structured"],
        "Transactions per Labor Hour": ["structured"],
        "Labor Coverage vs Demand Curve": ["structured"],
        "Employee Performance Rating distribution": ["structured"],
        "Staff behaviour": ["review"],
        "Staff Availability": ["image", "structured"],
    },
    "Store Environment": {
        "Cleanliness Compliance": ["image", "review"],
        "On-Shelf Availability": ["image", "structured"],
        "Placement Quality Score": ["image"],
    }
}

def _map_structured_keys():
    """
    map our calculate_metrics keys to human metric names used above
    """
    return {
        "Total Sales": "TotalSales",
        "Average Transaction Value": "AverageTransactionValue",
        "Items per Basket": "ItemsPerBasket",
        "Unique Customer Count": "UniqueCustomers",
        "New Customer Count": "NewCustomers",
        "NLP Sentiment Score of Reviews": "SentimentScore",
        "Sales per Labor Hour": "SalesPerLaborHour",
        "Transactions per Labor Hour": "TransactionsPerLaborHour",
        "Labor Coverage vs Demand Curve": "CoverageIndex",
        # Employee distribution handled separately
    }

def build_category_payload(engine, sel_stores: Optional[List[str]] = None) -> Dict[str, Any]:
    """
    Returns a structure with per-category metrics, picking values from allowed sources.
    For structured metrics, we pull from compute_structured_monthly() and prefer it when allowed.
    For image/review, we query chroma `store_insights`.
    """
    structured = compute_structured_monthly(engine, sel_stores or None)
    if structured is None:
        structured = {}
    mapped = _map_structured_keys()

    payload = {"labels": structured.get("labels", {}), "categories": {}}

    for cat, metrics in CATEGORY_METRICS.items():
        cat_out = {}
        for metric_name, allowed_sources in metrics.items():
            value = None
            source_used = None
            date = None

            # if structured is allowed and mapping exists
            if "structured" in allowed_sources and metric_name in mapped:
                val = structured.get("current", {}).get(mapped[metric_name])
                prev_val = structured.get("previous", {}).get(mapped[metric_name])
                value = val
                source_used = "structured" if val is not None else None
                date = payload["labels"].get("latest")

            # if still None or structured not allowed, try chroma (image/review)
            if (value is None) and any(s in ["image", "review"] for s in allowed_sources):
                # priority: use allowed_sources order; translate "review"->source "review" in chroma
                chroma_order = [s for s in allowed_sources if s in ("image", "review")]
                rec = None
                for s in chroma_order:
                    rec = fetch_metric_value(sel_stores[0] if sel_stores else None, metric_name, [s])
                    if rec and rec.get("value") is not None:
                        value = rec.get("value")
                        source_used = rec.get("source") or s
                        date = rec.get("date")
                        break

            # For employee distribution, include the structured distribution table
            if metric_name == "Employee Performance Rating distribution":
                dist_df = structured.get("distribution")
                cat_out[metric_name] = {"value": dist_df.to_dict(orient="records") if dist_df is not None else None, "source": "structured"}
            else:
                cat_out[metric_name] = {"value": value, "source": source_used, "date": date}

        payload["categories"][cat] = cat_out

    return payload
