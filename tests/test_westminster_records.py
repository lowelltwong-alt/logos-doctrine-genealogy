"""Synthetic metadata boundary checks; no source acquisition or rights grant."""
import unittest
from dataclasses import FrozenInstanceError,replace
from studies.westminster_scripture.records import Record,RecordError,RevisionRef,RevisionStore,RightsAssessment,RightsView,parse_json

NOW='2026-11-01T16:00:00+00:00'
LATER='2026-11-01T17:00:00+00:00'
D1='sha256:'+'1'*64
D2='sha256:'+'2'*64

def artifact(n,**kwargs):return Record.make('t613:test:'+n,'artifact',{'label':n},NOW,**kwargs)
def catalogue():
    w=Record.make('t613:work:a','work',{'title':'Synthetic work'},NOW)
    e=Record.make('t613:edition:a','edition',{'work_ref':w.ref.value(),'edition_label':'Synthetic v1','language':'en','content_digest':D1,'provenance_ref':'synthetic:catalogue'},NOW)
    t=Record.make('t613:translation:a','translation',{'source_edition_ref':e.ref.value(),'language':'fr','content_digest':D2,'provenance_ref':'synthetic:translation'},NOW)
    q=Record.make('t613:question:a','question',{'text':'Synthetic bounded question'},NOW)
    passage=Record.make('t613:passage:a','passage',{'edition_ref':e.ref.value(),'locator':'1:1','context_locator':'1:1-10'},NOW)
    return w,e,t,q,passage
def claim(q,passage):
    return {'question_ref':q.ref.value(),'claim_class':'provisional_interpretation','statement':'Synthetic assertion; no scholarship claimed.','source_refs':[passage.ref.value()],'evidence':[],'counterevidence':[],'inferences':[],'alternatives':[],'confidence_basis':'Unreviewed synthetic test.','dependency_refs':[],'review_state':'unreviewed'}
def assessment(e,**changes):
    values={'edition':e.ref,'content_digest':e.payload['content_digest'],'rights_class':'cc0','license_identifier':'CC0-1.0','uses':('local_extract','public_excerpt'),'evidence_ref':'synthetic:independent-assessment','reviewed_at':'2026-11-01T00:00:00Z','expires_at':'2026-11-02T00:00:00Z'};values.update(changes);return RightsAssessment(**values)


class RecordTests(unittest.TestCase):
    def rule(self,name,fn):
        with self.assertRaises(RecordError) as cm:fn()
        self.assertEqual(cm.exception.rule,name)

    def test_payload_is_detached_and_revision_content_bound(self):
        value={'label':'a','annotations':{'layers':[1,2]}};r=Record.make('t613:test:a','artifact',value,NOW);value['annotations']['layers'].append(3)
        got=r.payload;got['annotations']['layers'].append(9)
        self.assertEqual(r.payload['annotations']['layers'],[1,2])
        with self.assertRaises(FrozenInstanceError):r.kind='work'
        self.rule('record_digest_mismatch',lambda:replace(r,payload_json='{"label":"b"}'))

    def test_identity_and_revision_wire_must_match(self):
        self.rule('identity_invalid',lambda:Record.make('T613:Bad','artifact',{'label':'a'},NOW))
        r=artifact('a');self.rule('revision_identity_unbound',lambda:RevisionRef(r.ref.stable_id,'wrong',r.ref.digest))
        self.rule('reference_invalid',lambda:RevisionRef.from_value({**r.ref.value(),'alias':'a'}))

    def test_duplicate_or_nonfinite_payload_is_rejected(self):
        self.rule('duplicate_key',lambda:parse_json('{"x":1,"x":2}'))
        self.rule('non_json_value',lambda:Record.make('t613:test:a','artifact',{'label':'a','value':float('nan')},NOW))

    def test_time_and_validity_are_explicit(self):
        self.rule('time_unbound',lambda:Record.make('t613:test:a','artifact',{'label':'a'},'2026-11-01T12:00:00'))
        self.rule('validity_invalid',lambda:Record.make('t613:test:a','artifact',{'label':'a'},NOW,valid_from=LATER,valid_until=NOW))

    def test_append_only_history_and_exact_supersession(self):
        s=RevisionStore();a=artifact('a');s.add(a);body=a.payload_json
        b=Record.make(a.ref.stable_id,'artifact',{'label':'b'},LATER,supersedes=a.ref);self.assertTrue(s.add(b));self.assertFalse(s.add(b))
        self.assertEqual(s.current(a.ref.stable_id),b);self.assertEqual(s.history(a.ref.stable_id),(a,b));self.assertEqual(s.get(a.ref).payload_json,body)
        c=Record.make(a.ref.stable_id,'artifact',{'label':'c'},LATER,supersedes=a.ref)
        self.rule('supersession_not_current',lambda:s.add(c));self.assertEqual(len(s.history(a.ref.stable_id)),2)

    def test_same_title_does_not_merge_work_or_edition_identities(self):
        a=Record.make('t613:work:a','work',{'title':'Same label'},NOW);b=Record.make('t613:work:b','work',{'title':'Same label'},NOW)
        s=RevisionStore();s.add(a);s.add(b);self.assertNotEqual(a.ref,b.ref);self.assertEqual(len(s.revisions()),2)

    def test_kind_changes_and_unknown_embedded_references_fail_before_append(self):
        s=RevisionStore();a=artifact('a');s.add(a)
        b=Record.make(a.ref.stable_id,'work',{'title':'Changed kind'},LATER,supersedes=a.ref);self.rule('record_kind_changed',lambda:s.add(b))
        ghost=artifact('ghost');c=Record.make('t613:test:c','artifact',{'label':'c','annotations':{'dependency_refs':[ghost.ref.value()]}},NOW)
        self.rule('unknown_revision',lambda:s.add(c));self.assertEqual(len(s.revisions()),1)

    def test_exact_source_hierarchy_and_claim_context(self):
        w,e,t,q,p=catalogue();s=RevisionStore()
        for r in [w,e,t,q,p]:s.add(r)
        c=Record.make('t613:claim:a','claim',claim(q,p),NOW);s.add(c)
        self.assertEqual(s.get(c.ref).payload['source_refs'],[p.ref.value()]);self.assertNotEqual(e.ref,t.ref)
        bad=claim(q,p);del bad['alternatives'];self.rule('field_unbound',lambda:Record.make('t613:claim:bad','claim',bad,NOW))
        bad=claim(q,p);bad['source_refs']=[e.ref.value()];r=Record.make('t613:claim:bad','claim',bad,NOW)
        self.rule('claim_source_requires_passage',lambda:s.add(r))

    def test_wrong_reference_kind_and_raw_passage_body_are_not_silently_accepted(self):
        w,e,t,q,p=catalogue();s=RevisionStore();s.add(w);s.add(q)
        bad=Record.make('t613:edition:bad','edition',{**e.payload,'work_ref':q.ref.value()},NOW)
        self.rule('reference_kind_mismatch',lambda:s.add(bad))
        self.rule('source_body_not_metadata',lambda:Record.make('t613:passage:bad','passage',{**p.payload,'text':'Source body'},NOW))

    def test_model_declaration_cannot_be_a_human_gate_approval(self):
        a=artifact('a');body={'target_refs':[a.ref.value()],'issuer_kind':'model','issuer_name':'Synthetic model','disposition':'approve','scope':'Synthetic only'}
        self.rule('model_cannot_approve_human_gate',lambda:Record.make('t613:decision:a','decision',body,NOW))
        body['disposition']='advisory';r=Record.make('t613:decision:a','decision',body,NOW)
        s=RevisionStore();s.add(a);s.add(r);self.assertEqual(r.payload['disposition'],'advisory')


class RightsTests(unittest.TestCase):
    def setUp(self):self.work,self.edition,self.translation,_,_=catalogue()
    def rule(self,name,fn):
        with self.assertRaises(RecordError) as cm:fn()
        self.assertEqual(cm.exception.rule,name)

    def test_metadata_pointer_and_positive_use_have_separate_boundaries(self):
        empty=RightsView();self.assertEqual(empty.check_use(self.edition,'pointer_only',NOW),'pointer_only_no_source_body')
        self.rule('rights_assessment_missing',lambda:empty.check_use(self.edition,'public_excerpt',NOW))
        view=RightsView([assessment(self.edition)]);self.assertEqual(view.check_use(self.edition,'local_extract',NOW),'eligible_under_supplied_assessment_only')

    def test_exact_revision_translation_and_content_do_not_inherit_rights(self):
        a=assessment(self.edition);v=RightsView([a])
        self.rule('rights_assessment_missing',lambda:v.check_use(self.translation,'local_extract',NOW))
        revised=Record.make(self.edition.ref.stable_id,'edition',{**self.edition.payload,'content_digest':D2},LATER,supersedes=self.edition.ref)
        self.rule('rights_assessment_missing',lambda:v.check_use(revised,'local_extract',NOW))
        wrong=RightsView([assessment(self.edition,content_digest=D2)]);self.rule('rights_edition_mismatch',lambda:wrong.check_use(self.edition,'local_extract',NOW))

    def test_unsupported_class_use_and_missing_evidence_fail_closed(self):
        v=RightsView([assessment(self.edition,rights_class='unknown')]);self.rule('rights_not_eligible',lambda:v.check_use(self.edition,'local_extract',NOW))
        v=RightsView([assessment(self.edition,uses=('local_extract',))]);self.rule('rights_use_not_assessed',lambda:v.check_use(self.edition,'public_excerpt',NOW))
        self.rule('field_unbound',lambda:assessment(self.edition,evidence_ref=''))

    def test_period_start_and_expiry_are_enforced_exactly(self):
        a=assessment(self.edition);v=RightsView([a])
        self.assertEqual(v.check_use(self.edition,'local_extract',a.reviewed_at),'eligible_under_supplied_assessment_only')
        self.rule('rights_not_current',lambda:v.check_use(self.edition,'local_extract',a.expires_at))
        self.rule('rights_not_current',lambda:v.check_use(self.edition,'local_extract','2026-10-31T23:59:59Z'))
        self.rule('time_unbound',lambda:v.check_use(self.edition,'local_extract','2026-11-01T16:00:00'))

    def test_cc_by_requires_attribution_and_decisions_are_unique(self):
        self.rule('field_unbound',lambda:assessment(self.edition,rights_class='cc_by',license_identifier='CC-BY-4.0'))
        a=assessment(self.edition,rights_class='cc_by',license_identifier='CC-BY-4.0',attribution='Synthetic author and exact source; synthetic rights test only.')
        self.assertEqual(RightsView([a]).check_use(self.edition,'public_excerpt',NOW),'eligible_under_supplied_assessment_only')
        self.rule('duplicate_rights_assessment',lambda:RightsView([a,a]))

    def test_record_validity_and_assessment_validity_are_both_required(self):
        for original in [self.edition,self.translation]:
            for bounds in [{'valid_until':'2026-11-01T15:00:00Z'},{'valid_from':'2026-11-01T17:00:00Z'}]:
                with self.subTest(kind=original.kind,bounds=bounds):
                    record=Record.make(original.ref.stable_id,original.kind,original.payload,NOW,**bounds)
                    view=RightsView([assessment(record)])
                    self.rule('record_not_current',lambda:view.check_use(record,'local_extract',NOW))
                    self.assertEqual(view.check_use(record,'pointer_only',NOW),'pointer_only_no_source_body')
        record=Record.make(self.edition.ref.stable_id,'edition',self.edition.payload,NOW,valid_from=NOW,valid_until=LATER)
        view=RightsView([assessment(record)])
        self.assertEqual(view.check_use(record,'local_extract',NOW),'eligible_under_supplied_assessment_only')
        self.rule('record_not_current',lambda:view.check_use(record,'local_extract',LATER))
        shorter=RightsView([assessment(record,expires_at='2026-11-01T16:30:00Z')])
        self.rule('rights_not_current',lambda:shorter.check_use(record,'local_extract','2026-11-01T16:30:00Z'))

if __name__=='__main__':unittest.main()
