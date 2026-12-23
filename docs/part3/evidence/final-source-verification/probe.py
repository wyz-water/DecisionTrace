import json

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


if __name__ == "__main__":
    probe()
