from decimal import Decimal
import uuid
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import parsers, permissions as drf_permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import TenantMembership
from apps.audit.services import AuditService, get_client_ip
from apps.employees.models import Department, Designation, Employee
from apps.employees.services import EmployeeService
from apps.notifications.services import NotificationService
from apps.operations.models import (
    AppraisalCycle,
    CandidateApplication,
    CandidateOffer,
    CandidateStageHistory,
    EmployeeGoal,
    ExpenseClaim,
    JobPosting,
    PerformanceReview,
    SupportTicket,
    Workflow,
    WorkflowApproval,
    WorkflowStep,
)
from apps.operations.serializers import (
    AppraisalCycleSerializer,
    CandidateApplicationSerializer,
    CandidateOfferSerializer,
    EmployeeGoalSerializer,
    ExpenseClaimSerializer,
    JobPostingSerializer,
    PerformanceReviewSerializer,
    SupportTicketSerializer,
    WorkflowApprovalSerializer,
    WorkflowSerializer,
)
from apps.payroll.models import EmployeeCompensation, PayrollRun, RoleCompensationTemplate
from apps.payroll.views import RoleCompensationTemplateViewSet
from apps.permissions.services import user_has_permission
from common.permissions import HasSubscriptionModule, HasTenantPermission, IsSuperAdmin, IsTenantUser
from common.referential_integrity import ProtectedDeleteMixin
from common.tenant_context import platform_unscoped_context, tenant_context


class RecruitmentRoleCompensationViewSet(RoleCompensationTemplateViewSet):
    """Recruitment-scoped mirror so recruiters can read/manage role bands when RECRUITMENT is enabled."""

    required_module = "RECRUITMENT"


class JobPostingViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = JobPostingSerializer
    permission_classes = [HasTenantPermission]
    required_module = "RECRUITMENT"
    protected_relations = [("candidates", "candidate application(s)")]
    required_permission = "manage_recruitment"
    filterset_fields = ["status", "department"]
    search_fields = ["title", "code", "location"]

    def get_queryset(self):
        return JobPosting.objects.filter(tenant=self.request.tenant).select_related("department", "designation")

    @transaction.atomic
    def perform_create(self, serializer):
        raw_code = (serializer.validated_data.get("code") or "").strip().upper()
        if raw_code:
            job = serializer.save(tenant=self.request.tenant, posted_by=self.request.user, code=raw_code)
        else:
            job = serializer.save(
                tenant=self.request.tenant,
                posted_by=self.request.user,
                code=f"__TMP_{uuid.uuid4().hex[:12]}",
            )
            num = 10000 + job.id
            candidate_code = f"JO_{num}"
            while JobPosting.objects.filter(tenant=self.request.tenant, code=candidate_code).exclude(pk=job.pk).exists():
                num += 1
                candidate_code = f"JO_{num}"
            job.code = candidate_code
            job.save(update_fields=["code", "updated_at"])

        AuditService.log(
            action="JOB_POSTING_CREATED",
            module="Recruitment",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=job.code,
            success=True,
        )


def _record_candidate_stage(
    cand: CandidateApplication,
    to_stage: str,
    from_stage: str = "",
    user=None,
    notes: str = "",
    changed_at=None,
):
    CandidateStageHistory.objects.create(
        tenant=cand.tenant,
        candidate=cand,
        from_stage=from_stage or "",
        to_stage=to_stage,
        changed_by=user if (user and getattr(user, "is_authenticated", False)) else None,
        notes=(notes or "")[:1000],
        changed_at=changed_at or timezone.now(),
    )
    if hasattr(cand, "_prefetched_objects_cache"):
        cand._prefetched_objects_cache.pop("stage_history", None)


class CandidateApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = CandidateApplicationSerializer
    permission_classes = [HasTenantPermission]
    required_module = "RECRUITMENT"
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    required_permission = "manage_recruitment"
    filterset_fields = ["job_posting", "stage"]
    search_fields = ["full_name", "email"]

    def get_queryset(self):
        return CandidateApplication.objects.filter(tenant=self.request.tenant).select_related(
            "job_posting", "job_posting__department", "job_posting__designation", "converted_employee"
        ).prefetch_related("offers", "stage_history", "stage_history__changed_by")

    def perform_create(self, serializer):
        cand = serializer.save(tenant=self.request.tenant)
        _record_candidate_stage(
            cand,
            to_stage=cand.stage,
            from_stage="",
            user=self.request.user,
            notes="Application submitted",
            changed_at=cand.created_at,
        )

    def perform_update(self, serializer):
        prev_stage = serializer.instance.stage
        cand = serializer.save()
        if cand.stage != prev_stage:
            _record_candidate_stage(
                cand,
                to_stage=cand.stage,
                from_stage=prev_stage,
                user=self.request.user,
                notes=cand.notes or "",
            )

    @action(detail=True, methods=["post"], url_path="move-stage")
    def move_stage(self, request, pk=None):
        cand = self.get_object()
        new_stage = request.data.get("stage")
        if new_stage not in dict(CandidateApplication.Stage.choices):
            return Response({"success": False, "error": {"message": "Invalid candidate stage."}}, status=400)
        prev_stage = cand.stage
        cand.stage = new_stage
        if "notes" in request.data:
            cand.notes = request.data["notes"]
        if "rating" in request.data:
            cand.rating = request.data["rating"]
        cand.save()
        if new_stage != prev_stage or request.data.get("notes"):
            _record_candidate_stage(
                cand,
                to_stage=new_stage,
                from_stage=prev_stage,
                user=request.user,
                notes=request.data.get("notes") or "",
            )
        if new_stage == CandidateApplication.Stage.OFFER_WITHDRAWN:
            cand.offers.filter(status=CandidateOffer.Status.RELEASED).update(status=CandidateOffer.Status.WITHDRAWN)
        elif new_stage == CandidateApplication.Stage.OFFER_REJECTED:
            cand.offers.filter(status=CandidateOffer.Status.RELEASED).update(status=CandidateOffer.Status.DECLINED)
        AuditService.log(
            action="CANDIDATE_STAGE_UPDATED",
            module="Recruitment",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=str(cand.id),
            success=True,
            details={"stage": new_stage},
        )
        return Response({"success": True, "data": CandidateApplicationSerializer(cand).data})

    @action(detail=True, methods=["post"], url_path="schedule-interview")
    def schedule_interview(self, request, pk=None):
        cand = self.get_object()
        interview_date = request.data.get("interview_date")
        if not interview_date:
            return Response({"success": False, "error": {"message": "interview_date is required."}}, status=400)

        panel_names = []
        raw_ids = request.data.get("interview_panel_ids")
        if isinstance(raw_ids, list) and raw_ids:
            try:
                clean_ids = [int(x) for x in raw_ids]
            except (TypeError, ValueError):
                return Response(
                    {"success": False, "error": {"message": "Invalid employee ID in interview_panel_ids."}},
                    status=400,
                )
            emps = list(Employee.objects.filter(tenant=request.tenant, pk__in=clean_ids))
            if len(emps) != len(set(clean_ids)):
                return Response(
                    {"success": False, "error": {"message": "One or more selected panelists were not found in this company."}},
                    status=400,
                )
            emp_by_id = {e.id: e for e in emps}
            for eid in clean_ids:
                e = emp_by_id.get(eid)
                if e:
                    label = f"{e.full_name} ({e.employee_code})"
                    if label not in panel_names:
                        panel_names.append(label)

        free_panel = (request.data.get("interview_panel") or "").strip()
        if panel_names:
            cand.interview_panel = ", ".join(panel_names)
        elif free_panel:
            cand.interview_panel = free_panel
        else:
            cand.interview_panel = cand.interview_panel or ""

        cand.interview_date = interview_date
        cand.interview_mode = request.data.get("interview_mode", cand.interview_mode or "Video")
        if "interview_feedback" in request.data:
            cand.interview_feedback = request.data["interview_feedback"]
        prev_stage = cand.stage
        if cand.stage in (CandidateApplication.Stage.APPLIED, CandidateApplication.Stage.SCREENING):
            cand.stage = CandidateApplication.Stage.INTERVIEW
        cand.save()
        _record_candidate_stage(
            cand,
            to_stage=cand.stage,
            from_stage=prev_stage,
            user=request.user,
            notes=f"{cand.interview_mode} interview scheduled for {cand.interview_date}"
            + (f" · Panel: {cand.interview_panel}" if cand.interview_panel else ""),
        )
        AuditService.log(
            action="CANDIDATE_INTERVIEW_SCHEDULED",
            module="Recruitment",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=str(cand.id),
            success=True,
        )
        return Response({"success": True, "data": CandidateApplicationSerializer(cand).data})

    @action(detail=True, methods=["post"], url_path="release-offer")
    def release_offer(self, request, pk=None):
        cand = self.get_object()
        if cand.converted_employee_id:
            return Response(
                {"success": False, "error": {"message": "Candidate has already been converted to an employee."}},
                status=400,
            )

        data = request.data
        desig_id = data.get("offered_designation") or cand.job_posting.designation_id
        dept_id = data.get("department") or cand.job_posting.department_id
        tpl_id = data.get("role_template")

        desig = None
        if desig_id:
            desig = Designation.objects.filter(tenant=request.tenant, pk=desig_id).first()
            if not desig:
                return Response(
                    {"success": False, "error": {"message": "Selected designation was not found in this company."}},
                    status=403,
                )

        dept = None
        if dept_id:
            dept = Department.objects.filter(tenant=request.tenant, pk=dept_id).first()
            if not dept:
                return Response(
                    {"success": False, "error": {"message": "Selected department was not found in this company."}},
                    status=403,
                )

        role_tpl = None
        if tpl_id:
            role_tpl = RoleCompensationTemplate.objects.filter(tenant=request.tenant, pk=tpl_id).first()
            if not role_tpl:
                return Response(
                    {"success": False, "error": {"message": "Role compensation template was not found in this company."}},
                    status=403,
                )

        joining_date = data.get("proposed_joining_date")
        valid_until = data.get("offer_valid_until")
        if not joining_date or not valid_until:
            return Response(
                {"success": False, "error": {"message": "proposed_joining_date and offer_valid_until are required."}},
                status=400,
            )

        def _dec(field_name, default="0.00"):
            raw = data.get(field_name, default)
            if raw in (None, ""):
                raw = default
            try:
                val = Decimal(str(raw))
            except Exception:
                raise ValueError(f"Invalid numeric value for {field_name}.")
            if val < Decimal("0.00"):
                raise ValueError(f"{field_name} cannot be negative.")
            return val.quantize(Decimal("0.01"))

        try:
            ctc_annual = _dec("ctc_annual")
            basic_monthly = _dec("basic_monthly")
            hra_monthly = _dec("hra_monthly")
            conveyance_monthly = _dec("conveyance_monthly")
            special_allowance_monthly = _dec("special_allowance_monthly")
            other_allowances_monthly = _dec("other_allowances_monthly")
            variable_pay_annual = _dec("variable_pay_annual")
            joining_bonus = _dec("joining_bonus")
        except ValueError as exc:
            return Response({"success": False, "error": {"message": str(exc)}}, status=400)

        if ctc_annual <= Decimal("0.00"):
            return Response(
                {"success": False, "error": {"message": "ctc_annual must be greater than zero."}},
                status=400,
            )

        role_title = (
            (data.get("offered_role_title") or "").strip()
            or (desig.title if desig else "")
            or cand.job_posting.title
        )

        with transaction.atomic():
            CandidateOffer.objects.filter(
                tenant=request.tenant, candidate=cand, status=CandidateOffer.Status.RELEASED
            ).update(status=CandidateOffer.Status.SUPERSEDED)

            offer = CandidateOffer.objects.create(
                tenant=request.tenant,
                candidate=cand,
                offer_number=f"__TMP_{uuid.uuid4().hex[:12]}",
                role_template=role_tpl,
                offered_designation=desig,
                department=dept,
                offered_role_title=role_title,
                work_location=(data.get("work_location") or cand.job_posting.location or "").strip(),
                employment_type=(data.get("employment_type") or cand.job_posting.employment_type or "Full-Time").strip(),
                proposed_joining_date=joining_date,
                offer_valid_until=valid_until,
                probation_months=int(data.get("probation_months") or 6),
                notice_period_days=int(data.get("notice_period_days") or 30),
                ctc_annual=ctc_annual,
                basic_monthly=basic_monthly,
                hra_monthly=hra_monthly,
                conveyance_monthly=conveyance_monthly,
                special_allowance_monthly=special_allowance_monthly,
                other_allowances_monthly=other_allowances_monthly,
                variable_pay_annual=variable_pay_annual,
                joining_bonus=joining_bonus,
                tax_regime=data.get("tax_regime") or "New",
                work_state=(data.get("work_state") or "Maharashtra").strip(),
                pf_applicable=bool(data.get("pf_applicable", True)),
                esi_applicable=bool(data.get("esi_applicable", False)),
                pt_applicable=bool(data.get("pt_applicable", True)),
                lwf_applicable=bool(data.get("lwf_applicable", True)),
                compensation_notes=(data.get("compensation_notes") or "").strip(),
                terms_and_conditions=(data.get("terms_and_conditions") or "").strip(),
                status=CandidateOffer.Status.RELEASED,
                released_by=request.user,
                released_at=timezone.now(),
            )
            num = 10000 + offer.id
            offer_num = f"OFR_{num}"
            while CandidateOffer.objects.filter(tenant=request.tenant, offer_number=offer_num).exclude(pk=offer.pk).exists():
                num += 1
                offer_num = f"OFR_{num}"
            offer.offer_number = offer_num
            offer.save(update_fields=["offer_number", "updated_at"])

            prev_stage = cand.stage
            cand.stage = CandidateApplication.Stage.OFFERED
            cand.save(update_fields=["stage", "updated_at"])
            _record_candidate_stage(
                cand,
                to_stage=cand.stage,
                from_stage=prev_stage,
                user=request.user,
                notes=f"Offer {offer.offer_number} released (CTC ₹{ctc_annual})",
            )

        accept_url = NotificationService.send_candidate_offer(
            offer=offer,
            candidate=cand,
            company_name=request.tenant.company_name,
        )
        AuditService.log(
            action="OFFER_RELEASED",
            module="Recruitment",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=offer.offer_number,
            success=True,
            details={"candidate_id": cand.id, "ctc_annual": str(ctc_annual)},
        )
        return Response(
            {
                "success": True,
                "acceptance_url": accept_url,
                "offer": CandidateOfferSerializer(offer).data,
                "data": CandidateApplicationSerializer(cand).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"], url_path="convert-to-employee")
    def convert_to_employee(self, request, pk=None):
        cand = self.get_object()
        if cand.converted_employee_id:
            return Response(
                {"success": False, "error": {"message": "Candidate has already been converted to an employee."}},
                status=400,
            )
        if Employee.objects.filter(tenant=request.tenant, email__iexact=cand.email).exists():
            return Response(
                {"success": False, "error": {"message": f"An employee with email {cand.email} already exists."}},
                status=400,
            )

        active_offer = (
            cand.offers.filter(status=CandidateOffer.Status.ACCEPTED).order_by("-created_at").first()
            or cand.offers.filter(status=CandidateOffer.Status.RELEASED).order_by("-created_at").first()
        )

        name_parts = (cand.full_name or "").strip().split()
        first_name = name_parts[0] if name_parts else "New"
        last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else "Joiner"
        next_num = Employee.objects.filter(tenant=request.tenant).count() + 1
        emp_code = (request.data.get("employee_code") or f"EMP-{next_num:04d}").strip()
        doj = (
            request.data.get("date_of_joining")
            or (active_offer.proposed_joining_date.isoformat() if active_offer else timezone.localdate().isoformat())
        )
        dept = active_offer.department if active_offer and active_offer.department_id else cand.job_posting.department
        desig = (
            active_offer.offered_designation
            if active_offer and active_offer.offered_designation_id
            else cand.job_posting.designation
        )
        emp_type = (
            active_offer.employment_type
            if active_offer
            else (cand.job_posting.employment_type or Employee.EmploymentType.FULL_TIME)
        )

        try:
            with transaction.atomic():
                emp = EmployeeService.create_employee(
                    tenant=request.tenant,
                    validated_data={
                        "employee_code": emp_code,
                        "first_name": first_name,
                        "last_name": last_name,
                        "email": cand.email,
                        "phone": cand.phone,
                        "gender": cand.gender,
                        "department": dept,
                        "designation": desig,
                        "employment_type": emp_type,
                        "employment_status": Employee.EmploymentStatus.ONBOARDING,
                        "date_of_joining": doj,
                    },
                    performed_by=request.user,
                    request=request,
                )
                comp_created = False
                if active_offer:
                    EmployeeCompensation.objects.create(
                        tenant=request.tenant,
                        employee=emp,
                        ctc_annual=active_offer.ctc_annual,
                        basic_monthly=active_offer.basic_monthly,
                        hra_monthly=active_offer.hra_monthly,
                        special_allowance_monthly=active_offer.special_allowance_monthly,
                        other_allowances_monthly=(
                            active_offer.other_allowances_monthly + active_offer.conveyance_monthly
                        ),
                        tax_regime=active_offer.tax_regime,
                        work_state=active_offer.work_state,
                        effective_from=doj,
                        pf_applicable=active_offer.pf_applicable,
                        esi_applicable=active_offer.esi_applicable,
                        pt_applicable=active_offer.pt_applicable,
                        lwf_applicable=active_offer.lwf_applicable,
                        is_active=True,
                    )
                    active_offer.hr_processed = True
                    active_offer.save(update_fields=["hr_processed", "updated_at"])
                    comp_created = True

                prev_stage = cand.stage
                cand.converted_employee = emp
                cand.stage = CandidateApplication.Stage.HIRED
                cand.save(update_fields=["converted_employee", "stage", "updated_at"])
                _record_candidate_stage(
                    cand,
                    to_stage=cand.stage,
                    from_stage=prev_stage,
                    user=request.user,
                    notes=f"Converted to employee {emp.employee_code}",
                )
        except DjangoValidationError as exc:
            msg = exc.messages[0] if hasattr(exc, "messages") and exc.messages else str(exc)
            return Response({"success": False, "error": {"message": msg}}, status=400)

        AuditService.log(
            action="CANDIDATE_CONVERTED_TO_EMPLOYEE",
            module="Recruitment",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=f"{cand.id}->{emp.employee_code}",
            success=True,
            details={"offer_number": active_offer.offer_number if active_offer else None, "compensation_applied": comp_created},
        )
        return Response(
            {
                "success": True,
                "employee_id": emp.id,
                "employee_code": emp.employee_code,
                "compensation_applied": comp_created,
                "data": CandidateApplicationSerializer(cand).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CandidateOfferViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CandidateOfferSerializer
    permission_classes = [HasTenantPermission]
    required_module = "RECRUITMENT"
    required_permission = "manage_recruitment"
    filterset_fields = ["candidate", "status", "hr_processed"]

    def get_queryset(self):
        return CandidateOffer.objects.filter(tenant=self.request.tenant).select_related(
            "candidate", "offered_designation", "department", "released_by"
        )

    @action(detail=True, methods=["post"])
    def withdraw(self, request, pk=None):
        offer = self.get_object()
        if offer.status != CandidateOffer.Status.RELEASED:
            return Response(
                {"success": False, "error": {"message": "Only released offers can be withdrawn."}},
                status=400,
            )
        offer.status = CandidateOffer.Status.WITHDRAWN
        offer.save(update_fields=["status", "updated_at"])
        prev_stage = offer.candidate.stage
        offer.candidate.stage = CandidateApplication.Stage.OFFER_WITHDRAWN
        offer.candidate.save(update_fields=["stage", "updated_at"])
        _record_candidate_stage(
            offer.candidate,
            to_stage=offer.candidate.stage,
            from_stage=prev_stage,
            user=request.user,
            notes=f"Offer {offer.offer_number} withdrawn",
        )
        AuditService.log(
            action="OFFER_WITHDRAWN",
            module="Recruitment",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=offer.offer_number,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(offer).data})


def _serialize_public_offer(offer: CandidateOffer, request=None) -> dict:
    tenant = offer.tenant
    cand = offer.candidate
    logo_url = None
    if tenant.company_logo and request is not None:
        logo_url = request.build_absolute_uri(tenant.company_logo.url)
    elif tenant.company_logo:
        logo_url = tenant.company_logo.url

    return {
        "offer_number": offer.offer_number,
        "status": offer.status,
        "is_expired": bool(
            offer.status == CandidateOffer.Status.RELEASED and offer.offer_valid_until < timezone.localdate()
        ),
        "company": {
            "name": tenant.company_name,
            "legal_name": tenant.legal_company_name or tenant.company_name,
            "logo": logo_url,
            "email": tenant.company_email,
            "phone": tenant.company_phone,
            "address": tenant.registered_address or f"{tenant.city}, {tenant.state}, {tenant.country}".strip(", "),
        },
        "candidate": {
            "full_name": cand.full_name,
            "email": cand.email,
        },
        "role": {
            "title": offer.offered_role_title,
            "job_code": cand.job_posting.code,
            "designation": offer.offered_designation.title if offer.offered_designation else offer.offered_role_title,
            "department": offer.department.name if offer.department else "General",
            "work_location": offer.work_location or "Office / Hybrid",
            "employment_type": offer.employment_type,
            "proposed_joining_date": offer.proposed_joining_date.isoformat(),
            "offer_valid_until": offer.offer_valid_until.isoformat(),
            "probation_months": offer.probation_months,
            "notice_period_days": offer.notice_period_days,
        },
        "compensation": {
            "ctc_annual": str(offer.ctc_annual),
            "basic_monthly": str(offer.basic_monthly),
            "hra_monthly": str(offer.hra_monthly),
            "conveyance_monthly": str(offer.conveyance_monthly),
            "special_allowance_monthly": str(offer.special_allowance_monthly),
            "other_allowances_monthly": str(offer.other_allowances_monthly),
            "monthly_gross_fixed": str(offer.monthly_gross_fixed),
            "variable_pay_annual": str(offer.variable_pay_annual),
            "joining_bonus": str(offer.joining_bonus),
            "tax_regime": offer.tax_regime,
            "work_state": offer.work_state,
            "pf_applicable": offer.pf_applicable,
            "esi_applicable": offer.esi_applicable,
            "pt_applicable": offer.pt_applicable,
            "lwf_applicable": offer.lwf_applicable,
            "compensation_notes": offer.compensation_notes,
        },
        "terms_and_conditions": offer.terms_and_conditions,
        "released_at": offer.released_at.isoformat() if offer.released_at else None,
        "responded_at": offer.responded_at.isoformat() if offer.responded_at else None,
        "accepted_signature_name": offer.accepted_signature_name,
        "candidate_remarks": offer.candidate_remarks,
    }


class PublicOfferDetailView(APIView):
    permission_classes = [drf_permissions.AllowAny]

    def get(self, request, token):
        with platform_unscoped_context():
            offer = (
                CandidateOffer.unscoped_objects.select_related(
                    "tenant", "candidate", "candidate__job_posting", "offered_designation", "department"
                )
                .filter(offer_token=token)
                .first()
            )
            if not offer:
                return Response(
                    {"success": False, "error": {"message": "Invalid or expired offer link."}},
                    status=404,
                )
            return Response({"success": True, "data": _serialize_public_offer(offer, request=request)})


class PublicOfferRespondView(APIView):
    permission_classes = [drf_permissions.AllowAny]

    def post(self, request, token):
        decision = (request.data.get("decision") or "").strip()
        signature_name = (request.data.get("signature_name") or "").strip()
        remarks = (request.data.get("remarks") or "").strip()

        if decision not in (CandidateOffer.Status.ACCEPTED, CandidateOffer.Status.DECLINED):
            return Response(
                {"success": False, "error": {"message": "Decision must be 'Accepted' or 'Declined'."}},
                status=400,
            )
        if decision == CandidateOffer.Status.ACCEPTED and not signature_name:
            return Response(
                {"success": False, "error": {"message": "Please enter your full name as digital signature to accept the offer."}},
                status=400,
            )

        with platform_unscoped_context():
            offer = (
                CandidateOffer.unscoped_objects.select_related(
                    "tenant", "candidate", "candidate__job_posting",
                    "candidate__job_posting__posted_by", "offered_designation",
                    "department", "released_by",
                )
                .filter(offer_token=token)
                .first()
            )
            if not offer:
                return Response(
                    {"success": False, "error": {"message": "Invalid or expired offer link."}},
                    status=404,
                )

        if offer.status != CandidateOffer.Status.RELEASED:
            return Response(
                {"success": False, "error": {"message": f"This offer is already marked as '{offer.status}'."}},
                status=400,
            )
        if offer.offer_valid_until < timezone.localdate():
            return Response(
                {"success": False, "error": {"message": f"This offer expired on {offer.offer_valid_until}."}},
                status=400,
            )

        ip_addr = get_client_ip(request) or ""
        with transaction.atomic(), tenant_context(offer.tenant_id):
            offer.status = decision
            offer.responded_at = timezone.now()
            offer.accepted_signature_name = signature_name if decision == CandidateOffer.Status.ACCEPTED else ""
            offer.candidate_remarks = remarks
            offer.candidate_ip = ip_addr
            offer.save()

            cand = offer.candidate
            prev_stage = cand.stage
            cand.stage = (
                CandidateApplication.Stage.OFFER_ACCEPTED
                if decision == CandidateOffer.Status.ACCEPTED
                else CandidateApplication.Stage.OFFER_REJECTED
            )
            cand.save(update_fields=["stage", "updated_at"])
            _record_candidate_stage(
                cand,
                to_stage=cand.stage,
                from_stage=prev_stage,
                user=None,
                notes=f"Candidate {decision.lower()} offer {offer.offer_number}"
                + (f" · Signed: {signature_name}" if signature_name else ""),
            )

            NotificationService.notify_hr_offer_response(offer=offer, candidate=cand, decision=decision)
            AuditService.log(
                action="OFFER_ACCEPTED" if decision == CandidateOffer.Status.ACCEPTED else "OFFER_DECLINED",
                module="Recruitment",
                user=None,
                tenant=offer.tenant,
                request=request,
                record_reference=offer.offer_number,
                success=True,
                details={"candidate_email": cand.email, "decision": decision},
            )

        return Response(
            {
                "success": True,
                "message": (
                    f"Thank you! Your acceptance of offer {offer.offer_number} has been recorded and HR has been notified."
                    if decision == CandidateOffer.Status.ACCEPTED
                    else f"Your response declining offer {offer.offer_number} has been recorded and shared with HR."
                ),
                "data": _serialize_public_offer(offer, request=request),
            }
        )


class AppraisalCycleViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = AppraisalCycleSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PERFORMANCE"
    protected_relations = [
        ("goals", "employee goal(s)"),
        ("reviews", "performance review(s)"),
    ]
    permission_map = {
        "GET": None,
        "POST": "manage_performance",
        "PATCH": "manage_performance",
        "DELETE": "manage_performance",
    }

    def get_queryset(self):
        return AppraisalCycle.objects.filter(tenant=self.request.tenant)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)


class EmployeeGoalViewSet(viewsets.ModelViewSet):
    serializer_class = EmployeeGoalSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PERFORMANCE"
    permission_map = {
        "GET": None,
        "POST": None,
        "PATCH": None,
        "DELETE": "manage_performance",
    }
    filterset_fields = ["cycle", "employee", "status"]

    def get_queryset(self):
        qs = EmployeeGoal.objects.filter(tenant=self.request.tenant).select_related("employee", "cycle")
        if user_has_permission(self.request.user, self.request.tenant, "manage_performance"):
            return qs
        return qs.filter(employee__user=self.request.user)

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        if not data.get("employee"):
            own_emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
            if own_emp:
                data["employee"] = own_emp.id
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        emp = serializer.validated_data["employee"]
        if (
            emp.user_id != request.user.id
            and not user_has_permission(request.user, request.tenant, "manage_performance")
        ):
            raise PermissionDenied("Only managers or HR can assign goals to other employees.")
        self.perform_create(serializer)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)

    def perform_update(self, serializer):
        goal = self.get_object()
        if (
            goal.employee.user_id != self.request.user.id
            and not user_has_permission(self.request.user, self.request.tenant, "manage_performance")
        ):
            raise PermissionDenied("You may only update progress on your own goals.")
        serializer.save()


class PerformanceReviewViewSet(viewsets.ModelViewSet):
    serializer_class = PerformanceReviewSerializer
    permission_classes = [HasTenantPermission]
    required_module = "PERFORMANCE"
    action_permission_map = {
        "submit_manager_review": "manage_performance",
        "submit_self_review": None,
    }
    permission_map = {
        "GET": None,
        "POST": "manage_performance",
        "PATCH": "manage_performance",
    }
    filterset_fields = ["cycle", "employee", "status"]

    def get_queryset(self):
        qs = PerformanceReview.objects.filter(tenant=self.request.tenant).select_related("employee", "cycle")
        if user_has_permission(self.request.user, self.request.tenant, "manage_performance"):
            return qs
        return qs.filter(employee__user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(tenant=self.request.tenant)

    @action(detail=True, methods=["post"], url_path="self-review")
    def submit_self_review(self, request, pk=None):
        review = self.get_object()
        if review.employee.user_id != request.user.id:
            raise PermissionDenied("You may only submit self-appraisal for your own review.")
        review.self_rating = request.data.get("self_rating")
        review.self_comments = request.data.get("self_comments", "")
        if review.status == PerformanceReview.Status.PENDING:
            review.status = PerformanceReview.Status.SELF_SUBMITTED
        review.save()
        return Response({"success": True, "data": PerformanceReviewSerializer(review).data})

    @action(detail=True, methods=["post"], url_path="manager-review")
    def submit_manager_review(self, request, pk=None):
        review = self.get_object()
        review.manager_rating = request.data.get("manager_rating")
        review.manager_comments = request.data.get("manager_comments", "")
        review.reviewer = request.user
        review.status = PerformanceReview.Status.COMPLETED
        review.save()
        return Response({"success": True, "data": PerformanceReviewSerializer(review).data})


class ExpenseClaimViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseClaimSerializer
    permission_classes = [HasTenantPermission]
    required_module = "EXPENSES"
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]
    action_permission_map = {"review": "approve_payroll"}
    permission_map = {
        "GET": None,
        "POST": None,
        "DELETE": "approve_payroll",
    }
    filterset_fields = ["status", "category", "employee"]

    def get_queryset(self):
        qs = ExpenseClaim.objects.filter(tenant=self.request.tenant).select_related("employee")
        if user_has_permission(self.request.user, self.request.tenant, "approve_payroll") or user_has_permission(
            self.request.user, self.request.tenant, "view_payroll"
        ):
            return qs
        return qs.filter(employee__user=self.request.user)

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        if not data.get("employee"):
            own_emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
            if own_emp:
                data["employee"] = own_emp.id
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        emp = serializer.validated_data["employee"]
        if (
            emp.user_id != request.user.id
            and not user_has_permission(request.user, request.tenant, "approve_payroll")
            and not user_has_permission(request.user, request.tenant, "edit_employee")
        ):
            raise PermissionDenied("You can only submit expense claims for yourself.")
        self.perform_create(serializer)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def perform_create(self, serializer):
        claim = serializer.save(tenant=self.request.tenant)
        AuditService.log(
            action="EXPENSE_CLAIM_SUBMITTED",
            module="Expenses",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=str(claim.id),
            success=True,
            details={"category": claim.category, "amount": str(claim.amount)},
        )

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        claim = self.get_object()
        decision = request.data.get("decision", "Approved")
        if decision not in (
            ExpenseClaim.Status.APPROVED,
            ExpenseClaim.Status.REJECTED,
            ExpenseClaim.Status.REIMBURSED,
        ):
            return Response({"success": False, "error": {"message": "Invalid expense decision."}}, status=400)
        claim.status = decision
        claim.reviewed_by = request.user
        claim.reviewed_at = timezone.now()
        claim.review_remarks = request.data.get("review_remarks", "")
        claim.save()
        AuditService.log(
            action=f"EXPENSE_{decision.upper()}",
            module="Expenses",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=str(claim.id),
            success=True,
        )
        return Response({"success": True, "data": ExpenseClaimSerializer(claim).data})


class WorkflowViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    serializer_class = WorkflowSerializer
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    protected_relations = [("approvals", "workflow approval request(s)")]
    action_permission_map = {"run_daily_alerts": "manage_company_settings"}
    permission_map = {
        "GET": None,
        "POST": "manage_company_settings",
        "PATCH": "manage_company_settings",
        "DELETE": "manage_company_settings",
    }
    filterset_fields = ["module", "is_active"]

    def get_queryset(self):
        return (
            Workflow.objects.filter(tenant=self.request.tenant)
            .select_related("department")
            .prefetch_related("steps")
        )

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        steps_data = request.data.get("steps") or []
        if not steps_data:
            return Response(
                {"success": False, "error": {"message": "Provide at least one workflow approval step."}},
                status=400,
            )
        wf = serializer.save(tenant=request.tenant)
        for idx, st in enumerate(steps_data, start=1):
            WorkflowStep.objects.create(
                tenant=request.tenant,
                workflow=wf,
                step_order=int(st.get("step_order", idx)),
                approver_role_code=st["approver_role_code"],
                approver_label=st.get("approver_label") or st["approver_role_code"],
            )
        wf = self.get_queryset().get(pk=wf.pk)
        AuditService.log(
            action="WORKFLOW_CREATED",
            module="Workflow",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=wf.name,
            success=True,
        )
        return Response({"success": True, "data": self.get_serializer(wf).data}, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], url_path="run-daily-alerts")
    def run_daily_alerts(self, request):
        from apps.enterprise.tasks import run_hr_daily_reminders_task

        res = run_hr_daily_reminders_task(tenant_id=request.tenant.id)
        return Response({"success": True, **res})


class WorkflowApprovalViewSet(viewsets.ModelViewSet):
    serializer_class = WorkflowApprovalSerializer
    permission_classes = [HasTenantPermission]
    required_module = "CORE_HR"
    action_permission_map = {"decide": None}
    permission_map = {
        "GET": None,
        "POST": None,
    }
    filterset_fields = ["module", "status", "employee"]

    def get_queryset(self):
        return WorkflowApproval.objects.filter(tenant=self.request.tenant).select_related("workflow", "employee")

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        if not data.get("employee"):
            emp = Employee.objects.filter(tenant=request.tenant, user=request.user).first()
            if emp:
                data["employee"] = emp.id

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        emp = d.get("employee")
        if emp and emp.tenant_id != request.tenant.id:
            return Response({"success": False, "error": {"message": "Cross-tenant workflow request prohibited."}}, status=403)

        amount = d.get("amount") or Decimal("0.00")
        wf_qs = Workflow.objects.filter(
            tenant=request.tenant, module=d["module"], is_active=True, min_amount__lte=amount
        ).filter(Q(max_amount__isnull=True) | Q(max_amount__gte=amount))
        if emp and emp.department_id:
            wf = wf_qs.filter(Q(department_id=emp.department_id) | Q(department__isnull=True)).order_by("-department_id").first()
        else:
            wf = wf_qs.filter(department__isnull=True).first() or wf_qs.first()
        if not wf:
            return Response(
                {"success": False, "error": {"message": f"No active workflow configured for module '{d['module']}'."}},
                status=400,
            )

        steps = list(wf.steps.order_by("step_order"))
        total_steps = max(1, len(steps))
        approval = serializer.save(
            tenant=request.tenant,
            workflow=wf,
            requested_by=request.user,
            current_step=1,
            total_steps=total_steps,
            step_history=[],
        )
        if steps:
            step1_role = steps[0].approver_role_code
            for m in TenantMembership.objects.select_related("user").filter(
                tenant=request.tenant,
                is_active=True,
                user__user_roles__tenant=request.tenant,
                user__user_roles__role__code=step1_role,
            ).distinct():
                NotificationService.create_in_app(
                    user=m.user,
                    tenant=request.tenant,
                    title=f"Approval Needed (Step 1/{total_steps}): {wf.module}",
                    message=f"{approval.record_reference} awaiting review by {steps[0].approver_label}.",
                    category="Workflow",
                )
        return Response({"success": True, "data": self.get_serializer(approval).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        approval = self.get_object()
        if approval.status != WorkflowApproval.Status.PENDING:
            return Response({"success": False, "error": {"message": "Approval request already finalized."}}, status=400)

        steps = list(approval.workflow.steps.order_by("step_order"))
        step_obj = next((s for s in steps if s.step_order == approval.current_step), None)
        user_roles = set(
            request.user.user_roles.filter(tenant=request.tenant).values_list("role__code", flat=True)
        )
        is_admin = user_has_permission(request.user, request.tenant, "manage_company_settings")
        if step_obj and not is_admin and step_obj.approver_role_code not in user_roles:
            return Response(
                {
                    "success": False,
                    "error": {"message": f"Step {approval.current_step} requires role {step_obj.approver_role_code}."},
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        approve = bool(request.data.get("approve", True))
        remarks = request.data.get("remarks", "")
        history = list(approval.step_history or [])
        history.append(
            {
                "step": approval.current_step,
                "role": step_obj.approver_role_code if step_obj else "ADMIN",
                "actor": request.user.email,
                "decision": "Approved" if approve else "Rejected",
                "remarks": remarks,
                "timestamp": timezone.now().isoformat(),
            }
        )
        approval.step_history = history

        if not approve:
            approval.status = WorkflowApproval.Status.REJECTED
        elif approval.current_step >= approval.total_steps:
            approval.status = WorkflowApproval.Status.APPROVED
        else:
            approval.current_step += 1

        approval.save()
        if approval.status in (WorkflowApproval.Status.APPROVED, WorkflowApproval.Status.REJECTED) and approval.employee and approval.employee.user:
            NotificationService.create_in_app(
                user=approval.employee.user,
                tenant=request.tenant,
                title=f"Workflow {approval.status}: {approval.module}",
                message=f"Request {approval.record_reference} has been {approval.status.lower()}.",
                category="Workflow",
            )
        AuditService.log(
            action="WORKFLOW_STEP_DECIDED",
            module="Workflow",
            user=request.user,
            tenant=request.tenant,
            request=request,
            record_reference=f"{approval.record_reference}:S{history[-1]['step']}",
            success=True,
            details={"decision": history[-1]["decision"], "status": approval.status},
        )
        return Response({"success": True, "data": self.get_serializer(approval).data})


class HRAnalyticsReportView(APIView):
    permission_classes = [HasSubscriptionModule]
    required_module = "REPORTS"

    def get(self, request):
        tenant = request.tenant
        dept_counts = list(
            Employee.objects.filter(tenant=tenant)
            .values("department__name")
            .annotate(count=Count("id"))
            .order_by("-count")
        )
        headcount_by_dept = [
            {"department": row["department__name"] or "Unassigned", "count": row["count"]}
            for row in dept_counts
        ]

        payroll_trend = [
            {
                "period": f"{r.month:02d}/{r.year}",
                "gross": float(r.total_gross),
                "net": float(r.total_net_pay),
            }
            for r in PayrollRun.objects.filter(tenant=tenant).order_by("year", "month")[:12]
        ]

        expense_by_cat = [
            {"category": row["category"], "amount": float(row["total"] or 0)}
            for row in ExpenseClaim.objects.filter(tenant=tenant)
            .values("category")
            .annotate(total=Sum("amount"))
        ]

        pipeline = [
            {"stage": row["stage"], "count": row["count"]}
            for row in CandidateApplication.objects.filter(tenant=tenant)
            .values("stage")
            .annotate(count=Count("id"))
        ]

        return Response(
            {
                "success": True,
                "data": {
                    "headcount_by_department": headcount_by_dept,
                    "payroll_trend": payroll_trend,
                    "expense_by_category": expense_by_cat,
                    "recruitment_pipeline": pipeline,
                },
            }
        )


class CompanySupportTicketViewSet(viewsets.ModelViewSet):
    serializer_class = SupportTicketSerializer
    permission_classes = [IsTenantUser]
    filterset_fields = ["status", "priority", "category"]

    def get_queryset(self):
        return SupportTicket.objects.filter(tenant=self.request.tenant).select_related("tenant", "created_by")

    def perform_create(self, serializer):
        t_num = f"R2S-TKT-{uuid.uuid4().hex[:8].upper()}"
        ticket = serializer.save(
            tenant=self.request.tenant,
            created_by=self.request.user,
            ticket_number=t_num,
        )
        AuditService.log(
            action="SUPPORT_TICKET_CREATED",
            module="Support",
            user=self.request.user,
            tenant=self.request.tenant,
            request=self.request,
            record_reference=ticket.ticket_number,
            success=True,
        )


class SaasSupportTicketViewSet(viewsets.ModelViewSet):
    serializer_class = SupportTicketSerializer
    permission_classes = [IsSuperAdmin]
    filterset_fields = ["status", "priority", "category", "tenant"]
    search_fields = ["ticket_number", "subject", "tenant__company_name"]

    def get_queryset(self):
        return SupportTicket.unscoped_objects.select_related("tenant", "created_by").all()

    def list(self, request, *args, **kwargs):
        with platform_unscoped_context():
            return super().list(request, *args, **kwargs)

    def retrieve(self, request, *args, **kwargs):
        with platform_unscoped_context():
            return super().retrieve(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        with platform_unscoped_context():
            return super().partial_update(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        with platform_unscoped_context():
            ticket = SupportTicket.unscoped_objects.get(pk=pk)
            ticket.status = request.data.get("status", SupportTicket.Status.RESOLVED)
            ticket.resolution_notes = request.data.get("resolution_notes", "")
            ticket.assigned_to = request.user
            ticket.save()
        AuditService.log(
            action="SUPPORT_TICKET_RESOLVED",
            module="Support",
            user=request.user,
            tenant=ticket.tenant,
            request=request,
            record_reference=ticket.ticket_number,
            success=True,
        )
        return Response({"success": True, "data": SupportTicketSerializer(ticket).data})
