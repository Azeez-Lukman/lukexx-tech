"""Phase 1 static service & content catalog for Public Website preview.

NOTE: This module supplies structured copy derived directly from the approved
Lukexx Technology Project Master Blueprint v1.0. No fake testimonials,
statistics, pricing figures, or unapproved contact details are included.
In Phases 3-5, these views will switch to live PostgreSQL/CMS models.
"""

SERVICE_CATEGORIES = [
    {
        "slug": "cac-registration",
        "title": "CAC Registration & Services",
        "short_title": "CAC Registration",
        "tagline": "Your Trusted Partner in Swift CAC Registrations.",
        "description": (
            "Establish your business name, company or NGO cleanly with practical "
            "guidance, documentation support and annual returns filing."
        ),
        "notice": (
            "Lukexx Technology operates as a business registration support provider "
            "and is not the Corporate Affairs Commission (CAC)."
        ),
        "icon": "building",
        "services": [
            {
                "slug": "business-name-registration",
                "title": "Business Name Registration",
                "summary": "Register your enterprise or sole proprietorship cleanly with full documentation support.",
                "description": (
                    "We guide aspiring entrepreneurs and small business owners through name availability checks, "
                    "application preparation and registration follow-up for Business Names."
                ),
                "benefits": [
                    "Structured name search and reservation guidance",
                    "Accurate preparation of application details",
                    "Transparent progress updates through your Client Portal",
                ],
                "requirements": [
                    "# PERSONAL DETAILS",
                    "Surname",
                    "First Name",
                    "Other Name",
                    "Date of Birth (DD/MM/YYYY)",
                    "Gender",
                    "Phone Number",
                    "# RESIDENTIAL ADDRESS",
                    "State",
                    "LGA",
                    "City / Town / Village",
                    "House Number",
                    "Street Name",
                    "# BUSINESS ADDRESS",
                    "State",
                    "LGA",
                    "City / Town / Village",
                    "House Number",
                    "Street Name",
                    "# BUSINESS DETAILS",
                    "Nature of Business",
                    "Business Name 1",
                    "Business Name 2",
                    "Functional Email Address",
                ],
                "documents": [
                    "NIN Card (clear photo or scan)",
                    "Passport photograph (clear photo or scan)",
                    "Signature specimen (sign on plain white paper, snap clearly and upload)",
                ],
                "pricing_model": "fixed",
                "base_price": "40000.00",
                "currency": "NGN",
                "delivery_note": "Within 1 working day",
                "pricing_label": "₦40,000.00",
            },
            {
                "slug": "company-registration",
                "title": "Company Registration",
                "summary": "Incorporate your Private Limited Company (LTD) with structured guidance from start to certificate.",
                "description": (
                    "Designed for startups and growing enterprises requiring limited liability, "
                    "shareholding structure and formal corporate documentation."
                ),
                "benefits": [
                    "Guidance on company structure and objectives",
                    "Preparation of director, witness and object of memorandum details",
                    "Centralised document tracking in your Client Portal",
                ],
                "requirements": [
                    "# APPLICANT PERSONAL DETAILS",
                    "Surname",
                    "First Name",
                    "Other Name",
                    "Date of Birth (DD/MM/YYYY)",
                    "Gender",
                    "Phone Number",
                    "Functional Email Address",
                    "# APPLICANT HOME ADDRESS",
                    "State",
                    "LGA",
                    "City / Town / Village",
                    "House Number",
                    "Street Name",
                    "# COMPANY BUSINESS ADDRESS",
                    "State",
                    "LGA",
                    "City / Town / Village",
                    "House Number",
                    "Street Name",
                    "# COMPANY DETAILS",
                    "Nature of Business",
                    "Business Name 1",
                    "Business Name 2",
                    "# DIRECTOR INFORMATION",
                    "Director Surname",
                    "Director First Name",
                    "Director Other Name",
                    "Director Date of Birth (DD/MM/YYYY)",
                    "Director Gender",
                    "Director Nationality",
                    "Director Phone Number",
                    "Director Email Address",
                    "Director State",
                    "Director LGA",
                    "Director City / Town / Village",
                    "Director House Number",
                    "Director Street Name",
                    "Director ID Type",
                    "Director Identity Number",
                    "# WITNESS INFORMATION",
                    "Witness Surname",
                    "Witness First Name",
                    "Witness Other Name",
                    "Witness Phone Number",
                    "Witness Email Address",
                    "Witness Date of Birth (DD/MM/YYYY)",
                    "Witness State",
                    "Witness LGA",
                    "Witness City / Town / Village",
                    "Witness House Number",
                    "Witness Street Name",
                    "# OBJECT OF MEMORANDUM (What your company will do)",
                    "Object 1",
                    "Object 2",
                    "Object 3",
                    "Object 4",
                ],
                "documents": [
                    "Applicant Valid ID Card (clear photo or scan)",
                    "Applicant Signature specimen (sign on plain paper, snap clearly and upload)",
                    "Witness Valid ID Card (clear photo or scan)",
                    "Witness Signature specimen (sign on plain paper, snap clearly and upload)",
                ],
                "pricing_model": "fixed",
                "base_price": "75000.00",
                "currency": "NGN",
                "delivery_note": "Within 3 working days",
                "pricing_label": "₦75,000.00",
            },
            {
                "slug": "ngo-foundation-registration",
                "title": "NGO & Foundation Registration",
                "summary": "Register NGOs, NPOs, foundations, clubs, associations and religious organisations as Incorporated Trustees.",
                "description": (
                    "Structured CAC Incorporated Trustees registration support for NGOs, non-profit organisations (NPOs), "
                    "foundations, clubs, associations, community initiatives and religious organisations. "
                    "We guide you through name reservation, trustee documentation, mandatory newspaper publications and filing follow-up."
                ),
                "benefits": [
                    "Clear checklist covering organisation details and Board of Trustees",
                    "Guidance on mandatory national newspaper publications and governing constitution",
                    "Step-by-step progress tracking inside your Client Portal",
                ],
                "requirements": [
                    "# ORGANISATION DETAILS",
                    "Proposed Name 1 (highest priority)",
                    "Proposed Name 2",
                    "Proposed Name 3",
                    "Aims & Objectives",
                    "Official Address",
                    "Official Email Address",
                    "Official Phone Number",
                    "# BOARD OF TRUSTEE MEMBER (Repeat for each Trustee; minimum 2)",
                    "Full Name",
                    "Date of Birth (DD/MM/YYYY)",
                    "Email Address",
                    "Phone Number",
                    "Home Address",
                    "Designation (e.g. Chairman, Secretary)",
                ],
                "documents": [
                    "Valid Means of ID for each Trustee (clear photo or scan)",
                    "Passport photograph for each Trustee",
                    "Signature specimen for each Trustee (signed on plain paper, clear photo or scan)",
                    "Adopted constitution and meeting minutes (guided during processing where needed)",
                ],
                "pricing_model": "fixed",
                "base_price": "180000.00",
                "currency": "NGN",
                "delivery_note": "Approx. 20 working days",
                "pricing_label": "₦180,000.00",
            },
            {
                "slug": "annual-returns-filing",
                "title": "Annual Returns Filing",
                "summary": "Stay compliant with verified annual returns schedules and filing support.",
                "description": (
                    "Keep your registered business name, company or organisation up to date with "
                    "structured annual returns preparation and deadline tracking. Fees vary by entity type and any overdue years/penalties."
                ),
                "benefits": [
                    "Compliance reminders based on verified business records",
                    "Filing history stored inside your Client Portal",
                ],
                "requirements": [
                    "# ENTITY DETAILS",
                    "Registered Business / Company / NGO Name",
                    "RC / BN / IT Number",
                    "Years to be Filed",
                    "# CURRENT ADDRESS & CONTACT",
                    "Current Registered Address",
                    "Email Address",
                    "Phone Number",
                    "# FINANCIAL SUMMARY (for Companies & NGOs)",
                    "Statement of Affairs / Financial Report Summary",
                    "Confirmation of Current Directors / Trustees",
                ],
                "documents": [
                    "CAC Certificate of Registration",
                    "Prior Annual Returns filing receipts (if any)",
                    "Audited Financial Statement / Report (for NGOs & Companies where required)",
                ],
                "delivery_note": "Approx. 2 working days",
                "pricing_label": "Custom quotation",
            },
            {
                "slug": "post-registration-changes",
                "title": "Post-Registration Changes",
                "summary": "Update business details, directors, share capital, address or objectives smoothly.",
                "description": (
                    "Support for official updates to existing CAC records including change of address, "
                    "addition or removal of directors, and business detail amendments."
                ),
                "benefits": [
                    "Clear review of required resolutions before filing",
                    "Tracked application milestones from request to confirmation",
                ],
                "requirements": [
                    "# ENTITY DETAILS",
                    "Registered Business / Company Name",
                    "RC / BN / IT Number",
                    "Email Address",
                    "Phone Number",
                    "# REQUESTED CHANGE",
                    "Type of Change (Address / Director / Name / Share Capital / Objects)",
                    "Exact New Details to Update",
                ],
                "documents": [
                    "CAC Certificate or Status Report",
                    "Valid IDs of affected directors / proprietors",
                    "Signed resolution or authorisation letter",
                ],
                "pricing_label": "Custom quotation",
            },
            {
                "slug": "cac-documentation-status-reports",
                "title": "CAC Documentation & Status Reports",
                "summary": "Assistance obtaining status reports, certified MEMART and core corporate records.",
                "description": (
                    "Helpful when preparing for banking, tenders, compliance checks or internal record-keeping."
                ),
                "benefits": [
                    "Secure digital delivery inside your Client Portal",
                    "Centralised archive linked to your business profile",
                ],
                "requirements": [
                    "# ENTITY DETAILS",
                    "Registered Business / Company Name",
                    "RC / BN / IT Number",
                    "Document Needed (Status Report / Certified MEMART / Certificate)",
                    "Email Address",
                    "Phone Number",
                ],
                "documents": [
                    "Authorisation letter or valid director ID (where required)",
                ],
                "pricing_model": "fixed",
                "base_price": "19999.00",
                "currency": "NGN",
                "delivery_note": "Approx. 2 working days",
                "pricing_label": "₦19,999.00",
            },
        ],
    },
    {
        "slug": "nin-services",
        "title": "NIN Registration & Services",
        "short_title": "NIN Services",
        "tagline": "Clear guidance for National Identification Number processes.",
        "description": (
            "Practical assistance with enrolment guidance, data modification, detail corrections, "
            "slip retrieval and verification support following official procedures."
        ),
        "notice": (
            "All NIN services are handled within applicable official procedures. "
            "Sensitive identity data receives strict access controls and is never publicly exposed."
        ),
        "icon": "id-card",
        "services": [
            {
                "slug": "nin-enrolment-assistance",
                "title": "NIN Enrolment Assistance",
                "summary": "Step-by-step preparation and guidance for National Identification Number enrolment.",
                "description": "Prepare accurate documentation ahead of your official enrolment appointment.",
                "benefits": [
                    "Clear document readiness checklist",
                    "Guided support to avoid preventable delays",
                ],
                "requirements": ["Valid personal details and supporting identification"],
                "documents": ["Birth certificate or valid qualifying ID where required"],
                "pricing_label": "Available on consultation",
            },
            {
                "slug": "nin-data-modification",
                "title": "NIN Data Modification",
                "summary": "Guidance on updating permitted personal records accurately (baseline: first-time DOB update).",
                "description": "Structured support to review requirements and prepare accurate modification requests.",
                "benefits": ["Requirement check before submission", "Strict privacy handling"],
                "requirements": [
                    "# PERSONAL DETAILS",
                    "Full Name (as currently on NIN)",
                    "NIN Number",
                    "Phone Number",
                    "Email Address",
                    "# MODIFICATION DETAILS",
                    "Field to Modify (Date of Birth / Name / Address)",
                    "Current Value",
                    "Correct New Value",
                ],
                "documents": [
                    "NIN Slip / Card (clear photo or scan)",
                    "Sworn Affidavit / Age Declaration (where required)",
                    "Valid supporting government ID / birth certificate",
                ],
                "pricing_model": "fixed",
                "base_price": "68000.00",
                "currency": "NGN",
                "delivery_note": "Approx. 8 working days",
                "pricing_label": "₦68,000.00",
            },
            {
                "slug": "nin-personal-details-correction",
                "title": "Personal Details Correction",
                "summary": "Assistance preparing corrections for names, date of birth or supporting personal details.",
                "description": "Follow official procedures carefully to reduce errors and resubmissions.",
                "benefits": ["Document verification checklist", "Guided status tracking"],
                "requirements": ["Summary of incorrect vs. accurate details"],
                "documents": ["Affidavit or official supporting documents as required"],
                "pricing_label": "Available on consultation",
            },
            {
                "slug": "nin-address-contact-updates",
                "title": "Address & Contact Updates",
                "summary": "Support updating contact phone numbers and residential address records.",
                "description": "Keep your identity records aligned with your current contact details.",
                "benefits": ["Simple requirement review", "Confidential record handling"],
                "requirements": ["Current and updated contact or address details"],
                "documents": ["Proof of address or ID where required"],
                "pricing_label": "Available on consultation",
            },
            {
                "slug": "nin-slip-retrieval-reprinting",
                "title": "NIN Slip Retrieval & Reprinting",
                "summary": "Assistance retrieving and reprinting your official NIN slip securely.",
                "description": "Regain access to your NIN slip through proper verification procedures.",
                "benefits": ["Secure handling of identity information", "Convenient pickup or digital support"],
                "requirements": ["Verified identity details and authorisation"],
                "documents": ["Supporting identification where required"],
                "pricing_label": "Available on consultation",
            },
            {
                "slug": "nin-verification-assistance",
                "title": "NIN Verification Assistance",
                "summary": "Guided assistance confirming identity record status within approved procedures.",
                "description": "Support resolving verification questions for business or personal documentation.",
                "benefits": ["Practical troubleshooting guidance", "NDPA-conscious privacy practices"],
                "requirements": ["Purpose of verification and authorised request details"],
                "documents": ["Supporting identity record where required"],
                "pricing_label": "Available on consultation",
            },
        ],
    },
    {
        "slug": "trademark-ip",
        "title": "Trademark & Intellectual Property",
        "short_title": "Trademark & IP",
        "tagline": "Protect the brand identity you are building.",
        "description": (
            "Search, prepare and track trademark applications and renewals with clear "
            "guidance throughout the process."
        ),
        "notice": (
            "Trademark registration is handled through the relevant government authority, not CAC. "
            "Lukexx Technology provides assistance and support rather than claiming to be the "
            "registration authority or offering unqualified legal advice."
        ),
        "icon": "shield",
        "services": [
            {
                "slug": "trademark-name-search",
                "title": "Trademark Name Search",
                "summary": "Check proposed brand names before investing heavily in marketing or packaging.",
                "description": "Practical preliminary search support to help evaluate name availability in your class.",
                "benefits": ["Informed branding decisions", "Reduced risk of conflicting names"],
                "requirements": ["Proposed brand name", "Intended goods or services category"],
                "documents": ["Brand logo file if conducting a device mark search"],
                "pricing_label": "Available on consultation",
            },
            {
                "slug": "trademark-availability-search",
                "title": "Trademark Availability Search",
                "summary": "Structured search assistance across relevant trademark classes.",
                "description": "Understand potential conflicts prior to filing your formal application.",
                "benefits": ["Clear summary report", "Class selection guidance"],
                "requirements": ["Mark name/logo and business activity description"],
                "documents": ["High-resolution logo artwork where applicable"],
                "pricing_label": "Available on consultation",
            },
            {
                "slug": "trademark-registration",
                "title": "Trademark Registration",
                "summary": "End-to-end application assistance to protect your brand name or logo.",
                "description": "We prepare documentation, assist with submission through the relevant authority and track status milestones.",
                "benefits": ["Structured filing checklist", "Centralised documentation in your Client Portal"],
                "requirements": [
                    "# BRAND DETAILS",
                    "Brand Name / Wordmark / Slogan",
                    "Type of Mark (Wordmark / Logo / Both)",
                    "Class of Goods or Services (describe what your brand sells/does)",
                    "# APPLICANT DETAILS",
                    "Applicant Full Name or Company Name",
                    "Email Address",
                    "Phone Number",
                    "Full Contact Address",
                ],
                "documents": [
                    "High-resolution Logo artwork (if registering a logo)",
                    "Valid Means of ID or CAC Certificate",
                    "Signed authorisation / power of attorney (guided during processing)",
                ],
                "pricing_model": "fixed",
                "base_price": "55000.00",
                "currency": "NGN",
                "delivery_note": "Approx. 10 working days",
                "pricing_label": "₦55,000.00",
            },
            {
                "slug": "trademark-application-assistance",
                "title": "Trademark Application Assistance",
                "summary": "Practical support preparing, organising and following up on trademark filings.",
                "description": "Ideal for founders who want clear guidance across documentation and status updates.",
                "benefits": ["Organised record keeping", "Prompt status notifications"],
                "requirements": ["Application details and mark specifications"],
                "documents": ["Supporting authorisation and brand files"],
                "pricing_label": "Custom quotation",
            },
            {
                "slug": "trademark-renewal-support",
                "title": "Trademark Renewal Support",
                "summary": "Timely assistance keeping existing trademark protections current.",
                "description": "Review renewal requirements early and track progress through completion.",
                "benefits": ["Structured deadline tracking", "Reduced risk of lapsed protection"],
                "requirements": ["Existing trademark details and class information"],
                "documents": ["Previous registration certificate or reference"],
                "pricing_label": "Custom quotation",
            },
            {
                "slug": "trademark-status-tracking",
                "title": "Trademark Documentation & Status Tracking",
                "summary": "Organised tracking and documentation management for ongoing IP applications.",
                "description": "Keep acknowledgements, notices and certificates stored cleanly in one place.",
                "benefits": ["Easy client portal access", "Structured milestone updates"],
                "requirements": ["Existing filing reference details"],
                "documents": ["Copies of prior correspondence where available"],
                "pricing_label": "Available on consultation",
            },
        ],
    },
    {
        "slug": "website-digital",
        "title": "Website Development & Digital Growth",
        "short_title": "Web & Digital",
        "tagline": "Modern websites and growth systems built for credibility.",
        "description": (
            "From business websites, e-commerce stores and custom web applications to "
            "SEO, local visibility and digital marketing."
        ),
        "notice": None,
        "icon": "globe",
        "services": [
            {
                "slug": "business-website-development",
                "title": "Business Website Development",
                "summary": "Fast, responsive corporate websites that turn visitors into genuine enquiries.",
                "description": "Custom-designed websites aligned with your brand identity, built mobile-first with clear calls to action.",
                "benefits": ["Responsive across phones, tablets and desktops", "Search-friendly structure", "Easy enquiry and WhatsApp integration"],
                "requirements": ["Business overview, services and brand assets", "Preferred pages and goals"],
                "documents": ["Logo, brand colours and approved copy/media"],
                "pricing_label": "Custom quotation (consultation first)",
            },
            {
                "slug": "ecommerce-website-development",
                "title": "E-commerce Website Development",
                "summary": "Online stores designed for smooth product discovery, checkout and order management.",
                "description": "Sell products or digital goods confidently with organised catalogues and payment integration.",
                "benefits": ["Mobile-friendly checkout flow", "Manageable product catalogue", "Payment gateway readiness"],
                "requirements": ["Product categories, pricing approach and delivery workflow"],
                "documents": ["Product imagery and descriptions"],
                "pricing_label": "Custom quotation",
            },
            {
                "slug": "web-application-development",
                "title": "Web Application Development",
                "summary": "Custom portals, booking systems and workflow tools tailored to your operations.",
                "description": "Built cleanly with secure authentication, role permissions and scalable relational databases.",
                "benefits": ["Tailored to real business processes", "Secure role-based architecture", "Maintainable modular codebase"],
                "requirements": ["Functional goals, user roles and key workflows"],
                "documents": ["Existing process notes or requirements brief"],
                "pricing_label": "Consultation first",
            },
            {
                "slug": "portfolio-and-landing-pages",
                "title": "Portfolio, Landing Pages & Redesigns",
                "summary": "Focused personal sites, campaign landing pages and modern redesigns.",
                "description": "Elevate outdated websites or launch targeted offers with clarity and speed.",
                "benefits": ["Strong visual hierarchy", "Improved mobile experience", "Clear conversion focus"],
                "requirements": ["Current URL (for redesign) or campaign goal"],
                "documents": ["Brand assets and key message points"],
                "pricing_label": "Custom quotation",
            },
            {
                "slug": "website-maintenance-hosting",
                "title": "Website Maintenance, Domain & Hosting Setup",
                "summary": "Ongoing updates, security checks, domain configuration and hosting guidance.",
                "description": "Keep your website dependable, secure and up to date after launch.",
                "benefits": ["Peace-of-mind technical support", "Reliable DNS and SSL configuration"],
                "requirements": ["Domain/hosting details and site overview"],
                "documents": ["Authorised access instructions (never shared insecurely)"],
                "pricing_label": "Custom quotation",
            },
            {
                "slug": "seo-and-digital-marketing",
                "title": "SEO & Digital Marketing",
                "summary": "Local SEO, Google Business Profile optimisation, social media and ad campaigns.",
                "description": "Increase relevant visibility through structured search optimisation, content strategy and targeted campaigns.",
                "benefits": ["Practical local search visibility", "Aligned content and promotion strategy", "Clear performance reporting"],
                "requirements": ["Target audience, location and business goals"],
                "documents": ["Existing website/social profile links"],
                "pricing_label": "Consultation first",
            },
        ],
    },
    {
        "slug": "business-consultancy",
        "title": "Business Strategy, Development & Consultancy",
        "short_title": "Consultancy",
        "tagline": "Practical structure and clarity for every business stage.",
        "description": (
            "Business planning, feasibility, compliance advisory, branding, customer "
            "acquisition and ongoing performance improvement."
        ),
        "notice": None,
        "icon": "compass",
        "services": [
            {
                "slug": "business-plan-and-feasibility",
                "title": "Business Planning & Feasibility",
                "summary": "Business plans, business models, idea assessments and feasibility studies.",
                "description": "Turn raw ideas into structured, realistic plans with clear milestones and priorities.",
                "benefits": ["Objective assessment of opportunities and risks", "Clear execution roadmap"],
                "requirements": ["Business idea summary, target market and goals"],
                "documents": ["Existing notes or financial assumptions if any"],
                "pricing_label": "Consultation first",
            },
            {
                "slug": "registration-compliance-advisory",
                "title": "Business Structure & Compliance Advisory",
                "summary": "Choose the right structure and understand your ongoing documentation obligations.",
                "description": "Practical guidance before you register, scale or reorganise your enterprise.",
                "benefits": ["Informed structure selection", "Clear compliance roadmap"],
                "requirements": ["Current or proposed business setup"],
                "documents": ["Existing registration records if applicable"],
                "pricing_label": "Consultation first",
            },
            {
                "slug": "branding-and-business-identity",
                "title": "Branding & Business Identity",
                "summary": "Naming assistance, brand positioning, identity development and business profiles.",
                "description": "Build a cohesive, trustworthy presence across digital and offline touchpoints.",
                "benefits": ["Clear positioning that sets you apart", "Consistent corporate identity"],
                "requirements": ["Business mission, audience and brand preferences"],
                "documents": ["Existing brand materials if any"],
                "pricing_label": "Custom quotation",
            },
            {
                "slug": "marketing-customer-acquisition",
                "title": "Marketing & Customer Acquisition Strategy",
                "summary": "Practical positioning, promotion and customer acquisition plans.",
                "description": "Focus effort on the channels and messaging most likely to reach your audience.",
                "benefits": ["Focused marketing priorities", "Clear action steps"],
                "requirements": ["Products/services, current channels and growth targets"],
                "documents": ["Prior campaign summaries if available"],
                "pricing_label": "Consultation first",
            },
            {
                "slug": "business-growth-management",
                "title": "Business Growth & Process Improvement",
                "summary": "Performance reviews, process improvement and ongoing development support.",
                "description": "Strengthen operations so your business can grow sustainably without unnecessary chaos.",
                "benefits": ["Identify operational bottlenecks", "Track goals and milestones clearly"],
                "requirements": ["Current workflow overview and growth objectives"],
                "documents": ["Relevant operational outlines where available"],
                "pricing_label": "Consultation first",
            },
        ],
    },
]

JOURNEY_STAGES = [
    {
        "number": "01",
        "title": "Idea Stage",
        "summary": "Shape raw concepts into workable business models with objective guidance.",
        "needs": ["Idea assessment", "Feasibility checks", "Startup advisory"],
        "related_category": "business-consultancy",
        "related_label": "Business Consultancy",
    },
    {
        "number": "02",
        "title": "Startup Stage",
        "summary": "Build your foundation with proper planning, branding and legal registration.",
        "needs": ["Business plan", "Brand identity", "CAC & Trademark support"],
        "related_category": "cac-registration",
        "related_label": "CAC Registration",
    },
    {
        "number": "03",
        "title": "Establishment Stage",
        "summary": "Launch a credible digital presence that builds trust from day one.",
        "needs": ["Business website", "Domain & hosting", "Local visibility"],
        "related_category": "website-digital",
        "related_label": "Web & Digital",
    },
    {
        "number": "04",
        "title": "Growth Stage",
        "summary": "Attract more customers with focused marketing and digital systems.",
        "needs": ["SEO & Google Business", "Digital marketing", "Acquisition strategy"],
        "related_category": "website-digital",
        "related_label": "SEO & Digital Growth",
    },
    {
        "number": "05",
        "title": "Sustainability Stage",
        "summary": "Protect compliance, refine operations and review progress consistently.",
        "needs": ["Annual returns tracking", "Process improvement", "Growth reviews"],
        "related_category": "cac-registration",
        "related_label": "Compliance & Returns",
    },
]

HOW_IT_WORKS = [
    {"step": "1", "title": "Explore Services", "text": "Browse clear categories to find the support your business needs right now."},
    {"step": "2", "title": "Create an Account", "text": "Register in minutes with just your name, email, phone and password."},
    {"step": "3", "title": "Submit an Application", "text": "Complete a guided request and upload required documents securely."},
    {"step": "4", "title": "Track Progress", "text": "Follow status updates, messages, invoices and deliverables in one portal."},
    {"step": "5", "title": "Receive Your Service", "text": "Download completed deliverables and keep your business records organised."},
]

HOME_FAQS = [
    {
        "q": "Can I request a service even if my business is not registered yet?",
        "a": "Yes. You can create a client account without adding a business profile, and our platform supports both proposed (unregistered) and officially registered businesses.",
    },
    {
        "q": "Do the five business journey stages restrict which services I can apply for?",
        "a": "No. The business journey stages are there purely to guide you. You can apply for any service from any category regardless of your current stage.",
    },
    {
        "q": "Is Lukexx Technology the Corporate Affairs Commission (CAC) or Trademark Registry?",
        "a": "No. Lukexx Technology is an independent business support and digital solutions company providing professional assistance and guidance. Official registrations are processed through the relevant government authorities.",
    },
    {
        "q": "How do payments work on the platform?",
        "a": "Services use fixed pricing, custom quotations, or consultation-first proposals depending on the service. Both online payments and manual bank transfers with staff verification will be supported.",
    },
    {
        "q": "How are my identity and business documents protected?",
        "a": "Uploaded documents are stored privately and accessed only by authorised staff and the account owner through permission-checked routes. They are never placed at public URLs.",
    },
]

# Testimonials remain intentionally empty until genuine, approved testimonials are supplied.
APPROVED_TESTIMONIALS = []


def get_service_by_slug(slug: str):
    """Find a single service and its parent category by slug."""
    for category in SERVICE_CATEGORIES:
        for service in category["services"]:
            if service["slug"] == slug:
                return category, service
    return None, None
