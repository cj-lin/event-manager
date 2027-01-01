from unittest.mock import patch

import pytest
import yaml

from event_manager import cli
from event_manager.event_manager import EventManager


def load_manager(root, events, recursive=False):
    conf = root / "events.yml"
    conf.write_text(yaml.safe_dump({"Events": events}, sort_keys=False))
    args = ["start", "-d", str(root), "-f", str(conf)]
    if recursive:
        args.append("-r")
    # Exercise CLI configuration without starting the long-running workers.
    with patch.object(EventManager, "run", autospec=True) as run:
        cli.main(args, standalone_mode=False)
    return run.call_args.args[0]


@pytest.mark.parametrize("recursive", [False, True])
def test_multiple_file_patterns(tmp_path, monkeypatch, recursive):
    first = tmp_path / "a"
    second = tmp_path / "b"
    first.mkdir()
    second.mkdir()
    monkeypatch.setenv("SECOND", str(second))
    manager = load_manager(
        tmp_path,
        {
            "both": {
                "File": ["a/(?P<name>one)", "$SECOND/(?P<name>two)", "a/(.*)"],
                "Process": "echo $1 $file",
                "Backup": "saved/$name",
            },
            "single": {"File": "a/one", "Process": "echo single"},
        },
        recursive,
    )
    assert manager.filewatcher.watch_dirs == (
        {tmp_path} if recursive else {first, second}
    )

    one = first / "one"
    two = second / "two"
    one.write_text("1")
    two.write_text("2")
    changes = [("file", one), ("file", two), ("file", second / "other")]
    monkeypatch.setattr(manager.filewatcher, "read", lambda: changes)
    manager.read_file_event()

    assert manager.queue.get_nowait().sub == f"echo one {one}"
    assert manager.queue.get_nowait().sub == "echo single"
    assert manager.queue.get_nowait().sub == f"echo two {two}"
    assert manager.queue.empty()
    assert (tmp_path / "saved" / "one").read_text() == "1"
    assert (tmp_path / "saved" / "two").read_text() == "2"


@pytest.mark.parametrize("patterns", [[], ["valid", None], [""]])
def test_invalid_patterns(tmp_path, patterns):
    with pytest.raises(ValueError, match="File.*example"):
        load_manager(tmp_path, {"example": {"File": patterns, "Process": "echo test"}})
