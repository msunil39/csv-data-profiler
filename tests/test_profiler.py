import pytest
import pandas as pd
import numpy as np
from app.profiler import detect_outliers_iqr, profile_column, profile, detect_issues


@pytest.fixture
def sample_df():
    return pd.DataFrame({
        "name":     ["Alice", "Bob", "Charlie", "Alice", None],
        "age":      [25, 30, 35, 25, None],
        "salary":   [50000, 60000, 70000, 50000, 1000000],  # outlier
        "constant": ["X", "X", "X", "X", "X"],
        "id":       [1, 2, 3, 4, 5],
    })


def test_detect_outliers_iqr_finds_outlier():
    series = pd.Series([10, 12, 11, 13, 10, 12, 1000])
    result = detect_outliers_iqr(series)
    assert result["outlier_count"] >= 1


def test_detect_outliers_iqr_no_outliers():
    series = pd.Series([10, 11, 12, 13, 14, 15])
    result = detect_outliers_iqr(series)
    assert result["outlier_count"] == 0


def test_profile_column_nulls(sample_df):
    result = profile_column(sample_df["age"], len(sample_df))
    assert result["null_count"] == 1
    assert result["null_pct"] == 20.0


def test_profile_column_numeric_stats(sample_df):
    result = profile_column(sample_df["salary"], len(sample_df))
    assert "mean" in result
    assert "min" in result
    assert "max" in result
    assert result["max"] == 1000000.0


def test_profile_column_unique_count(sample_df):
    result = profile_column(sample_df["name"], len(sample_df))
    assert result["unique_count"] == 3  # Alice, Bob, Charlie


def test_profile_column_constant(sample_df):
    result = profile_column(sample_df["constant"], len(sample_df))
    assert result["is_constant"] is True


def test_profile_column_likely_id():
    df = pd.DataFrame({"id": list(range(1, 20))})
    result = profile_column(df["id"], len(df))
    assert result["is_likely_id"] is True


def test_profile_returns_required_keys(sample_df):
    result = profile(sample_df, "test.csv")
    assert "summary" in result
    assert "columns" in result
    assert "issues" in result
    assert "filename" in result


def test_profile_summary_row_count(sample_df):
    result = profile(sample_df, "test.csv")
    assert result["summary"]["total_rows"] == 5


def test_profile_detects_duplicates():
    df = pd.DataFrame({
        "name":   ["Alice", "Bob", "Alice"],
        "age":    [25, 30, 25],
        "salary": [50000, 60000, 50000],
    })
    result = profile(df, "test.csv")
    assert result["summary"]["duplicate_rows"] >= 1


def test_profile_quality_score_range(sample_df):
    result = profile(sample_df, "test.csv")
    assert 0 <= result["summary"]["quality_score"] <= 100


def test_profile_quality_label_valid(sample_df):
    result = profile(sample_df, "test.csv")
    assert result["summary"]["quality_label"] in ["Excellent", "Good", "Fair", "Poor"]


def test_profile_detects_constant_column_issue(sample_df):
    result = profile(sample_df, "test.csv")
    assert "constant" in result["issues"]


def test_profile_perfect_csv():
    df = pd.DataFrame({
        "name":   ["Alice", "Bob", "Charlie"],
        "age":    [25, 30, 35],
        "city":   ["NYC", "LA", "Chicago"],
    })
    result = profile(df, "perfect.csv")
    assert result["summary"]["quality_score"] >= 80
    assert result["summary"]["duplicate_rows"] == 0
