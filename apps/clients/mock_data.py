"""TEMPORARY Phase 2 Frontend Preview Mock Data.

WARNING: Every record below is clearly fictional UI preview data used solely to
demonstrate Client Portal and Admin Dashboard layouts before Phase 3/4 backend
integration. Never present these as real production records.
"""

MOCK_CLIENT = {
    "first_name": "Adaeze",
    "full_name": "Adaeze Okafor",
    "email": "adaeze.example@preview.local",
    "phone": "+234 800 000 0000",
    "email_verified": True,
}

MOCK_BUSINESSES = [
    {
        "id": "biz-1",
        "name": "BrightPath Advisory",
        "status": "Registered",
        "status_tone": "success",
        "cac_number": "BN-0000000 (Sample)",
        "category": "Business Consultancy",
        "stage": "Establishment Stage",
        "compliance_due": "Annual Returns — Sample Verified Date: 30 Jun 2027",
        "compliance_status": "Upcoming",
    },
    {
        "id": "biz-2",
        "name": "Okafor Digital Studio",
        "status": "Proposed",
        "status_tone": "warning",
        "cac_number": "Not yet registered",
        "category": "Digital Services",
        "stage": "Startup Stage",
        "compliance_due": "No compliance deadlines recorded yet",
        "compliance_status": "Not Applicable",
    },
]

MOCK_APPLICATIONS = [
    {
        "ref": "LKX-2026-000104",
        "service": "Business Website Development",
        "business": "BrightPath Advisory",
        "status": "In Progress",
        "tone": "info",
        "updated": "28 Dec 2026",
        "step_index": 4,
        "client_action": None,
        "assigned_staff": "Tunde A. (Sample)",
    },
    {
        "ref": "LKX-2026-000109",
        "service": "Business Name Registration",
        "business": "Okafor Digital Studio",
        "status": "Awaiting Client Information",
        "tone": "warning",
        "updated": "27 Dec 2026",
        "step_index": 2,
        "client_action": "Please upload a clearer copy of your valid photo ID.",
        "assigned_staff": "Ngozi K. (Sample)",
    },
    {
        "ref": "LKX-2026-000091",
        "service": "Annual Returns Filing",
        "business": "BrightPath Advisory",
        "status": "Completed",
        "tone": "success",
        "updated": "14 Dec 2026",
        "step_index": 5,
        "client_action": None,
        "assigned_staff": "Ngozi K. (Sample)",
    },
]

MOCK_DOCUMENTS = [
    {
        "id": "doc-1",
        "name": "Valid Photo ID (Front)",
        "app_ref": "LKX-2026-000109",
        "uploaded": "26 Dec 2026",
        "status": "Rejected",
        "tone": "danger",
        "reason": "Corner text is blurry. Please upload a sharper scan or photo.",
    },
    {
        "id": "doc-2",
        "name": "Brand Logo & Brief",
        "app_ref": "LKX-2026-000104",
        "uploaded": "20 Dec 2026",
        "status": "Approved",
        "tone": "success",
        "reason": None,
    },
    {
        "id": "doc-3",
        "name": "Filing Confirmation Receipt (Deliverable)",
        "app_ref": "LKX-2026-000091",
        "uploaded": "14 Dec 2026",
        "status": "Approved",
        "tone": "success",
        "reason": None,
    },
]

MOCK_INVOICES = [
    {
        "number": "INV-2026-0042",
        "service": "Business Name Registration",
        "total": "NGN 0.00 (Sample)",
        "paid": "NGN 0.00",
        "balance": "Pending Quote",
        "status": "Payment Pending",
        "tone": "warning",
        "due": "05 Jan 2027",
    },
    {
        "number": "INV-2026-0038",
        "service": "Annual Returns Filing",
        "total": "NGN 0.00 (Sample)",
        "paid": "NGN 0.00 (Sample)",
        "balance": "NGN 0.00",
        "status": "Confirmed",
        "tone": "success",
        "due": "Paid",
    },
]

MOCK_NOTIFICATIONS = [
    {
        "title": "Action required: Replace rejected document",
        "detail": "LKX-2026-000109 needs a clearer copy of your photo ID.",
        "time": "2 hours ago",
        "unread": True,
    },
    {
        "title": "Application moved to In Progress",
        "detail": "LKX-2026-000104 (Business Website Development) is underway.",
        "time": "Yesterday",
        "unread": False,
    },
]

MOCK_APPOINTMENTS = [
    {
        "type": "Website Discovery Consultation",
        "date": "04 Jan 2027",
        "time": "10:00 AM WAT",
        "staff": "Tunde A. (Sample)",
        "status": "Confirmed",
        "tone": "success",
    },
]

MOCK_TICKETS = [
    {
        "ref": "TKT-2026-0018",
        "subject": "Question on photo ID scan format",
        "status": "Open",
        "tone": "info",
        "updated": "27 Dec 2026",
    },
]

MOCK_ADMIN_KPIS = [
    {"label": "Registered Clients", "value": "—", "hint": "Sample preview (live DB in Phase 3+)"},
    {"label": "Active Applications", "value": "2", "hint": "Mock preview count"},
    {"label": "Pending Reviews", "value": "1", "hint": "Documents awaiting staff review"},
    {"label": "Open Support Tickets", "value": "1", "hint": "Mock preview count"},
]
