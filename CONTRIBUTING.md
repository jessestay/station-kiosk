# Contributing to Station Kiosk

This project follows a story-driven build standard. Every change starts
as a user story and is done only when its acceptance criteria are
proven by tests.

## Picking up a story

1. Stories live in `stories/`, one file per story, named by story ID
   (for example `stories/US-HA-25.md`). Pick an open story, or write a
   new one in the same form:
   - a statement in **As a / I want / so that** form,
   - a **difficulty score** (Fibonacci points),
   - **acceptance criteria** in Given/When/Then form — the criteria ARE
     the definition of success; a story is done exactly when every
     criterion is proven,
   - a **Tests** line citing the automated test file(s) for the story,
   - a **Tracking** record with the story's task and board references.
2. Keep stories self-contained and portable: a contributor who was not
   in the room must be able to work the story on their own machine.
   Use repository-relative paths only — never a machine-specific
   absolute path.

## Working a story

1. **Tests first.** Write the test file cited by the story from its
   acceptance criteria before writing the implementation. Criteria
   that can only be proven on real hardware get a live-verification
   test that reads `docs/live-verification.md`; record the hardware
   result there, honestly, including failures.
2. Implement the smallest change that makes the tests pass. This app
   deliberately uses only framework Android APIs (no support
   libraries) and stays compatible with API 22 — do not raise the
   minimum SDK or add a dependency without a story that says why.
3. Build with `./build.sh` (needs a JDK and an Android SDK with
   platform android-34 and build-tools 34.0.0).
4. Run the gates before calling anything done:
   - `python3 -m pytest tests/` — the project suite,
   - the story lint and project check from the build-gates tooling
     used by the maintainer (story format, cited tests present,
     traceability current).
5. Update `docs/requirements-traceability.md` in the same change: each
   criterion maps to its test(s) and its implementation.

## Ground rules

- No feature creep: the app is a fullscreen dashboard shell. New
  capability arrives as a new story, not as a drive-by addition.
- The control endpoint has no authentication by design and is only
  safe on a trusted LAN; never add a feature that assumes it is
  reachable from the open internet.
- No credentials in the app, ever. The tablet stores a start URL, a
  station name, a server base URL, and a skin choice — nothing else.
