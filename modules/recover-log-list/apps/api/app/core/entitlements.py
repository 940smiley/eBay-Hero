from collections.abc import Callable

from fastapi import Depends, HTTPException, status

from .auth import CurrentUser, get_current_user


def require_entitlement(name: str) -> Callable[[CurrentUser], bool]:
    def checker(user: CurrentUser = Depends(get_current_user)) -> bool:
        if name not in user.entitlements:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing entitlement: {name}",
            )
        return True

    return checker
