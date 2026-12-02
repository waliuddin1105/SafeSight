"""Build editable Diagram Design HTML sources for the FYP-I figures.

The PNGs embedded in Word are exported from these files with the Diagram Design
plugin's export_png.py. This script does not edit the Word documents.
"""

from __future__ import annotations

from html import escape
from pathlib import Path

from fyp1_diagrams import SPECS


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "fyp1" / "diagrams"
PAPER = "#f4f4ed"
INK = "#1c3028"
MUTED = "#56654f"
SOFT = "#68786f"
ACCENT = "#a6c777"
ACCENT_DARK = "#385b28"
RULE = "#cbd1c6"

DETAILS = {
    "Safety reviewer": "auth • test • review", "React / Flask": "browser + REST boundary",
    "Supabase Auth": "hosted identity", "PostgreSQL": "jobs + incidents",
    "Camera / upload": "live + recorded media", "Inference worker": "single processing owner",
    "Models + evidence": "versioned weights + local files",
    "Reviewer": "safety staff", "Login + test": "select input + model",
    "Camera + health": "start • stop • status", "Incident review": "confirm / dismiss",
    "Developer": "model lifecycle", "Validate + train": "source-group splits",
    "Qualify model": "held-out event footage", "Browser UI": "React / TypeScript",
    "Flask API": "auth • routes • jobs", "Five adapters": "independent model contracts",
    "Local media": "clips + evidence frames", "React presentation": "capture • testing • review",
    "Flask REST API": "authenticated JSON", "Models + media": "configurable roots",
    "Reviewer browser": "webcam / upload", "Host: API + UI": "Flask + static frontend",
    "Host: worker": "decode + inference", "Supabase Auth + DB": "hosted TLS service",
    "Local models + media": "persistent host volume", "RTSP / USB source": "optional source adapter",
    "User": "role + Supabase ID", "AuthSession": "backend-held tokens",
    "Review": "decision + notes", "Location": "timezone + policy",
    "Source": "input + location", "Job": "version snapshot + progress",
    "JobFrame": "prediction timeline", "Incident": "event + review status",
    "Evidence": "frame / clip path", "ModelVersion": "via predictions",
    "Evidence + review": "media + decision history", "SafeSight": "detection + review system",
    "1 Ingest": "validate + spool media", "2 Validate models": "cards + quality status",
    "3 Infer frames": "decode + adapters", "4 Fuse + persist": "temporal events",
    "Media spool": "local bounded queue", "Model versions": "immutable references",
    "Job frames": "timestamped results", "Incident store": "idempotent writes",
    "Queued": "await worker claim", "Running": "sample + infer",
    "Completed": "terminal success", "Paused": "recoverable wait",
    "Failed": "visible error", "Cancelled": "terminal request",
    "Login": "Supabase Auth", "Overview": "health + incidents",
    "Testing": "choose input + version", "Job timeline": "seek + detections",
    "Sources": "camera / RTSP settings", "Incidents": "filter + inspect",
    "Testing inputs": "video • image • webcam", "Model selector": "version snapshot",
    "Job progress": "fps • status • cancel", "Video + boxes": "evidence playback",
    "Timeline": "detections + unknowns", "Incident filters": "type • date • location",
    "Evidence review": "confirm / dismiss",
}

KINDS = {
    "System context": "CONTEXT", "Actors and use cases": "USE CASES",
    "System component architecture": "ARCHITECTURE",
    "Layered software architecture": "LAYER STACK", "Deployment nodes": "DEPLOYMENT",
    "Entity relationships": "DATA MODEL", "Domain component relationships": "DOMAIN MODEL",
    "DFD level 0": "DATA FLOW  ·  LEVEL 0", "DFD level 1": "DATA FLOW  ·  LEVEL 1",
    "Recording job states": "STATE MACHINE", "Screen navigation": "NAVIGATION",
    "Main-screen wireframe map": "SCREEN MAP",
}


def text(x: float, y: float, value: str, *, size: int = 16, color: str = INK,
         weight: int = 600, anchor: str = "middle", family: str = "sans") -> str:
    font = "'Georgia', serif" if family == "serif" else ("'Consolas', monospace" if family == "mono" else "'Segoe UI', Arial, sans-serif")
    return (f'<text x="{x:.0f}" y="{y:.0f}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" font-family="{font}" text-anchor="{anchor}">{escape(value)}</text>')


def wrap(value: str, limit: int = 19) -> list[str]:
    words = value.split()
    lines = [""]
    for word in words:
        candidate = (lines[-1] + " " + word).strip()
        if len(candidate) > limit and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = candidate
    return lines[:2]


def node(label: str, x: float, y: float, focal: bool = False) -> str:
    width, height = 162, 80
    left, top = x - width / 2, y - height / 2
    stroke = ACCENT_DARK if focal else RULE
    fill = "#ecf3df" if focal else "#ffffff"
    parts = [f'<rect x="{left:.0f}" y="{top:.0f}" width="{width}" height="{height}" rx="7" fill="{fill}" stroke="{stroke}" stroke-width="{1.5 if focal else 1}"/>']
    name_lines = wrap(label, 15)
    base_y = y - (6 if len(name_lines) == 1 else 15)
    for i, line in enumerate(name_lines):
        parts.append(text(x, base_y + i * 18, line))
    subtitle = DETAILS.get(label, "")
    for i, line in enumerate(wrap(subtitle, 22)):
        parts.append(text(x, y + 22 + i * 11, line, size=10, color=SOFT, weight=400, family="mono"))
    return "\n".join(parts)


def connector(a: tuple[float, float], b: tuple[float, float], focal: bool = False,
              source_offset: float = 0, target_offset: float = 0) -> str:
    x1, y1 = a
    x2, y2 = b
    color = ACCENT_DARK if focal else MUTED
    if abs(x2 - x1) >= abs(y2 - y1):
        side = 1 if x2 > x1 else -1
        sx, ex = x1 + 81 * side, x2 - 90 * side
        y1 += source_offset
        y2 += target_offset
        if abs(y2 - y1) < 4:
            path = f"M {sx:.0f},{y1:.0f} H {ex:.0f}"
        else:
            mid = (sx + ex) / 2
            path = f"M {sx:.0f},{y1:.0f} H {mid:.0f} V {y2:.0f} H {ex:.0f}"
    else:
        side = 1 if y2 > y1 else -1
        sy, ey = y1 + 40 * side, y2 - 48 * side
        x1 += source_offset
        x2 += target_offset
        if abs(x2 - x1) < 4:
            path = f"M {x1:.0f},{sy:.0f} V {ey:.0f}"
        else:
            mid = (sy + ey) / 2
            path = f"M {x1:.0f},{sy:.0f} V {mid:.0f} H {x2:.0f} V {ey:.0f}"
    return f'<path d="{path}" fill="none" stroke="{color}" stroke-width="1.5" marker-end="url(#arrow)"/>'


def html_page(slug: str, title: str, kind: str, body: str, width: int = 960, height: int = 600) -> str:
    # Inline SVG is the source; the plugin exports the diagram-only PNG for Word.
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} — SafeSight</title>
<style>body{{margin:0;background:{PAPER};color:{INK};font-family:'Segoe UI',Arial,sans-serif}}
.frame{{max-width:{width}px;margin:24px auto}}.diagram-container{{width:100%;overflow-x:auto}}
svg{{width:100%;min-width:{width}px;display:block}}@media print{{.diagram-container{{overflow-x:visible}}svg{{min-width:0}}}}</style>
</head><body><div class="frame"><div class="diagram-container">
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="{slug}-title {slug}-desc">
<title id="{slug}-title">{escape(title)}</title>
<desc id="{slug}-desc">SafeSight {escape(kind.lower())} diagram showing the named components and their relationships.</desc>
<defs><marker id="arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0,8 3,0 6" fill="{MUTED}"/></marker></defs>
<rect width="{width}" height="{height}" fill="{PAPER}"/>
<rect x="32" y="28" width="5" height="44" rx="2" fill="{ACCENT_DARK}"/>
{text(52,48,kind,size=11,color=ACCENT_DARK,weight=700,anchor='start',family='mono')}
{text(52,76,title,size=27,color=INK,weight=400,anchor='start',family='serif')}
<line x1="52" y1="96" x2="908" y2="96" stroke="{RULE}"/>
{body}
<line x1="52" y1="{height-48}" x2="908" y2="{height-48}" stroke="{RULE}"/>
{text(52,height-24,'SAFESIGHT  /  FYP-I DESIGN BASELINE',size=10,color=SOFT,weight=400,anchor='start',family='mono')}
{text(908,height-24,kind,size=10,color=SOFT,weight=400,anchor='end',family='mono')}
</svg></div></div></body></html>'''


def structural(index: int, spec: tuple) -> None:
    title, nodes, edges = spec
    slug = f"figure_{index:02d}"
    centers = [(128 + x * 704, 176 + y * 300) for _, x, y, _ in nodes]
    if index == 1:
        # Keep the context view to its primary exchanges; worker persistence is
        # specified in the more detailed data-flow and sequence figures.
        edges = [edge for edge in edges if edge != (5, 3)]
    if index == 3:
        centers[6] = (136, 416)  # media belongs to the worker, not to an adapter
        edges = [(0, 1), (1, 2), (1, 3), (1, 4), (4, 5), (4, 6)]
    if index == 5:
        # The optional RTSP/USB adapter is physically co-located with the
        # processing host; placement is clearer than a route across hosts.
        edges = [edge for edge in edges if edge != (5, 2)]
    if index == 6:
        centers[9] = (136, 432)
        edges = [edge for edge in edges if edge != (0, 2)]
    if index == 10:
        centers = [(144, 280), (376, 280), (736, 160), (144, 152),
                   (736, 416), (376, 440)]
        edges = [(0, 1), (1, 2), (1, 3), (1, 4), (0, 5), (1, 5)]
    if index == 11:
        edges = [(0, 1), (1, 2), (2, 3), (2, 4), (1, 5), (5, 6)]
    if index == 12:
        centers[2] = (612, 216)
        centers[3] = (816, 216)
    # Each figure keeps its authored topology, but uses an editorial title,
    # type label, differentiated focus, and a second explanatory line per node.
    # Fan multiple connections across distinct ports on the same node edge.
    from collections import Counter, defaultdict
    side_groups: dict[tuple[int, str], list[int]] = defaultdict(list)
    for edge_index, (a, b) in enumerate(edges):
        x1, y1 = centers[a]
        x2, y2 = centers[b]
        if abs(x2 - x1) >= abs(y2 - y1):
            side_groups[(a, "right" if x2 > x1 else "left")].append(edge_index)
            side_groups[(b, "left" if x2 > x1 else "right")].append(edge_index)
        else:
            side_groups[(a, "bottom" if y2 > y1 else "top")].append(edge_index)
            side_groups[(b, "top" if y2 > y1 else "bottom")].append(edge_index)
    offsets = {}
    for (node_index, side), members in side_groups.items():
        for rank, edge_index in enumerate(members):
            offsets[(edge_index, node_index)] = (rank - (len(members) - 1) / 2) * 20
    parts = [connector(centers[a], centers[b], focal=(a == 0 and b == 1),
                       source_offset=offsets.get((i, a), 0), target_offset=offsets.get((i, b), 0))
             for i, (a, b) in enumerate(edges)]
    parts.extend(node(label, *centers[i], focal=i in (1,)) for i, (label, *_rest) in enumerate(nodes))
    (OUTPUT / f"{slug}.html").write_text(html_page(slug, title, KINDS[title], "\n".join(parts)), encoding="utf-8")


def sequence(index: int, title: str, lines: list[str]) -> None:
    slug = f"sequence_{index:02d}"
    messages = []
    actors = []
    for line in lines:
        source, remainder = line.split(" -> ", 1)
        target, message = remainder.split(": ", 1)
        if source not in actors:
            actors.append(source)
        if target not in actors:
            actors.append(target)
        messages.append((source, target, message))
    width = 960
    height = max(600, 300 + len(messages) * 58)
    xs = {actor: 68 + i * (824 / max(1, len(actors) - 1)) for i, actor in enumerate(actors)}
    box_width = min(116, int(824 / max(1, len(actors) - 1)) - 24)
    parts = []
    for actor, x in xs.items():
        parts.append(f'<rect x="{x-box_width/2:.0f}" y="124" width="{box_width}" height="48" rx="6" fill="#ffffff" stroke="{RULE}"/>')
        display_actor = actor.replace("PostgreSQL/media", "Database / media")
        for line_i, name in enumerate(wrap(display_actor, 12 if len(actors)>6 else 14)):
            parts.append(text(x, 145 + line_i * 16, name, size=12 if len(actors) > 5 else 14))
        parts.append(f'<line x1="{x:.0f}" y1="172" x2="{x:.0f}" y2="{height-70}" stroke="{RULE}" stroke-dasharray="4,4"/>')
    for i, (source, target, message) in enumerate(messages):
        y = 212 + i * 58
        sx, tx = xs[source], xs[target]
        side = 1 if tx > sx else -1
        start, end = sx + side * 8, tx - side * 10
        label = message if len(message) <= 51 else message[:48].rstrip() + "…"
        mid = (sx + tx) / 2
        parts.append(f'<path d="M {start:.0f},{y} H {end:.0f}" fill="none" stroke="{ACCENT_DARK if i == len(messages)-1 else MUTED}" stroke-width="1.5" marker-end="url(#arrow)"/>')
        label_width = min(360, max(108, len(label) * 7 + 44))
        label_left = max(20, min(width - 20 - label_width, mid - label_width / 2))
        parts.append(f'<rect x="{label_left:.0f}" y="{y-30}" width="{label_width:.0f}" height="23" rx="3" fill="{PAPER}"/>')
        parts.append(text(label_left + label_width / 2, y-14, f"{i+1:02d}  {label}", size=11, color=INK, weight=500, family="mono"))
    page = html_page(slug, title, "SEQUENCE", "\n".join(parts), width, height)
    (OUTPUT / f"{slug}.html").write_text(page, encoding="utf-8")


SEQUENCES = [
    ("Upload and test", ["Reviewer -> Flask: upload(file, versions)", "Flask -> DB: create Job(snapshot)", "Worker -> DB: claim Job", "Worker -> Registry: load(cards, hashes)", "Worker -> Media: decode(sampled frames)", "Worker -> Engine: infer + temporal decisions", "Worker -> DB/Media: commit progress, incidents, evidence", "Reviewer -> Flask: GET results(job_id)"]),
    ("Sign-in", ["Reviewer -> Flask: login(email, password)", "Flask -> Supabase Auth: authenticate(credentials)", "Supabase Auth -> Flask: verified identity/tokens", "Flask -> PostgreSQL: bind user role; create local session", "Flask -> Reviewer: session cookie or error"]),
    ("Live camera", ["Reviewer -> Browser: grant permission/start source", "Browser -> Flask: frames(sequence, JPEG, timestamp)", "Flask -> PostgreSQL/media: queue bounded packet", "Worker -> Registry/Engine: infer and fuse", "Worker -> PostgreSQL/media: incident and evidence", "Reviewer -> Flask: poll health/incidents"]),
    ("Browse incidents", ["Reviewer -> Flask: list incidents(filters, page)", "Flask -> PostgreSQL: query indexed incidents", "Flask -> Reviewer: incident page", "Reviewer -> Flask: detail(incident_id)", "Flask -> PostgreSQL/media: read contributions/evidence", "Flask -> Reviewer: authorized detail/media"]),
    ("Review incident", ["Reviewer -> Flask: review(incident_id, decision, notes)", "Flask -> PostgreSQL: validate role and incident", "Flask -> PostgreSQL: append review; update status", "Flask -> Reviewer: review result or error"]),
    ("Train model", ["Developer -> Validator: validate(dataset, slug)", "Validator -> Developer: provenance/label report", "Developer -> Trainer: train(config, seed)", "Trainer -> Splitter: assign source groups", "Trainer -> Model store: weights, card, validation report"]),
    ("Qualify model", ["Developer -> Qualification tool: candidate + event recordings", "Tool -> Registry: load immutable version", "Tool -> Validation footage: calibrate thresholds", "Tool -> Untouched test footage: evaluate alerts", "Tool -> Model store: attestation PASS/FAIL", "Developer -> Activation tool: activate qualified PASS only"]),
]


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for i, spec in enumerate(SPECS.values(), 1):
        structural(i, spec)
    for i, (title, lines) in enumerate(SEQUENCES):
        sequence(i, title, lines)
    print(f"Wrote {len(SPECS) + len(SEQUENCES)} editable HTML diagrams to {OUTPUT}")


if __name__ == "__main__":
    main()
