from core.enums import UserRole


def get_active_filter(
    role: UserRole,
    show_active: bool | None,
) -> bool | None:
    """Get the active filter according to the user role."""
    if role == UserRole.USER:
        return True

    if role == UserRole.MANAGER and show_active is None:
        return True

    return show_active
