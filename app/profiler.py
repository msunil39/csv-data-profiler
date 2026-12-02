import pandas as pd
import numpy as np
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def detect_outliers_iqr(series: pd.Series) -> dict:

    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outlier_mask = (series < lower) | (series > upper)
    outlier_count = int(outlier_mask.sum())
    return {
        "outlier_count":  outlier_count,
        "outlier_pct":    round(outlier_count / len(series) * 100, 2) if len(series) else 0,
        "lower_bound":    round(lower, 4),
        "upper_bound":    round(upper, 4),
    }


def profile_column(series: pd.Series, total_rows: int) -> dict:

    null_count   = int(series.isna().sum())
    unique_count = int(series.nunique(dropna=True))
    non_null     = series.dropna()

    profile = {
        "dtype":           str(series.dtype),
        "null_count":      null_count,
        "null_pct":        round(null_count / total_rows * 100, 2) if total_rows else 0,
        "unique_count":    unique_count,
        "cardinality_pct": round(unique_count / total_rows * 100, 2) if total_rows else 0,
        "is_constant":     unique_count <= 1,
        "is_likely_id":    unique_count == total_rows and total_rows > 10,
        "top_values":      non_null.value_counts().head(5).to_dict(),
        "sample_values":   non_null.head(3).tolist(),
    }

    if pd.api.types.is_numeric_dtype(series):
        profile.update({
            "min":      round(float(non_null.min()), 4) if len(non_null) else None,
            "max":      round(float(non_null.max()), 4) if len(non_null) else None,
            "mean":     round(float(non_null.mean()), 4) if len(non_null) else None,
            "median":   round(float(non_null.median()), 4) if len(non_null) else None,
            "std":      round(float(non_null.std()), 4) if len(non_null) else None,
            "outliers": detect_outliers_iqr(non_null) if len(non_null) > 4 else None,
        })

    if pd.api.types.is_object_dtype(series):
        str_lengths = non_null.astype(str).str.len()
        profile.update({
            "min_length":  int(str_lengths.min()) if len(str_lengths) else None,
            "max_length":  int(str_lengths.max()) if len(str_lengths) else None,
            "avg_length":  round(float(str_lengths.mean()), 1) if len(str_lengths) else None,
        })

    return profile


def detect_issues(col_name: str, col_profile: dict, total_rows: int) -> list[str]:

    issues = []

    if col_profile["null_pct"] > 50:
        issues.append(f"HIGH NULL RATE: {col_profile['null_pct']}% missing values")
    elif col_profile["null_pct"] > 20:
        issues.append(f"MODERATE NULL RATE: {col_profile['null_pct']}% missing values")

    if col_profile["is_constant"]:
        issues.append("CONSTANT COLUMN: only one unique value — may not be useful")

    if col_profile["is_likely_id"]:
        issues.append("POSSIBLE ID COLUMN: all values unique — consider excluding from analysis")

    if col_profile.get("outliers") and col_profile["outliers"]["outlier_pct"] > 5:
        pct = col_profile["outliers"]["outlier_pct"]
        issues.append(f"OUTLIERS DETECTED: {pct}% of values outside IQR bounds")

    return issues


def profile(df: pd.DataFrame, filename: str = "") -> dict:

    total_rows  = len(df)
    total_cols  = len(df.columns)
    dup_count   = int(df.duplicated().sum())
    empty_cols  = [c for c in df.columns if df[c].isna().all()]
    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    categorical_cols = df.select_dtypes(include="object").columns.tolist()

    columns = {}
    all_issues = {}

    for col in df.columns:
        col_profile = profile_column(df[col], total_rows)
        columns[col] = col_profile
        issues = detect_issues(col, col_profile, total_rows)
        if issues:
            all_issues[col] = issues

    overall_null_pct = round(df.isna().sum().sum() / (total_rows * total_cols) * 100, 2)

    quality_score = 100
    quality_score -= min(30, overall_null_pct)
    quality_score -= min(20, (dup_count / total_rows * 100) if total_rows else 0)
    quality_score -= min(20, len(empty_cols) / total_cols * 100 if total_cols else 0)
    quality_score -= min(10, len(all_issues) / total_cols * 20 if total_cols else 0)
    quality_score = max(0, round(quality_score, 1))

    quality_label = (
        "Excellent" if quality_score >= 85 else
        "Good"      if quality_score >= 70 else
        "Fair"      if quality_score >= 50 else
        "Poor"
    )

    return {
        "filename":           filename,
        "profiled_at":        datetime.utcnow().isoformat(),
        "summary": {
            "total_rows":        total_rows,
            "total_columns":     total_cols,
            "numeric_columns":   len(numeric_cols),
            "categorical_columns": len(categorical_cols),
            "duplicate_rows":    dup_count,
            "duplicate_pct":     round(dup_count / total_rows * 100, 2) if total_rows else 0,
            "empty_columns":     empty_cols,
            "overall_null_pct":  overall_null_pct,
            "quality_score":     quality_score,
            "quality_label":     quality_label,
        },
        "columns":            columns,
        "issues":             all_issues,
        "column_names":       df.columns.tolist(),
    }
