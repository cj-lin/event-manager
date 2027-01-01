# EventManager

EventManager is a lightweight workflow tool with shell utilities.
Requires Python 3.12+.
One can simply execute ``uv sync`` to install the tool.
(Strongly recommend to install in a virtual environment)

The entrypoint of EventManager is ``event-manager``.
To run EventManager, type ``event-manager start``.

# config

Config is in ``yaml`` format, execute ``event-manager config`` to see and modify it.

Define each event by name under `Events`. A file event needs `File` and `Process`.
`File` accepts one path pattern or a list of alternatives.

```yaml
Events:
  import:
    File:
      - incoming/(?P<name>[A-Za-z0-9_-]+[.]csv)$
      - exports/(?P<name>[A-Za-z0-9_-]+[.]csv)$
    Process: echo "Importing $name"
    Backup: backup/$name
```

A change matching either pattern triggers the event. If several patterns in
the same event match one change, only the first supplies the capture groups
and the event runs once. Other events can still match the same file.

Each event can include the following fields.

* File: One file path pattern or a list of patterns with regular expression groups.
* Process: Shell command to run when the event is detected.
* Timeout: Timeout before ``Process`` terminated.
* Success: Shell execution after ``Process`` succeeded.
* Fail: Shell execution after ``Process`` failed.
* Backup: Destination for a copy of the matching file.

# test

We use ``pytest`` to run our tests, all you have to do is run ``uv run pytest`` in the project directory.
