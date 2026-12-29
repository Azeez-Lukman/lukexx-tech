"""Financial models: Quotations, Invoices, Payments, Allocations, Receipts & Refunds.

All monetary values use NUMERIC(14,2) DecimalField with explicit currency.
Manual payment evidence NEVER automatically marks a payment as confirmed.
"""
import uuid
from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Quotation(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SENT = "sent", "Sent"
        ACCEPTED = "accepted", "Accepted"
        DECLINED = "declined", "Declined"
        EXPIRED = "expired", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference_number = models.CharField(max_length=40, unique=True)
    application = models.ForeignKey(
        "applications.ServiceApplication",
        on_delete=models.PROTECT,
        related_name="quotations",
    )
    client = models.ForeignKey(
        "clients.ClientProfile",
        on_delete=models.PROTECT,
        related_name="quotations",
    )
    description = models.TextField()
    currency = models.CharField(max_length=3, default="NGN")
    total_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    valid_until = models.DateField(null=True, blank=True)
    payment_terms = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    responded_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments_quotation"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.reference_number} ({self.get_status_display()})"


class QuotationItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    quotation = models.ForeignKey(Quotation, on_delete=models.CASCADE, related_name="items")
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    line_total = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        db_table = "payments_quotation_item"


class Invoice(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        ISSUED = "issued", "Issued / Unpaid"
        PARTIALLY_PAID = "partially_paid", "Partially Paid"
        PAID = "paid", "Paid"
        VOID = "void", "Void"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice_number = models.CharField(max_length=40, unique=True)
    client = models.ForeignKey(
        "clients.ClientProfile",
        on_delete=models.PROTECT,
        related_name="invoices",
    )
    application = models.ForeignKey(
        "applications.ServiceApplication",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="invoices",
    )
    quotation = models.ForeignKey(
        Quotation,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="invoices",
    )
    currency = models.CharField(max_length=3, default="NGN")
    total_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    amount_paid = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    allow_partial_payment = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments_invoice"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["client", "status", "due_date"]),
        ]

    @property
    def balance_due(self) -> Decimal:
        return max(Decimal("0.00"), self.total_amount - self.amount_paid)

    def __str__(self) -> str:
        return f"{self.invoice_number} ({self.get_status_display()})"


class InvoiceItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="items")
    description = models.CharField(max_length=255)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2)
    line_total = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        db_table = "payments_invoice_item"


class Payment(models.Model):
    class Method(models.TextChoices):
        ONLINE_GATEWAY = "online_gateway", "Online Payment Gateway"
        BANK_TRANSFER = "bank_transfer", "Manual Bank Transfer"

    class Status(models.TextChoices):
        INITIATED = "initiated", "Initiated"
        PENDING_VERIFICATION = "pending_verification", "Pending Staff Verification"
        CONFIRMED = "confirmed", "Confirmed"
        REJECTED = "rejected", "Rejected"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transaction_reference = models.CharField(max_length=80, unique=True)
    client = models.ForeignKey(
        "clients.ClientProfile",
        on_delete=models.PROTECT,
        related_name="payments",
    )
    method = models.CharField(max_length=25, choices=Method.choices)
    provider = models.CharField(max_length=50, blank=True)
    currency = models.CharField(max_length=3, default="NGN")
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.INITIATED)
    evidence_file = models.FileField(upload_to="payment_evidence/%Y/%m/", null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_payments",
    )
    verification_note = models.TextField(blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments_payment"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="chk_payment_amount_positive"),
        ]
        indexes = [
            models.Index(fields=["status", "-paid_at"]),
            models.Index(fields=["transaction_reference"]),
        ]

    def __str__(self) -> str:
        return f"{self.transaction_reference} — {self.currency} {self.amount}"


class PaymentAllocation(models.Model):
    """Links a confirmed payment to one or more invoices (supports partial payments)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="allocations")
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="allocations")
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payments_allocation"
        constraints = [
            models.UniqueConstraint(fields=["payment", "invoice"], name="uq_payment_invoice_allocation"),
        ]


class Receipt(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    receipt_number = models.CharField(max_length=40, unique=True)
    payment = models.OneToOneField(Payment, on_delete=models.PROTECT, related_name="receipt")
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payments_receipt"

    def __str__(self) -> str:
        return self.receipt_number


class Refund(models.Model):
    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        APPROVED = "approved", "Approved"
        PROCESSED = "processed", "Processed"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="refunds")
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED)
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments_refund"
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="chk_refund_amount_positive"),
        ]


class PaymentWebhookEvent(models.Model):
    """Idempotent record of incoming payment gateway webhook events."""

    class ProcessingStatus(models.TextChoices):
        RECEIVED = "received", "Received"
        PROCESSED = "processed", "Processed"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.CharField(max_length=50)
    provider_event_id = models.CharField(max_length=160)
    event_type = models.CharField(max_length=120)
    processing_status = models.CharField(
        max_length=20,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.RECEIVED,
    )
    error_reference = models.CharField(max_length=200, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "payments_webhook_event"
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "provider_event_id"],
                name="uq_webhook_provider_event_id",
            ),
        ]
        ordering = ["-received_at"]
