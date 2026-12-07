---
id: adr-0018
type: decision
status: accepted
links: [dashboard, video_testing, alerts, architecture]
---
# ADR 0018: Route-owned frontend pages and shared alert state

## Context

The overview view contained alerts, incident review, live capture and setup. Navigation used
local component state, so refresh and direct links could not restore a panel or incident.
The app also needed a global alert badge without polling the inbox twice.

## Options considered

Keep two local view states and add anchors; write a custom History API router; use a
declarative router with route-owned pages and a shared shell.

## Decision

Use real routes for Overview, Live, Incidents, incident detail, Alerts, Testing and admin-only
Setup. The shared shell owns authentication, health, navigation and alert polling. Page-only
data loads while its page is visible. Incident filters live in the URL query string. Testing
and video-heavy pages load lazily. A capture session stops when leaving its route.

The Phase 1 plan named `react-router-dom`. Official React Router v7 installation guidance
uses the single `react-router` package for `BrowserRouter`, routes and navigation, so the
implementation pins that package instead of the compatibility re-export.

## Consequences

Direct links, refresh and browser history work for incident review and filtered lists.
The global alert store polls `/alerts` and `/alerts/unread-count` once for all pages;
the header polls `/models` for health. Existing Flask fallback already serves the SPA
entry point for non-API paths. The backend APIs, model logic and database are unchanged.
