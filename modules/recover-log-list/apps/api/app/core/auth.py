from dataclasses import dataclass

from fastapi import Header, HTTPException, status


@dataclass
class CurrentUser:
    user_id: str
    entitlements: list[str]


def get_current_user(x_demo_user: str | None = Header(default=None)) -> CurrentUser:
    if not x_demo_user:
        return CurrentUser(user_id="demo", entitlements=["core.read", "core.write"])

    if x_demo_user == "pro":
        return CurrentUser(
            user_id="pro-user",
            entitlements=["core.read", "core.write", "valuation.read", "valuation.run"],
        )

    if x_demo_user == "business":
        return CurrentUser(
            user_id="business-user",
            entitlements=[
                "core.read",
                "core.write",
                "valuation.read",
                "valuation.run",
                "listing.read",
                "listing.write",
                "listing.publish",
            ],
        )

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid demo user")
