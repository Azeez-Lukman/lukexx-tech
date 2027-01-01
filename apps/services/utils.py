"""Shared helpers for formatting service requirements into copyable/editable templates."""


def build_requirements_template(
    *,
    title: str,
    requirements: list[str] | None = None,
    documents: list[str] | None = None,
) -> str:
    """Build a clean, copy-ready and editable submission template for any service."""
    lines: list[str] = [f"=== {title.upper()} ===", ""]

    reqs = [r.strip() for r in (requirements or []) if r and r.strip()]
    if reqs:
        lines.append("REQUIRED DETAILS:")
        for idx, req in enumerate(reqs, start=1):
            lines.append(f"{idx}. {req}")
            lines.append("   Answer: ")
        lines.append("")

    docs = [d.strip() for d in (documents or []) if d and d.strip()]
    if docs:
        lines.append("DOCUMENTS TO UPLOAD:")
        for doc in docs:
            lines.append(f"- [ ] {doc}")
        lines.append("")

    if not reqs and not docs:
        lines.append("Describe what you need:")
        lines.append("")

    return "\n".join(lines).strip()
