import pytest
import pandas as pd
from app.profiler import profile
from app.reporter import generate_markdown


@pytest.fixture
def sample_report():
    df = pd.DataFrame({
        "name":   ["Alice", "Bob", None],
        "age":    [25, 30, 35],
        "salary": [50000, 60000, 70000],
    })
    return profile(df, "sample.csv")


def test_markdown_contains_filename(sample_report):
    md = generate_markdown(sample_report)
    assert "sample.csv" in md


def test_markdown_contains_quality_score(sample_report):
    md = generate_markdown(sample_report)
    assert "Quality Score" in md


def test_markdown_contains_summary_table(sample_report):
    md = generate_markdown(sample_report)
    assert "Total Rows" in md
    assert "Total Columns" in md


def test_markdown_contains_column_names(sample_report):
    md = generate_markdown(sample_report)
    assert "name" in md
    assert "age" in md
    assert "salary" in md


def test_markdown_is_string(sample_report):
    md = generate_markdown(sample_report)
    assert isinstance(md, str)
    assert len(md) > 100
