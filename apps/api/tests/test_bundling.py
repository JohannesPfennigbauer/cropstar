import uuid
from datetime import date

from cropstar_api.tasks.bundling import Key, Moving, OpenTask, bundle

WEEK = date(2027, 4, 5)
TINE = Key("mechanical_weed_control", WEEK, "tine")
HOE = Key("mechanical_weed_control", WEEK, "hoe")
SOWING = Key("sowing", WEEK, "null")

A, B, C = (uuid.uuid4() for _ in range(3))


def ids(n: int) -> list[uuid.UUID]:
    return [uuid.uuid4() for _ in range(n)]


def test_new_equal_operations_form_one_task_and_join_an_open_one() -> None:
    op1, op2, op3, task_op = ids(4)
    existing = OpenTask(uuid.uuid4(), HOE, {task_op: A})

    result = bundle([existing], [Moving(op1, A, TINE), Moving(op2, B, TINE), Moving(op3, B, HOE)])

    assert [(g.key, g.operation_ids) for g in result.new] == [(TINE, [op1, op2])]
    assert result.placed == {op3: existing.id}


def test_a_task_moving_as_a_whole_is_rekeyed_but_not_one_with_done_work_or_another_type() -> None:
    op1, op2, op3, done = ids(4)
    whole = OpenTask(uuid.uuid4(), TINE, {op1: A, op2: B})
    partly_done = OpenTask(uuid.uuid4(), SOWING, {op3: A, done: B}, has_done=True)

    result = bundle(
        [whole, partly_done],
        [Moving(op1, A, HOE, whole.id), Moving(op2, B, HOE, whole.id)],
    )
    assert result.rekeyed == {whole.id: HOE}
    assert result.placed == {op1: whole.id, op2: whole.id}

    other_week = Key("sowing", None, "null")
    result = bundle([partly_done], [Moving(op3, A, other_week, partly_done.id)])
    assert (result.rekeyed, len(result.new)) == ({}, 1)

    result = bundle([whole], [Moving(op1, A, SOWING, whole.id), Moving(op2, B, SOWING, whole.id)])
    assert result.rekeyed == {}
    assert [(g.source, g.operation_ids) for g in result.new] == [(whole.id, [op1, op2])]


def test_a_task_holds_one_operation_per_plot() -> None:
    op1, op2, task_op = ids(3)
    existing = OpenTask(uuid.uuid4(), TINE, {task_op: A})

    result = bundle([existing], [Moving(op1, A, TINE), Moving(op2, A, TINE)])

    assert result.placed == {}
    assert [g.operation_ids for g in result.new] == [[op1], [op2]]


def test_an_import_s_task_takes_no_operations_from_elsewhere() -> None:
    new_op, task_op = ids(2)
    imported = OpenTask(uuid.uuid4(), TINE, {task_op: A}, joinable=False)

    result = bundle([imported], [Moving(new_op, C, TINE)])

    assert (result.placed, len(result.new)) == ({}, 1)
