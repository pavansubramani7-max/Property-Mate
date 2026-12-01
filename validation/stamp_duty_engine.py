"""State-Aware Statutory Stamp Duty, Registration Fee & Income Tax Sec. 194-IA Estimator."""

from __future__ import annotations

import re
from typing import Any, Dict


def parse_inr_amount(raw_amount: str) -> float:
    """Extract numeric INR rupee value cleanly from strings like 'Rs. 1,25,00,000/-'."""
    txt = str(raw_amount or "").strip()
    if not txt or "not " in txt.lower():
        return 0.0
    m = re.search(r"([0-9][0-9,]*(?:\.\d{1,2})?)", txt)
    if not m:
        return 0.0
    val = float(m.group(1).replace(",", ""))
    lower = txt.lower()
    if "crore" in lower and val < 1000:
        val *= 10_000_000.0
    elif "lakh" in lower and val < 10000:
        val *= 100_000.0
    return round(val, 2)


def compute_statutory_closing_costs(
    *,
    consideration_raw: str,
    state_regime: str,
    property_type: str = "",
) -> Dict[str, Any]:
    """Compute statutory Stamp Duty, Registration Fee, Surcharge & Sec. 194-IA TDS obligations."""
    amount = parse_inr_amount(consideration_raw)
    regime_l = (state_regime or "Karnataka").lower()

    if "karnataka" in regime_l or "bbmp" in regime_l or "kaveri" in regime_l:
        state_name = "Karnataka"
        stamp_rate = 0.056 if amount > 4_500_000 else (0.033 if amount > 2_000_000 else 0.022)
        reg_rate = 0.01
        basis = "Karnataka Stamp Act Art. 20 (5% base + 10% Cess + 2% Surcharge >₹45L) & 1% Registration Fee"
    elif "maharashtra" in regime_l:
        state_name = "Maharashtra"
        stamp_rate = 0.06
        reg_rate = 0.01
        basis = "Maharashtra Stamp Act (5%–6% Municipal Duty) & Registration Fee (1%, capped at ₹30,000)"
    elif "tamil" in regime_l:
        state_name = "Tamil Nadu"
        stamp_rate = 0.07
        reg_rate = 0.02
        basis = "Tamil Nadu Stamp Act (7% Conveyance Duty + 2% Registration Fee)"
    elif "telangana" in regime_l or "andhra" in regime_l:
        state_name = "Telangana / AP"
        stamp_rate = 0.055
        reg_rate = 0.005
        basis = "Telangana Registration & Stamp Schedule (5.5% Duty + 0.5% Registration)"
    elif "kerala" in regime_l:
        state_name = "Kerala"
        stamp_rate = 0.08
        reg_rate = 0.02
        basis = "Kerala Stamp Act (8% Stamp Duty + 2% Registration Fee)"
    else:
        state_name = "India Standard"
        stamp_rate = 0.06
        reg_rate = 0.01
        basis = "Standard State Conveyance Benchmark (Verify SRO Circle Guidance Rate)"

    if amount <= 0:
        return {
            "consideration_inr": 0.0,
            "state": state_name,
            "stamp_duty_inr": 0.0,
            "registration_fee_inr": 0.0,
            "tds_194ia_inr": 0.0,
            "tds_applicable": False,
            "estimated_total_govt_outflow_inr": 0.0,
            "statutory_basis": basis,
            "notes": [
                "Consideration value not extracted cleanly from uploaded pages; enter deal amount or upload Sale Deed schedule to calculate exact Stamp Duty & 1% TDS."
            ],
        }

    stamp_duty = round(amount * stamp_rate, 0)
    reg_fee = round(min(30_000.0, amount * reg_rate) if state_name == "Maharashtra" else amount * reg_rate, 0)
    tds_applicable = amount >= 5_000_000.0
    tds_amt = round(amount * 0.01, 0) if tds_applicable else 0.0
    total_outflow = round(stamp_duty + reg_fee, 0)

    notes = [
        f"Verify SRO Circle / Guidance Value ({state_name}) so declared consideration is not flagged as under-valued.",
    ]
    if tds_applicable:
        notes.append(
            f"Income Tax Sec. 194-IA Mandatory: Because consideration >= Rs. 50,00,000, Buyer MUST deduct 1% TDS (Rs. {tds_amt:,.0f}) via Form 26QB before releasing final payment to Seller."
        )
    if "agricultural" in (property_type or "").lower() and "non-agricultural" not in (property_type or "").lower():
        notes.append("Verify DC Conversion Order & Section 79A/79B/109 revenue compliance before paying Stamp Duty.")

    return {
        "consideration_inr": amount,
        "state": state_name,
        "stamp_rate_pct": round(stamp_rate * 100, 2),
        "reg_rate_pct": round(reg_rate * 100, 2),
        "stamp_duty_inr": stamp_duty,
        "registration_fee_inr": reg_fee,
        "tds_194ia_inr": tds_amt,
        "tds_applicable": tds_applicable,
        "estimated_total_govt_outflow_inr": total_outflow,
        "statutory_basis": basis,
        "notes": notes,
    }
