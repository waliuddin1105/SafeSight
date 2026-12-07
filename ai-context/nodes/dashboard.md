---
id: dashboard
type: component
status: implemented
links:
- video_testing
- adr-0007
- architecture
- quality
- adr-0018
---
# Dashboard

## What, why and how

React has route-owned Overview, Live, Incidents, incident detail, Alerts, Testing and
admin-only Setup pages. A shared shell provides navigation, auth, model/worker health
and the alert badge. Overview is a summary with links, not a copy of full registers.

## Inputs and outputs

Input: REST polling and getUserMedia. Output: bounded JPEG requests, upload jobs and append-only review actions.

## Gotchas

A reconnect starts a new capture generation and invalidates old callbacks. Camera permission errors and offline workers are visible. Synthetic models remain labeled evaluation only.

Incident rows and details show location. Camera loops stop on terminal session/source errors; old capture callbacks cannot cross reconnect generations. Browser review/history checks use explicit fixtures.

Login uses invited Supabase email/password through Flask. Browser tokens/localStorage are unnecessary; 401 returns to login and stops local capture.

Typed API/auth/capture/incidents/setup/testing modules remain independent. BrowserRouter
supports refresh, Back, direct incident links and filter query strings. A route change stops
live capture; page-owned requests stop when their page unmounts. Dates use the configured
timezone. Incident review is a dedicated page with evidence and history.

Dashboard modules are formatted and distinguish collection responses from paginated lists. Optional supplied-ground-truth metrics are displayed separately from detection scores.

Layout is responsive from 320px up: a compact sticky header exposes navigation and sign-out on small screens, filters and health cards reflow, forms stack, and incident rows become labelled cards below 640px. Wide tables scroll inside their container instead of expanding the page.

The testing lab starts with an explicit input choice, then exposes only compatible model
selectors. Webcam tests use active versions; recording/image jobs pin immutable versions.

The login page overrides the dashboard main's width cap so its industrial photograph
fills the right viewport edge. Branding is a plain SafeSight wordmark. The alert inbox
uses a page header with unread severity badge, persistent sound preference, and
per-user read actions. The shared alert store polls `/alerts` and `/alerts/unread-count`
every five seconds, including while another page is visible, and
shows explicit loading, API error, and stale/offline monitoring states. Incident
details supply evidence thumbnails and evaluation labels when available. New critical
IDs cause one sound cue per browser session; acknowledgement clears the critical banner.
