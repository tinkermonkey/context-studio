"""In-memory ClaimRepository for domain tests; behaves like the SQLite one."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from typing import Optional, Sequence
from uuid import uuid4

from domain.versioning.claims import (
    Claim,
    ClaimFilter,
    ClaimTriage,
    ClaimVerdict,
    ClaimVerdictEntry,
    RetiredClaims,
)


class FakeClaimRepository:
    """Stores claims in a dict keyed by id."""

    def __init__(self) -> None:
        self.claims: dict[str, Claim] = {}

    def upsert(self, claims: Sequence[Claim]) -> list[Claim]:
        now = datetime.now(timezone.utc)
        stored = []
        for claim in claims:
            if claim.superseded_at is not None:
                twin = next(
                    (
                        c
                        for c in self.claims.values()
                        if (c.taxonomy_id, c.key, c.text, c.superseded_at)
                        == (claim.taxonomy_id, claim.key, claim.text, claim.superseded_at)
                    ),
                    None,
                )
                saved = twin or replace(claim, id=self._free_id(claim.id), updated_at=now)
                if twin is None and saved.verdict is not None and not saved.verdict_history:
                    saved = replace(saved, verdict_history=[self._entry(saved.verdict)])
                self.claims[saved.id] = saved
                self._share_note(saved)
                stored.append(saved)
                continue
            existing = self._by_key(claim.taxonomy_id, claim.key)
            if existing is not None and existing.text != claim.text and self._answered(existing):
                self.claims[existing.id] = replace(
                    existing, superseded_at=now, superseded_by=claim.source_run_id
                )
                existing = None
            if existing is None:
                saved = replace(claim, id=self._free_id(claim.id), updated_at=now)
                if saved.verdict is not None and not saved.verdict_history:
                    saved = replace(saved, verdict_history=[self._entry(saved.verdict)])
            else:
                saved = replace(
                    claim,
                    id=existing.id,
                    created_at=existing.created_at,
                    updated_at=now,
                    triage=existing.triage,
                    verdict=existing.verdict,
                    verdict_history=existing.verdict_history,
                )
            self.claims[saved.id] = saved
            self._share_note(saved)
            stored.append(saved)
        return [self.claims[c.id] for c in stored]

    def retire_for_note(
        self,
        taxonomy_id: str,
        note_ref: str,
        keep_keys: Sequence[str] = (),
        superseded_by: Optional[str] = None,
    ) -> RetiredClaims:
        now = datetime.now(timezone.utc)
        deleted = superseded = 0
        for claim in list(self.claims.values()):
            if (
                claim.taxonomy_id != taxonomy_id
                or claim.note_ref != note_ref
                or claim.superseded_at is not None
                or claim.key in keep_keys
            ):
                continue
            if self._answered(claim):
                self.claims[claim.id] = replace(
                    claim, superseded_at=now, superseded_by=superseded_by
                )
                superseded += 1
            else:
                del self.claims[claim.id]
                deleted += 1
        return RetiredClaims(deleted=deleted, superseded=superseded)

    def get(self, claim_id: str) -> Optional[Claim]:
        return self.claims.get(claim_id)

    def list_claims(
        self, filters: ClaimFilter, limit: Optional[int] = None, offset: int = 0
    ) -> list[Claim]:
        matching = sorted(
            (c for c in self.claims.values() if self._matches(c, filters)),
            key=lambda c: (c.created_at, c.key, c.id),
        )
        end = None if limit is None else offset + limit
        return matching[offset:end]

    def count_claims(self, filters: ClaimFilter) -> int:
        return len(self.list_claims(filters))

    def save_triage(self, claim_id: str, triage: ClaimTriage) -> None:
        self._set(claim_id, triage=triage)

    def set_verdict(self, claim_id: str, verdict: ClaimVerdict) -> None:
        claim = self.claims.get(claim_id)
        if claim is not None:
            self._set(
                claim_id,
                verdict=verdict,
                verdict_history=[*claim.verdict_history, self._entry(verdict)],
            )

    def clear_verdict(self, claim_id: str, cleared_by: str) -> None:
        claim = self.claims.get(claim_id)
        if claim is not None and claim.verdict is not None:
            cleared = ClaimVerdictEntry(validity=None, adjudicated_by=cleared_by)
            self._set(claim_id, verdict=None, verdict_history=[*claim.verdict_history, cleared])

    def _set(self, claim_id: str, **values) -> None:
        if claim_id in self.claims:
            self.claims[claim_id] = replace(
                self.claims[claim_id], updated_at=datetime.now(timezone.utc), **values
            )

    def _free_id(self, claim_id: str) -> str:
        return str(uuid4()) if claim_id in self.claims else claim_id

    def _share_note(self, saved: Claim) -> None:
        """A note is stored once: every claim of it reads the text and source last given."""
        for claim_id, other in list(self.claims.items()):
            if other.taxonomy_id == saved.taxonomy_id and other.note_ref == saved.note_ref:
                self.claims[claim_id] = replace(
                    other,
                    note_source=saved.note_source,
                    note_agent=saved.note_agent,
                    note_text=saved.note_text if saved.note_text is not None else other.note_text,
                )

    @staticmethod
    def _entry(verdict: ClaimVerdict) -> ClaimVerdictEntry:
        return ClaimVerdictEntry(
            validity=verdict.validity,
            adjudicated_by=verdict.adjudicated_by,
            adjudicated_at=verdict.adjudicated_at,
            rationale=verdict.rationale,
            category=verdict.category,
            severity=verdict.severity,
            fix_scope=verdict.fix_scope,
        )

    @staticmethod
    def _answered(claim: Claim) -> bool:
        return claim.triage is not None or bool(claim.verdict_history)

    def _by_key(self, taxonomy_id: str, key: str) -> Optional[Claim]:
        return next(
            (
                c
                for c in self.claims.values()
                if c.taxonomy_id == taxonomy_id and c.key == key and c.superseded_at is None
            ),
            None,
        )

    @staticmethod
    def _matches(claim: Claim, f: ClaimFilter) -> bool:
        states = f.states
        in_state = claim.superseded_at is None if states is None else claim.state in states
        return (
            claim.taxonomy_id == f.taxonomy_id
            and in_state
            and (f.subject_id is None or claim.subject_id == f.subject_id)
            and (f.note_ref is None or claim.note_ref == f.note_ref)
            and (f.note_sources is None or claim.note_source in f.note_sources)
            and (f.keys is None or claim.key in f.keys)
            and (f.triaged is None or (claim.triage is not None) == f.triaged)
            and (f.has_verdict is None or (claim.verdict is not None) == f.has_verdict)
            and (
                f.validity is None
                or (claim.triage is not None and claim.triage.validity == f.validity)
            )
        )
