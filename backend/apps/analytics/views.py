from django.core.exceptions import PermissionDenied
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.exports import export_analytics_response
from apps.analytics.filters import AnalyticsFilterError, get_analytics_scope, parse_analytics_filters
from apps.analytics.services_overview import get_analytics_meta, get_overview_data, get_workforce_data
from apps.analytics.services_payroll_talent import (
    get_payroll_data,
    get_performance_data,
    get_recruitment_data,
)
from apps.analytics.services_time_leave import get_attendance_data, get_leave_data
from apps.audit.services import AuditService
from common.permissions import HasSubscriptionModule


def _analytics_response(report_name: str, flt, data: dict, scope) -> Response:
    return Response(
        {
            "success": True,
            "report": report_name,
            "filters": flt.to_dict(),
            "data": data,
            "metadata": {
                "generated_at": timezone.now().isoformat(),
                "timezone": flt.timezone_name,
                "scope": scope.level,
                "has_data": bool(data.get("available", True)),
            },
        }
    )


class BaseAnalyticsView(APIView):
    permission_classes = [HasSubscriptionModule]
    required_module = "REPORTS"

    def _prepare(self, request):
        flt = parse_analytics_filters(request, request.tenant)
        scope = get_analytics_scope(request.user, request.tenant)
        return flt, scope

    def _page_params(self, request):
        try:
            page = max(1, int(request.query_params.get("page", 1)))
        except (TypeError, ValueError):
            page = 1
        try:
            page_size = min(100, max(5, int(request.query_params.get("page_size", 15))))
        except (TypeError, ValueError):
            page_size = 15
        return page, page_size


class AnalyticsMetaView(BaseAnalyticsView):
    def get(self, request):
        scope = get_analytics_scope(request.user, request.tenant)
        return Response({"success": True, "data": get_analytics_meta(request.tenant, request.user, scope)})


class AnalyticsOverviewView(BaseAnalyticsView):
    def get(self, request):
        try:
            flt, scope = self._prepare(request)
        except AnalyticsFilterError as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_400_BAD_REQUEST)
        data = get_overview_data(request.tenant, request.user, flt, scope)
        return _analytics_response("overview", flt, data, scope)


class AnalyticsWorkforceView(BaseAnalyticsView):
    def get(self, request):
        try:
            flt, scope = self._prepare(request)
        except AnalyticsFilterError as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_400_BAD_REQUEST)
        data = get_workforce_data(request.tenant, request.user, flt, scope)
        return _analytics_response("workforce", flt, data, scope)


class AnalyticsAttendanceView(BaseAnalyticsView):
    def get(self, request):
        try:
            flt, scope = self._prepare(request)
        except AnalyticsFilterError as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_400_BAD_REQUEST)
        page, page_size = self._page_params(request)
        data = get_attendance_data(request.tenant, request.user, flt, scope, page=page, page_size=page_size)
        return _analytics_response("attendance", flt, data, scope)


class AnalyticsLeaveView(BaseAnalyticsView):
    def get(self, request):
        try:
            flt, scope = self._prepare(request)
        except AnalyticsFilterError as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_400_BAD_REQUEST)
        page, page_size = self._page_params(request)
        data = get_leave_data(request.tenant, request.user, flt, scope, page=page, page_size=page_size)
        return _analytics_response("leave", flt, data, scope)


class AnalyticsPayrollView(BaseAnalyticsView):
    def get(self, request):
        try:
            flt, scope = self._prepare(request)
            data = get_payroll_data(request.tenant, request.user, flt, scope)
        except AnalyticsFilterError as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_403_FORBIDDEN)
        return _analytics_response("payroll", flt, data, scope)


class AnalyticsRecruitmentView(BaseAnalyticsView):
    def get(self, request):
        try:
            flt, scope = self._prepare(request)
            data = get_recruitment_data(request.tenant, request.user, flt, scope)
        except AnalyticsFilterError as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_403_FORBIDDEN)
        return _analytics_response("recruitment", flt, data, scope)


class AnalyticsPerformanceView(BaseAnalyticsView):
    def get(self, request):
        try:
            flt, scope = self._prepare(request)
        except AnalyticsFilterError as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_400_BAD_REQUEST)
        data = get_performance_data(request.tenant, request.user, flt, scope)
        return _analytics_response("performance", flt, data, scope)


class AnalyticsExportView(BaseAnalyticsView):
    ALLOWED_SECTIONS = {"overview", "workforce", "attendance", "leave", "payroll", "recruitment", "performance"}
    ALLOWED_FORMATS = {"csv", "xlsx", "pdf"}

    def get(self, request):
        section = (request.query_params.get("section") or "overview").strip().lower()
        fmt = (request.query_params.get("file_format") or request.query_params.get("export_format") or "csv").strip().lower()
        if section not in self.ALLOWED_SECTIONS:
            return Response({"success": False, "error": {"message": f"Invalid export section '{section}'."}}, status=400)
        if fmt not in self.ALLOWED_FORMATS:
            return Response({"success": False, "error": {"message": f"Unsupported format '{fmt}'. Use csv, xlsx, or pdf."}}, status=400)

        try:
            flt, scope = self._prepare(request)
            resp = export_analytics_response(request.tenant, request.user, flt, scope, section, fmt)
        except AnalyticsFilterError as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_400_BAD_REQUEST)
        except PermissionDenied as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=status.HTTP_403_FORBIDDEN)

        AuditService.log(
            action="ANALYTICS_EXPORTED",
            module="Analytics",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=f"{section}.{fmt}",
            success=True,
            details=flt.to_dict(),
        )
        return resp
