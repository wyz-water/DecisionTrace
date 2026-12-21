from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import column, inspect, select, table
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.models.candidate import Candidate
from app.models.chain import Chain
from app.models.chain_annotation import ChainAnnotation
from app.models.chain_comment import ChainComment
from app.models.commitment import Commitment
from app.models.commitment_history import CommitmentHistory
from app.models.decision import Decision
from app.models.decision_history import DecisionHistory
from app.models.dependency import Dependency
from app.models.discussion import Discussion
from app.schemas.project import ProjectCreate, ProjectResponse


router = APIRouter(
    prefix="/projects",
    tags=["Projects"]
)


@router.post(
    "",
    response_model=ProjectResponse
)
def create_project(
    project: ProjectCreate,
    db: Session = Depends(get_db)
):
    new_project = Project(
        name=project.name,
        description=project.description
    )

    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    return new_project


@router.get(
    "",
    response_model=list[ProjectResponse]
)
def get_projects(
    db: Session = Depends(get_db)
):
    return db.query(Project).all()


@router.delete("/{project_id}", response_model=ProjectResponse)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(404, "Project not found")

    # Older databases may contain history no longer managed by this prototype.
    # Do not silently discard it or leave it attached to a reusable project ID.
    existing = inspect(db.connection()).get_table_names()
    for name in ("snapshots", "arguments", "decision_dependencies"):
        if name not in existing:
            continue
        legacy = table(name, column("project_id"))
        records = select(legacy.c.project_id).where(legacy.c.project_id == project_id)
        if db.scalar(records.limit(1)) is not None:
            raise HTTPException(409, "Project still has legacy records")

    # Delete children before their parents in one transaction. The history
    # tables and comments have no project_id, so scope them via their parent.
    chains = select(Chain.id).where(Chain.project_id == project_id)
    decisions = select(Decision.id).where(Decision.project_id == project_id)
    tasks = select(Commitment.id).where(Commitment.project_id == project_id)
    for model, parent, ids in (
        (ChainAnnotation, ChainAnnotation.chain_id, chains),
        (ChainComment, ChainComment.chain_id, chains),
        (DecisionHistory, DecisionHistory.decision_id, decisions),
        (CommitmentHistory, CommitmentHistory.commitment_id, tasks),
    ):
        db.query(model).filter(parent.in_(ids)).delete(synchronize_session=False)

    for model in (Dependency, Commitment, Decision, Chain, Candidate, Discussion):
        db.query(model).filter(model.project_id == project_id).delete(
            synchronize_session=False
        )

    db.delete(project)
    db.commit()
    return project
