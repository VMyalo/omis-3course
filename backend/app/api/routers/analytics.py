"""Analytics dashboards and report exports."""

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import get_facade, require_roles
from app.models import User
from app.schemas import ReportOut
from app.services.facade import PlatformFacade

router = APIRouter(prefix="/analytics", tags=["analytics"])
analyst_only = require_roles("teacher", "admin")


@router.get("/courses/{course_id}", response_model=ReportOut)
def course_report(
    course_id: int,
    period_days: int = Query(default=30, ge=1, le=365),
    _: User = Depends(analyst_only),
    facade: PlatformFacade = Depends(get_facade),
) -> ReportOut:
    return facade.course_report(course_id, period_days)


@router.get("/groups/{group}", response_model=ReportOut)
def group_report(
    group: str,
    period_days: int = Query(default=30, ge=1, le=365),
    _: User = Depends(analyst_only),
    facade: PlatformFacade = Depends(get_facade),
) -> ReportOut:
    return facade.group_report(group, period_days)


@router.get("/courses/{course_id}/export.csv")
def export_csv(
    course_id: int,
    period_days: int = Query(default=30, ge=1, le=365),
    _: User = Depends(analyst_only),
    facade: PlatformFacade = Depends(get_facade),
) -> Response:
    report = facade.course_report(course_id, period_days)
    return Response(
        content="\ufeff" + facade.analytics.export_csv(report),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="course_{course_id}.csv"'},
    )


@router.get("/courses/{course_id}/export.pdf")
def export_pdf(
    course_id: int,
    period_days: int = Query(default=30, ge=1, le=365),
    _: User = Depends(analyst_only),
    facade: PlatformFacade = Depends(get_facade),
) -> Response:
    report = facade.course_report(course_id, period_days)
    return Response(
        content=facade.analytics.export_pdf(report),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="course_{course_id}.pdf"'},
    )
