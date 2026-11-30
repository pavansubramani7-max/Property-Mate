"""Document category catalogue and multi-document relationship management."""

from __future__ import annotations

from typing import Dict, List

from database.models import DocumentCategoryInfo
from database.user_repository import UserRepository

DEFAULT_DOCUMENT_CATALOGUE: List[DocumentCategoryInfo] = [
    # Ownership and deed documents
    DocumentCategoryInfo(name="Sale Deed", group="Ownership and deed documents", description="Records transfer of property ownership from seller to buyer."),
    DocumentCategoryInfo(name="Mother Deed / Parent Deed", group="Ownership and deed documents", description="Traces the historical chain of title and prior ownership."),
    DocumentCategoryInfo(name="Gift Deed", group="Ownership and deed documents", description="Transfers property ownership voluntarily without monetary consideration."),
    DocumentCategoryInfo(name="Partition Deed", group="Ownership and deed documents", description="Divides jointly held or ancestral property among co-owners."),
    DocumentCategoryInfo(name="Release Deed", group="Ownership and deed documents", description="Relinquishes a co-owner's or claimant's share in favour of another."),
    DocumentCategoryInfo(name="Agreement of Sale", group="Ownership and deed documents", description="Captures agreed terms and price prior to executing a final Sale Deed."),
    DocumentCategoryInfo(name="Will Deed", group="Ownership and deed documents", description="Testamentary document stating property disposition after the testator's lifetime."),
    DocumentCategoryInfo(name="General Power of Attorney", group="Ownership and deed documents", description="Authorizes an agent to act on the property owner's behalf as stated."),
    DocumentCategoryInfo(name="Joint Development Agreement", group="Ownership and deed documents", description="Agreement between landowner and developer for joint construction."),
    # Khata and municipal documents
    DocumentCategoryInfo(name="A-Khata Certificate", group="Khata and municipal documents", description="Municipal property tax assessment record for properties compliant with planning norms."),
    DocumentCategoryInfo(name="B-Khata Certificate", group="Khata and municipal documents", description="Separate municipal tax register entry for properties awaiting regularization."),
    DocumentCategoryInfo(name="E-Khata Certificate", group="Khata and municipal documents", description="Digitally issued municipal Khata record."),
    DocumentCategoryInfo(name="Khata Extract", group="Khata and municipal documents", description="Detailed municipal extract listing property dimensions, tax, and assessment entries."),
    DocumentCategoryInfo(name="Khata Transfer Records", group="Khata and municipal documents", description="Record of mutation of municipal Khata from previous owner to new owner."),
    DocumentCategoryInfo(name="Property Tax Receipts", group="Khata and municipal documents", description="Receipts evidencing municipal property tax payments."),
    # Registration documents
    DocumentCategoryInfo(name="Encumbrance Certificate (EC)", group="Registration documents", description="Sub-registrar record of registered transactions and charges for a search period."),
    DocumentCategoryInfo(name="Form 15 EC", group="Registration documents", description="EC issued when registered transactions or encumbrances exist during the search period."),
    DocumentCategoryInfo(name="Form 16 EC", group="Registration documents", description="Nil-encumbrance certificate indicating no registered transactions in the search period."),
    DocumentCategoryInfo(name="Registration Receipt", group="Registration documents", description="Acknowledgement receipt issued upon document presentation/registration."),
    DocumentCategoryInfo(name="Stamp Duty Receipt", group="Registration documents", description="Proof of stamp duty payment for property instrument registration."),
    # Land and survey documents
    DocumentCategoryInfo(name="RTC / Pahani", group="Land and survey documents", description="Record of Rights, Tenancy and Crops maintained by the revenue department."),
    DocumentCategoryInfo(name="Mutation Register Extract", group="Land and survey documents", description="Revenue mutation order updating land records after transfer or inheritance."),
    DocumentCategoryInfo(name="11E Sketch", group="Land and survey documents", description="Survey sketch required for subdivision or transfer of a portion of agricultural land."),
    DocumentCategoryInfo(name="Survey Sketch", group="Land and survey documents", description="Official sketch showing survey boundaries and dimensions."),
    DocumentCategoryInfo(name="Tippani", group="Land and survey documents", description="Original field survey measurement book sketch for a survey number."),
    DocumentCategoryInfo(name="Atlas", group="Land and survey documents", description="Compiled village/survey map sheet showing adjoining survey numbers."),
    DocumentCategoryInfo(name="Phodi / Durasti Records", group="Land and survey documents", description="Records of official land subdivision (phodi) and boundary rectification (durasti)."),
    DocumentCategoryInfo(name="Land Conversion Order", group="Land and survey documents", description="DC conversion order permitting agricultural land to be used for non-agricultural purposes."),
    # Building and supporting documents
    DocumentCategoryInfo(name="Building Plan Approval", group="Building and supporting documents", description="Sanctioned building layout/plan approved by planning or municipal authority."),
    DocumentCategoryInfo(name="Occupancy Certificate", group="Building and supporting documents", description="Municipal/authority certificate confirming building completion for safe occupation."),
    DocumentCategoryInfo(name="Completion Certificate", group="Building and supporting documents", description="Certificate confirming construction completed as per sanctioned plan."),
    DocumentCategoryInfo(name="RERA Certificate", group="Building and supporting documents", description="Real Estate Regulatory Authority project registration certificate."),
    DocumentCategoryInfo(name="Affidavit", group="Building and supporting documents", description="Sworn written declaration made before an authorized officer or notary."),
    DocumentCategoryInfo(name="Family Tree", group="Building and supporting documents", description="Genealogical record (Vamshavruksha) showing legal family relationships."),
    DocumentCategoryInfo(name="Legal Heir Certificate", group="Building and supporting documents", description="Document identifying surviving legal heirs of a deceased person."),
    DocumentCategoryInfo(name="NOC", group="Building and supporting documents", description="No Objection Certificate issued by a relevant authority, society, or lender."),
    DocumentCategoryInfo(name="Indemnity Bond", group="Building and supporting documents", description="Undertaking to compensate for specified losses or title defects."),
]


def get_document_catalogue(repo: UserRepository | None = None) -> List[DocumentCategoryInfo]:
    """Return built-in catalogue plus any admin-configured custom categories."""
    items = list(DEFAULT_DOCUMENT_CATALOGUE)
    if repo is not None:
        for custom in repo.get_custom_categories():
            name = custom.get("name", "").strip()
            if name and not any(d.name.lower() == name.lower() for d in items):
                items.append(
                    DocumentCategoryInfo(
                        name=name,
                        group=custom.get("group", "Custom categories"),
                        description=custom.get("description", "Administrator-configured category."),
                    )
                )
    return items


def get_categories_by_group(repo: UserRepository | None = None) -> Dict[str, List[DocumentCategoryInfo]]:
    grouped: Dict[str, List[DocumentCategoryInfo]] = {}
    for item in get_document_catalogue(repo):
        grouped.setdefault(item.group, []).append(item)
    return grouped


def get_all_category_names(repo: UserRepository | None = None) -> List[str]:
    return [item.name for item in get_document_catalogue(repo)]
