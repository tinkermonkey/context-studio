"""
The params of each rule kind: their shape, and the entities they name.

`check_params(kind, params)` validates a rule's params and returns them with
the references they make. Ids are only checked for shape here; whether each one
exists, on the right side and of the right kind, is checked against the two
taxonomies when a rule is proposed.

Params by kind (S = an id in the source taxonomy, T = in the target):

    element       source_class: S class, target_class: T class,
                  when?: {attribute: S attribute, in | not_in: [value, ...]},
                  set?: [setter], match?: a SKOS match predicate (SKOS_MATCHES)
    identity      predicate: S predicate, target_class: T class
    containment   relationship_type: S relationship type, parent: source | target,
                  mode: strict | shared
    placement     relationship_type: S relationship type, host: source | target,
                  target_class: T class
    fold          predicate: S predicate, folded: source | target,
                  classes?: [S class], set?: [setter]
    relationship  predicate: S predicate, target_relation: T predicate,
                  direction: keep | flip, label?: text
    derived       via_classes: [S class], from: leg, to: leg,
                  target_relation: T predicate, label: text
                  (leg = {predicate: S predicate, via_end: source | target,
                          target_classes?: [T class]})

A setter gives a target attribute its value: {attribute: T attribute} and
exactly one of value (a constant), from (an S attribute of the element, or of
the folded node for a fold) or from_name: true (that node's name), with an
optional suffix after a from or from_name value. It is how a rule carries what
a target vocabulary adds, such as C4's technology line, without the format
knowing about C4.

Mapping settings: merge_by_name: [T class] (elements of these classes with the
same name are one), fold_depth: a positive integer (how many links a fold may
travel).
"""

from __future__ import annotations

from typing import Any, Callable

from domain.mapping.exceptions import InvalidMappingRuleError
from domain.mapping.value_objects import (
    SKOS_MATCHES,
    EntityKind,
    RuleKind,
    RuleReference,
    Side,
)

Params = dict[str, Any]

_ENDS = ("source", "target")


class _Reader:
    """Reads one params object, collecting the references it makes."""

    def __init__(
        self,
        params: Any,
        path: str = "",
        resolve: Callable[[str], str] | None = None,
        resolve_reference: Callable[[RuleReference], str] | None = None,
    ) -> None:
        if not isinstance(params, dict):
            raise InvalidMappingRuleError(f"{path or 'params'} must be an object")
        self.params = params
        self.path = path
        # Maps each entity id as it is stored (a proposal's "$ref" to the id it made)
        self.resolve: Callable[[str], str] = resolve or (lambda value: value)
        # Maps an id knowing where it appears (its side, kind and role), for callers
        # whose names are only unique within one of them (a bundle's identifiers)
        self.resolve_reference = resolve_reference
        self.refs: list[RuleReference] = []
        self.out: Params = {}

    def _role(self, key: str) -> str:
        return f"{self.path}.{key}" if self.path else key

    def _resolved(self, ref: RuleReference) -> str:
        if self.resolve_reference is not None:
            return self.resolve_reference(ref)
        return self.resolve(ref.entity_id)

    def _inner(self, params: Any, path: str) -> "_Reader":
        return _Reader(params, path, self.resolve, self.resolve_reference)

    def allow_only(self, *keys: str) -> None:
        unknown = set(self.params) - set(keys)
        if unknown:
            where = f" in {self.path}" if self.path else ""
            raise InvalidMappingRuleError(f"Unknown keys{where}: {', '.join(sorted(unknown))}")

    def id(
        self, key: str, side: Side, kind: EntityKind, required: bool = True, values: tuple = ()
    ) -> str | None:
        value = self.params.get(key)
        if value is None:
            if required:
                raise InvalidMappingRuleError(f"{self._role(key)} is required")
            return None
        if not isinstance(value, str) or not value.strip():
            raise InvalidMappingRuleError(f"{self._role(key)} must be an entity id")
        ref = RuleReference(side, kind, value, self._role(key), values)
        self.refs.append(ref)
        self.out[key] = self._resolved(ref)
        return value

    def ids(self, key: str, side: Side, kind: EntityKind, required: bool) -> None:
        value = self.params.get(key)
        if value is None:
            if required:
                raise InvalidMappingRuleError(f"{self._role(key)} is required")
            return
        if not isinstance(value, list) or not value:
            raise InvalidMappingRuleError(f"{self._role(key)} must be a non-empty list of ids")
        refs = []
        for item in value:
            if not isinstance(item, str) or not item.strip():
                raise InvalidMappingRuleError(f"{self._role(key)} must be a list of entity ids")
            refs.append(RuleReference(side, kind, item, self._role(key)))
        if len(set(value)) != len(value):
            raise InvalidMappingRuleError(f"{self._role(key)} names an id twice")
        self.refs.extend(refs)
        self.out[key] = [self._resolved(ref) for ref in refs]

    def choice(self, key: str, options: tuple[str, ...]) -> None:
        value = self.params.get(key)
        if value not in options:
            raise InvalidMappingRuleError(f"{self._role(key)} must be one of: {', '.join(options)}")
        self.out[key] = value

    def text(self, key: str, required: bool) -> None:
        value = self.params.get(key)
        if value is None:
            if required:
                raise InvalidMappingRuleError(f"{self._role(key)} is required")
            return
        if not isinstance(value, str) or not value.strip():
            raise InvalidMappingRuleError(f"{self._role(key)} must be non-empty text")
        self.out[key] = value

    def nested(self, key: str, read: Callable[["_Reader"], None], required: bool) -> None:
        value = self.params.get(key)
        if value is None:
            if required:
                raise InvalidMappingRuleError(f"{self._role(key)} is required")
            return
        inner = self._inner(value, self._role(key))
        read(inner)
        self.refs.extend(inner.refs)
        self.out[key] = inner.out

    def setters(self, key: str) -> None:
        value = self.params.get(key)
        if value is None:
            return
        if not isinstance(value, list) or not value:
            raise InvalidMappingRuleError(f"{self._role(key)} must be a non-empty list")
        out = []
        targets = []
        for index, item in enumerate(value):
            inner = self._inner(item, f"{self._role(key)}[{index}]")
            _setter(inner)
            self.refs.extend(inner.refs)
            out.append(inner.out)
            targets.append(inner.out["attribute"])
        if len(set(targets)) != len(targets):
            raise InvalidMappingRuleError(f"{self._role(key)} sets one attribute twice")
        self.out[key] = out


def _setter(r: _Reader) -> None:
    r.allow_only("attribute", "value", "from", "from_name", "suffix")
    r.id("attribute", Side.TARGET, EntityKind.ATTRIBUTE)
    sources = [k for k in ("value", "from", "from_name") if r.params.get(k) is not None]
    if len(sources) != 1:
        raise InvalidMappingRuleError(f"{r.path} needs exactly one of value, from, from_name")
    if "value" in sources:
        r.text("value", required=True)
        if r.params.get("suffix") is not None:
            raise InvalidMappingRuleError(f"{r.path}.suffix only goes with from or from_name")
    elif "from" in sources:
        r.id("from", Side.SOURCE, EntityKind.ATTRIBUTE)
    else:
        if r.params["from_name"] is not True:
            raise InvalidMappingRuleError(f"{r.path}.from_name must be true")
        r.out["from_name"] = True
    if r.params.get("suffix") is not None:
        suffix = r.params["suffix"]
        if not isinstance(suffix, str) or not suffix:
            raise InvalidMappingRuleError(f"{r.path}.suffix must be text")
        r.out["suffix"] = suffix


def _guard(r: _Reader) -> None:
    r.allow_only("attribute", "in", "not_in")
    lists = [k for k in ("in", "not_in") if r.params.get(k) is not None]
    if len(lists) != 1:
        raise InvalidMappingRuleError(f"{r.path} needs exactly one of in, not_in")
    key = lists[0]
    values = r.params[key]
    if (
        not isinstance(values, list)
        or not values
        or not all(isinstance(v, str) and v for v in values)
    ):
        raise InvalidMappingRuleError(f"{r.path}.{key} must be a non-empty list of values")
    if len(set(values)) != len(values):
        raise InvalidMappingRuleError(f"{r.path}.{key} names a value twice")
    r.id("attribute", Side.SOURCE, EntityKind.ATTRIBUTE, values=tuple(values))
    r.out[key] = list(values)


def _leg(r: _Reader) -> None:
    r.allow_only("predicate", "via_end", "target_classes")
    r.id("predicate", Side.SOURCE, EntityKind.PREDICATE)
    r.choice("via_end", _ENDS)
    r.ids("target_classes", Side.TARGET, EntityKind.CLASS, required=False)


def _element(r: _Reader) -> None:
    r.allow_only("source_class", "target_class", "when", "set", "match")
    r.id("source_class", Side.SOURCE, EntityKind.CLASS)
    r.id("target_class", Side.TARGET, EntityKind.CLASS)
    r.nested("when", _guard, required=False)
    r.setters("set")
    match = r.params.get("match")
    if match is not None:
        if match not in SKOS_MATCHES:
            raise InvalidMappingRuleError(
                f"match must be one of: {', '.join(sorted(SKOS_MATCHES))}"
            )
        r.out["match"] = match


def _identity(r: _Reader) -> None:
    r.allow_only("predicate", "target_class")
    r.id("predicate", Side.SOURCE, EntityKind.PREDICATE)
    r.id("target_class", Side.TARGET, EntityKind.CLASS)


def _containment(r: _Reader) -> None:
    r.allow_only("relationship_type", "parent", "mode")
    r.id("relationship_type", Side.SOURCE, EntityKind.PROPERTY)
    r.choice("parent", _ENDS)
    r.choice("mode", ("strict", "shared"))


def _placement(r: _Reader) -> None:
    r.allow_only("relationship_type", "host", "target_class")
    r.id("relationship_type", Side.SOURCE, EntityKind.PROPERTY)
    r.choice("host", _ENDS)
    r.id("target_class", Side.TARGET, EntityKind.CLASS)


def _fold(r: _Reader) -> None:
    r.allow_only("predicate", "folded", "classes", "set")
    r.id("predicate", Side.SOURCE, EntityKind.PREDICATE)
    r.choice("folded", _ENDS)
    r.ids("classes", Side.SOURCE, EntityKind.CLASS, required=False)
    r.setters("set")


def _relationship(r: _Reader) -> None:
    r.allow_only("predicate", "target_relation", "direction", "label")
    r.id("predicate", Side.SOURCE, EntityKind.PREDICATE)
    r.id("target_relation", Side.TARGET, EntityKind.PREDICATE)
    r.choice("direction", ("keep", "flip"))
    r.text("label", required=False)


def _derived(r: _Reader) -> None:
    r.allow_only("via_classes", "from", "to", "target_relation", "label")
    r.ids("via_classes", Side.SOURCE, EntityKind.CLASS, required=True)
    r.nested("from", _leg, required=True)
    r.nested("to", _leg, required=True)
    r.id("target_relation", Side.TARGET, EntityKind.PREDICATE)
    r.text("label", required=True)


_READERS: dict[RuleKind, Callable[[_Reader], None]] = {
    RuleKind.ELEMENT: _element,
    RuleKind.IDENTITY: _identity,
    RuleKind.CONTAINMENT: _containment,
    RuleKind.PLACEMENT: _placement,
    RuleKind.FOLD: _fold,
    RuleKind.RELATIONSHIP: _relationship,
    RuleKind.DERIVED: _derived,
}


def check_params(
    kind: RuleKind | str,
    params: Any,
    resolve: Callable[[str], str] | None = None,
    resolve_reference: Callable[[RuleReference], str] | None = None,
) -> tuple[Params, list[RuleReference]]:
    """
    Validate a rule's params for its kind.

    resolve, when given, maps each entity id in the params as stored (a
    proposal's "$ref" to the id its create made); text such as a label or a
    setter's value is never passed to it. The references keep the ids as given.
    resolve_reference does the same for a caller that needs to know where the id
    appears (side, kind and role), and takes precedence.

    Returns:
        The params as stored (only known keys, lists copied) and the references
        they make, in the order they appear

    Raises:
        InvalidMappingRuleError: if the kind is unknown or the params don't fit it
    """
    try:
        kind = RuleKind(kind)
    except ValueError:
        raise InvalidMappingRuleError(
            f"Unknown rule kind '{kind}'. Must be one of: {', '.join(k.value for k in RuleKind)}"
        ) from None
    reader = _Reader(params, resolve=resolve, resolve_reference=resolve_reference)
    _READERS[kind](reader)
    return reader.out, reader.refs


def check_settings(
    settings: Any,
    resolve: Callable[[str], str] | None = None,
    resolve_reference: Callable[[RuleReference], str] | None = None,
) -> tuple[Params, list[RuleReference]]:
    """
    Validate a mapping's settings; resolve maps entity ids as in check_params.

    Raises:
        InvalidMappingRuleError: if a key is unknown or a value malformed
    """
    reader = _Reader(
        settings if settings is not None else {}, "settings", resolve, resolve_reference
    )
    reader.allow_only("merge_by_name", "fold_depth")
    reader.ids("merge_by_name", Side.TARGET, EntityKind.CLASS, required=False)
    depth = reader.params.get("fold_depth")
    if depth is not None:
        if not isinstance(depth, int) or isinstance(depth, bool) or depth < 1:
            raise InvalidMappingRuleError("settings.fold_depth must be a positive integer")
        reader.out["fold_depth"] = depth
    return reader.out, reader.refs
