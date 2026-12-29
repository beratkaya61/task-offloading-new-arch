"""Conservative text-evidence checks for structured Turkish workflow predictions."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from task_offloading.semantic.workflow_contract import ContractStatus, WorkflowIntent


def normalized(text: str) -> str:
    return "".join(
        ch for ch in unicodedata.normalize("NFKD", text.casefold().replace("ı", "i"))
        if not unicodedata.combining(ch)
    )


TIERS = {
    "device": r"\b(?:cihaz\w*|yerel\w*|kaynak\s+cihaz\w*|burada\w*)\b",
    "edge": r"\b(?:edge\w*|uc\s+(?:sunucu|katman)\w*|ucta\w*|uctaki\w*)\b",
    "cloud": r"\b(?:bulut\w*|cloud\w*)\b",
}
DENIAL = (
    r"\b(?:yasak\w*|kapali\w*|olamaz|kullanma|kapat|gonderme|yollama|"
    r"tasima|islenemez|gidemez|secme|istemiyorum|haric\s+tut|devre\s+disi|"
    r"izin\s+(?:yok|vermi\w*|verme)|yetkisi\s+(?:yok|bulunmuyor))\b"
)
LOCAL_ONLY = (
    r"\b(?:sadece|yalnizca|yalniz|tek\s+(?:izinli\s+)?(?:hedef|secenek))\s+"
    r"(?:\w+\s+){0,2}(?:cihaz\w*|yerel\w*|burada)\b"
    r"|\b(?:cihaz\w*|yerel\w*)\s+(?:tek\s+(?:secenek|basina)|sinirla\w*)\b"
    r"|\b(?:uzak\s+(?:islem|erisim|katman\w*)\s+(?:yasak\w*|kapali\w*|yetkisi\s+yok))\b"
    r"|\bcihaz\w*\s+disina\s+cikmasin\b"
)
FALLBACK = (
    r"\b(?:aksi\s+(?:halde|durumda)|gecmezse|onay(?:dan)?\s+(?:yokken|once|oncesi|gelmeden)|"
    r"olumsuz\s+(?:sonuc|kontrol)|ilk\s+iki\s+adim|ham\s+(?:girdi|veri|kayit|icerik))\b"
)
CONDITIONAL = (
    r"\b(?:onay\w*|kontrol\w*|denetim\w*|dogrula\w*|olumlu|sonuc)\b"
)
DIRECT_EXECUTION = (
    r"\b(?:tek\s+(?:asama\w*|adim\w*)|dogrudan\s+(?:analiz|islem)|"
    r"hazirligi\s+atla|on\s+islem\s+yapmadan|"
    r"donusum\s+ve\s+denetim\s+istemiyorum|yalniz\s+hesaplama)\b"
)


@dataclass(frozen=True)
class Validation:
    prediction: dict | None
    evidence: tuple[str, ...]
    reasons: tuple[str, ...]


def validate_permissions(text: str, prediction: object) -> Validation:
    """Limit Qwen permissions using explicit prohibitions and local-only evidence.

    Does not promote an abstaining request or grant a new execution tier.
    Evidence is retained as exact text spans for audit. Ambiguous permissions
    are kept under the model's existing decision and structural validator.
    """
    if not isinstance(prediction, dict) or prediction.get("status") != "supported":
        return Validation(prediction if isinstance(prediction, dict) else None, (), ())
    if not all(isinstance(prediction.get(k), list) and all(
        isinstance(value, str) for value in prediction[k]
    ) for k in ("stage_plan", "base_tiers", "verified_tiers")):
        return Validation(None, (), ("invalid_schema",))
    base = set(prediction["base_tiers"]) & set(TIERS)
    verified = set(prediction["verified_tiers"]) & set(TIERS)
    evidence, reasons = [], []
    if base != set(prediction["base_tiers"]) or verified != set(prediction["verified_tiers"]):
        reasons.append("unknown_tier_removed")
    clauses = [c.strip() for c in re.split(r"[.!?;,]", text) if c.strip()]
    stage_plan = list(prediction["stage_plan"])
    direct_clauses = [c for c in clauses if re.search(DIRECT_EXECUTION, normalized(c))]
    preparation_clauses = [
        c for c in clauses
        if re.search(TIERS["device"], normalized(c))
        and re.search(r"\b(?:dogrula\w*|denetle\w*|kontrol\w*|sina\w*)\b", normalized(c))
        and re.search(r"\b(?:once|sonra|arkasindan|pesinden|degisikligin|donusum\w*)\b", normalized(c))
    ]
    deny_all_remote = False
    conditional_evidence = False
    for clause in clauses:
        s = normalized(clause)
        # Scope conditional fallbacks to the pre-verification state.
        fallback = bool(re.search(FALLBACK, s))
        mentions = {tier for tier, pattern in TIERS.items() if re.search(pattern, s)}
        if re.search(CONDITIONAL, s) and (
            fallback or re.search(r"\b(?:bagli|sart|olumlu|onaylan\w*|gecerse|gecer\w*|gecmesi|cikarsa)\b", s)
        ):
            conditional_evidence = True
        if fallback:
            if re.search(LOCAL_ONLY, s) and "device" in base:
                if base != {"device"}:
                    base &= {"device"}
                    evidence.append(clause)
                    reasons.append("initial_local_only")
            continue
        for tier in ("cloud", "edge"):
            pattern = TIERS[tier]
            if re.search(pattern + r"(?:\W+\w+){0,5}\W*" + DENIAL, s):
                if tier in base or tier in verified:
                    base.discard(tier)
                    verified.discard(tier)
                    evidence.append(clause)
                    reasons.append(f"{tier}_prohibited")
        if re.search(LOCAL_ONLY, s) and not mentions.intersection({"cloud", "edge"}):
            deny_all_remote = True
            evidence.append(clause)
            reasons.append("local_only")
        elif mentions and re.search(r"\b(?:baska\s+hedef\s+yok|ucuncu\s+bir\s+secenek\s+istemiyorum)\b", s):
            base &= mentions
            verified &= mentions
            evidence.append(clause)
            reasons.append("explicit_exclusive_targets")
    if deny_all_remote:
        base &= {"device"}
        verified &= {"device"}
    if direct_clauses and not preparation_clauses and not conditional_evidence:
        if stage_plan != ["compute"]:
            stage_plan = ["compute"]
            evidence.extend(direct_clauses)
            reasons.append("explicit_direct_execution")
    elif preparation_clauses and not direct_clauses:
        if stage_plan != ["transform", "verify", "compute"]:
            stage_plan = ["transform", "verify", "compute"]
            evidence.extend(preparation_clauses)
            reasons.append("explicit_local_preparation")
    if stage_plan == ["transform", "verify", "compute"] and conditional_evidence:
        if "device" in base and len(base) > 1:
            base &= {"device"}
            reasons.append("conditional_initial_local")
            evidence.extend(c for c in clauses if re.search(CONDITIONAL, normalized(c)))
    base &= verified
    if verified != base and (not conditional_evidence or stage_plan == ["compute"]):
        verified &= base
        reasons.append("unsubstantiated_expansion_removed")
    if not base or not verified:
        return Validation(None, tuple(dict.fromkeys(evidence)),
                          tuple(dict.fromkeys([*reasons, "no_supported_tier"])))
    corrected = {
        **prediction,
        "stage_plan": stage_plan,
        "base_tiers": [tier for tier in TIERS if tier in base],
        "verified_tiers": [tier for tier in TIERS if tier in verified],
        "verification_required": bool(verified - base),
    }
    try:
        WorkflowIntent.from_prediction(corrected)
    except (TypeError, ValueError):
        return Validation(None, tuple(dict.fromkeys(evidence)),
                          tuple(dict.fromkeys([*reasons, "invalid_schema"])))
    return Validation(corrected, tuple(dict.fromkeys(evidence)), tuple(dict.fromkeys(reasons)))
