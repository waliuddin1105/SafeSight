---
id: adr-0016
type: decision
status: accepted
links: [artifacts, inference, cigarette_smoking, quality]
---
# Explicit class maps for imported detectors

## Context

An imported cigarette checkpoint exposes `Cigarette`, `Person`, `Smoke`, and `Vape` in that
ID order. SafeSight's smoking task uses lowercase canonical labels and does not include
vaping. Changing the checkpoint's class names or mapping Vape to cigarette would misstate
what the model learned; rejecting the entire checkpoint would prevent testing its relevant
outputs.

## Options considered

Reject checkpoints with extra classes; expand SafeSight's task taxonomy to include vaping;
rewrite the checkpoint; or require a card that records every raw class and an explicit
per-ID mapping, with `null` for ignored classes.

## Decision

Imported YOLO cards may declare `checkpoint_classes` and `class_id_map`. The loader
verifies raw names in exact ID order and that every emitted label belongs to the card's
supported SafeSight classes. A `null` mapping drops that raw class before detections enter
the inference pipeline. Existing cards without these fields continue to require exact
ordered class agreement. The imported version remains evaluation-only until separately
qualified.

## Consequences

The testing page can display cigarette, person, and smoke predictions from this checkpoint
without presenting Vape as a smoking violation. The full original class list remains
auditable. Checkpoint/card mismatches fail loading, and an ignored class supplies no
temporal cue. The version still lacks lighter detection and measured event quality.
