"""Provider-independent financial & payment verification services.

Critical invariants:
- Monetary arithmetic uses Decimal only.
- Uploading manual bank transfer evidence NEVER automatically confirms a payment.
- All confirmations, allocations, receipts, and refunds run inside atomic transactions.
"""
import uuid
from decimal import Decimal
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.audit.services import log_audit_event
from apps.notifications.services import notify_user

from .models import Invoice, InvoiceItem, Payment, PaymentAllocation, Receipt, Refund


class PaymentProviderBase:
    """Adapter interface for future online payment gateway selection."""

    def initialize_payment(self, payment: Payment, callback_url: str) -> dict:
        raise NotImplementedError("Payment gateway provider has not been configured yet.")

    def verify_transaction(self, reference: str) -> dict:
        raise NotImplementedError("Payment gateway provider has not been configured yet.")


def generate_reference(prefix: str) -> str:
    return f"{prefix}-{timezone.now().year}-{uuid.uuid4().hex[:8].upper()}"


@transaction.atomic
def create_invoice_for_application(*, application, actor=None, request=None) -> Invoice:
    """Auto-issue an invoice for a fixed-price service application (Decimal only)."""
    from datetime import timedelta

    existing = Invoice.objects.filter(application=application).first()
    if existing:
        return existing

    service = application.service
    amount = service.base_price
    if amount is None or amount <= Decimal("0.00"):
        raise ValidationError("Service does not have a valid fixed price.")

    invoice = Invoice.objects.create(
        invoice_number=generate_reference("INV"),
        client=application.client,
        application=application,
        currency=service.currency or "NGN",
        total_amount=amount,
        amount_paid=Decimal("0.00"),
        status=Invoice.Status.ISSUED,
        due_date=(timezone.now() + timedelta(days=7)).date(),
    )
    InvoiceItem.objects.create(
        invoice=invoice,
        description=service.name,
        quantity=1,
        unit_price=amount,
        line_total=amount,
    )
    log_audit_event(
        action="invoice.auto_created",
        entity_type="Invoice",
        entity_id=str(invoice.id),
        actor=actor or application.client.user,
        request=request,
        metadata={
            "invoice_number": invoice.invoice_number,
            "application_ref": application.reference_number,
            "amount": str(amount),
            "currency": invoice.currency,
        },
    )
    return invoice


def recalculate_invoice_balance(invoice: Invoice) -> Invoice:
    confirmed_total = (
        invoice.allocations.filter(payment__status=Payment.Status.CONFIRMED).aggregate(
            total=Sum("amount")
        )["total"]
        or Decimal("0.00")
    )
    invoice.amount_paid = confirmed_total
    if confirmed_total >= invoice.total_amount and invoice.total_amount > Decimal("0.00"):
        invoice.status = Invoice.Status.PAID
    elif confirmed_total > Decimal("0.00"):
        invoice.status = Invoice.Status.PARTIALLY_PAID
    elif invoice.status != Invoice.Status.VOID:
        invoice.status = Invoice.Status.ISSUED
    invoice.save(update_fields=["amount_paid", "status", "updated_at"])
    return invoice


@transaction.atomic
def submit_manual_payment_evidence(*, client, amount: Decimal, evidence_file, actor=None, request=None) -> Payment:
    """Record manual transfer evidence strictly as PENDING_VERIFICATION (never CONFIRMED)."""
    if amount <= Decimal("0.00"):
        raise ValidationError("Payment amount must be greater than zero.")
    payment = Payment.objects.create(
        transaction_reference=generate_reference("PAY"),
        client=client,
        method=Payment.Method.BANK_TRANSFER,
        currency="NGN",
        amount=amount,
        status=Payment.Status.PENDING_VERIFICATION,
        evidence_file=evidence_file,
    )
    notify_user(
        recipient=client.user,
        title=f"Payment evidence received: {payment.transaction_reference}",
        message=(
            "Thank you. Your payment evidence has been submitted and is pending "
            "verification by our finance team. It is not confirmed yet."
        ),
        event_type="payment_evidence_submitted",
        link_url="/portal/payments/",
    )
    log_audit_event(
        action="payment.manual_evidence_submitted",
        entity_type="Payment",
        entity_id=str(payment.id),
        actor=actor or client.user,
        request=request,
        metadata={"ref": payment.transaction_reference, "amount": str(amount), "currency": payment.currency},
    )
    return payment


@transaction.atomic
def verify_manual_payment(
    *,
    payment: Payment,
    invoice: Invoice | None,
    staff_user,
    approve: bool,
    note: str = "",
    request=None,
) -> Payment:
    """Confirm or reject a pending manual payment (requires explicit staff authority)."""
    if not (staff_user.is_superuser or staff_user.has_perm("payments.verify_payments")):
        raise PermissionDenied("You do not have permission to verify payments.")
    if payment.status != Payment.Status.PENDING_VERIFICATION:
        raise ValidationError("Only payments pending verification can be reviewed.")

    payment.verified_by = staff_user
    payment.verification_note = note.strip()

    if approve:
        payment.status = Payment.Status.CONFIRMED
        payment.paid_at = timezone.now()
        payment.save(update_fields=["status", "paid_at", "verified_by", "verification_note", "updated_at"])

        if invoice is not None:
            alloc_amount = min(payment.amount, invoice.balance_due) if invoice.balance_due > Decimal("0.00") else payment.amount
            PaymentAllocation.objects.get_or_create(
                payment=payment,
                invoice=invoice,
                defaults={"amount": alloc_amount},
            )
            recalculate_invoice_balance(invoice)

        Receipt.objects.get_or_create(
            payment=payment,
            defaults={"receipt_number": generate_reference("RCT")},
        )
        notify_user(
            recipient=payment.client.user,
            title=f"Payment confirmed: {payment.transaction_reference}",
            message=f"Your payment of {payment.currency} {payment.amount} has been verified and confirmed.",
            event_type="payment_confirmed",
            link_url="/portal/payments/",
        )
        action = "payment.verified_confirmed"
    else:
        if not note.strip():
            raise ValidationError("A rejection reason is required.")
        payment.status = Payment.Status.REJECTED
        payment.save(update_fields=["status", "verified_by", "verification_note", "updated_at"])
        notify_user(
            recipient=payment.client.user,
            title=f"Payment evidence rejected: {payment.transaction_reference}",
            message=f"We could not verify your payment evidence.\n\nReason: {note.strip()}",
            event_type="payment_rejected",
            link_url="/portal/payments/",
        )
        action = "payment.verified_rejected"

    log_audit_event(
        action=action,
        entity_type="Payment",
        entity_id=str(payment.id),
        actor=staff_user,
        request=request,
        metadata={"ref": payment.transaction_reference, "approved": approve},
    )
    return payment


@transaction.atomic
def record_refund(*, payment: Payment, amount: Decimal, reason: str, staff_user, request=None) -> Refund:
    if not (staff_user.is_superuser or staff_user.has_perm("payments.manage_refunds")):
        raise PermissionDenied("You do not have permission to manage refunds.")
    if payment.status != Payment.Status.CONFIRMED:
        raise ValidationError("Refunds can only be recorded against confirmed payments.")
    if amount <= Decimal("0.00") or amount > payment.amount:
        raise ValidationError("Refund amount must be positive and cannot exceed the payment amount.")

    refund = Refund.objects.create(
        payment=payment,
        amount=amount,
        reason=reason.strip(),
        status=Refund.Status.PROCESSED,
        processed_by=staff_user,
    )
    log_audit_event(
        action="payment.refund_recorded",
        entity_type="Refund",
        entity_id=str(refund.id),
        actor=staff_user,
        request=request,
        metadata={"payment_ref": payment.transaction_reference, "amount": str(amount)},
    )
    return refund
