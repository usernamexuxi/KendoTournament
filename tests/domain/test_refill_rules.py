from dataclasses import replace

from kendo_tournament.domain.division.presets import PresetChoice, make_rules, refill_rules
from kendo_tournament.domain.model import Event, Grade

BOTH = (Event.INDIVIDUAL, Event.TEAM)


def filled(existing=(), min_entries=None):
    made = make_rules(PresetChoice(BOTH, min_entries), [rule.id for rule in existing])
    return refill_rules(existing, made)


def test_기준을_두_번_채워도_같은_기준이_겹치지_않는다():
    once = filled()
    assert once
    assert filled(once) == once


def test_합치기_인원을_바꿔_다시_채우면_줄은_그대로고_인원만_바뀐다():
    once = filled()
    again = filled(once, min_entries=4)
    assert [rule.id for rule in again] == [rule.id for rule in once]
    assert {rule.min_entries for rule in again} == {4}


def test_손으로_고친_줄은_지우지_않고_빠진_종별만_더한다():
    once = filled()
    edited = replace(once[0], grade_from=Grade(1), grade_to=Grade(6))
    again = filled([edited, *once[2:]])
    assert again[0] == edited
    assert {rule.label for rule in once} <= {rule.label for rule in again}
    assert len({rule.id for rule in again}) == len(again)
