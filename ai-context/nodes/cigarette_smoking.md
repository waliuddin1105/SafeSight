---
id: cigarette_smoking
type: use_case
status: implemented
links:
- architecture
- quality
- dataset_cigarette_smoking
- adr-0016
---
# Cigarette Smoking

cigarette_smoking is independently trainable and replaceable. Its taxonomy and collection contract are in datasets/cigarette_smoking/README.md; recipes and quality targets are in training/cigarette_smoking/config.yaml. It does not import another use-case trainer.

Imported evaluation candidates may contain a nonempty subset of the canonical classes. The
`imported-cigarette-v1` candidate supports only visible cigarette boxes; it has no person,
lighter, or smoke detector outputs and is unqualified. The inference context can still associate
visible cigarette boxes with pose tracks, while hidden-smoking cues requiring missing detector
classes remain unavailable. The canonical trained model contract remains unchanged.

`imported-cigarette-p2-v2` is a separate YOLO26m-P2 evaluation candidate. Its raw
classes are Cigarette, Person, Smoke, and Vape; the model card explicitly maps the
first three to SafeSight labels and ignores Vape. It has no lighter output and is not
qualified for production. Smoke detections by themselves cannot establish tobacco use.
