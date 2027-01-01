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
* Success: Name of the event to run after ``Process`` succeeded.
* Fail: Name of the event to run after ``Process`` failed.
* Backup: Destination for a copy of the matching file.

`Success` and `Fail` link events into a graph. A follow-up event needs only
`Process`, and it can use the capture groups of the file that started the chain.

```yaml
Events:
  import:
    File: incoming/(?P<name>[A-Za-z0-9_-]+[.]csv)$
    Process: load-csv $file
    Success: report
    Fail: alert
  report:
    Process: echo "Imported $name"
  alert:
    Process: echo "Could not import $name"
```

The links are checked when the config is loaded. Names that are not defined under
`Events` and links that form a cycle, including an event that links to itself,
are reported as errors.

# test

We use ``pytest`` to run our tests, all you have to do is run ``uv run pytest`` in the project directory.
