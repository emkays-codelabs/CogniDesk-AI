# ADR-0014: The application checks its own passwords

## Status

Accepted (built 2026-12-08).

## Context

Password sign-in briefly used an outside identity service. The owner asked for no dependency on it.

## Decision

`profiles.password_hash` holds an scrypt hash. An administrator creates accounts with
`python -m app.services.user_admin`; the application issues its own JSON Web Token.

## Consequences

- Sign-in works offline and needs no outside account.
- The project now owns password safety. There is no self-registration, password reset screen, multi-factor
  authentication or account lockout; only the request rate limit slows guessing. These are needed before real users.
