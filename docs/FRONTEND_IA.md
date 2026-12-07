# SafeSight frontend information architecture — Phase 1 plan

**Status:** approved and implemented on `feat/frontend-pages` for review. The branch has not been merged into `main`.

## Current inventory

The app is mounted by `frontend/src/main.tsx`. Navigation is a local `view` state with only **Safety overview** and **Testing lab** buttons. There are no client routes, so browser refresh/back/forward cannot restore a panel or open an incident directly. Flask already serves `frontend/dist/index.html` for non-API deep links (`safesight/backend/routes/frontend.py`); the frontend still needs routing.

| Current panel or capability | Current component/file | Current API or browser facility | Current placement |
|---|---|---|---|
| Session check, sign-in, sign-out, CSRF state | `main.tsx`, `Authentication.tsx`, `api.ts` | `GET /auth/me`, `POST /auth/login`, `POST /auth/logout`; API paths are prefixed with `/api/v1` | Login and shared shell |
| Sidebar, user/role label, timezone, global error | `main.tsx`, `style.css` | User and timezone from `/auth/me`; logout as above | Both views |
| Alert count, critical banner, sound preference, alert list, read/acknowledge, evidence thumbnail, open incident | `Alerts.tsx` | `GET /alerts` every 5 s; `GET /incidents/:id` for details/evidence; `POST /alerts/:id/read`, `POST /alerts/:id/acknowledge`; `localStorage` and Web Audio | Top of Overview |
| Incident total, model readiness, worker state, fusion warning | `main.tsx` | `GET /overview` every 5 s | Overview |
| Incident register, type/location/status/date filters, pagination, evidence frame/clip, review notes/actions/history | `Incidents.tsx`, `main.tsx` | Incident data from `GET /overview` with filters; `GET /incidents/:id`; `POST /incidents/:id/review`; authenticated evidence URLs in detail | Overview |
| Source choice, browser preview, start/stop, active-source status and dropped frames | `main.tsx`, `capture.ts` | Source data from `/overview`; `POST /sources/:id/start`, `/stop`, `/frames`; `getUserMedia` for browser cameras. The same capture controller can start native USB/RTSP sources. | Overview |
| Add location with timezone/policy JSON; add browser/upload/USB/RTSP source with enabled models, entrance regions and crossing line | `WorkspaceSetup.tsx` | `POST /locations`, `POST /sources`; location choices and refreshed lists from `/overview` | Overview, shown only for `admin` |
| Choose image, recording or webcam test; choose compatible models and pinned versions; optional capture time/ground truth | `TestingWorkspace.tsx` | `GET /models/versions`; webcam uses `capture.ts`; `POST /uploads` | Testing lab |
| Test history, selected job progress/cancellation, video playback, bounding boxes, predictions, alert timeline, unknown periods and optional ground-truth metrics | `TestingWorkspace.tsx` | `GET /jobs` every 10 s; `GET /jobs/:id/results` every 2 s while selected, `GET /jobs/:id/video`; `POST /jobs/:id/cancel` | Testing lab |

`frontend/src/types.ts` holds the existing contracts; `time.ts` formats timestamps. There is no frontend user-management component or `/users` API in use. Current roles are `admin` and `reviewer`; there is no `viewer` role to route separately. Setup currently **adds** locations/sources; it does not edit or delete them. The current alert list does not expose a per-alert email delivery state, so the frontend cannot guarantee a delivery-failure indicator without a later API contract change.

## Proposed page map

| Route | One job | Existing UI to move or reuse | Data and navigation |
|---|---|---|---|
| `/` — Overview | Triage at a glance | Small worker/model/source health summary and counts from `main.tsx`; compact latest-critical and recent-incident summaries | `GET /overview` every 5 s while visible; shared alert state. Each summary links to `/alerts`, `/live` or an incident detail. No full register, capture controls or setup forms. |
| `/live` — Live monitoring | Operate and inspect sources | Source selector, browser preview, capture controls and source health from `main.tsx`; `useCapture` from `capture.ts` | Source data from `/overview` while visible; existing source start/stop/frame APIs. Show enabled models and source status. |
| `/incidents` — Incident register | Find and review incidents | Filters, paginated list and empty state from `Incidents.tsx` | Prefer existing `GET /incidents` for list, with filter/page query parameters in the URL. This is an existing route; no backend change. |
| `/incidents/:id` — Incident detail | Inspect evidence and record review | Detail dialog content from `Incidents.tsx` becomes a page; preserve evidence, review notes/actions and history | `GET /incidents/:id`, `POST /incidents/:id/review`, evidence URL. Alert/overview links land directly here; Back returns to the filtered register. |
| `/alerts` — Alert center | Read and acknowledge alerts | Entire redesigned `Alerts.tsx` inbox, including sound control and critical acknowledgement card | Consume shared five-second `/alerts` state and existing read/ack/detail calls; no duplicate polling. |
| `/testing` — Testing lab | Evaluate footage, images and webcam | Entire `TestingWorkspace.tsx` flow, test history, selected result and timeline | Keep `/models/versions`, `/jobs`, `/jobs/:id/results`, `/jobs/:id/video`, `/uploads`, cancel and webcam capture. Optional `?job=<id>` preserves a selected test. |
| `/setup` — Workspace setup | Configure locations and sources | `WorkspaceSetup.tsx` | Existing create APIs and lists from `/overview`. Admin-only route and nav entry. Keep locations and sources together because they share one short workflow and the source form needs a location. |

**Do not add `/users` now.** The current product has no user-management UI or corresponding workflow to move. Adding that page would create a new feature outside this UI-only task. Do not invent viewer permissions; use the current `admin`/`reviewer` roles. An unauthorized reviewer who enters `/setup` directly gets an access-denied page or redirect; the backend remains authoritative.

**Testing webcam stays in Testing.** It selects evaluation models and shows test results. Operational browser capture stays in Live. Both reuse `useCapture` and the source API, with a single capture owner so navigation cannot leave an untracked stream running.

## Navigation and shared shell

- Keep the existing SafeSight sidebar and palette. Replace view buttons with links for Overview, Live, Incidents, Alerts and Testing; show Setup only to admins. Active route uses `aria-current="page"`. On mobile, retain the existing collapsible sidebar with Escape support, focus management and a clear close action.
- Use a pinned, compatible React Router release. The implementation uses `react-router` v7 because its official declarative setup now imports `BrowserRouter` from that package. This replaces the plan's `react-router-dom` re-export; [ADR 0018](../ai-context/decisions/0018-routed-frontend-pages.md) records the choice. The dependency is justified by nested incident routes, history/back behavior, query parameters, route guards and lazy loading.
- The shared shell owns user/session state, sign-out, timezone, the mobile menu, a visible worker/model health indicator, an alert-count bell linking to `/alerts`, and a critical-alert banner. Hide the shell banner on `/alerts` because that page already has the full critical card. Maintain a visible unknown/degraded state on failed health requests.
- A shared alert store polls `GET /alerts` every five seconds for critical items and inbox content, and `GET /alerts/unread-count` for an exact global active-unread badge. It keeps the existing sound preference and seen-ID behavior across page changes. The Alerts page consumes this store; it does not launch a second poll. The shell polls existing `GET /models` every five seconds for worker/model health. This avoids fetching the full incident snapshot just to draw the header.
- Page-owned requests run only while that page is mounted/visible. Overview and Live keep the existing five-second snapshot cadence; Testing retains its current ten-second job-history and two-second selected-result cadence. Use request cancellation or generation guards so stale responses cannot replace newer route state.
- Initialize the selected route after `GET /auth/me`. Unauthenticated deep links return to sign-in, then to the originally requested internal URL. `auth-expired` returns to sign-in and stops capture. `document.title` follows the active route. Unknown paths show a recoverable not-found page.
- Keep the incident filters and page number in `/incidents` query parameters. A detail page preserves the list URL as its return destination. Alert links use the incident ID, never an anchor to a table row.
- Lazy-load Testing, Live and incident detail with an accessible loading fallback. The shared header and navigation remain responsive while their bundles load.

## Page states and migration sequence

Every page has an explicit loading, empty, error/retry and permission state. Empty alert or incident lists must not be presented as proof that monitoring is healthy. The Overview is a summary, with direct links to the owning pages.

1. Add the router and shared shell without removing the current panels; verify refresh, back/forward, sign-in return and role guard.
2. Extract Overview summaries and Live controls; keep capture cleanup on route changes.
3. Move incident register to `/incidents`, then detail/review to `/incidents/:id`; preserve filter query strings and evidence access.
4. Move the alert inbox to `/alerts` and lift its polling/sound state to the shell; verify new-critical audio occurs once and read/ack remains correct.
5. Move the existing Testing lab to `/testing`, then Setup to `/setup`; lazy-load heavy views and remove obsolete `view` state only after all routes work.
6. Update `ai-context` dashboard/video-testing nodes, add a numbered ADR for routing/page ownership, update affected docs and browser tests. Verify lint, typecheck, tests, build and desktop/mobile browser navigation. Capture the existing Overview/Testing panels as **before** references at both widths, then capture each new route as **after** at both widths; the new routes have no literal pre-change page screenshot.

## Risks and deliberate scope limits

| Risk or cut | Decision and reason |
|---|---|
| Lost live stream on navigation | Keep one capture controller and stop it on leaving Live/Testing, logout or session expiry; show a clear stop/leave affordance. |
| Duplicate polling and critical audio after navigation | Use one shared alert owner in the shell, one seen-ID set and one sound preference. |
| Deep links returning the wrong file | Flask already has a non-API SPA fallback; verify direct loads and refresh for each route during Phase 2. No backend route change is planned. |
| Alert badge count disagrees with list | Use `/alerts/unread-count` for the exact active-unread count; the list endpoint is limited to 100 items. Label the badge accordingly. |
| `/health/ready` reports degraded as HTTP 503 | Use the authenticated `/models` response for header worker/model status; show unknown if that request fails. |
| Setup role confusion | Only `admin` and `reviewer` exist today. Hide Setup from reviewers and guard its URL; do not add a viewer/user-management feature. |
| Broken incident review flow | Reuse the existing detail/review APIs and evidence URLs; check direct detail loads, reviews and return to filters. |
| Existing alert delivery status absent | Preserve current information only. Do not fabricate a failure badge or add an API field in this frontend-only phase. |
| Added dependency | Only the router is proposed; no new UI or state-management library is needed. |

## Phase 1 boundary

The Phase 1 inventory above describes the original two-view app. The approved Phase 2
implementation lives on `feat/frontend-pages`; the branch can be reviewed or discarded
without changing `main`. API routes, database, models and alert decision logic remain unchanged.

## Visual review artifacts

The old app had two views, so `frontend/screenshots/pages/before-*-1280.png` and
`before-*-390.png` crop the relevant Overview or Testing panel. Corresponding
`after-*-1280.png` and `after-*-390.png` show each routed page, including incident
detail. These are synthetic, authenticated browser fixtures; they do not assert real
model performance or backend health.

## Verification on the feature branch

- `npm run build` passed TypeScript compilation and the Vite production build.
- Biome lint passed for the new shell, alert store, routed pages, moved alert/list
  components and their focused browser tests. The repository does not yet have a
  whole-frontend lint script; older components retain unrelated lint findings.
- Nine focused UI tests passed in the combined run. The remaining sign-in deep-link
  test initially used an outdated email label; after correcting the locator, that
  one test passed in an isolated rerun. This verifies all ten focused scenarios
  without repeating the long screenshot suite.
- Six API response tests passed. `tools/build_context_graph.py --check` passed.
- The older `dashboard.spec.ts` browser suite was updated for the routes but not
  executed: it creates sources through the currently running backend and would
  write to the connected database. Real camera permission, audio playback, backend
  source creation and uploaded-job processing were not verified by the mocked UI run.
