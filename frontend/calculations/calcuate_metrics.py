
import os
import pandas as pd
from fr_config.connection import fetch_df

# Env
SCHEMA =  "dbo"
TXN_TABLE = f"{SCHEMA}.customer_transactions"
DATE_COL  =  "[Date]"
STORE_COL =  "Store"
TOTAL_QTY_COL  =  "Total_Quantity"
TOTAL_AMT_COL  =  "Total_Amount"
CUSTOMER_ID_COL=  "Customer_ID"
FEEDBACK_COL   =  "Customer_Feedback"

EMP_TABLE =  f"{SCHEMA}.employee_info"
EMP_ID_COL =  "Employee_ID"
EMP_STORE_COL = "Store"
EMP_RATING_COL =  "[Overall Employee Performance Rating]"

SHIFTS_TABLE =  f"{SCHEMA}.employee_shifts"
SHIFTS_DATE_COL =  "Date"
SHIFTS_STORE_COL =  "Store"
SHIFT_HOURS_COL =  "Shift_Hours"


def _store_in_clause(stores):
    if not stores:
        return "", {}
    names = []
    params = {}
    for i, s in enumerate(stores):
        key = f"store_{i}"
        names.append(f":{key}")
        params[key] = s
    clause = f" AND {STORE_COL} IN (" + ",".join(names) + ")"
    return clause, params


def get_latest_month_bounds(engine, stores=None):
    clause, p = _store_in_clause(stores)
    # Max date from txns
    sql_tx = f"SELECT MAX(CAST({DATE_COL} AS date)) AS maxdate FROM {TXN_TABLE} WHERE 1=1{clause}"
    # Max date from shifts
    sql_sh = f"SELECT MAX(CAST({SHIFTS_DATE_COL} AS date)) AS maxdate FROM {SHIFTS_TABLE} WHERE 1=1" + (f" AND {SHIFTS_STORE_COL} IN (" + ",".join([f':{k}' for k in p]) + ")" if p else "")

    dft = fetch_df(engine, sql_tx, p)
    dfs = fetch_df(engine, sql_sh, p)

    mt = pd.to_datetime(dft.iloc[0]["maxdate"]) if not dft.empty else None
    ms = pd.to_datetime(dfs.iloc[0]["maxdate"]) if not dfs.empty else None

    max_date = max([d for d in [mt, ms] if pd.notnull(d)]) if any(pd.notnull(x) for x in [mt, ms]) else None
    if max_date is None:
        return None

    latest_start = pd.Timestamp(max_date.year, max_date.month, 1)
    next_start = (latest_start + pd.offsets.MonthBegin(1))
    prev_start = (latest_start - pd.offsets.MonthBegin(1))
    return {
        "latest_start": latest_start.date(),
        "next_start": next_start.date(),
        "prev_start": prev_start.date(),
        "latest_label": latest_start.strftime("%b %Y"),
        "prev_label": (prev_start).strftime("%b %Y"),
    }


def _sum_tx(engine, start, next_start, stores=None, expr=TOTAL_AMT_COL):
    clause, p = _store_in_clause(stores)
    sql = f"""
    SELECT SUM(CAST({expr} AS float)) AS s
    FROM {TXN_TABLE}
    WHERE CAST({DATE_COL} AS date) >= :start AND CAST({DATE_COL} AS date) < :next_start {clause}
    """
    return (fetch_df(engine, sql, {"start": start, "next_start": next_start, **p}).iloc[0]["s"]) or 0.0


def _count_tx(engine, start, next_start, stores=None):
    clause, p = _store_in_clause(stores)
    sql = f"""
    SELECT COUNT(*) AS c
    FROM {TXN_TABLE}
    WHERE CAST({DATE_COL} AS date) >= :start AND CAST({DATE_COL} AS date) < :next_start {clause}
    """
    return int((fetch_df(engine, sql, {"start": start, "next_start": next_start, **p}).iloc[0]["c"]) or 0)


def _avg_items(engine, start, next_start, stores=None):
    clause, p = _store_in_clause(stores)
    sql = f"""
    SELECT AVG(CAST({TOTAL_QTY_COL} AS float)) AS a
    FROM {TXN_TABLE}
    WHERE CAST({DATE_COL} AS date) >= :start AND CAST({DATE_COL} AS date) < :next_start {clause}
    """
    val = fetch_df(engine, sql, {"start": start, "next_start": next_start, **p}).iloc[0]["a"]
    return float(val) if val is not None else 0.0


def _unique_customers(engine, start, next_start, stores=None):
    clause, p = _store_in_clause(stores)
    sql = f"""
    SELECT COUNT(DISTINCT {CUSTOMER_ID_COL}) AS c
    FROM {TXN_TABLE}
    WHERE CAST({DATE_COL} AS date) >= :start AND CAST({DATE_COL} AS date) < :next_start {clause}
    """
    return int((fetch_df(engine, sql, {"start": start, "next_start": next_start, **p}).iloc[0]["c"]) or 0)


def _new_customers(engine, start, next_start, stores=None):
    clause, p = _store_in_clause(stores)
    sql = f"""
    WITH firsts AS (
      SELECT {CUSTOMER_ID_COL} AS cid, MIN(CAST({DATE_COL} AS date)) AS first_date
      FROM {TXN_TABLE}
      WHERE 1=1 {clause}
      GROUP BY {CUSTOMER_ID_COL}
    )
    SELECT COUNT(DISTINCT t.{CUSTOMER_ID_COL}) AS c
    FROM {TXN_TABLE} t
    JOIN firsts f ON f.cid = t.{CUSTOMER_ID_COL}
    WHERE CAST(t.{DATE_COL} AS date) >= :start AND CAST(t.{DATE_COL} AS date) < :next_start
      AND f.first_date >= :start AND f.first_date < :next_start {clause}
    """
    return int((fetch_df(engine, sql, {"start": start, "next_start": next_start, **p}).iloc[0]["c"]) or 0)


def _sentiment(engine, start, next_start, stores=None):
    clause, p = _store_in_clause(stores)
    # Map: Excellent=1.0, Good=0.5, Average=0.0, Bad=-0.5; NULL excluded
    sql = f"""
    SELECT AVG(CAST(CASE
        WHEN {FEEDBACK_COL} = 'Excellent' THEN 1.0
        WHEN {FEEDBACK_COL} = 'Good' THEN 0.5
        WHEN {FEEDBACK_COL} = 'Average' THEN 0.0
        WHEN {FEEDBACK_COL} = 'Bad' THEN -0.5
        ELSE NULL
    END AS float)) AS s
    FROM {TXN_TABLE}
    WHERE CAST({DATE_COL} AS date) >= :start AND CAST({DATE_COL} AS date) < :next_start {clause}
    """
    val = fetch_df(engine, sql, {"start": start, "next_start": next_start, **p}).iloc[0]["s"]
    return float(val) if val is not None else None


def _sum_shift_hours(engine, start, next_start, stores=None):
    clause, p = _store_in_clause(stores)
    # Note: Using shifts table columns
    s_clause = ""
    if p:
        names = ",".join([f":{k}" for k in p])
        s_clause = f" AND {SHIFTS_STORE_COL} IN (" + names + ")"
    sql = f"""
    SELECT SUM(CAST({SHIFT_HOURS_COL} AS float)) AS h
    FROM {SHIFTS_TABLE}
    WHERE CAST({SHIFTS_DATE_COL} AS date) >= :start AND CAST({SHIFTS_DATE_COL} AS date) < :next_start {s_clause}
    """
    val = fetch_df(engine, sql, {"start": start, "next_start": next_start, **p}).iloc[0]["h"]
    return float(val) if val is not None else 0.0


def _coverage_index(engine, start, next_start, stores=None):
    clause, p = _store_in_clause(stores)
    # Daily coverage index (sum of min of shares), 0..1
    s_clause_sh = ""
    if p:
        names = ",".join([f":{k}" for k in p])
        s_clause_sh = f" AND {SHIFTS_STORE_COL} IN (" + names + ")"
    sql = f"""
    WITH s AS (
      SELECT CAST({DATE_COL} AS date) AS d, SUM(CAST({TOTAL_AMT_COL} AS float)) AS sales
      FROM {TXN_TABLE}
      WHERE CAST({DATE_COL} AS date) >= :start AND CAST({DATE_COL} AS date) < :next_start {clause}
      GROUP BY CAST({DATE_COL} AS date)
    ), h AS (
      SELECT CAST({SHIFTS_DATE_COL} AS date) AS d, SUM(CAST({SHIFT_HOURS_COL} AS float)) AS hrs
      FROM {SHIFTS_TABLE}
      WHERE CAST({SHIFTS_DATE_COL} AS date) >= :start AND CAST({SHIFTS_DATE_COL} AS date) < :next_start {s_clause_sh}
      GROUP BY CAST({SHIFTS_DATE_COL} AS date)
    ), u AS (
      SELECT COALESCE(s.d, h.d) AS d, ISNULL(s.sales, 0.0) AS sales, ISNULL(h.hrs, 0.0) AS hrs
      FROM s FULL OUTER JOIN h ON s.d = h.d
    ), totals AS (
      SELECT SUM(sales) AS ts, SUM(hrs) AS th FROM u
    )
    SELECT CAST(SUM(CASE WHEN ts>0 AND th>0 THEN CASE WHEN sales/ts < hrs/th THEN sales/ts ELSE hrs/th END ELSE 0 END) AS float) AS idx
    FROM u CROSS JOIN totals;
    """
    val = fetch_df(engine, sql, {"start": start, "next_start": next_start, **p}).iloc[0]["idx"]
    return float(val) if val is not None else None


def _rating_distribution(engine, start, next_start, stores=None):
    # Distribution among employees with shifts in month (active employees)
    clause, p = _store_in_clause(stores)
    s_clause = ""
    if p:
        names = ",".join([f":{k}" for k in p])
        s_clause = f" AND {SHIFTS_STORE_COL} IN (" + names + ")"
    e_clause = clause.replace(STORE_COL, EMP_STORE_COL) if clause else ""

    sql = f"""
    WITH active AS (
      SELECT DISTINCT {EMP_ID_COL} AS eid
      FROM {SHIFTS_TABLE}
      WHERE CAST({SHIFTS_DATE_COL} AS date) >= :start AND CAST({SHIFTS_DATE_COL} AS date) < :next_start {s_clause}
    ), dist AS (
      SELECT {EMP_RATING_COL} AS Rating, COUNT(1) AS Cnt
      FROM {EMP_TABLE} ei
      JOIN active a ON a.eid = ei.{EMP_ID_COL}
      WHERE 1=1 {e_clause}
      GROUP BY {EMP_RATING_COL}
    ), tot AS (
      SELECT SUM(Cnt) AS T FROM dist
    )
    SELECT Rating, Cnt, CAST(CASE WHEN T>0 THEN 100.0*Cnt/T ELSE 0 END AS float) AS Pct
    FROM dist CROSS JOIN tot
    ORDER BY Rating
    """
    return fetch_df(engine, sql, {"start": start, "next_start": next_start, **p})


def pct_change(cur, prev):
    try:
        if prev in (None, 0):
            return None
        return 100.0 * (float(cur) - float(prev)) / float(prev)
    except Exception:
        return None


def compute_monthly_kpis(engine, stores=None):
    bounds = get_latest_month_bounds(engine, stores)
    if bounds is None:
        return None
    ls, ns, ps = bounds["latest_start"], bounds["next_start"], bounds["prev_start"]

    # Current month
    sales_cur = _sum_tx(engine, ls, ns, stores)
    tx_cur = _count_tx(engine, ls, ns, stores)
    atv_cur = (sales_cur / tx_cur) if tx_cur else None
    ipb_cur = _avg_items(engine, ls, ns, stores)
    uniq_cur = _unique_customers(engine, ls, ns, stores)
    newc_cur = _new_customers(engine, ls, ns, stores)
    sent_cur = _sentiment(engine, ls, ns, stores)
    hrs_cur = _sum_shift_hours(engine, ls, ns, stores)
    splh_cur = (sales_cur / hrs_cur) if hrs_cur else None
    tplh_cur = (tx_cur / hrs_cur) if hrs_cur else None
    cov_cur = _coverage_index(engine, ls, ns, stores)

    # Previous month
    sales_prev = _sum_tx(engine, ps, ls, stores)
    tx_prev = _count_tx(engine, ps, ls, stores)
    atv_prev = (sales_prev / tx_prev) if tx_prev else None
    ipb_prev = _avg_items(engine, ps, ls, stores)
    uniq_prev = _unique_customers(engine, ps, ls, stores)
    newc_prev = _new_customers(engine, ps, ls, stores)
    sent_prev = _sentiment(engine, ps, ls, stores)
    hrs_prev = _sum_shift_hours(engine, ps, ls, stores)
    splh_prev = (sales_prev / hrs_prev) if hrs_prev else None
    tplh_prev = (tx_prev / hrs_prev) if hrs_prev else None
    cov_prev = _coverage_index(engine, ps, ls, stores)

    # Rating distribution tables
    dist_cur = _rating_distribution(engine, ls, ns, stores)
    dist_prev = _rating_distribution(engine, ps, ls, stores)
    dist = dist_cur.merge(dist_prev, on='Rating', how='outer', suffixes=('_Cur','_Prev')).fillna(0)

    return {
        "labels": {"latest": bounds["latest_label"], "prev": bounds["prev_label"]},
        "current": {
            "TotalSales": sales_cur,
            "AverageTransactionValue": atv_cur,
            "ItemsPerBasket": ipb_cur,
            "UniqueCustomers": uniq_cur,
            "NewCustomers": newc_cur,
            "SentimentScore": sent_cur,
            "SalesPerLaborHour": splh_cur,
            "TransactionsPerLaborHour": tplh_cur,
            "CoverageIndex": cov_cur,
        },
        "previous": {
            "TotalSales": sales_prev,
            "AverageTransactionValue": atv_prev,
            "ItemsPerBasket": ipb_prev,
            "UniqueCustomers": uniq_prev,
            "NewCustomers": newc_prev,
            "SentimentScore": sent_prev,
            "SalesPerLaborHour": splh_prev,
            "TransactionsPerLaborHour": tplh_prev,
            "CoverageIndex": cov_prev,
        },
        "distribution": dist
    }
