"""Unified Role-Based Access Control (RBAC) for all 6 Property-Mate user roles."""

from __future__ import annotations

from typing import Dict, Set

from database.models import UserRole

# Canonical capability keys across the unified 20-section workspace
ROLE_CAPABILITIES: Dict[str, Set[str]] = {
    "customer": {
        "dashboard",
        "my_properties",
        "document_manager",
        "upload_documents",
        "ai_analysis",
        "property_intelligence",
        "record_comparison",
        "chronology",
        "ai_assistant",
        "language_centre",
        "complete_reports",
        "security_audit",
        "settings",
    },
    "lawyer": {
        "dashboard",
        "my_properties",
        "document_manager",
        "upload_documents",
        "ai_analysis",
        "property_intelligence",
        "record_comparison",
        "chronology",
        "ai_assistant",
        "language_centre",
        "complete_reports",
        "client_management",
        "lawyer_review",
        "team_collaboration",
        "analytics",
        "evaluation_models",
        "security_audit",
        "settings",
    },
    "consultant": {
        "dashboard",
        "my_properties",
        "document_manager",
        "upload_documents",
        "ai_analysis",
        "property_intelligence",
        "record_comparison",
        "chronology",
        "ai_assistant",
        "language_centre",
        "complete_reports",
        "client_management",
        "real_estate_portfolio",
        "team_collaboration",
        "analytics",
        "evaluation_models",
        "security_audit",
        "settings",
    },
    "builder": {
        "dashboard",
        "my_properties",
        "document_manager",
        "upload_documents",
        "ai_analysis",
        "property_intelligence",
        "record_comparison",
        "chronology",
        "ai_assistant",
        "language_centre",
        "complete_reports",
        "real_estate_portfolio",
        "team_collaboration",
        "analytics",
        "evaluation_models",
        "security_audit",
        "settings",
    },
    "enterprise_admin": {
        "dashboard",
        "my_properties",
        "document_manager",
        "upload_documents",
        "ai_analysis",
        "property_intelligence",
        "record_comparison",
        "chronology",
        "ai_assistant",
        "language_centre",
        "complete_reports",
        "client_management",
        "lawyer_review",
        "real_estate_portfolio",
        "team_collaboration",
        "analytics",
        "evaluation_models",
        "security_audit",
        "settings",
        "administration",
    },
    "platform_admin": {
        "dashboard",
        "my_properties",
        "document_manager",
        "upload_documents",
        "ai_analysis",
        "property_intelligence",
        "record_comparison",
        "chronology",
        "ai_assistant",
        "language_centre",
        "complete_reports",
        "client_management",
        "lawyer_review",
        "real_estate_portfolio",
        "team_collaboration",
        "analytics",
        "evaluation_models",
        "security_audit",
        "settings",
        "administration",
    },
}

ROLE_LABELS: Dict[str, str] = {
    "user": "Customer",
    "customer": "Customer",
    "lawyer": "Lawyer",
    "consultant": "Consultant / Agent",
    "builder": "Builder / Developer",
    "enterprise_admin": "Enterprise Administrator",
    "admin": "Platform Administrator",
    "platform_admin": "Platform Administrator",
}


def canonical_role(role: UserRole | str) -> str:
    raw = role.value if isinstance(role, UserRole) else str(role)
    if raw == "user":
        return "customer"
    if raw == "admin":
        return "platform_admin"
    return raw if raw in ROLE_CAPABILITIES else "customer"


def has_capability(role: UserRole | str, capability: str) -> bool:
    return capability in ROLE_CAPABILITIES.get(canonical_role(role), set())


def is_admin_role(role: UserRole | str) -> bool:
    return canonical_role(role) in {"enterprise_admin", "platform_admin"}


def role_display_name(role: UserRole | str) -> str:
    raw = role.value if isinstance(role, UserRole) else str(role)
    return ROLE_LABELS.get(raw, raw.title())
