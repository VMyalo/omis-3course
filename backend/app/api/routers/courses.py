"""Courses, modules, lessons and enrolments."""

from fastapi import APIRouter, Depends, status

from app.api.deps import (
    course_member,
    get_current_user,
    get_facade,
    student_only,
    teacher_only,
)
from app.models import User
from app.schemas import (
    CourseCreate,
    CourseOut,
    CourseUpdate,
    EnrollmentOut,
    LessonCreate,
    LessonOut,
    LessonUpdate,
    ModuleCreate,
    ModuleOut,
    ModuleUpdate,
)
from app.services.facade import PlatformFacade

router = APIRouter(prefix="", tags=["courses"])


@router.post("/courses", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreate,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> CourseOut:
    return facade.create_course(user, payload)


@router.get("/courses", response_model=list[CourseOut])
def list_courses(
    _: User = Depends(get_current_user), facade: PlatformFacade = Depends(get_facade)
) -> list[CourseOut]:
    return facade.courses_all()


@router.get("/courses/me/enrolled", response_model=list[CourseOut])
def my_courses(
    user: User = Depends(course_member), facade: PlatformFacade = Depends(get_facade)
) -> list[CourseOut]:
    return facade.courses_enrolled(user)


@router.get("/courses/{course_id}", response_model=CourseOut)
def course(
    course_id: int,
    _: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> CourseOut:
    return facade.course_details(course_id)


@router.post("/courses/{course_id}/enroll", response_model=EnrollmentOut)
def enroll(
    course_id: int,
    user: User = Depends(student_only),
    facade: PlatformFacade = Depends(get_facade),
) -> EnrollmentOut:
    return facade.enroll(user, course_id)


@router.post("/courses/{course_id}/modules", response_model=ModuleOut)
def add_module(
    course_id: int,
    payload: ModuleCreate,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> ModuleOut:
    return facade.add_module(user, course_id, payload)


@router.post("/modules/{module_id}/lessons", response_model=LessonOut)
def add_lesson(
    module_id: int,
    payload: LessonCreate,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> LessonOut:
    return facade.add_lesson(user, module_id, payload)


@router.get("/courses/{course_id}/lessons", response_model=list[LessonOut])
def lessons(
    course_id: int,
    _: User = Depends(get_current_user),
    facade: PlatformFacade = Depends(get_facade),
) -> list[LessonOut]:
    return facade.lessons(course_id)


@router.patch("/courses/{course_id}", response_model=CourseOut)
def update_course(
    course_id: int,
    payload: CourseUpdate,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> CourseOut:
    return facade.update_course(user, course_id, payload)


@router.delete("/courses/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(
    course_id: int,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> None:
    facade.delete_course(user, course_id)


@router.patch("/modules/{module_id}", response_model=ModuleOut)
def update_module(
    module_id: int,
    payload: ModuleUpdate,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> ModuleOut:
    return facade.update_module(user, module_id, payload)


@router.delete("/modules/{module_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_module(
    module_id: int,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> None:
    facade.delete_module(user, module_id)


@router.patch("/lessons/{lesson_id}", response_model=LessonOut)
def update_lesson(
    lesson_id: int,
    payload: LessonUpdate,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> LessonOut:
    return facade.update_lesson(user, lesson_id, payload)


@router.delete("/lessons/{lesson_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lesson(
    lesson_id: int,
    user: User = Depends(teacher_only),
    facade: PlatformFacade = Depends(get_facade),
) -> None:
    facade.delete_lesson(user, lesson_id)
