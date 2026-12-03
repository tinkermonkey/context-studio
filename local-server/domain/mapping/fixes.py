"""
Suggested fixes for the mapping rules a change would orphan (#1871).

A change that removes something a rule (or a mapping's settings) names is
refused until no rule names it (#1753, `domain.mapping.in_use`). For each such
use this module works out the edits that would let the change through, so a
person and an agent work from the same list instead of writing each fix by hand:

- retarget the rule: name a replacement instead, one fix per candidate (#1867):
  the successor the change names (a merge, rename or split's replacement), the
  class's parent, or a same-named entity on the taxonomy; each says where it
  came from (`basis`) and, once the proposal reads it, what the rule would then
  match (`effect`, see `domain.mapping.effect`). Never one picked for the user;
- narrow the guard: only allowed values go, so the guard stops testing them
  (the rule is deleted instead when its `in` list would be left empty);
- drop the parts that name it: an optional part (a guard, a setter, an id in a
  list) goes and the rest of the rule stays;
- edit the mapping's settings, when the settings (not a rule) name it;
- delete the rule, which is always possible.

Each fix is a whole mapping_rule or mapping operation (update or delete) whose
params are checked as a proposal would check them. Which seq it takes, and
whether it can go in the same proposal at all, is the proposal's to say (see
`ProposalService.mapping_uses`). The fixes read only the params: nothing here
knows what any taxonomy means.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Collection, Mapping, Sequence

from domain.mapping.effect import RuleEffect
from domain.mapping.exceptions import InvalidMappingRuleError
from domain.mapping.in_use import MappingUse
from domain.mapping.rules import check_params, check_settings
from domain.mapping.value_objects import RuleReference


class FixKind(str, Enum):
    """What a suggested fix does to the rule (or settings) that names the entity."""

    RETARGET_RULE = "retarget_rule"
    NARROW_GUARD = "narrow_guard"
    DROP_PARTS = "drop_parts"
    EDIT_SETTINGS = "edit_settings"
    DELETE_RULE = "delete_rule"


class ReplacementBasis(str, Enum):
    """Where a replacement candidate comes from."""

    SUCCESSOR = "successor"  # the replacement the change names (merge, rename, split)
    PARENT = "parent"  # the deleted class's parent class
    SAME_NAME = "same_name"  # an entity of the same kind with the same identifier or title


_BASIS_TEXT = {
    ReplacementBasis.SUCCESSOR: "the replacement the change names",
    ReplacementBasis.PARENT: "the parent class",
    ReplacementBasis.SAME_NAME: "the same-named entity on the taxonomy",
}


@dataclass(frozen=True)
class Replacement:
    """
    One candidate to name in place of what a change removes.

    Attributes:
        basis: Where it comes from
        entity_id: The candidate (an id, or "$<ref>" of a create in the proposal)
        substitutions: Each removed id -> what names it instead: the removed
            entity -> entity_id, and for a class, each of its attributes -> the
            candidate's attribute with the same identifier, where it has one
    """

    basis: ReplacementBasis
    entity_id: str
    substitutions: Mapping[str, str]


@dataclass(frozen=True)
class SuggestedFix:
    """
    One way to stop a rule (or a mapping's settings) naming what a change removes.

    Attributes:
        kind: What it does
        summary: The fix as a person reads it
        op: "update" or "delete"
        target_kind: "mapping_rule" or "mapping" (the operation kind)
        target_id: The rule, or the mapping for its settings
        fields: The update's fields ({"params": ...} or {"settings": ...}); empty
            for a delete
        taxonomy_id: The taxonomy that owns the mapping, where the fix is proposed
        taxonomy_title: Its title (None when unknown)
        seq: Set on review: the seq the fix takes in the proposal, ahead of the
            change when one is free. None when the rule is on another taxonomy,
            which this proposal can't change
        before_seq: Set on review: the seq of the change it unblocks
        basis: A retarget's (or settings edit's) candidate: where it comes from
        replacement_id: That candidate (an id or "$<ref>")
        effect: Set on review for a rule update: what the rule would then match
    """

    kind: FixKind
    summary: str
    op: str
    target_kind: str
    target_id: str
    taxonomy_id: str
    taxonomy_title: str | None
    fields: dict[str, Any] = field(default_factory=dict)
    seq: int | None = None
    before_seq: int | None = None
    basis: ReplacementBasis | None = None
    replacement_id: str | None = None
    effect: RuleEffect | None = None

    @property
    def successor_refs(self) -> list[str]:
        """The "$ref"s of creates in the proposal this fix names (a retarget's successor)."""
        found: list[str] = []
        _collect_refs(self.fields, found)
        return found


def suggest_fixes(
    use: MappingUse,
    current: Mapping[str, Any] | None,
    removed: Collection[str],
    removed_values: Collection[str] | None = None,
    successors: Mapping[str, str] | None = None,
    replacements: Sequence[Replacement] = (),
) -> list[SuggestedFix]:
    """
    The fixes for one use, the ones that keep most of the rule first: a
    retarget per replacement candidate (in the order given; two that give the
    same edit are offered once, the first kept), then the narrower edits, then
    the delete.

    Args:
        use: Where a rule (or settings) names an entity the change removes
        current: The rule's params, or the mapping's settings for a settings use
            (None when it is gone: no fix is offered)
        removed: Every entity id the change removes (a deleted class's
            attributes too), so a fix doesn't leave the rule naming another of them
        removed_values: Given, the change only stops an attribute allowing these
            values: the fix narrows the guards that test them
        successors: Entity id -> what the change says replaces it (an id, or
            "$<ref>" of a create in the same proposal). Used for every removed
            entity the rule names besides the candidate's own substitutions
        replacements: The candidates for the entity the use names; none given,
            the successors make one retarget (basis successor)
    """
    if current is None:
        return []
    successors = {k: v for k, v in (successors or {}).items() if k in removed}
    gone = set(removed)
    values = set(removed_values) if removed_values is not None else None
    if not replacements and any(_names(current, old) for old in successors):
        replacements = [Replacement(ReplacementBasis.SUCCESSOR, "", {})]
    if use.rule_id is None:
        return _settings_fixes(use, dict(current), gone, successors, replacements)
    rule_id, rule_kind = use.rule_id, use.rule_kind
    assert rule_kind is not None
    fixes: list[SuggestedFix] = []
    name = _rule_name(use)

    offered: list[Any] = []

    def update(
        kind: FixKind, params: Any, summary: str, replacement: Replacement | None = None
    ) -> None:
        if params is None or params == current or params in offered:
            return
        if not _sound(lambda: check_params(rule_kind, params)[1], gone, values, use):
            return
        offered.append(params)
        fix = _fix(use, kind, "update", "mapping_rule", rule_id, summary, params)
        fixes.append(_with_replacement(fix, replacement))

    if values is not None:
        update(
            FixKind.NARROW_GUARD,
            _narrow(dict(current), use.entity_id, values),
            f"Narrow the guard of {name}: stop testing {', '.join(sorted(values))}",
        )
    else:
        for replacement in replacements:
            moves = {**successors, **replacement.substitutions}
            named = {old: new for old, new in moves.items() if _names(current, old)}
            moved = ", ".join(f"{old} to {new}" for old, new in named.items())
            update(
                FixKind.RETARGET_RULE,
                _dropped(_substituted(dict(current), moves), gone),
                f"Retarget {name}: {moved}{_from(replacement)}",
                replacement,
            )
        update(
            FixKind.DROP_PARTS,
            _dropped(dict(current), gone),
            f"Update {name}: leave out the parts that name what goes, keep the rest",
        )
    fixes.append(
        _fix(
            use,
            FixKind.DELETE_RULE,
            "delete",
            "mapping_rule",
            rule_id,
            f"Delete {name}: it means nothing without what goes",
            None,
        )
    )
    return fixes


def _settings_fixes(
    use: MappingUse,
    current: dict[str, Any],
    gone: set[str],
    successors: Mapping[str, str],
    replacements: Sequence[Replacement],
) -> list[SuggestedFix]:
    """
    A settings use: the settings naming each candidate instead (one fix each),
    then the settings with the entity left out.
    """
    fixes: list[SuggestedFix] = []
    offered: list[Any] = []
    where = f"Edit the settings of mapping {use.mapping_identifier} ({use.role})"
    options: list[tuple[Replacement | None, Mapping[str, str], str]] = [
        (r, {**successors, **r.substitutions}, f"name {_named(r)} instead") for r in replacements
    ]
    options.append((None, {}, "leave it out"))
    for replacement, moves, what in options:
        settings = _dropped(_substituted(current, moves), gone)
        if settings is None or settings == current or settings in offered:
            continue
        if not _sound(lambda: check_settings(settings)[1], gone, None, use):
            continue
        offered.append(settings)
        fix = _fix(
            use,
            FixKind.EDIT_SETTINGS,
            "update",
            "mapping",
            use.mapping_id,
            f"{where}: {what}",
            settings,
        )
        fixes.append(_with_replacement(fix, replacement))
    return fixes


def _with_replacement(fix: SuggestedFix, replacement: Replacement | None) -> SuggestedFix:
    if replacement is None:
        return fix
    return replace(fix, basis=replacement.basis, replacement_id=replacement.entity_id or None)


def _named(replacement: Replacement) -> str:
    if replacement.entity_id:
        return f"{replacement.entity_id} ({_BASIS_TEXT[replacement.basis]})"
    return _BASIS_TEXT[replacement.basis]


def _from(replacement: Replacement) -> str:
    return f" ({_BASIS_TEXT[replacement.basis]})"


def _fix(
    use: MappingUse,
    kind: FixKind,
    op: str,
    target_kind: str,
    target_id: str,
    summary: str,
    value: dict[str, Any] | None,
) -> SuggestedFix:
    key = "settings" if target_kind == "mapping" else "params"
    return SuggestedFix(
        kind=kind,
        summary=summary,
        op=op,
        target_kind=target_kind,
        target_id=target_id,
        taxonomy_id=use.owner_taxonomy_id,
        taxonomy_title=use.owner_taxonomy_title,
        fields={key: value} if value is not None else {},
    )


def _rule_name(use: MappingUse) -> str:
    name = f" '{use.rule_identifier}'" if use.rule_identifier else ""
    kind = use.rule_kind.value if use.rule_kind else "?"
    return f"{kind} rule #{(use.rule_position or 0) + 1}{name} of mapping {use.mapping_identifier}"


def _sound(read_refs: Any, gone: set[str], values: set[str] | None, use: MappingUse) -> bool:
    """Whether params (or settings) are valid and name nothing the change removes."""
    try:
        refs: list[RuleReference] = read_refs()
    except (InvalidMappingRuleError, KeyError, TypeError):
        return False
    if values is not None:
        return not any(r.entity_id == use.entity_id and set(r.values) & values for r in refs)
    return not any(r.entity_id in gone for r in refs)


# ------------------------------------------------------------------ rewrites

_DEAD = object()


def _dropped(params: Any, gone: set[str]) -> Any:
    """
    The params without what names an entity that goes: an object that names one
    directly (a guard, a setter) is left out of its parent, an id leaves its list,
    and a list left empty is left out. None when the params themselves name one
    directly (the rule can't do without it).
    """
    result = _drop(params, gone)
    return None if result is _DEAD else result


def _drop(value: Any, gone: set[str]) -> Any:
    if isinstance(value, str):
        return _DEAD if value in gone else value
    if isinstance(value, list):
        kept = [v for v in (_drop(item, gone) for item in value) if v is not _DEAD]
        return _DEAD if value and not kept else kept
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in value.items():
            new = _drop(item, gone)
            if new is _DEAD:
                if isinstance(item, str):
                    return _DEAD  # this object names it directly
                continue  # an emptied list, or a part that names it: leave it out
            out[key] = new
        return out
    return value


def _substituted(value: Any, successors: Mapping[str, str]) -> Any:
    """The params with each entity that goes replaced by its successor (lists kept unique)."""
    if isinstance(value, str):
        return successors.get(value, value)
    if isinstance(value, list):
        out: list[Any] = []
        for item in (_substituted(v, successors) for v in value):
            if item not in out:
                out.append(item)
        return out
    if isinstance(value, dict):
        return {k: _substituted(v, successors) for k, v in value.items()}
    return value


def _narrow(params: Any, attribute_id: str, values: set[str]) -> Any:
    """
    The params with every guard on the attribute no longer testing the values:
    a `not_in` left empty drops the guard (it excluded only what goes); an `in`
    left empty matches nothing, so there is no narrower rule (None).
    """
    result = _narrow_value(params, attribute_id, values)
    return None if result is _DEAD else result


def _narrow_value(value: Any, attribute_id: str, values: set[str]) -> Any:
    if isinstance(value, list):
        out = []
        for item in value:
            new = _narrow_value(item, attribute_id, values)
            if new is _DEAD:
                return _DEAD
            out.append(new)
        return out
    if not isinstance(value, dict):
        return value
    if value.get("attribute") == attribute_id and ("in" in value or "not_in" in value):
        key = "in" if "in" in value else "not_in"
        kept = [v for v in value[key] if v not in values]
        if kept:
            return {**value, key: kept}
        return _DEAD if key == "in" else None  # None: drop the guard
    out_dict: dict[str, Any] = {}
    for key, item in value.items():
        new = _narrow_value(item, attribute_id, values)
        if new is _DEAD:
            return _DEAD
        if new is None and isinstance(item, dict):
            continue  # a not_in guard left empty: dropped
        out_dict[key] = new
    return out_dict


def _names(value: Any, entity_id: str) -> bool:
    if isinstance(value, str):
        return value == entity_id
    if isinstance(value, list):
        return any(_names(v, entity_id) for v in value)
    if isinstance(value, dict):
        return any(_names(v, entity_id) for v in value.values())
    return False


def _collect_refs(value: Any, found: list[str]) -> None:
    if isinstance(value, str):
        if value.startswith("$") and value not in found:
            found.append(value)
    elif isinstance(value, list):
        for v in value:
            _collect_refs(v, found)
    elif isinstance(value, dict):
        for v in value.values():
            _collect_refs(v, found)
