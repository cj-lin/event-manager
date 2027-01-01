import asyncio
from unittest.mock import patch

import pytest
import yaml

from event_manager import cli
from event_manager.event_manager import EventManager, GeneralConfig


def write_config(root, events):
    conf = root / "events.yml"
    conf.write_text(yaml.safe_dump({"Events": events}, sort_keys=False))
    return conf


def start(root, events):
    """Load a config through the CLI without starting the workers."""
    conf = write_config(root, events)
    with patch.object(EventManager, "run", autospec=True) as run:
        cli.main(
            ["start", "-d", str(root), "-f", str(conf)],
            standalone_mode=False,
        )
    return run.call_args.args[0]


def event(**links):
    return {"File": "data", "Process": "echo", **links}


def test_links(tmp_path):
    events = start(
        tmp_path,
        {
            "first": event(Success="second", Fail="last"),
            "second": event(Success="last"),
            "last": {"Process": "echo"},
        },
    ).events

    assert list(events) == ["first", "second", "last"]
    assert events.links("first") == {"Success": "second", "Fail": "last"}
    assert events.links("second") == {"Success": "last"}
    assert events.links("last") == {}


def test_unknown_names(tmp_path):
    with pytest.raises(ValueError) as error:
        start(
            tmp_path,
            {
                "first": event(Success="echo done"),
                "second": event(Fail=["first"]),
            },
        )
    assert str(error.value).splitlines() == [
        "Success of event first is not an event name: echo done",
        "Fail of event second is not an event name: ['first']",
    ]


@pytest.mark.parametrize(
    ("events", "path"),
    [
        ({"a": event(Fail="a")}, "a -> a"),
        ({"a": event(Success="b"), "b": event(Fail="a")}, "a -> b -> a|b -> a -> b"),
    ],
)
def test_cycles(tmp_path, events, path):
    with pytest.raises(ValueError, match=f"cycle: ({path})$"):
        start(tmp_path, events)


@pytest.mark.parametrize(
    ("command", "expected"), [("true", "ok one"), ("false", "bad one")]
)
def test_run_follow_up(tmp_path, command, expected):
    output = tmp_path / "output"
    conf = write_config(
        tmp_path,
        {
            "start": {
                "File": "(?P<name>one)$",
                "Process": command,
                "Success": "ok",
                "Fail": "bad",
            },
            "ok": {"Process": f"echo ok $name > {output}"},
            "bad": {"Process": f"echo bad $name > {output}"},
        },
    )
    source = tmp_path / "one"
    source.touch()

    async def run():
        manager = EventManager(GeneralConfig(watch=str(tmp_path), conf=str(conf)))
        with patch.object(manager.filewatcher, "read", return_value=[("file", source)]):
            manager.read_file_event()
        worker = asyncio.create_task(manager.worker())
        async with asyncio.timeout(5):
            while not output.exists() or not output.read_text():
                await asyncio.sleep(0.05)
        worker.cancel()

    asyncio.run(run())
    assert output.read_text().strip() == expected
