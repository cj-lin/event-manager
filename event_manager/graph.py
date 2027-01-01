#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Filename: graph

Store events as a directed acyclic graph linked by their follow-up events.
"""

import graphlib
from collections.abc import Mapping

# Config fields that link an event to the next one, and their EventItem attributes.
LINKS = {"Success": "success", "Fail": "fail"}


class EventGraph(Mapping):
    """Read-only mapping of event names to events, checked when it is built.

    Nodes are events. An edge goes from an event to each event named in its
    Success or Fail field. Unknown names and cycles raise ValueError.
    """

    def __init__(self, events: Mapping):
        self._events = dict(events)
        self._check_names()
        self._check_cycles()

    def __getitem__(self, name):
        return self._events[name]

    def __iter__(self):
        return iter(self._events)

    def __len__(self):
        return len(self._events)

    def links(self, name) -> dict:
        """Return the follow-up events of an event, keyed by config field."""
        event = self._events[name]
        return {
            field: target
            for field, attribute in LINKS.items()
            if (target := getattr(event, attribute))
        }

    def _check_names(self):
        # list() keeps unhashable values, such as a yaml list, from raising TypeError.
        names = list(self._events)
        unknown = [
            f"{field} of event {name} is not an event name: {target}"
            for name in self._events
            for field, target in self.links(name).items()
            if target not in names
        ]
        if unknown:
            raise ValueError("\n".join(unknown))

    def _check_cycles(self):
        sorter = graphlib.TopologicalSorter()
        for name in self._events:
            sorter.add(name)
            for target in self.links(name).values():
                sorter.add(target, name)
        try:
            sorter.prepare()
        except graphlib.CycleError as e:
            path = " -> ".join(map(str, e.args[1]))
            raise ValueError(f"Events must not form a cycle: {path}") from e
