import pytest
from app.loader import detect_delimiter, load_csv


def test_detect_delimiter_comma():
    content = "name,age,city\nJohn,25,NYC"
    assert detect_delimiter(content) == ","


def test_detect_delimiter_semicolon():
    content = "name;age;city\nJohn;25;NYC"
    assert detect_delimiter(content) == ";"


def test_load_csv_basic():
    csv_bytes = b"name,age,city\nJohn,25,NYC\nJane,30,LA"
    df = load_csv(csv_bytes, "test.csv")
    assert len(df) == 2
    assert list(df.columns) == ["name", "age", "city"]


def test_load_csv_with_nulls():
    csv_bytes = b"name,age\nJohn,25\nJane,"
    df = load_csv(csv_bytes, "test.csv")
    assert df["age"].isna().sum() == 1


def test_load_csv_semicolon_delimiter():
    csv_bytes = b"name;age;city\nJohn;25;NYC"
    df = load_csv(csv_bytes, "test.csv")
    assert len(df.columns) == 3


def test_load_csv_empty_raises():
    with pytest.raises(ValueError):
        load_csv(b"", "empty.csv")
