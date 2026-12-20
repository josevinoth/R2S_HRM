from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit.services import AuditService
from apps.subscriptions.models import Invoice, Subscription, SubscriptionPlan
from apps.subscriptions.serializers import (
    InvoiceSerializer,
    SubscriptionPlanSerializer,
    SubscriptionSerializer,
)
from apps.subscriptions.services import RazorpayGatewayService, SubscriptionService
from apps.tenants.models import Tenant
from common.permissions import IsSuperAdmin, IsTenantUser


class SaasPlanViewSet(viewsets.ModelViewSet):
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [IsSuperAdmin]
    queryset = SubscriptionPlan.objects.all().order_by("monthly_price_per_employee")
    search_fields = ["plan_name", "plan_code"]
    filterset_fields = ["is_active"]


class SaasSubscriptionViewSet(viewsets.ModelViewSet):
    serializer_class = SubscriptionSerializer
    permission_classes = [IsSuperAdmin]
    queryset = Subscription.objects.select_related("tenant", "subscription_plan").all().order_by("-created_at")
    filterset_fields = ["subscription_status", "billing_cycle", "payment_status", "tenant"]
    search_fields = ["tenant__company_name", "tenant__tenant_code"]

    def create(self, request, *args, **kwargs):
        tenant = Tenant.objects.get(pk=request.data["tenant"])
        plan = SubscriptionPlan.objects.get(pk=request.data["subscription_plan"])
        sub = SubscriptionService.create_subscription(
            tenant=tenant,
            plan=plan,
            billing_cycle=request.data.get("billing_cycle", Subscription.BillingCycle.MONTHLY),
            employee_count=int(request.data.get("billing_employee_count", tenant.employee_limit)),
            start_as_trial=bool(request.data.get("start_as_trial", False)),
        )
        AuditService.log(
            action="SUBSCRIPTION_ASSIGNED",
            module="Subscriptions",
            user=request.user,
            tenant=tenant,
            request=request,
            record_reference=str(sub.id),
            success=True,
            details={"plan": plan.plan_code, "cycle": sub.billing_cycle},
        )
        return Response({"success": True, "data": SubscriptionSerializer(sub).data}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="generate-invoice")
    def generate_invoice(self, request, pk=None):
        sub = self.get_object()
        inv = SubscriptionService.generate_invoice(sub)
        return Response({"success": True, "invoice": InvoiceSerializer(inv).data})


class SaasInvoiceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = InvoiceSerializer
    permission_classes = [IsSuperAdmin]
    queryset = (
        Invoice.objects.select_related("tenant", "subscription", "subscription__subscription_plan")
        .all()
        .order_by("-issued_at")
    )
    filterset_fields = ["status", "tenant"]

    @action(detail=True, methods=["post"], url_path="record-payment")
    def record_payment(self, request, pk=None):
        inv = self.get_object()
        if inv.status == Invoice.Status.PAID:
            return Response({"success": False, "error": {"message": "Invoice is already paid."}}, status=400)
        inv.status = Invoice.Status.PAID
        inv.paid_at = timezone.now()
        inv.payment_method = (request.data.get("payment_method") or "Bank Transfer / NEFT").strip()
        inv.payment_reference = (request.data.get("payment_reference") or "").strip()
        inv.save(update_fields=["status", "paid_at", "payment_method", "payment_reference", "updated_at"])

        sub = inv.subscription
        sub.payment_status = Subscription.PaymentStatus.PAID
        sub.save(update_fields=["payment_status", "updated_at"])

        AuditService.log(
            action="INVOICE_PAYMENT_RECORDED",
            module="Billing",
            user=request.user,
            tenant=inv.tenant,
            request=request,
            record_reference=inv.invoice_number,
            success=True,
            details={"method": inv.payment_method, "reference": inv.payment_reference},
        )
        return Response({"success": True, "invoice": InvoiceSerializer(inv).data})


class CompanySubscriptionView(APIView):
    permission_classes = [IsTenantUser]

    def get(self, request):
        sub = (
            Subscription.objects.select_related("subscription_plan")
            .filter(tenant=request.tenant)
            .order_by("-created_at")
            .first()
        )
        invoices = Invoice.objects.filter(tenant=request.tenant).order_by("-issued_at")[:12]
        billable_count = SubscriptionService.get_billable_employee_count(request.tenant)
        return Response(
            {
                "success": True,
                "subscription": SubscriptionSerializer(sub).data if sub else None,
                "billable_employee_count": billable_count,
                "employee_limit": request.tenant.employee_limit,
                "invoices": InvoiceSerializer(invoices, many=True).data,
                "razorpay_configured": RazorpayGatewayService.is_configured(),
            }
        )
