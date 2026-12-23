"""Three post-defence design probes, run on an isolated copy of the final source.
Usage: python run_poc.py /path/to/DecisionTrace_Final_Source.zip --out results.json
No external APIs or meetings. Fixture actions are hypothetical; historical titles are
paraphrases of C17/C26, not claimed to be events in the historical project.
"""
import argparse, hashlib, importlib, itertools, json, pkgutil, platform, sys, tempfile, zipfile
from pathlib import Path
from types import SimpleNamespace as NS

FIXTURES = [
 ('V1', 'Standalone argument layer', 'C17: preserve reasoning with FOR/AGAINST arguments and contested state'),
 ('V2', 'Node-bound decision chain', 'C26: replace separate argument layer with node discussion and supervisor verdicts'),
]
NOTE = 'Hypothetical reviewer: clarify trade-off for the first version'
TASK = 'Hypothetical implementation task'

class VersionedLog:
    """Credible lightweight alternative: append-only typed events and explicit references.
    One topic, immutable version records, selected version, version-specific notes, task links.
    It does not implement a complete HTTP API or storage engine. Guards are executable.
    """
    def __init__(self): self.events=[]
    def view(self):
        v={}; notes=[]; selected=None; submitted=False; tasks=[]
        for e in self.events:
            k=e['event']
            if k=='version': v[e['id']]=[e['title'],e['rationale']]
            elif k=='submit': submitted=True
            elif k=='note': notes.append([e['id'],e['text']])
            elif k=='select': selected=e['id']
            elif k=='task': tasks.append([e['id'],e['text']])
        return v,notes,selected,submitted,tasks
    def add(self,id,title,rationale):
        v,_,selected,_,_=self.view()
        if selected or id in v: return False
        self.events.append(dict(event='version',id=id,title=title,rationale=rationale)); return True
    def submit(self): self.events.append(dict(event='submit'))
    def note(self,id,text):
        if id not in self.view()[0]: return False
        self.events.append(dict(event='note',id=id,text=text)); return True
    def select(self,id):
        v,_,selected,submitted,_=self.view()
        if not submitted or selected or id not in v: return False
        self.events.append(dict(event='select',id=id)); return True
    def task(self,text,id=None):
        _,_,selected,_,_=self.view()
        if selected is None or (id is not None and id!=selected): return False
        self.events.append(dict(event='task',id=selected,text=text)); return True

def run(source):
    from fastapi import HTTPException
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    import app.models
    for m in pkgutil.iter_modules(app.models.__path__): importlib.import_module('app.models.'+m.name)
    from app.database import Base
    from app.models.project import Project
    from app.models.decision import Decision
    from app.models.commitment import Commitment
    from app.routes.chains import create_chain,append_chain_node,submit_chain,teacher_action,add_chain_task,get_chain
    from app.routes.decisions import update_decision
    from app.schemas.chain import ChainCreate,ChainNodeCreate,TeacherAction
    from app.schemas.decision import DecisionUpdate
    from app.schemas.execution import ExecutionTaskCreate
    from app.services.graph import analyze_node_states,topological_order,find_cycle_with_edge
    def fresh(fn):
        eng=create_engine('sqlite://'); Base.metadata.create_all(eng)
        try:
            with sessionmaker(bind=eng)() as db:
                p=Project(name='Design probe fixture',description='Hypothetical engineering actions'); db.add(p); db.flush()
                _,t,r=FIXTURES[0]; v=Decision(project_id=p.id,title=t,rationale=r,status='CONFIRMED'); db.add(v); db.commit()
                c=create_chain(ChainCreate(project_id=p.id,decision_id=v.id),db=db)
                return fn(db,c.id,v.id)
        finally: eng.dispose()
    def call(fn):
        try: fn(); return True
        except HTTPException: return False
    # 1. Same information, same requirements, two distinct representations.
    def log_case():
        l=VersionedLog()
        for id,t,r in FIXTURES: assert l.add(id,t,r)
        before=l.task(TASK); l.submit(); assert l.note('V1',NOTE); assert l.select('V1')
        wrong=l.task(TASK,'V2'); ok=l.task(TASK); v,n,s,_,tasks=l.view()
        return dict(history=[[id,*v[id]] for id in v],feedback=n,selected=s,task_links=tasks,
                    denied_before_selection=not before,denied_wrong_version=not wrong,created=ok,events=l.events)
    def chain_case(db,c,v1):
        _,t,r=FIXTURES[1]; v2=append_chain_node(c,ChainNodeCreate(title=t,rationale=r),db=db).id; labels={v1:'V1',v2:'V2'}
        before=call(lambda:add_chain_task(c,ExecutionTaskCreate(owner='Student',description=TASK),db=db)); submit_chain(c,db=db)
        teacher_action(c,TeacherAction(note=NOTE,decision_id=v1),db=db)
        teacher_action(c,TeacherAction(status='APPROVED',decision_id=v1),db=db)
        wrong=call(lambda:add_chain_task(c,ExecutionTaskCreate(owner='Student',description=TASK,decision_id=v2),db=db))
        ok=call(lambda:add_chain_task(c,ExecutionTaskCreate(owner='Student',description=TASK),db=db))
        detail=get_chain(c,db=db); tasks=db.query(Commitment).all()
        return dict(history=[[labels[n.id],n.title,n.rationale] for n in detail.nodes],feedback=[[labels[n.decision_id],n.text] for n in detail.annotations],selected=next(labels[n.id] for n in detail.nodes if n.teacher_status=='APPROVED'),task_links=[[labels[t.decision_id],t.description] for t in tasks],denied_before_selection=not before,denied_wrong_version=not wrong,created=ok)
    expected=dict(history=[list(x) for x in FIXTURES],feedback=[['V1',NOTE]],selected='V1',task_links=[['V1',TASK]],denied_before_selection=True,denied_wrong_version=True,created=True)
    observations={'versioned_event_log':log_case(),'final_chain':fresh(chain_case)}
    trace={'expected':expected,'observations':observations,'checks':{k:{q:val.get(q)==e for q,e in expected.items()} for k,val in observations.items()}}
    # 2. Same live code, plus an experimental submitted-content manifest guard.
    # Stronger requirement under investigation: only previously submitted content
    # can receive a verdict. Keep editing possible, require explicit re-submission.
    def submission_case(case,guard):
        def scenario(db,c,v1):
            manifest={}
            def content(n): return [n.title,n.rationale,n.decided_by,n.status]
            def submit():
                submit_chain(c,db=db); manifest.clear(); manifest.update({n.id:content(n) for n in get_chain(c,db=db).nodes})
            def decide(id):
                if guard and (id not in manifest or content(db.get(Decision,id))!=manifest[id]): return False
                return call(lambda:teacher_action(c,TeacherAction(status='APPROVED',decision_id=id),db=db))
            submit(); target=v1
            if case in ('new_unsubmitted','new_resubmitted','older_unchanged'):
                v2=append_chain_node(c,ChainNodeCreate(title='Revised choice',rationale='Engineering test only'),db=db).id
                if case!='older_unchanged': target=v2
            if case in ('edited_unsubmitted','edited_resubmitted'):
                update_decision(v1,DecisionUpdate(rationale='Changed after submission'),db=db)
            if case in ('new_resubmitted','edited_resubmitted'): submit()
            if case=='note_on_draft':
                v2=append_chain_node(c,ChainNodeCreate(title='Draft for guidance',rationale='Engineering test only'),db=db).id
                note_ok=call(lambda:teacher_action(c,TeacherAction(note='Advisory note',decision_id=v2),db=db))
                return dict(note_accepted=note_ok,approved_count=sum(n.teacher_status=='APPROVED' for n in get_chain(c,db=db).nodes))
            approved=decide(target); task_ok=call(lambda:add_chain_task(c,ExecutionTaskCreate(owner='Student',description=TASK),db=db))
            detail=get_chain(c,db=db); n=db.get(Decision,target)
            return dict(approved=approved,task_created=task_ok,approved_count=sum(x.teacher_status=='APPROVED' for x in detail.nodes),target_matches_submission=target in manifest and content(n)==manifest[target])
        return fresh(scenario)
    cases=['new_unsubmitted','edited_unsubmitted','older_unchanged','new_resubmitted','edited_resubmitted','note_on_draft']
    submissions=[]
    for case in cases:
        expected2=({'note_accepted':True,'approved_count':0} if case=='note_on_draft' else {'approved':case not in ('new_unsubmitted','edited_unsubmitted'),'task_created':case not in ('new_unsubmitted','edited_unsubmitted'),'approved_count':0 if case in ('new_unsubmitted','edited_unsubmitted') else 1,'target_matches_submission':case not in ('new_unsubmitted','edited_unsubmitted')})
        current=submission_case(case,False); candidate=submission_case(case,True)
        submissions.append(dict(case=case,expected_under_stronger_requirement=expected2,live_chain=current,manifest_guard=candidate,live_matches=current==expected2,guard_matches=candidate==expected2))
    # 3. Compare the actual graph service with a total-order list and a strong
    # prerequisite checklist. All use the same IDs/statuses; a fixed order cannot
    # encode independent vs dependent work; a checklist can encode the same DAG.
    # Independent oracle enumerates all permutations for these tiny cases.
    graph_cases=[
        ('independent', {1:'OPEN',2:'OPEN',3:'OPEN'}, [], [1,2,3]),
        ('linear', {1:'OPEN',2:'OPEN',3:'OPEN'}, [(1,2),(2,3)], [1,2,3]),
        ('parallel_after_design', {1:'COMPLETED',2:'OPEN',3:'OPEN'}, [(1,2),(1,3)], [1,2,3]),
        ('delayed_branch', {1:'COMPLETED',2:'DELAYED',3:'OPEN',4:'OPEN'}, [(1,2),(1,3),(2,4)], [1,2,3,4]),
        ('join', {1:'COMPLETED',2:'OPEN',3:'COMPLETED',4:'OPEN'}, [(1,2),(2,4),(3,4)], [1,2,3,4]),
        ('cycle', {1:'OPEN',2:'OPEN',3:'OPEN'}, [(1,2),(2,3),(3,1)], [1,2,3]),
    ]
    graphs=[]
    for name,status,pairs,ranks in graph_cases:
        ids=list(status); valid_orders=[list(p) for p in itertools.permutations(ids) if all(p.index(a)<p.index(b) for a,b in pairs)]
        cyclic=not valid_orders
        edges=[NS(predecessor_commitment_id=a,successor_commitment_id=b,dependency_type='BLOCKS') for a,b in pairs]
        rows={i:NS(id=i,status=s) for i,s in status.items()}
        actual={str(x['commitment_id']):x['state'] for x in analyze_node_states(rows,edges)}
        # The fixture's cycle contains every node. No transitive delay claim.
        # Readiness semantics explicitly match direct-prerequisite rule.
        def state(i,pred):
            if status[i]=='COMPLETED': return 'DONE'
            if any(status[p] in {'DELAYED','BLOCKED'} for p in pred): return 'BLOCKED'
            if any(status[p]!='COMPLETED' for p in pred): return 'WAITING'
            return 'READY'
        checklist={str(i):'CYCLIC' if cyclic else state(i,[a for a,b in pairs if b==i]) for i in ids}
        rank_only={str(i):state(i,ranks[:ranks.index(i)]) for i in ids}
        order=topological_order(edges,ids)
        graphs.append(dict(case=name,status=status,edges=pairs,rank_order=ranks,oracle_valid_orders=valid_orders,checklist=checklist,rank_only=rank_only,actual_graph=actual,topological_order=order,graph_matches=actual==checklist and (not order if cyclic else order in valid_orders),rank_matches=rank_only==checklist,rank_false_waiting_or_blocked=[int(i) for i,s in checklist.items() if s=='READY' and rank_only[i] in ('WAITING','BLOCKED')]))
    cycle_probe={'edges':[[1,2],[2,3]],'proposed':[3,1], 'actual_cycle':find_cycle_with_edge([NS(predecessor_commitment_id=a,successor_commitment_id=b,dependency_type='BLOCKS') for a,b in [(1,2),(2,3)]],3,1)}
    return dict(trace=trace,submission=submissions,dependencies=graphs,cycle_probe=cycle_probe)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('archive',type=Path); ap.add_argument('--out',type=Path,default=Path('results.json')); args=ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        with zipfile.ZipFile(args.archive) as z:
            # Trusted project archive only. Refuse traversal.
            for n in z.namelist():
                if not (root/n).resolve().is_relative_to(root.resolve()): raise ValueError('Unsafe path')
            commit=z.comment.decode(); z.extractall(root)
        sys.path.insert(0,str(root/'backend'))
        data=run(root)
        import sqlalchemy,fastapi,pydantic
        data['manifest']={'commit':commit,'archive_sha256':hashlib.sha256(args.archive.read_bytes()).hexdigest(),'python':platform.python_version(),'sqlalchemy':sqlalchemy.__version__,'fastapi':fastapi.__version__,'pydantic':pydantic.__version__,'fixtures':'C17/C26 content paraphrases plus explicitly hypothetical engineering operations; no participant study or real meeting transcript','scope':'direct backend route calls with isolated in-memory SQLite; graph service calls; prototype alternatives; no source modifications or API/network'}
        args.out.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        print('TRACE', {k:sum(v.values()) for k,v in data['trace']['checks'].items()})
        print('SUBMISSION',sum(x['live_matches'] for x in data['submission']),sum(x['guard_matches'] for x in data['submission']))
        for x in data['submission']: print(x['case'],x['live_chain'],x['manifest_guard'])
        print('DEPENDENCIES',sum(x['rank_matches'] for x in data['dependencies']),sum(x['graph_matches'] for x in data['dependencies']))
        for x in data['dependencies']: print(x['case'],x['rank_only'],x['actual_graph'],x['rank_false_waiting_or_blocked'])
        print('CYCLE',data['cycle_probe'])
