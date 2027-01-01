"""Shared helpers for formatting service requirements into copyable/editable templates."""


def build_requirements_template(
    *,
    title: str,
    requirements: list[str] | None = None,
    documents: list[str] | None = None,
) -> str:
    """Build a clean, copy-ready and editable template with one detail per line."""
    lines: list[str] = [f"=== {title.upper()} ===", ""]

    reqs = [r.strip() for r in (requirements or []) if r and r.strip()]
    if reqs:
        counter = 0
        for req in reqs:
            # Lines starting with "#" are section headings (no number, blank line before)
            if req.startswith("#"):
                if lines and lines[-1] != "":
                    lines.append("")
                lines.append(req.lstrip("#").strip())
                lines.append("")
                continue
            counter += 1
            if req.endswith(":"):
                lines.append(f"{counter}. {req} ")
            else:
                lines.append(f"{counter}. {req}: ")
        lines.append("")

    docs = [d.strip() for d in (documents or []) if d and d.strip()]
    if docs:
        lines.append("SUPPORTING DOCUMENTS TO UPLOAD:")
        for doc in docs:
            lines.append(f"- [ ] {doc}")
        lines.append("")

    if not reqs and not docs:
        lines.append("Describe what you need:")
        lines.append("")

    return "\n".join(lines).strip()


def _normalize_ws(text: str) -> str:
    return " ".join((text or "").split()).strip().lower()


def is_unfilled_template(submitted_text: str, blank_template: str) -> bool:
    """Return True if the user submitted empty text or the unmodified blank template."""
    clean_submitted = (submitted_text or "").strip()
    if not clean_submitted:
        return True
    if blank_template and _normalize_ws(clean_submitted) == _normalize_ws(blank_template):
        return True
    return False
