"""Which Task each new or changed Operation belongs to when planning in bulk. Pure.

Equal entries (Operation Type, planned week, Planned Details) share one Task, and join an Open
Task that already plans the same. A Task whose Operations all change alike keeps its identity.
"""

import uuid
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class Key:
    operation_type: str
    planned_week: date | None
    # The stored Planned Details in a canonical text form.
    details: str


@dataclass(frozen=True)
class OpenTask:
    id: uuid.UUID
    key: Key
    # The Plot of every Operation it holds.
    plots: Mapping[uuid.UUID, uuid.UUID]
    has_done: bool = False
    # Whether Operations from elsewhere may join it.
    joinable: bool = True


@dataclass(frozen=True)
class Moving:
    """A new Operation, or one whose key changed, with the Task it is in so far."""

    operation_id: uuid.UUID
    plot_id: uuid.UUID
    key: Key
    source: uuid.UUID | None = None


@dataclass
class NewBundle:
    key: Key
    # The Task whose assignee, stage and priority it takes over.
    source: uuid.UUID | None
    operation_ids: list[uuid.UUID] = field(default_factory=list)
    plot_ids: set[uuid.UUID] = field(default_factory=set)


@dataclass
class Bundling:
    # Tasks that keep their Operations and take on a new key.
    rekeyed: dict[uuid.UUID, Key]
    # Operations that go into an existing Task.
    placed: dict[uuid.UUID, uuid.UUID]
    new: list[NewBundle]


def bundle(tasks: Sequence[OpenTask], moving: Sequence[Moving]) -> Bundling:
    moving_ids = {m.operation_id for m in moving}
    staying = {
        task.id: {plot for op, plot in task.plots.items() if op not in moving_ids} for task in tasks
    }
    by_id = {task.id: task for task in tasks}
    groups: dict[Key, list[Moving]] = {}
    for entry in moving:
        groups.setdefault(entry.key, []).append(entry)

    rekeyed: dict[uuid.UUID, Key] = {}
    for key, entries in groups.items():
        if any(task.key == key and task.joinable for task in tasks):
            continue
        sources = Counter(e.source for e in entries if e.source is not None)
        for source, _ in sources.most_common():
            task = by_id.get(source)
            if (
                task is not None
                and source not in rekeyed
                and not staying[source]
                and not task.has_done
                and task.key.operation_type == key.operation_type
            ):
                rekeyed[source] = key
                break

    placed: dict[uuid.UUID, uuid.UUID] = {}
    new: list[NewBundle] = []
    for key, entries in groups.items():
        sources_here = {e.source for e in entries}
        targets = sorted(
            (
                task
                for task in tasks
                if rekeyed.get(task.id, task.key) == key
                and (task.joinable or task.id in sources_here)
            ),
            key=lambda task: task.id not in sources_here,
        )
        for entry in entries:
            target = next((t for t in targets if entry.plot_id not in staying[t.id]), None)
            if target is not None:
                placed[entry.operation_id] = target.id
                staying[target.id].add(entry.plot_id)
                continue
            group = next((g for g in new if g.key == key and entry.plot_id not in g.plot_ids), None)
            if group is None:
                group = NewBundle(key, entry.source)
                new.append(group)
            group.operation_ids.append(entry.operation_id)
            group.plot_ids.add(entry.plot_id)
    return Bundling(rekeyed, placed, new)
