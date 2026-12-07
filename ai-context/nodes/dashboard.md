---
id: dashboard
type: component
status: implemented
links:
- video_testing
- adr-0007
- architecture
- quality
---
# Dashboard

## What, why and how

React provides an operational overview for health/incidents/setup and a separate model-testing
page for recorded footage, browser webcam and still-image inputs.

## Inputs and outputs

Input: REST polling and getUserMedia. Output: bounded JPEG requests, upload jobs and append-only review actions.

## Gotchas

A reconnect starts a new capture generation and invalidates old callbacks. Camera permission errors and offline workers are visible. Synthetic models remain labeled evaluation only.

Incident rows and details show location. Camera loops stop on terminal session/source errors; old capture callbacks cannot cross reconnect generations. Browser review/history checks use explicit fixtures.

Login uses invited Supabase email/password through Flask. Browser tokens/localStorage are unnecessary; 401 returns to login and stops local capture.

Typed API/auth/capture/incidents/setup/testing modules replace the monolithic component. Page-level
navigation separates routine review from controlled evaluation. Polling rejects stale responses;
dates use configured timezone, and review dialogs trap/restore focus.

Dashboard modules are formatted and distinguish collection responses from paginated lists. Optional supplied-ground-truth metrics are displayed separately from detection scores.

Layout is responsive from 320px up: a compact sticky header exposes navigation and sign-out on small screens, filters and health cards reflow, forms stack, and incident rows become labelled cards below 640px. Wide tables scroll inside their container instead of expanding the page.

The testing lab starts with an explicit input choice, then exposes only compatible model
selectors. Webcam tests use active versions; recording/image jobs pin immutable versions.

The login page overrides the dashboard main's width cap so its industrial photograph
fills the right viewport edge. Branding is a plain SafeSight wordmark. The alert inbox
uses a page header with unread severity badge, persistent sound preference, and
per-user read actions. It polls the existing alert endpoint every five seconds and
shows explicit loading, API error, and stale/offline monitoring states. Incident
details supply evidence thumbnails and evaluation labels when available. New critical
IDs cause one sound cue per browser session; acknowledgement clears the critical banner.
