import json
import logging

import pytest

from kestra import JsonFormatter, Kestra


def make_record(msg="%d: %s", args=(1, "hello")) -> logging.LogRecord:
    record = logging.LogRecord(
        name="logger-name",
        level=logging.DEBUG,
        pathname="/path/file.py",
        lineno=10,
        msg=msg,
        args=args,
        func="test_function",
        exc_info=None,
    )
    record.created = 1584713566
    record.msecs = 123
    return record


def test_formatter():
    formatter = JsonFormatter()
    out = formatter.format(make_record())

    assert out.find('::{"logs": [') >= 0
    assert out.find("1: hello") >= 0
    assert out.find("2020-03-20T14:12:46.000Z") >= 0


class RaisingStr:
    def __str__(self):
        raise RuntimeError("boom")


class NonStringStr:
    def __str__(self):
        return 1


def generator():
    while True:
        yield 1


def self_list():
    value = [1]
    value.append(value)
    return value


def self_dict():
    value = {}
    value["self"] = value
    return value


@pytest.mark.parametrize(
    "msg, args, expected",
    [
        (RaisingStr(), None, "RaisingStr object at"),
        (NonStringStr(), None, "NonStringStr object at"),
        ("%s", (RaisingStr(),), "%s ("),
        (None, None, "None"),
        (self_list(), None, "[1, [...]]"),
        (self_dict(), None, "{'self': {...}}"),
        (generator(), None, "<generator object"),
    ],
)
def test_formatter_never_fails(msg, args, expected):
    out = JsonFormatter().format(make_record(msg, args))

    message = json.loads(out[2:-2])["logs"][0]["message"]
    assert message.startswith("2020-03-20T14:12:46.000Z - ")
    assert expected in message


@pytest.mark.parametrize(
    "level, expected",
    [
        (5, "TRACE"),
        (logging.DEBUG, "DEBUG"),
        (15, "DEBUG"),
        (logging.INFO, "INFO"),
        (25, "INFO"),
        (logging.WARNING, "WARN"),
        (35, "WARN"),
        (logging.ERROR, "ERROR"),
        (logging.CRITICAL, "ERROR"),
    ],
)
def test_level_is_mapped_by_range(level, expected):
    assert JsonFormatter._logger_level(level) == expected


@pytest.fixture
def new_logger():
    """Lets the test build a fresh Kestra.logger(), so its handlers write to the captured
    stdout and stderr, and puts the previous logger back afterwards."""
    logger = logging.getLogger("Kestra")
    saved = Kestra._logger, logger.handlers[:], logger.level
    Kestra._logger = None
    logger.handlers.clear()
    yield
    logger.handlers[:] = saved[1]
    logger.setLevel(saved[2])
    Kestra._logger = saved[0]


def sent(stream: str) -> list:
    return [json.loads(line[2:-2])["logs"][0]["level"] for line in stream.splitlines()]


@pytest.mark.parametrize(
    "level, stdout, stderr",
    [
        (5, ["TRACE"], []),
        (logging.DEBUG, ["DEBUG"], []),
        (15, ["DEBUG"], []),
        (logging.INFO, ["INFO"], []),
        (25, ["INFO"], []),
        (logging.WARNING, [], ["WARN"]),
        (35, [], ["WARN"]),
        (logging.ERROR, [], ["ERROR"]),
        (logging.CRITICAL, [], ["ERROR"]),
    ],
)
def test_every_level_is_sent_once(new_logger, capsys, level, stdout, stderr):
    logger = Kestra.logger()
    logger.setLevel(1)
    logger.log(level, "message")

    out, err = capsys.readouterr()
    assert sent(out) == stdout
    assert sent(err) == stderr


def test_the_logger_level_still_filters(new_logger, capsys):
    Kestra.logger().log(5, "below the default DEBUG level")

    out, err = capsys.readouterr()
    assert out == "" and err == ""
