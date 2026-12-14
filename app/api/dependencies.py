from fastapi import Header, HTTPException, status


async def require_verified_cpaas_identity(
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> None:
    """Require a CPaaS Bearer token before allowing campaign generation.

    This checks that the caller supplied a token in the expected header format.
    Cryptographic token verification and tenant/permission checks require the
    CPaaS issuer's documented verification contract and are not implemented yet.
    """
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header. Sign in to CPaaS and send Authorization: Bearer <cpaas-token>.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    scheme, separator, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not separator or not token.strip():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Authorization header. Expected Bearer <cpaas-token>.",
            headers={"WWW-Authenticate": "Bearer"},
        )
