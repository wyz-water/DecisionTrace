# Setup helper verification (software tests only)

Verified against the previously delivered Part III FastAPI routes and the
revised controlled-pilot tooling, using FastAPI TestClient and isolated
in-memory SQLite. Reconstructed the frozen reference from the supplied GOLD
and bundled texts with Windows CRLF line endings; SHA-256 matched the team's
R01 frozen reference exactly.

Passed: four new isolated projects; 16 discussions per project; zero
candidates in each manual project; ten rules candidates in each review
project; repeated setup rejected; snapshot with unfinished candidates
rejected; completed review snapshot captured actual API gate counts.
No external model calls were made. Test-only confirmations were used solely
to exercise the snapshot API; no participant time or performance observations
are included or claimed.

The real Windows environment and manual browser task performance have not been
tested by this helper verification. The team must run prepare against its
own local backend and perform actual timed sessions.
