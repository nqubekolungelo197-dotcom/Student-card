from flask import Flask, render_template, request, send_file
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps
import datetime

app = Flask(__name__)

PRIMARY = (99, 102, 241)   # hsl(250 85% 56%) approx
ACCENT = (168, 85, 247)    # hsl(280 76% 60%) approx
BG = (247, 249, 255)
CARD = (255, 255, 255)
MUTED = (107, 114, 128)
TEXT = (17, 24, 39)
BORDER = (229, 231, 235)

WIDTH, HEIGHT = 1000, 600
RADIUS = 24
PADDING = 28
PHOTO_SIZE = 200


def load_font(size: int, bold: bool = False):
    candidates = [
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
        ("/Library/Fonts/Arial.ttf"),
        ("arialbd.ttf" if bold else "arial.ttf"),
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def draw_rounded_rect(draw: ImageDraw.ImageDraw, xy, radius, fill, outline=None, width=1):
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill, outline=outline, width=width)


def initials_from_name(name: str) -> str:
    parts = [p for p in name.strip().split() if p]
    if not parts:
        return "ID"
    return (parts[0][0] + (parts[1][0] if len(parts) > 1 else "")).upper()


def compose_card(name: str, student_id: str, department: str, valid_until: str, photo_file) -> BytesIO:
    # Canvas
    canvas = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(canvas)

    # Card container
    card_rect = (PADDING, PADDING, WIDTH - PADDING, HEIGHT - PADDING)
    draw_rounded_rect(draw, card_rect, RADIUS, fill=CARD, outline=BORDER, width=2)

    # Accent top bar
    bar_h = 10
    bar_rect = (PADDING + RADIUS, PADDING + RADIUS, WIDTH - PADDING - RADIUS, PADDING + RADIUS + bar_h)
    draw.rounded_rectangle(bar_rect, radius=6, fill=PRIMARY)

    # Left photo panel
    left_x = PADDING + 24
    left_y = PADDING + 24 + 24
    photo_bg_rect = (left_x, left_y, left_x + PHOTO_SIZE, left_y + PHOTO_SIZE)
    draw_rounded_rect(draw, photo_bg_rect, 16, fill=(239, 246, 255), outline=BORDER)

    # Place photo or initials
    if photo_file and hasattr(photo_file, 'read'):
        try:
            img = Image.open(photo_file).convert("RGB")
            img = ImageOps.fit(img, (PHOTO_SIZE - 12, PHOTO_SIZE - 12), Image.Resampling.LANCZOS)
            canvas.paste(img, (left_x + 6, left_y + 6))
        except Exception:
            # fallback initials
            pass
    if not photo_file or photo_file.filename == '':
        initials = initials_from_name(name)
        circle = Image.new("RGBA", (PHOTO_SIZE - 12, PHOTO_SIZE - 12), (0, 0, 0, 0))
        cd = ImageDraw.Draw(circle)
        cd.ellipse([0, 0, PHOTO_SIZE - 12, PHOTO_SIZE - 12], fill=(233, 213, 255))
        f = load_font(72, bold=True)
        tw, th = cd.textsize(initials, font=f)
        cd.text(((PHOTO_SIZE - 12 - tw)//2, (PHOTO_SIZE - 12 - th)//2 - 6), initials, font=f, fill=ACCENT)
        canvas.paste(circle, (left_x + 6, left_y + 6), circle)

    # Right content
    content_x = left_x + PHOTO_SIZE + 36
    content_y = left_y - 8

    # Labels and values
    label_font = load_font(18, bold=False)
    title_font = load_font(34, bold=True)
    value_font = load_font(22, bold=True)

    # University / Title
    draw.text((content_x, content_y), "University", fill=MUTED, font=label_font)
    draw.text((content_x, content_y + 26), name or "Student Name", fill=TEXT, font=title_font)

    # Grid values
    row1_y = content_y + 26 + 46
    draw.text((content_x, row1_y), "Student ID", fill=MUTED, font=label_font)
    draw.text((content_x, row1_y + 22), student_id or "S123456", fill=TEXT, font=value_font)

    col2_x = content_x + 320
    draw.text((col2_x, row1_y), "Valid Until", fill=MUTED, font=label_font)
    try:
        # Normalize date to YYYY-MM-DD
        if valid_until:
            dt = datetime.date.fromisoformat(valid_until)
            vu_text = dt.strftime("%Y-%m-%d")
        else:
            vu_text = "YYYY-MM-DD"
    except Exception:
        vu_text = valid_until or "YYYY-MM-DD"
    draw.text((col2_x, row1_y + 22), vu_text, fill=TEXT, font=value_font)

    row2_y = row1_y + 78
    draw.text((content_x, row2_y), "Department", fill=MUTED, font=label_font)
    dep = department or "Department"
    # truncate if too long
    max_w = WIDTH - PADDING - content_x
    dep_w, _ = draw.textsize(dep, font=value_font)
    while dep and dep_w > max_w:
        dep = dep[:-1]
        dep_w, _ = draw.textsize(dep + '…', font=value_font)
    draw.text((content_x, row2_y + 22), dep if dep_w <= max_w else dep + '…', fill=TEXT, font=value_font)

    # Bottom gradient-like bar using two colors
    stripe_h = 14
    for i in range(WIDTH - PADDING*2 - 48):
        t = i / max(1, (WIDTH - PADDING*2 - 48))
        r = int(PRIMARY[0] * (1-t) + ACCENT[0] * t)
        g = int(PRIMARY[1] * (1-t) + ACCENT[1] * t)
        b = int(PRIMARY[2] * (1-t) + ACCENT[2] * t)
        x = PADDING + 24 + i
        y = HEIGHT - PADDING - 24 - stripe_h
        draw.line([(x, y), (x, y + stripe_h)], fill=(r, g, b))

    # Export
    buf = BytesIO()
    canvas.save(buf, format='PNG')
    buf.seek(0)
    return buf


@app.get("/")
def index():
    return render_template("index.html", title="Student Card Generator | Python + HTML")


@app.post("/generate")
def generate():
    name = request.form.get("name", "").strip()
    student_id = request.form.get("studentId", "").strip()
    department = request.form.get("department", "").strip()
    valid_until = request.form.get("validUntil", "").strip()
    photo = request.files.get("photo")

    img_io = compose_card(name, student_id, department, valid_until, photo if photo and photo.filename else None)
    filename = f"{(name or 'student').replace(' ', '_').lower()}_card.png"
    return send_file(img_io, mimetype='image/png', as_attachment=True, download_name=filename)


if __name__ == "__main__":
    app.run(debug=True)
