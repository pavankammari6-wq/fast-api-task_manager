from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session
import models
import schemas


def get_tasks(db: Session, skip: int = 0, limit: int = 100) -> List[models.Task]:
    stmt = select(models.Task).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_task(db: Session, task_id: int) -> Optional[models.Task]:
    stmt = select(models.Task).where(models.Task.id == task_id)
    return db.scalars(stmt).first()


def create_task(db: Session, task: schemas.TaskCreate) -> models.Task:
    db_task = models.Task(**task.model_dump())
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task


def update_task(db: Session, task_id: int, task_update: schemas.TaskUpdate) -> Optional[models.Task]:
    db_task = get_task(db, task_id)
    if not db_task:
        return None
    for key, value in task_update.model_dump(exclude_unset=True).items():
        setattr(db_task, key, value)
    db.commit()
    db.refresh(db_task)
    return db_task


def delete_task(db: Session, task_id: int) -> bool:
    db_task = get_task(db, task_id)
    if not db_task:
        return False
    db.delete(db_task)
    db.commit()
    return True

