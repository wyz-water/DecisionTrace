"""DecisionTrace design-refinement PoC. No external services or user data.
Run: python run_design_poc.py path/to/DecisionTrace-main.zip --out results
Requires project backend dependencies (FastAPI, SQLAlchemy, Pydantic, etc.).
The input archive is not modified; variant B is an isolated minimal patch.
"""
import argparse, difflib, hashlib, json, os, platform, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

# Run in a subprocess whose working directory is one of the extracted backends.
def probe():
    import importlib, pkgutil
    from fastapi import HTTPException
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.database import Base
    import app.models
    for mod in pkgutil.iter_modules(app.models.__path__):
        importlib.import_module('app.models.'+mod.name)
    from app.models.project import Project
    from app.models.decision import Decision
    from app.models.commitment import Commitment
    from app.routes.chains import create_chain, append_chain_node, submit_chain, teacher_action, add_chain_task, get_chain
    from app.routes.decisions import update_decision
    from app.schemas.chain import ChainCreate, ChainNodeCreate, TeacherAction
    from app.schemas.decision import DecisionUpdate
    from app.schemas.execution import ExecutionTaskCreate

    def setup(db):
        p=Project(name='Isolated engineering fixture',description='No real meeting data')
        db.add(p); db.flush()
        v1=Decision(project_id=p.id,title='V1',rationale='Reason 1',status='CONFIRMED')
        db.add(v1); db.commit()
        c=create_chain(ChainCreate(project_id=p.id,decision_id=v1.id),db=db)
        return c.id,v1.id
    def prepare(db,c,v1):
        submit_chain(c,db=db)
        v2=append_chain_node(c,ChainNodeCreate(title='V2',rationale='Reason 2'),db=db).id
        submit_chain(c,db=db)
        teacher_action(c,TeacherAction(status='APPROVED',decision_id=v1),db=db)
        return v2
    def reject(fn):
        try: fn(); return 'ACCEPTED'
        except HTTPException as e: return f'HTTP {e.status_code}'
    def state(db,c):
        detail=get_chain(c,db=db)
        return [f'{n.title}:{n.teacher_status}' for n in detail.nodes]
    def draft(db,c,v1):
        response=reject(lambda: teacher_action(c,TeacherAction(status='APPROVED',decision_id=v1),db=db))
        return {'response':response,'states':state(db,c)}
    def before(db,c,v1):
        submit_chain(c,db=db)
        response=reject(lambda: add_chain_task(c,ExecutionTaskCreate(owner='A',description='work',decision_id=v1),db=db))
        return {'response':response,'tasks':db.query(Commitment).count()}
    def select(db,c,v1):
        prepare(db,c,v1)
        return {'states':state(db,c)}
    def implicit(db,c,v1):
        prepare(db,c,v1)
        response=reject(lambda: add_chain_task(c,ExecutionTaskCreate(owner='A',description='work'),db=db))
        row=db.query(Commitment).first()
        return {'response':response,'bound_to_v1':bool(row and row.decision_id==v1)}
    def explicit(db,c,v1):
        prepare(db,c,v1)
        response=reject(lambda: add_chain_task(c,ExecutionTaskCreate(owner='A',description='work',decision_id=v1),db=db))
        row=db.query(Commitment).first()
        return {'response':response,'bound_to_v1':bool(row and row.decision_id==v1)}
    def wrong(db,c,v1):
        v2=prepare(db,c,v1)
        response=reject(lambda: add_chain_task(c,ExecutionTaskCreate(owner='A',description='work',decision_id=v2),db=db))
        return {'response':response,'tasks':db.query(Commitment).count()}
    def edit(db,c,v1):
        prepare(db,c,v1)
        response=reject(lambda: update_decision(v1,DecisionUpdate(title='Changed after approval',rationale='New reason'),db=db))
        db.expire_all(); row=db.get(Decision,v1)
        return {'response':response,'unchanged':row.title=='V1' and row.rationale=='Reason 1','status':row.teacher_status}
    def append(db,c,v1):
        prepare(db,c,v1)
        response=reject(lambda: append_chain_node(c,ChainNodeCreate(title='V3',rationale='Reason 3'),db=db))
        return {'response':response,'nodes':len(get_chain(c,db=db).nodes)}
    def note(db,c,v1):
        prepare(db,c,v1)
        response=reject(lambda: teacher_action(c,TeacherAction(note='Follow-up guidance',decision_id=v1),db=db))
        d=get_chain(c,db=db)
        return {'response':response,'note_on_v1':any(a.decision_id==v1 for a in d.annotations),'states':state(db,c)}
    cases=[
      ('P1',draft,{'response':'HTTP 400','states':['V1:None']}),
      ('P2',before,{'response':'HTTP 400','tasks':0}),
      ('P3',select,{'states':['V1:APPROVED','V2:REJECTED']}),
      ('P4',implicit,{'response':'ACCEPTED','bound_to_v1':True}),
      ('P5',explicit,{'response':'ACCEPTED','bound_to_v1':True}),
      ('P6',wrong,{'response':'HTTP 400','tasks':0}),
      ('P7',edit,{'response':'HTTP 400','unchanged':True,'status':'APPROVED'}),
      ('P8',append,{'response':'HTTP 400','nodes':2}),
      ('P9',note,{'response':'ACCEPTED','note_on_v1':True,'states':['V1:APPROVED','V2:REJECTED']})]
    result=[]
    for id,fn,expected in cases:
        engine=create_engine('sqlite://')
        Base.metadata.create_all(engine)
        with sessionmaker(bind=engine)() as db:
            try:
                c,v1=setup(db)
                actual=fn(db,c,v1)
            except Exception as e:
                actual={'exception':type(e).__name__, 'detail':str(e)}
        engine.dispose()
        result.append({'id':id,'case':fn.__name__,'expected':expected,'actual':actual,'pass':actual==expected})
    print(json.dumps(result,ensure_ascii=False,indent=2))

def patch(backend):
    changes=[]
    def apply(rel,replacements):
        path=backend/rel
        orig=path.read_text(encoding='utf-8')
        text=orig
        for a,b in replacements:
            if text.count(a)!=1: raise RuntimeError(f'Expected one matching source fragment in {rel}')
            text=text.replace(a,b,1)
        path.write_text(text,encoding='utf-8')
        changes.extend(difflib.unified_diff(orig.splitlines(True),text.splitlines(True),fromfile='a/backend/'+rel,tofile='b/backend/'+rel))
    apply('app/routes/chains.py',[(
        '    if status is not None:\n        if status not in TEACHER_STATUSES:',
        '    if status is not None:\n        if chain.submitted_at is None:\n            raise HTTPException(status_code=400, detail="Submit the chain before a verdict")\n        if status not in TEACHER_STATUSES:'),(
        '''        latest_node = (
            db.query(Decision)
            .filter(Decision.chain_id == chain.id)
            .order_by(Decision.created_at.desc(), Decision.id.desc())
            .first()
        )
        decision_id = latest_node.id if latest_node else None''',
        '''        approved = db.query(Decision).filter(
            Decision.chain_id == chain.id,
            Decision.teacher_status == "APPROVED",
        ).all()
        if len(approved) != 1:
            raise HTTPException(status_code=400, detail="Exactly one approved decision is required")
        decision_id = approved[0].id''')])
    apply('app/routes/decisions.py',[(
        '    old_title = decision.title\n    old_rationale = decision.rationale',
        '''    if decision.chain_id is not None and db.query(Decision).filter(
        Decision.chain_id == decision.chain_id,
        Decision.teacher_status == "APPROVED",
    ).first() is not None:
        raise HTTPException(status_code=400, detail="Approved chain is locked")

    old_title = decision.title
    old_rationale = decision.rationale''')])
    return ''.join(changes)

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('archive',type=Path); parser.add_argument('--out',type=Path,default=Path('results')); args=parser.parse_args()
    out=args.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='dt_poc_') as temp:
        tmp=Path(temp)
        with zipfile.ZipFile(args.archive) as z:
            for member in z.infolist():
                p=Path(member.filename)
                if p.is_absolute() or '..' in p.parts: raise ValueError('Unsafe zip member')
            z.extractall(tmp/'baseline')
        backend=next((tmp/'baseline').glob('*/backend'))
        candidate=tmp/'candidate'/'backend'; shutil.copytree(backend,candidate)
        (out/'experimental_refinement.patch').write_text(patch(candidate),encoding='utf-8')
        report={'source_archive':args.archive.name,'source_sha256':hashlib.sha256(args.archive.read_bytes()).hexdigest(),'python':platform.python_version(),'platform':platform.platform(),'scope':'Direct route functions + in-memory SQLite. No live HTTP/authentication/concurrency/UI tests. B is a temporary experimental patch, not a repository change. V1/V2 are engineering fixtures.','variants':{}}
        for key,root in [('A_part_II_archive',backend),('B_experimental_refinement',candidate)]:
            env=dict(os.environ,PYTHONPATH=str(root),PYTHONDONTWRITEBYTECODE='1')
            run=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--probe'],cwd=root,env=env,text=True,capture_output=True,check=True)
            cases=json.loads(run.stdout)
            reg=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-q'],cwd=root,env=env,text=True,capture_output=True)
            log=reg.stdout+reg.stderr
            (out/(key+'_regression.txt')).write_text(log,encoding='utf-8')
            report['variants'][key]={'cases':cases,'passed':sum(c['pass'] for c in cases),'total':len(cases),'regression_exit_code':reg.returncode,'regression_log':log.strip()}
        (out/'design_poc_results.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
        for k,v in report['variants'].items():
            print(k, f"{v['passed']}/{v['total']}",v['regression_log'])
            for c in v['cases']: print(c['id'],c['pass'],c['actual'])
if __name__=='__main__':
    if '--probe' in sys.argv: probe()
    else: main()
