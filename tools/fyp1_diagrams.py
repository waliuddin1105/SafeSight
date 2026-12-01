"""Render clear, high-resolution diagrams for the SafeSight FYP-I Word documents."""

from __future__ import annotations

from pathlib import Path
import math

from PIL import Image, ImageDraw, ImageFont


NAVY = "#17324f"
BLUE = "#2077a7"
TEAL = "#178f89"
AMBER = "#ca8738"
GRAY = "#65798c"
BG = "#f7fafc"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    choices = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for choice in choices:
        if Path(choice).exists():
            return ImageFont.truetype(choice, size)
    return ImageFont.load_default()


def wrap(draw: ImageDraw.ImageDraw, value: str, text_font, width: int) -> list[str]:
    result: list[str] = []
    for paragraph in value.split("\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}".strip()
            if line and draw.textbbox((0, 0), candidate, font=text_font)[2] > width:
                result.append(line)
                line = word
            else:
                line = candidate
        result.append(line)
    return result


def arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], color=BLUE, width=5) -> None:
    draw.line([start, end], fill=color, width=width)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    left = (end[0] - 17 * math.cos(angle - 0.5), end[1] - 17 * math.sin(angle - 0.5))
    right = (end[0] - 17 * math.cos(angle + 0.5), end[1] - 17 * math.sin(angle + 0.5))
    draw.polygon([end, left, right], fill=color)


def graph(path: Path, title: str, nodes: list[tuple[str, float, float, str]], edges: list[tuple[int, int]]) -> None:
    image = Image.new("RGB", (1800, 920), BG)
    draw = ImageDraw.Draw(image)
    draw.text((70, 42), title, fill=NAVY, font=font(40, True))
    draw.line((70, 105, 1730, 105), fill="#dce6ed", width=3)
    centers = [(int(120 + x * 1560), int(190 + y * 620)) for _, x, y, _ in nodes]
    for source, target in edges:
        x1, y1 = centers[source]
        x2, y2 = centers[target]
        angle = math.atan2(y2 - y1, x2 - x1)
        start = (int(x1 + 135 * math.cos(angle)), int(y1 + 58 * math.sin(angle)))
        end = (int(x2 - 148 * math.cos(angle)), int(y2 - 62 * math.sin(angle)))
        arrow(draw, start, end, color="#81a0b8", width=5)
    for (label, _, _, shade), (x, y) in zip(nodes, centers):
        box = (x - 135, y - 58, x + 135, y + 58)
        draw.rounded_rectangle((box[0] + 5, box[1] + 7, box[2] + 5, box[3] + 7), radius=20, fill="#e5edf2")
        draw.rounded_rectangle(box, radius=20, fill="white", outline=shade, width=4)
        lines = wrap(draw, label, font(24, True), 238)
        height = 30 * len(lines)
        for index, line in enumerate(lines):
            bounds = draw.textbbox((0, 0), line, font=font(24, True))
            draw.text((x - (bounds[2] - bounds[0]) / 2, y - height / 2 + 30 * index), line, fill=NAVY, font=font(24, True))
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, optimize=True)


SPECS = {
    "SAFETY REVIEWER": ("System context", [("Safety reviewer",.08,.27,BLUE),("React / Flask",.48,.27,TEAL),("Supabase Auth",.86,.08,BLUE),("PostgreSQL",.86,.43,BLUE),("Camera / upload",.08,.76,AMBER),("Inference worker",.48,.76,TEAL),("Models + evidence",.86,.76,GRAY)],[(0,1),(1,2),(1,3),(4,5),(5,6),(5,3)]),
    "REVIEWER: (Login)": ("Actors and use cases",[("Reviewer",.07,.43,BLUE),("Login + test",.36,.12,TEAL),("Camera + health",.36,.43,TEAL),("Incident review",.36,.75,TEAL),("Developer",.66,.43,BLUE),("Validate + train",.91,.22,AMBER),("Qualify model",.91,.67,AMBER)],[(0,1),(0,2),(0,3),(4,5),(4,6)]),
    "[Browser UI]": ("System component architecture",[("Browser UI",.06,.25,BLUE),("Flask API",.34,.25,TEAL),("Supabase Auth",.65,.05,BLUE),("PostgreSQL",.91,.26,BLUE),("Inference worker",.34,.72,TEAL),("Five adapters",.65,.72,AMBER),("Local media",.91,.72,GRAY)],[(0,1),(1,2),(1,3),(1,4),(4,5),(4,6),(4,3)]),
    "PRESENTATION:": ("Layered software architecture",[("React presentation",.47,.04,BLUE),("Flask REST API",.18,.40,TEAL),("Inference worker",.74,.40,TEAL),("PostgreSQL",.18,.81,GRAY),("Models + media",.74,.81,AMBER)],[(0,1),(1,2),(1,3),(2,4),(2,3)]),
    "[Reviewer browser": ("Deployment nodes",[("Reviewer browser",.08,.35,BLUE),("Host: API + UI",.40,.35,TEAL),("Host: worker",.70,.35,TEAL),("Supabase Auth + DB",.40,.80,BLUE),("Local models + media",.85,.80,GRAY),("RTSP / USB source",.08,.80,AMBER)],[(0,1),(1,2),(1,3),(2,4),(5,2)]),
    "User 1--*": ("Entity relationships",[("User",.05,.08,BLUE),("AuthSession",.35,.08,GRAY),("Review",.73,.08,GRAY),("Location",.05,.46,BLUE),("Source",.35,.46,TEAL),("Job",.67,.46,TEAL),("JobFrame",.92,.46,GRAY),("Incident",.35,.85,AMBER),("Evidence",.68,.85,GRAY),("ModelVersion",.92,.85,BLUE)],[(0,1),(0,2),(3,4),(4,5),(5,6),(4,7),(7,2),(7,8),(9,7)]),
    "Source -> Job": ("Domain component relationships",[("Source",.06,.25,BLUE),("Job",.35,.25,TEAL),("JobFrame",.73,.25,GRAY),("Location",.06,.74,BLUE),("Incident",.35,.74,AMBER),("Evidence + review",.73,.74,GRAY)],[(0,1),(1,2),(3,0),(0,4),(4,5)]),
    "[Reviewer] --media": ("DFD level 0",[("Reviewer",.07,.40,BLUE),("SafeSight",.49,.40,TEAL),("Supabase Auth",.88,.10,BLUE),("PostgreSQL",.88,.72,GRAY)],[(0,1),(1,0),(1,2),(1,3)]),
    "1 Ingest": ("DFD level 1",[("1 Ingest",.05,.28,BLUE),("2 Validate models",.34,.28,TEAL),("3 Infer frames",.65,.28,TEAL),("4 Fuse + persist",.91,.28,AMBER),("Media spool",.05,.76,GRAY),("Model versions",.35,.76,GRAY),("Job frames",.65,.76,GRAY),("Incident store",.91,.76,GRAY)],[(0,1),(1,2),(2,3),(0,4),(1,5),(2,6),(3,7)]),
    "QUEUED ->": ("Recording job states",[("Queued",.07,.41,BLUE),("Running",.35,.41,TEAL),("Completed",.85,.05,TEAL),("Paused",.62,.39,AMBER),("Failed",.85,.43,AMBER),("Cancelled",.85,.81,GRAY)],[(0,1),(1,2),(1,3),(3,1),(1,4),(0,5),(1,5)]),
    "Login -> Overview": ("Screen navigation",[("Login",.06,.38,BLUE),("Overview",.34,.38,TEAL),("Testing",.67,.13,BLUE),("Job timeline",.92,.13,GRAY),("Sources",.67,.48,BLUE),("Incidents",.67,.83,AMBER),("Review",.92,.83,TEAL)],[(0,1),(1,2),(2,3),(1,4),(1,5),(5,6)]),
    "TESTING:": ("Main-screen wireframe map",[("Testing inputs",.06,.18,BLUE),("Model selector",.35,.18,TEAL),("Job progress",.67,.18,AMBER),("Video + boxes",.91,.18,BLUE),("Timeline",.67,.67,GRAY),("Incident filters",.06,.67,BLUE),("Evidence review",.35,.67,TEAL)],[(0,1),(1,2),(2,3),(3,4),(5,6)]),
}


def save_graph_for_lines(directory: Path, lines: list[str]) -> Path:
    first = lines[0]
    key = next((key for key in SPECS if first.startswith(key)), None)
    if key is None:
        raise ValueError(f"No diagram specification for: {first}")
    path = directory / ("figure_" + str(list(SPECS).index(key) + 1).zfill(2) + ".png")
    title, nodes, edges = SPECS[key]
    graph(path, title, nodes, edges)
    return path


def sequence(path: Path, title: str, lines: list[str]) -> None:
    messages=[]
    actors=[]
    for line in lines:
        source, rest=line.split(" -> ",1)
        target, message=rest.split(": ",1)
        for actor in (source,target):
            if actor not in actors:
                actors.append(actor)
        messages.append((source,target,message))
    width=1800
    height=max(650,230+105*len(messages))
    image=Image.new("RGB",(width,height),BG)
    draw=ImageDraw.Draw(image)
    draw.text((60,32),title,fill=NAVY,font=font(34,True))
    xs={actor:int(120+i*(width-240)/max(1,len(actors)-1)) for i,actor in enumerate(actors)}
    for actor,x in xs.items():
        draw.rounded_rectangle((x-95,100,x+95,162),radius=12,fill="white",outline=BLUE,width=3)
        name=wrap(draw,actor,font(20,True),175)
        for i,part in enumerate(name):
            bbox=draw.textbbox((0,0),part,font=font(20,True))
            draw.text((x-(bbox[2]-bbox[0])/2,107+i*23),part,fill=NAVY,font=font(20,True))
        draw.line((x,162,x,height-35),fill="#b7cbd9",width=3)
    for index,(source,target,message) in enumerate(messages):
        y=215+index*105
        start,end=xs[source],xs[target]
        arrow(draw,(start+10 if end>start else start-10,y),(end-17 if end>start else end+17,y),color=TEAL,width=4)
        text_font=font(19)
        label=message if len(message)<48 else message[:45]+"…"
        bbox=draw.textbbox((0,0),label,font=text_font)
        mid=(start+end)/2
        draw.rounded_rectangle((mid-(bbox[2]-bbox[0])/2-9,y-34,mid+(bbox[2]-bbox[0])/2+9,y-6),radius=5,fill="white")
        draw.text((mid-(bbox[2]-bbox[0])/2,y-31),label,fill=NAVY,font=text_font)
    path.parent.mkdir(parents=True,exist_ok=True)
    image.save(path,optimize=True)
