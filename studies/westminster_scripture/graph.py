"""Provisional revision graph: research dialogue and execution dependencies.

Dependency arrows run consumer -> input. Research cycles are allowed; only the
execution-prerequisite subgraph must be acyclic. No edge or review label grants
execution, source authority, theological truth, or current acceptance.
"""
from dataclasses import dataclass
import hashlib
from studies.westminster_scripture.records import Record,RevisionRef,RevisionStore,RecordError,canonical,instant,iter_references


class GraphError(ValueError):
    def __init__(self,rule):self.rule=rule;super().__init__(rule)


@dataclass(frozen=True,slots=True)
class Dependency:
    consumer:RevisionRef
    input:RevisionRef
    channel:str

    def __post_init__(self):
        if self.channel not in {'research','execution'}:raise GraphError('dependency_channel_invalid')


@dataclass(frozen=True,slots=True)
class ResearchRelation:
    left:RevisionRef
    right:RevisionRef
    kind:str
    dependency_direction:str='unestablished'

    def __post_init__(self):
        if self.dependency_direction not in {'left_uses_right','right_uses_left','both','association_only','unestablished'}:raise GraphError('relation_dependency_direction_invalid')
        if self.kind not in {'supports','contradicts','interprets','responds_to','compares','contextualizes'}:raise GraphError('relation_kind_invalid')


@dataclass(frozen=True,slots=True)
class Impact:
    changed:RevisionRef
    known_consumers:frozenset[RevisionRef]
    coverage:str
    graph_digest:str
    scope_declaration_ref:str|None

    @property
    def zero_known_scope_impact(self):return self.coverage=='declared_complete_known_scope' and not self.known_consumers
    @property
    def global_zero_impact_confirmed(self):return False


@dataclass(frozen=True,slots=True)
class RevisionView:
    record:Record
    is_current:bool
    stale:bool
    reasons:tuple[str,...]
    acceptance_authority:str='none'


class RevisionGraph:
    """Single-process metadata API; history is retained, never rewritten."""
    def __init__(self,records=()):
        self._store=RevisionStore();self._deps=set();self._relations=set();self._relation_resolutions={};self._relation_resolution_events=[];self._stale={};self._events=[];self._coverage=None
        for r in records:
            self._store.add(r)
            self._deps.update(Dependency(r.ref,ref,'research') for ref in iter_references(r.payload))
        self._refresh_staleness()

    def get(self,ref):return self._store.get(ref)
    def current(self,stable_id):return self._store.current(stable_id)
    def history(self,stable_id):return self._store.history(stable_id)
    def dependencies(self):return tuple(sorted(self._deps,key=lambda e:(e.consumer.revision_id,e.input.revision_id,e.channel)))
    def relations(self,*,include_history=False):
        values=self._relations if include_history else self._relations-set(self._relation_resolutions)
        return tuple(sorted(values,key=lambda e:(e.left.revision_id,e.right.revision_id,e.kind,e.dependency_direction)))
    def relation_resolution_history(self):return tuple(self._relation_resolution_events)
    def events(self):return tuple(self._events)

    def fingerprint(self):
        body={'revisions':[r.ref.value() for r in self._store.revisions()],'dependencies':[{'consumer':e.consumer.value(),'input':e.input.value(),'channel':e.channel} for e in self.dependencies()],'relations':[{'left':e.left.value(),'right':e.right.value(),'kind':e.kind,'dependency_direction':e.dependency_direction} for e in self.relations()],'relation_history':[{'left':e.left.value(),'right':e.right.value(),'kind':e.kind,'dependency_direction':e.dependency_direction} for e in self.relations(include_history=True)],'relation_resolution_events':[{'left':old.left.value(),'right':old.right.value(),'kind':old.kind,'before_direction':old.dependency_direction,'after_direction':new.dependency_direction,'declaration_ref':decl,'observed_at':stamp} for old,new,decl,stamp in self._relation_resolution_events]}
        return 'sha256:'+hashlib.sha256(canonical(body).encode()).hexdigest()

    def declare_known_scope(self,refs,declaration_ref):
        """Explicit external coverage assertion; not proof of world completeness."""
        supplied=tuple(refs)
        if len(supplied)!=len(set(supplied)) or set(supplied)!={r.ref for r in self._store.revisions()}:raise GraphError('coverage_members_mismatch')
        if not isinstance(declaration_ref,str) or not declaration_ref.strip():raise GraphError('coverage_declaration_missing')
        if any(e.dependency_direction=='unestablished' for e in self.relations()):raise GraphError('coverage_unresolved_relation')
        self._coverage=(self.fingerprint(),declaration_ref)

    def _coverage_state(self):
        if self._coverage and self._coverage[0]==self.fingerprint():return 'declared_complete_known_scope',self._coverage[1]
        return 'unknown',None

    def _execution_reaches(self,start,target):
        pending=[start];seen=set()
        while pending:
            r=pending.pop()
            if r==target:return True
            if r in seen:continue
            seen.add(r);pending.extend(e.input for e in self._deps if e.channel=='execution' and e.consumer==r)
        return False

    def _refresh_staleness(self):
        reverse={}
        seeds=set()
        for e in self._deps:
            reverse.setdefault(e.input,set()).add(e.consumer)
            if self.current(e.input.stable_id).ref!=e.input or e.input in self._stale:seeds.add(e.consumer)
        seen=set(seeds);pending=list(seeds)
        while pending:
            for consumer in reverse.get(pending.pop(),()):
                if consumer not in seen:seen.add(consumer);pending.append(consumer)
        for ref in seen:self._stale.setdefault(ref,set()).add('dependency_not_current_or_stale')

    def add_dependency(self,edge):
        if not isinstance(edge,Dependency):raise GraphError('dependency_type_invalid')
        edge.__post_init__();self.get(edge.consumer);self.get(edge.input)
        if edge.channel=='execution' and self._execution_reaches(edge.input,edge.consumer):raise GraphError('execution_cycle')
        self._deps.add(edge);self._refresh_staleness()

    def add_relation(self,edge):
        if not isinstance(edge,ResearchRelation):raise GraphError('relation_type_invalid')
        edge.__post_init__();self.get(edge.left);self.get(edge.right)
        if any((old.left,old.right,old.kind)==(edge.left,edge.right,edge.kind) and old!=edge for old in self.relations()):raise GraphError('relation_resolution_required')
        self._relations.add(edge)
        # Direction is explicit metadata, never inferred from a relation label.
        if edge.dependency_direction in {'left_uses_right','both'}:self._deps.add(Dependency(edge.left,edge.right,'research'))
        if edge.dependency_direction in {'right_uses_left','both'}:self._deps.add(Dependency(edge.right,edge.left,'research'))
        self._refresh_staleness()

    def resolve_relation(self,old,direction,declaration_ref,at):
        """Explicitly resolve current uncertainty; retain its original assertion."""
        if old not in self._relations or old in self._relation_resolutions or old.dependency_direction!='unestablished':raise GraphError('relation_not_current_unresolved')
        if direction not in {'left_uses_right','right_uses_left','both','association_only'}:raise GraphError('relation_resolution_direction_invalid')
        if not isinstance(declaration_ref,str) or not declaration_ref.strip():raise GraphError('relation_resolution_evidence_missing')
        stamp=instant(at).isoformat();new=ResearchRelation(old.left,old.right,old.kind,direction)
        self.get(new.left);self.get(new.right)
        deps=[]
        if direction in {'left_uses_right','both'}:deps.append(Dependency(new.left,new.right,'research'))
        if direction in {'right_uses_left','both'}:deps.append(Dependency(new.right,new.left,'research'))
        self._relations.add(new);self._relation_resolutions[old]=new;self._relation_resolution_events.append((old,new,declaration_ref,stamp));self._deps.update(deps);self._refresh_staleness()
        return new

    def impact(self,changed):
        """Complete known dependency closure, with no fixed hop cutoff.

        Mere research associations are not declared dependencies. Callers must
        register every load-bearing input; unknown coverage is never zero impact.
        The changed origin is separate from its consumer set even in a cycle.
        """
        self.get(changed);reverse={}
        for e in self._deps:reverse.setdefault(e.input,set()).add(e.consumer)
        seen={changed};pending=[changed]
        while pending:
            for consumer in reverse.get(pending.pop(),()):
                if consumer not in seen:seen.add(consumer);pending.append(consumer)
        coverage,ref=self._coverage_state()
        return Impact(changed,frozenset(seen-{changed}),coverage,self.fingerprint(),ref)

    def invalidate(self,changed,reason,at):
        if not isinstance(reason,str) or not reason.strip():raise GraphError('invalidation_reason_missing')
        stamp=instant(at).isoformat();impact=self.impact(changed)
        event=(changed,reason,stamp,impact)
        for ref in impact.known_consumers|{changed}:
            self._stale.setdefault(ref,set()).add(reason)
        self._events.append(event);return impact

    def add_revision(self,record,*,reason='revision_changed',at=None):
        if not isinstance(record,Record):raise RecordError('record_type_invalid')
        # All potentially failing record checks occur in the store before its
        # append. Invalidation is calculated before committing the new revision.
        old=None
        try:old=self.current(record.ref.stable_id)
        except RecordError as e:
            if e.rule!='unknown_identity':raise
        impact=self.impact(old.ref) if old and old.ref!=record.ref else None
        if impact is not None:
            if not isinstance(reason,str) or not reason.strip():raise GraphError('invalidation_reason_missing')
            stamp=instant(at or record.observed_at).isoformat()
        changed=self._store.add(record)
        if changed:
            self._deps.update(Dependency(record.ref,ref,'research') for ref in iter_references(record.payload))
        if changed and impact is not None:
            for ref in impact.known_consumers:self._stale.setdefault(ref,set()).add(reason)
            self._events.append((old.ref,reason,stamp,impact))
        if changed:self._refresh_staleness()
        return impact

    def current_view(self,stable_id):
        record=self.current(stable_id);reasons=tuple(sorted(self._stale.get(record.ref,set())))
        return RevisionView(record,True,bool(reasons),reasons)

    def historical_record(self,ref):return self.get(ref) # Original bytes/status.

    def execution_order(self):
        refs={r.ref for r in self._store.revisions()};inputs={r:set() for r in refs};consumers={r:set() for r in refs}
        for e in self._deps:
            if e.channel=='execution':inputs[e.consumer].add(e.input);consumers[e.input].add(e.consumer)
        ready=sorted((r for r in refs if not inputs[r]),key=lambda r:r.revision_id);result=[]
        while ready:
            r=ready.pop(0);result.append(r)
            for c in sorted(consumers[r],key=lambda x:x.revision_id):
                inputs[c].discard(r)
                if not inputs[c] and c not in result and c not in ready:ready.append(c)
            ready.sort(key=lambda x:x.revision_id)
        if len(result)!=len(refs):raise GraphError('execution_cycle')
        return tuple(result)
