"""Assignments, submissions and grading."""

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_facade, student_only, teacher_only
from app.models import User
from app.schemas import (
    AssignmentCreate,
    AssignmentOut,
    CountOut,
    GradeIn,
    SubmissionIn,
    SubmissionOut,
)
from app.services.facade import PlatformFacade

router = APIRouter(prefix="", tags=["assignments"])


@router.post(
    "/courses/{course_id}/assignments",
    response_model=AssignmentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_assignment(
    course_id: int,
    payload: AssignmentCreate,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> AssignmentOut:
    return facade.create_assignment(user, course_id, payload)


@router.get("/courses/{course_id}/assignments", response_model=list[AssignmentOut])
def assignments(
    course_id: int,
    _: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> list[AssignmentOut]:
    return facade.course_assignments(course_id)


@router.post("/assignments/notify-overdue", response_model=CountOut)
def notify_overdue(
    user: User = Depends(teacher_only), facade: PlatformFacade = Depends(get_facade)
) -> CountOut:
    return facade.notify_overdue(user)


@router.get("/assignments/mine", response_model=list[SubmissionOut])
def my_submissions(
    user: User = Depends(student_only), facade: PlatformFacade = Depends(get_facade)
) -> list[SubmissionOut]:
    return facade.my_submissions(user)


@router.post("/assignments/{assignment_id}/submit", response_model=SubmissionOut)
def submit(
    assignment_id: int,
    payload: SubmissionIn,
    user: User = Depends(student_only),
    facade: PlatformFacade = Depends(get_facade),
) -> SubmissionOut:
    return facade.submit_assignment(user, assignment_id, payload)


@router.get("/assignments/{assignment_id}/submissions", response_model=list[SubmissionOut])
def submissions(
    assignment_id: int,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> list[SubmissionOut]:
    course_id = facade.assignments.require_assignment(assignment_id).course_id
    return facade.submissions(user, course_id)


@router.post("/submissions/{submission_id}/grade", response_model=SubmissionOut)
def grade(
    submission_id: int,
    payload: GradeIn,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> SubmissionOut:
    return facade.grade_submission(user, submission_id, payload)
