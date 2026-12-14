# CPaaS authentication integration findings

## Scope

This document records what the Voice frontend proves. It does not claim to know the CPaaS backend's token-signing or verification implementation.

## Login flows found

### Tenant login (the main tenant-aware flow)

File: `voice/src/modules/auth/components/Tenant-Signin.js`

- Login submits to `${REACT_APP_SSO_API}websms/sso/authentication`.
- The request payload is encrypted in the browser. The plaintext fields assembled before encryption are:
  - `tenatname` (existing spelling in the frontend)
  - `username`
  - `password`
  - `createdAt`
  - `forcedLogin`
- The response is decrypted in the browser.
- The response is expected to contain a profile and separate credentials such as `cpaas-token`, `voice-token`, `sms-token`, `whatsapp-token`, `email-token`, and `rcs-token`.
- The frontend stores those credentials in cookies and stores the selected tenant separately.
- If 2FA is enabled, token storage is deferred until OTP validation.

### Superadmin sign-in flow

File: `voice/src/modules/auth/components/SignIn.js`

- Posts username/password and `admin: true` to the same SSO route.
- Stores `data.token` and `data.profile`.
- This is a distinct response shape from the tenant login flow; do not assume it is the token contract for all CPaaS users.

## Existing API credential selection

File: `voice/src/modules/common/apiManager.js`

- Common / CPaaS-global API routes use the `cpaas-token` cookie.
- Tenant Voice routes may use `voice-token`.
- SMS, WhatsApp, Email, and RCS routes select their corresponding channel tokens.
- Requests normally include `Authorization: Bearer <token>` and `X-TENANT-ID: <selected-tenant>`.
- Some public, 2FA, and single-inbox routes deliberately omit the tenant header or use a different credential.
- A 401 response triggers frontend logout/cleanup.

## Existing permission lookup

File: `voice/src/modules/common/dataset/api.js`

- The frontend requests `REACT_APP_CPAAS_GLOBAL_API + si/agent/user-permissions/`.
- It uses the API manager's direct request path.
- Its cache key includes selected tenant, voice token, and CPaaS token.
- Returned permissions are transformed into frontend navigation/module permission state.

This proves that the frontend fetches permissions. It does not establish a stable server-to-server contract or prove that frontend permission state is authoritative.

## Additional permission signals found in the frontend

- The template manager route maps to the user permission key `template-manager` in `PrivateRoutes.js`.
- The template manager component reads its access level with `globalStateSelector.getPermission(state, "template-manager")`.
- Tenant navigation gating uses the service key `template` in `fHasNavServicePermission` and the tenant-level permission payload fetched from the CPaaS superadmin `tenant-permission/?tenant_name=...` endpoint.
- The team-lead permission seed includes `template-manager` with `access: "full"`.

These are useful clues for the product permission names, but they are frontend permission wiring, not proof of the backend authorization contract. The backend owner must confirm which permission endpoint is authoritative, whether the CPaaS token is validated there, and how tenant membership is enforced for server-to-server calls.

## What this means for Campaign AI

1. Campaign AI must not accept a browser-supplied user ID, tenant ID, role, or permission as proof of identity.
2. The likely credential presented by the existing campaign UI for a CPaaS-global/common service is the CPaaS token, but its cryptographic validity and claims are not yet established.
3. Do not send the user's password to Campaign AI and do not replay the login endpoint from Campaign AI.
4. Do not treat decoding a JWT without signature verification as authentication.
5. The existing frontend's `X-TENANT-ID` header is a tenant selector, not proof that the authenticated principal belongs to that tenant.
6. The generation route must remain fail-closed until a trusted token-verification mechanism and tenant/permission check are agreed.

## Missing backend-owned contract

The frontend repository does not reveal:
- Token format and signing algorithm.
- Issuer and audience values.
- Signing key/JWKS location or rotation policy.
- Whether tokens are JWTs, opaque tokens, or a mixture.
- Token expiry/revocation and refresh semantics.
- A documented introspection/profile endpoint that can safely be called by another backend.
- The authoritative tenant-membership and campaign-generation permission semantics.
- Whether channel-specific tokens are valid for the proposed Campaign AI API.

These details must come from the CPaaS auth/API owner or a verified API contract. No signing keys, passwords, or stored browser credentials were accessed.

## Safe next implementation

Implement a server-side verifier only after one of these contracts is supplied:
- JWT verification with trusted issuer, audience, algorithm, and JWKS/public-key rotation details; or
- An authenticated token-introspection endpoint with documented request/response semantics.

After identity verification, resolve tenant membership and the required campaign-generation permission using a trusted server-side source. Continue returning 503 from generation until this is configured.
