from difflib import SequenceMatcher


def normalize_company(value: str | None) -> str:
    return " ".join((value or "").lower().replace(".", "").split())


def is_company_match(target: str, candidate: str | None, threshold: float = 0.82) -> bool:
    left = normalize_company(target)
    right = normalize_company(candidate)
    if not left or not right:
        return False
    if left == right:
        return True
    return SequenceMatcher(None, left, right).ratio() >= threshold


def find_company_index(company: str, rows: list[dict]) -> int | None:
    for index, row in enumerate(rows):
        candidate = row.get("Company") or row.get("company") or row.get("POSITION TITLE_COMPANY")
        if is_company_match(company, candidate):
            return index
    return None
