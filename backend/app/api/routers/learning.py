"""Tests and interactive lesson completion."""

from fastapi import APIRouter, Depends, status

from app.api.deps import get_current_user, get_facade, student_only, teacher_only
from app.models import User
from app.schemas import (
    LessonCompleteIn,
    LessonResult,
    TestCreate,
    TestOut,
    TestResult,
    TestSubmitIn,
)
from app.services.facade import PlatformFacade

router = APIRouter(prefix="", tags=["learning"])


@router.post("/lessons/{lesson_id}/complete", response_model=LessonResult)
def complete_lesson(
    lesson_id: int,
    payload: LessonCompleteIn,
    user: User = Depends(student_only),
    facade: PlatformFacade = Depends(get_facade),
) -> LessonResult:
    return facade.complete_lesson(user, lesson_id, payload)


@router.post(
    "/courses/{course_id}/tests", response_model=TestOut, status_code=status.HTTP_201_CREATED
)
def create_test(
    course_id: int,
    payload: TestCreate,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> TestOut:
    return facade.create_test(user, course_id, payload)


@router.get("/courses/{course_id}/tests", response_model=list[TestOut])
def tests(
    course_id: int,
    _: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> list[TestOut]:
    return facade.tests(course_id)


@router.get("/tests/{test_id}", response_model=TestOut)
def test(
    test_id: int,
    user: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> TestOut:
    return facade.test(test_id, include_answers=user.role in {"teacher", "admin"})


@router.post("/tests/{test_id}/submit", response_model=TestResult)
def submit_test(
    test_id: int,
    payload: TestSubmitIn,
    user: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> TestResult:
    return facade.submit_test(user, test_id, payload.answers)


@router.delete("/tests/{test_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_test(
    test_id: int,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> None:
    facade.delete_test(user, test_id)
