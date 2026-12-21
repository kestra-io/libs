import os
from datetime import datetime, timedelta, timezone

import pytest
from amazon.ion import simpleion
from kestra import Kestra


@pytest.fixture
def load_ion_data():
    def _load_ion_data(file_name):
        file_path = os.path.join(os.path.dirname(__file__), "data", file_name)
        return Kestra.read(file_path)

    return _load_ion_data


def test_basic_ion_file(load_ion_data):
    result = load_ion_data("basic.ion")
    expected = [{"key": "value", "list": [1, 2, 3]}]  # Adjusted expectation
    assert result == expected, f"The parsed data is not as expected: {result}"


def test_datetime_parsing(load_ion_data):
    result = load_ion_data("datetime.ion")
    print(result)  # Debugging output
    from datetime import datetime

    expected_date = datetime(2024, 4, 21, 13, 43, 24, 340000)
    assert (
        result[0]["start_date"] == expected_date
    ), "Datetime parsing failed: {result[0]}"


def test_empty_file(load_ion_data):
    # Test behavior with an empty Ion file
    result = load_ion_data("empty.ion")
    assert result == [], "Expected an empty list for empty Ion file."


def test_error_handling(load_ion_data):
    # Test handling of corrupted data files
    with pytest.raises(
        Exception
    ):  # Expect some kind of Exception, specify further as needed
        load_ion_data("corrupted.ion")


def test_iso_8601_parsing(load_ion_data):
    result = load_ion_data("iso_8601.ion")
    print(result)  # Debugging output
    # Test first record
    assert result[0]["iso_8601_column"] == datetime(
        2023, 12, 31, 23, 59, 59, tzinfo=timezone.utc
    )

    # Test second record with timezone offset
    expected_date = datetime(2023, 10, 4, 15, 30, tzinfo=timezone(timedelta(hours=2)))
    assert result[1]["iso_8601_column"] == expected_date

    # Test third record with microseconds and timezone offset
    expected_date = datetime(
        2023, 10, 4, 15, 30, 0, 123456, tzinfo=timezone(timedelta(hours=2))
    )
    assert result[2]["iso_8601_column"] == expected_date


def test_not_datetime_parsing(load_ion_data):
    result = load_ion_data("not_datetime.ion")
    print(result)  # Debugging output
    assert result[0]["not_datetime_column"] == "931811085135341"


@pytest.mark.parametrize("binary", [False, True])
def test_read_binary_ion_blob(tmp_path, binary):
    blob = bytes([0, 127, 128, 255])
    record = {"data": {"chunks": [blob]}, "id": "0007", "label": b"readable"}
    raw = simpleion.dumps([record], binary=binary, sequence_as_stream=True)
    path = tmp_path / "blob.ion"
    path.write_bytes(raw if binary else raw.encode())
    assert Kestra.read(str(path)) == [
        {"data": {"chunks": [blob]}, "id": "0007", "label": "readable"}
    ]
