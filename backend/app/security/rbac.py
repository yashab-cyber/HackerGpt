ROLE_RANK: dict[str, int] = {
    "viewer": 10,
    "analyst": 20,
    "admin": 30,
    "owner": 40,
}

VALID_ROLES = frozenset(ROLE_RANK.keys())


def has_role(user_role: str, required_role: str) -> bool:
    return ROLE_RANK.get(user_role, 0) >= ROLE_RANK.get(required_role, 999)
