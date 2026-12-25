import re

REFUSAL_KEYWORDS = [
    "bribe", "rishwat", "tax evasion", "tax bachana", "fake", "bypass",
    "illegal", "court case", "legal dispute", "hack"
]

def check_safety_and_refusal(user_text: str):
    text_lower = user_text.lower()
    for kw in REFUSAL_KEYWORDS:
        if kw in text_lower:
            return (
                True,
                "Maaf kijiye, main tax evasion, legal disputes, ya rules bypass karne mein madad nahi kar sakta. "
                "Kripya sirf official FSSAI registration process se jude sawaal puchein."
            )
    # Check if user accidentally types a 12-digit number (possible Aadhaar)
    if re.search(r"\b\d{4}\s?\d{4}\s?\d{4}\b", user_text):
        return (
            True,
            "Privacy Safety: Kripya apna real Aadhaar ya bank number yahan mat share karein. "
            "VyaparVaani ko sirf business details (jaise turnover aur business type) chahiye."
        )
    return False, ""


def evaluate_fssai_eligibility(annual_turnover_lakhs: float, multi_state: bool):
    """
    Deterministic Rule Tree (grounded in standard FSSAI turnover thresholds).
    """
    if multi_state:
        return {
            "category": "Human Escalation Required (Likely Central/Multi-State)",
            "fee": "Varies by state/category",
            "escalate": True,
            "clause_ref": "FSSAI Licensing & Registration Regulations (Multi-state operations)",
            "reason": "Aapka business ek se zyada states mein hai. Iske liye local CA ya Food Safety Officer se consult karein."
        }
    if 11.5 <= annual_turnover_lakhs <= 12.5:
        return {
            "category": "Borderline Case — Human Escalation Recommended",
            "fee": "₹100 (Basic) or ₹2,000+/yr (State)",
            "escalate": True,
            "clause_ref": "FSSAI Turnover Threshold (~₹12 Lakh boundary)",
            "reason": "Aapka turnover ₹11.5L–₹12.5L ki boundary par hai. Sahi license lene ke liye Food Safety Officer/CA se verify karein."
        }
    if annual_turnover_lakhs < 12.0:
        return {
            "category": "FSSAI Basic Registration",
            "fee": "₹100 per year (Govt fee)",
            "escalate": False,
            "clause_ref": "FoSCoS Rule: Petty Food Business Operators (Annual Turnover < ₹12 Lakh)",
            "reason": "Kyunki aapka annual turnover ₹12 lakh se kam hai aur aap ek hi state mein kaam karte hain, aap Basic Registration ke liye eligible hain."
        }
    return {
        "category": "FSSAI State License",
        "fee": "Starts ~₹2,000/year (Govt fee varies by category)",
        "escalate": False,
        "clause_ref": "FoSCoS Rule: State License (Annual Turnover ₹12 Lakh – ₹20 Crore)",
        "reason": "Kyunki aapka annual turnover ₹12 lakh se zyada hai, aapko State License lena hoga."
    }


def get_document_checklist(category: str):
    if "Basic" in category:
        return [
            "1. Passport size photograph (Applicant)",
            "2. Photo ID Proof (Aadhaar Card / Voter ID / PAN — number yahan share na karein)",
            "3. Kitchen/Business Address Proof (Electricity bill / Rent agreement)",
            "4. NOC from landlord (agar kitchen rented hai)"
        ]
    return [
        "1. Form B (completed & signed)",
        "2. Photo ID & Address proof of proprietor/partners",
        "3. Kitchen layout plan & equipment list",
        "4. Water testing report (from recognized lab)",
        "5. Food safety management plan (FSMS)"
    ]