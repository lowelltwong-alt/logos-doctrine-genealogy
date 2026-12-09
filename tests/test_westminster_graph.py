"""Synthetic graph invariants, including deep known reverse dependencies."""
import unittest
from studies.westminster_scripture.records import Record,RecordError
from studies.westminster_scripture.graph import RevisionGraph,Dependency,ResearchRelation,GraphError

NOW='2026-11-01T16:00:00+00:00';LATER='2026-11-01T17:00:00+00:00'
def node(n,**extra):return Record.make('t613:test:'+str(n),'artifact',{'label':str(n),**extra},NOW)


class GraphTests(unittest.TestCase):
    def rule(self,cls,name,fn):
        with self.assertRaises(cls) as cm:fn()
        self.assertEqual(cm.exception.rule,name)

    def test_execution_cycles_reject_without_mutating_graph(self):
        a,b,c=[node(i) for i in range(3)];g=RevisionGraph([a,b,c]);g.add_dependency(Dependency(c.ref,b.ref,'execution'));g.add_dependency(Dependency(b.ref,a.ref,'execution'))
        before=g.fingerprint();self.rule(GraphError,'execution_cycle',lambda:g.add_dependency(Dependency(a.ref,c.ref,'execution')));self.assertEqual(g.fingerprint(),before)
        self.rule(GraphError,'execution_cycle',lambda:g.add_dependency(Dependency(a.ref,a.ref,'execution')))
        order=g.execution_order();self.assertLess(order.index(a.ref),order.index(b.ref));self.assertLess(order.index(b.ref),order.index(c.ref))

    def test_research_cycles_and_mixed_cycles_do_not_become_execution_cycles(self):
        a,b=node('a'),node('b');g=RevisionGraph([a,b]);g.add_dependency(Dependency(a.ref,b.ref,'execution'));g.add_dependency(Dependency(b.ref,a.ref,'research'))
        g.add_dependency(Dependency(a.ref,a.ref,'research'));self.assertEqual(g.execution_order(),(b.ref,a.ref));self.assertEqual(g.impact(a.ref).known_consumers,frozenset({b.ref}))

    def test_relations_need_explicit_dependency_direction_for_closed_coverage(self):
        a,b=node('a'),node('b');g=RevisionGraph([a,b]);g.add_relation(ResearchRelation(a.ref,b.ref,'contradicts'))
        self.rule(GraphError,'coverage_unresolved_relation',lambda:g.declare_known_scope([a.ref,b.ref],'synthetic:scope'))
        self.assertEqual(g.impact(b.ref).coverage,'unknown');self.assertFalse(g.impact(b.ref).zero_known_scope_impact)
        g2=RevisionGraph([a,b]);g2.add_relation(ResearchRelation(a.ref,b.ref,'contradicts','left_uses_right'));g2.add_relation(ResearchRelation(b.ref,a.ref,'responds_to','left_uses_right'))
        self.assertEqual(g2.impact(b.ref).known_consumers,frozenset({a.ref}));self.assertEqual(len(g2.relations()),2);self.assertEqual(len(g2.execution_order()),2)

    def test_complete_known_transitive_invalidation_exceeds_three_hops(self):
        records=[node(i) for i in range(12)];g=RevisionGraph(records)
        for i in range(1,10):g.add_dependency(Dependency(records[i].ref,records[i-1].ref,'research'))
        g.add_dependency(Dependency(records[10].ref,records[3].ref,'execution'));g.add_dependency(Dependency(records[11].ref,records[8].ref,'research'))
        g.declare_known_scope([r.ref for r in records],'synthetic:complete-known-index')
        old=records[0];new=Record.make(old.ref.stable_id,'artifact',{'label':'revised'},LATER,supersedes=old.ref)
        impact=g.add_revision(new,reason='synthetic source correction',at=LATER)
        self.assertEqual(impact.known_consumers,frozenset(r.ref for r in records[1:]));self.assertEqual(impact.coverage,'declared_complete_known_scope')
        for r in records[1:]:self.assertTrue(g.current_view(r.ref.stable_id).stale)
        self.assertEqual(g.historical_record(old.ref),old);self.assertEqual(g.current(old.ref.stable_id),new)
        self.assertEqual(g.history(old.ref.stable_id),(old,new));self.assertEqual(len(g.events()),1)
        self.assertEqual(g.impact(new.ref).coverage,'unknown');self.assertFalse(impact.global_zero_impact_confirmed)

    def test_embedded_nested_references_are_known_dependencies_without_manual_edges(self):
        records=[node(0)]
        for i in range(1,9):records.append(node(i,annotations={'dependency_refs':[records[-1].ref.value()]}))
        g=RevisionGraph(records);impact=g.impact(records[0].ref)
        self.assertEqual(impact.known_consumers,frozenset(r.ref for r in records[1:]))
        g.invalidate(records[0].ref,'synthetic changed input',LATER)
        self.assertTrue(g.current_view(records[-1].ref.stable_id).stale)

    def test_unknown_coverage_never_becomes_zero_impact(self):
        a=node('a');g=RevisionGraph([a]);impact=g.impact(a.ref)
        self.assertEqual(impact.known_consumers,frozenset());self.assertEqual(impact.coverage,'unknown');self.assertFalse(impact.zero_known_scope_impact)
        g.declare_known_scope([a.ref],'synthetic:declared-index');self.assertTrue(g.impact(a.ref).zero_known_scope_impact);self.assertFalse(g.impact(a.ref).global_zero_impact_confirmed)
        g.add_revision(node('b'));self.assertEqual(g.impact(a.ref).coverage,'unknown')

    def test_coverage_cannot_omit_or_duplicate_a_known_revision(self):
        a,b=node('a'),node('b');g=RevisionGraph([a,b])
        self.rule(GraphError,'coverage_members_mismatch',lambda:g.declare_known_scope([a.ref],'synthetic:scope'))
        self.rule(GraphError,'coverage_members_mismatch',lambda:g.declare_known_scope([a.ref,a.ref,b.ref],'synthetic:scope'))

    def test_unknown_endpoints_and_bad_supersession_leave_state_intact(self):
        a,b=node('a'),node('b');g=RevisionGraph([a]);before=g.fingerprint()
        self.rule(RecordError,'unknown_revision',lambda:g.add_dependency(Dependency(a.ref,b.ref,'research')))
        fork=Record.make(a.ref.stable_id,'artifact',{'label':'bad'},LATER)
        self.rule(RecordError,'supersession_not_current',lambda:g.add_revision(fork));self.assertEqual(g.fingerprint(),before)

    def test_late_dependency_on_superseded_or_stale_input_propagates(self):
        a,b,c=node('a'),node('b'),node('c');g=RevisionGraph([a,b,c]);g.add_dependency(Dependency(c.ref,b.ref,'research'))
        new=Record.make(a.ref.stable_id,'artifact',{'label':'new'},LATER,supersedes=a.ref);g.add_revision(new)
        g.add_dependency(Dependency(b.ref,a.ref,'research'))
        self.assertTrue(g.current_view(b.ref.stable_id).stale);self.assertTrue(g.current_view(c.ref.stable_id).stale)
        self.assertEqual(g.historical_record(b.ref).payload,{'label':'b'});self.assertEqual(g.current_view(b.ref.stable_id).acceptance_authority,'none')

    def test_idempotent_revision_and_deep_cycle_terminate(self):
        a,b,c=node('a'),node('b'),node('c');g=RevisionGraph([a,b,c]);g.add_dependency(Dependency(a.ref,b.ref,'research'));g.add_dependency(Dependency(b.ref,c.ref,'research'));g.add_dependency(Dependency(c.ref,a.ref,'research'))
        before=g.fingerprint();self.assertIsNone(g.add_revision(a));self.assertEqual(g.fingerprint(),before)
        self.assertEqual(g.impact(a.ref).known_consumers,frozenset({b.ref,c.ref}));self.assertEqual(len(g.execution_order()),3)

    def test_invalidated_root_is_remembered_for_later_direct_transitive_and_cyclic_consumers(self):
        a,b,c,d=[node(x) for x in ['a','b','c','d']];g=RevisionGraph([a,b,c,d])
        g.add_dependency(Dependency(c.ref,b.ref,'research'));g.add_dependency(Dependency(d.ref,c.ref,'research'))
        g.invalidate(a.ref,'synthetic revoked root',NOW)
        self.assertTrue(g.current_view(a.ref.stable_id).stale)
        g.add_dependency(Dependency(b.ref,a.ref,'research'));g.add_dependency(Dependency(b.ref,d.ref,'research'))
        for r in [a,b,c,d]:self.assertTrue(g.current_view(r.ref.stable_id).stale)
        self.assertEqual(g.historical_record(a.ref).payload,{'label':'a'})
        extra=node('e',dependency_refs=[a.ref.value()]);g.add_revision(extra)
        self.assertTrue(g.current_view(extra.ref.stable_id).stale)

    def test_relation_resolution_preserves_uncertainty_and_allows_current_scope(self):
        a,b=node('a'),node('b');g=RevisionGraph([a,b]);old=ResearchRelation(a.ref,b.ref,'supports');g.add_relation(old)
        before=g.fingerprint()
        self.rule(GraphError,'relation_resolution_required',lambda:g.add_relation(ResearchRelation(a.ref,b.ref,'supports','left_uses_right')))
        self.rule(GraphError,'relation_resolution_evidence_missing',lambda:g.resolve_relation(old,'left_uses_right','',NOW))
        self.assertEqual(g.fingerprint(),before)
        current=g.resolve_relation(old,'left_uses_right','synthetic:direction-review',NOW)
        self.assertEqual(g.relations(),(current,));self.assertEqual(set(g.relations(include_history=True)),{old,current})
        self.assertEqual(g.relation_resolution_history()[0],(old,current,'synthetic:direction-review',NOW))
        g.declare_known_scope([a.ref,b.ref],'synthetic:complete-current-index')
        self.assertEqual(g.impact(b.ref).known_consumers,frozenset({a.ref}));self.assertEqual(g.impact(b.ref).coverage,'declared_complete_known_scope')
        self.rule(GraphError,'relation_not_current_unresolved',lambda:g.resolve_relation(old,'both','synthetic:repeat',LATER))

if __name__=='__main__':unittest.main()
