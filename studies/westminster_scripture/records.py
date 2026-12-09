"""Provisional, non-authorizing source/claim/decision metadata interfaces.

Stable identities, immutable content-bound revisions and exact declared rights
bindings are structural checks. They authenticate neither a human nor a source,
establish no theological truth, and acquire or redistribute no source body.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import re

ID = re.compile(r'^[a-z][a-z0-9._:-]*$')
DIGEST = re.compile(r'^sha256:[0-9a-f]{64}$')
KINDS = frozenset({'work','edition','translation','passage','question','claim','context','frame','decision','review','correction','adoption','practice','artifact'})
CLAIM_CLASSES = frozenset({'provisional_interpretation','descriptive_historical','institutional_adoption','observed_practice'})


class RecordError(ValueError):
    def __init__(self, rule, detail=''):
        self.rule = rule
        super().__init__(rule + (': ' + detail if detail else ''))


def canonical(value):
    try:
        return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    except (TypeError,ValueError,RecursionError) as exc:
        raise RecordError('non_json_value') from exc


def parse_json(text):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise RecordError('duplicate_key',k)
            result[k]=v
        return result
    try:return json.loads(text,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(RecordError('non_json_value')))
    except (TypeError,json.JSONDecodeError) as exc:raise RecordError('invalid_json') from exc


def instant(value):
    if not isinstance(value,str):raise RecordError('time_unbound')
    try:d=datetime.fromisoformat(value.replace('Z','+00:00'))
    except ValueError as exc:raise RecordError('time_unbound') from exc
    if d.tzinfo is None or d.utcoffset() is None:raise RecordError('time_unbound')
    return d.astimezone(timezone.utc)


def text(value, name):
    if not isinstance(value,str) or not value.strip():raise RecordError('field_unbound',name)


@dataclass(frozen=True,slots=True)
class RevisionRef:
    stable_id:str
    revision_id:str
    digest:str

    def __post_init__(self):
        if not isinstance(self.stable_id,str) or not ID.fullmatch(self.stable_id):raise RecordError('identity_invalid')
        if not isinstance(self.digest,str) or not DIGEST.fullmatch(self.digest):raise RecordError('digest_invalid')
        if self.revision_id!=self.stable_id+'@'+self.digest:raise RecordError('revision_identity_unbound')

    def value(self):return {'stable_id':self.stable_id,'revision_id':self.revision_id,'digest':self.digest}

    @classmethod
    def from_value(cls,value):
        if not isinstance(value,dict) or set(value)!={'stable_id','revision_id','digest'}:raise RecordError('reference_invalid')
        return cls(**value)


EXTERNAL_REFS = frozenset({'provenance_ref','evidence_ref','event_evidence_ref','observation_evidence_ref'})


def iter_references(value):
    """Internal *_ref/ *_refs slots are typed; external URI slots are explicit."""
    if isinstance(value,dict):
        if {'stable_id','revision_id','digest'} <= set(value):
            yield RevisionRef.from_value(value)
            return
        for k,v in value.items():
            if k.endswith('_ref') and k not in EXTERNAL_REFS:
                yield RevisionRef.from_value(v)
            elif k.endswith('_refs'):
                if not isinstance(v,list):raise RecordError('reference_list_invalid',k)
                for item in v:yield RevisionRef.from_value(item)
            elif k not in EXTERNAL_REFS:
                yield from iter_references(v)
    elif isinstance(value,list):
        for item in value:yield from iter_references(item)


def validate_payload(kind,payload):
    if not isinstance(payload,dict):raise RecordError('payload_not_object')
    required={'work':('title',),'edition':('work_ref','edition_label','language','content_digest','provenance_ref'),'translation':('source_edition_ref','language','content_digest','provenance_ref'),'passage':('edition_ref','locator','context_locator'),'question':('text',),'claim':('question_ref','claim_class','statement','source_refs','evidence','counterevidence','inferences','alternatives','confidence_basis','dependency_refs','review_state'),'decision':('target_refs','issuer_kind','issuer_name','disposition','scope'),'review':('target_ref','reviewer','result','evidence_ref'),'correction':('target_refs','reason'),'adoption':('document_ref','institution','event_evidence_ref'),'practice':('scope','observation_evidence_ref'),'artifact':('label',)}
    for k in required.get(kind,()):
        if k not in payload:raise RecordError('field_unbound',k)
    tuple(iter_references(payload))
    label={'work':'title','question':'text','artifact':'label'}.get(kind)
    if label:text(payload[label],label)
    if kind in {'edition','translation'}:
        for k in ['language','provenance_ref']:text(payload[k],k)
        if not isinstance(payload['content_digest'],str) or not DIGEST.fullmatch(payload['content_digest']):raise RecordError('content_digest_unbound')
    if kind=='edition':text(payload['edition_label'],'edition_label')
    if kind=='passage':
        text(payload['locator'],'locator');text(payload['context_locator'],'context_locator')
        if set(payload)&{'text','body','quote','content'}:raise RecordError('source_body_not_metadata')
    if kind=='claim':
        if payload['claim_class'] not in CLAIM_CLASSES:raise RecordError('claim_class_invalid')
        for k in ['statement','confidence_basis','review_state']:text(payload[k],k)
        for k in ['evidence','counterevidence','inferences','alternatives']:
            if not isinstance(payload[k],list):raise RecordError('claim_context_unbound',k)
        if payload['review_state'] not in {'unreviewed','disputed','rejected','reported_reviewed'}:raise RecordError('review_state_invalid')
    if kind=='decision':
        if payload['issuer_kind'] not in {'human','model'}:raise RecordError('issuer_invalid')
        if payload['disposition'] not in {'approve','reject','hold','advisory'}:raise RecordError('decision_invalid')
        if payload['issuer_kind']=='model' and payload['disposition']=='approve':raise RecordError('model_cannot_approve_human_gate')
        for k in ['issuer_name','scope']:text(payload[k],k)


@dataclass(frozen=True,slots=True)
class Record:
    ref:RevisionRef
    kind:str
    payload_json:str
    observed_at:str
    supersedes:RevisionRef|None=None
    event_at:str|None=None
    valid_from:str|None=None
    valid_until:str|None=None

    def body(self):
        return {'stable_id':self.ref.stable_id,'kind':self.kind,'payload':parse_json(self.payload_json),'observed_at':self.observed_at,'supersedes':self.supersedes.value() if self.supersedes else None,'event_at':self.event_at,'valid_from':self.valid_from,'valid_until':self.valid_until}

    def __post_init__(self):
        if not isinstance(self.ref,RevisionRef):raise RecordError('reference_invalid')
        if self.supersedes is not None and not isinstance(self.supersedes,RevisionRef):raise RecordError('reference_invalid')
        if self.kind not in KINDS:raise RecordError('record_kind_invalid')
        payload=parse_json(self.payload_json);validate_payload(self.kind,payload)
        if canonical(payload)!=self.payload_json:raise RecordError('payload_not_canonical')
        instant(self.observed_at)
        for t in [self.event_at,self.valid_from,self.valid_until]:
            if t is not None:instant(t)
        if self.valid_from and self.valid_until and instant(self.valid_until)<=instant(self.valid_from):raise RecordError('validity_invalid')
        if self.supersedes and self.supersedes.stable_id!=self.ref.stable_id:raise RecordError('supersession_identity_mismatch')
        expected='sha256:'+hashlib.sha256(canonical(self.body()).encode()).hexdigest()
        if self.ref.digest!=expected:raise RecordError('record_digest_mismatch')

    @property
    def payload(self):return parse_json(self.payload_json) # Fresh detached object.

    @classmethod
    def make(cls,stable_id,kind,payload,observed_at,*,supersedes=None,event_at=None,valid_from=None,valid_until=None):
        times=[instant(x).isoformat() if x is not None else None for x in [observed_at,event_at,valid_from,valid_until]]
        body={'stable_id':stable_id,'kind':kind,'payload':parse_json(canonical(payload)),'observed_at':times[0],'supersedes':supersedes.value() if supersedes else None,'event_at':times[1],'valid_from':times[2],'valid_until':times[3]}
        digest='sha256:'+hashlib.sha256(canonical(body).encode()).hexdigest();ref=RevisionRef(stable_id,stable_id+'@'+digest,digest)
        return cls(ref,kind,canonical(payload),times[0],supersedes,times[1],times[2],times[3])


class RevisionStore:
    """Append-only single-process metadata store; no acceptance or I/O."""
    def __init__(self):self._records={};self._current={};self._history={}

    def get(self,ref):
        record=self._records.get(ref.revision_id)
        if record is None or record.ref!=ref:raise RecordError('unknown_revision')
        return record

    def current(self,stable_id):
        if stable_id not in self._current:raise RecordError('unknown_identity')
        return self.get(self._current[stable_id])

    def revisions(self):return tuple(self._records[k] for k in sorted(self._records))
    def history(self,stable_id):return tuple(self.get(x) for x in self._history.get(stable_id,()))

    def add(self,record):
        # Reconstructing validates direct/deserialized objects before mutation.
        if not isinstance(record,Record):raise RecordError('record_type_invalid')
        record.__post_init__()
        if record.ref.revision_id in self._records:
            if self.get(record.ref)!=record:raise RecordError('revision_collision')
            return False
        old=self._current.get(record.ref.stable_id)
        if record.supersedes!=old:raise RecordError('supersession_not_current')
        if old and self.get(old).kind!=record.kind:raise RecordError('record_kind_changed')
        for ref in iter_references(record.payload):self.get(ref)
        expected={'work_ref':{'work'},'source_edition_ref':{'edition','translation'},'edition_ref':{'edition','translation'},'question_ref':{'question'}}
        for field,kinds in expected.items():
            if field in record.payload and self.get(RevisionRef.from_value(record.payload[field])).kind not in kinds:raise RecordError('reference_kind_mismatch',field)
        if record.kind=='claim':
            for ref in record.payload['source_refs']:
                if self.get(RevisionRef.from_value(ref)).kind!='passage':raise RecordError('claim_source_requires_passage')
        self._records[record.ref.revision_id]=record;self._current[record.ref.stable_id]=record.ref;self._history.setdefault(record.ref.stable_id,[]).append(record.ref);return True


@dataclass(frozen=True,slots=True)
class RightsAssessment:
    edition:RevisionRef
    content_digest:str
    rights_class:str
    license_identifier:str
    uses:tuple[str,...]
    evidence_ref:str
    reviewed_at:str
    expires_at:str
    attribution:str=''

    def __post_init__(self):
        if not isinstance(self.edition,RevisionRef):raise RecordError('reference_invalid')
        if not isinstance(self.content_digest,str) or not DIGEST.fullmatch(self.content_digest):raise RecordError('content_digest_unbound')
        text(self.evidence_ref,'rights_evidence');text(self.license_identifier,'license_identifier')
        if self.rights_class=='cc_by':text(self.attribution,'attribution')
        if not isinstance(self.uses,tuple) or not self.uses or set(self.uses)-{'local_extract','public_excerpt'}:raise RecordError('rights_uses_invalid')
        if instant(self.expires_at)<=instant(self.reviewed_at):raise RecordError('rights_period_invalid')


class RightsView:
    """Caller-trusted assessment snapshot, not authenticated legal authority."""
    def __init__(self,assessments=()):
        self._assessments={}
        for a in assessments:
            if not isinstance(a,RightsAssessment):raise RecordError('assessment_type_invalid')
            a.__post_init__()
            if a.edition.revision_id in self._assessments:raise RecordError('duplicate_rights_assessment')
            self._assessments[a.edition.revision_id]=a

    def check_use(self,record,use,at):
        if record.kind not in {'edition','translation'}:raise RecordError('rights_requires_exact_edition')
        if use=='pointer_only':return 'pointer_only_no_source_body'
        moment=instant(at)
        if (record.valid_from is not None and moment<instant(record.valid_from)) or (record.valid_until is not None and moment>=instant(record.valid_until)):raise RecordError('record_not_current')
        a=self._assessments.get(record.ref.revision_id)
        if a is None:raise RecordError('rights_assessment_missing')
        eligible={'public_domain':{'Public-Domain'},'cc0':{'CC0-1.0'},'cc_by':{'CC-BY-4.0'}}
        if a.edition!=record.ref or a.content_digest!=record.payload['content_digest']:raise RecordError('rights_edition_mismatch')
        if a.license_identifier not in eligible.get(a.rights_class,set()):raise RecordError('rights_not_eligible')
        if use not in a.uses:raise RecordError('rights_use_not_assessed')
        if not instant(a.reviewed_at)<=moment<instant(a.expires_at):raise RecordError('rights_not_current')
        return 'eligible_under_supplied_assessment_only'
