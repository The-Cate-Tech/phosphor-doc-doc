# Contributing

Contributions come in under the project's licence, GPL-3.0-or-later, and are signed off
with the Developer Certificate of Origin: add `Signed-off-by: Your Name <you@example.com>`
to each commit (`git commit -s`). That line says you wrote the change, or have the right
to submit it under this licence (https://developercertificate.org).

- Every source file starts with two lines:
  `SPDX-License-Identifier: GPL-3.0-or-later` and `Copyright (C) 2026 Dennis Godowsky`
  (contributors keep their own copyright on their changes and may add a line). The
  LibreOfficeKit headers in `native/include` are the exception: they are LibreOffice's,
  under MPL-2.0, and are never edited.
- Run the tests before sending anything: `python -m pytest` (see [docs/TESTING.md](docs/TESTING.md)).
- A fix that would help every LibreOfficeKit user belongs upstream in LibreOffice first.
  Phosphor Docs does not patch the engine. See [docs/FORK.md](docs/FORK.md).
- A new dependency needs its licence read and added to [THIRD-PARTY.md](THIRD-PARTY.md).
  It must be compatible with GPL-3.0-or-later (no GPL-2.0-only code, no "non-commercial" terms).
- No network code. Anything that would open a connection is refused unless the user asked
  for that exact action. See [docs/PRIVACY.md](docs/PRIVACY.md).
- Record why, not only what, in [docs/DECISIONS.md](docs/DECISIONS.md) when you change a
  design decision.
- If AI wrote a significant part, say so with `Assisted-by: MODEL (COMPANY)` in the commit. See
  [AI-POLICY.md](AI-POLICY.md).
- Security problems go through [SECURITY.md](SECURITY.md), not a public issue.
