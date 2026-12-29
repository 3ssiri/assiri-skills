import argparse
import base64
import html
import re
import tempfile
import subprocess
from pathlib import Path

HTML_TEMPLATE = """<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:">
<style>
  @font-face {{
    font-family: 'CairoLocal';
    src: local('Cairo Bold'), local('Cairo-Bold');
    font-weight: 700 900;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px;
    height: {height}px;
    background: transparent !important;
    font-family: '{font}', 'CairoLocal', 'Cairo', 'Segoe UI', sans-serif;
    overflow: hidden;
    position: relative;
  }}
  .badge {{
    position: absolute;
    {badge_position}
    display: inline-flex;
    align-items: center;
    gap: 16px;
    background: rgba(14, 19, 31, 0.93);
    border: 2px solid {accent_color};
    border-radius: 9999px;
    padding: 10px 24px 10px 14px;
    box-shadow: 0 10px 25px rgba(0, 0, 0, 0.55);
  }}
  .avatar {{
    width: 78px;
    height: 78px;
    border-radius: 50%;
    border: 3px solid {accent_color};
    object-fit: cover;
  }}
  .handle {{
    color: #FFFFFF;
    font-size: 34px;
    font-weight: 800;
    letter-spacing: 0.5px;
    direction: ltr;
  }}
  .card {{
    position: absolute;
    {card_position}
    width: {card_width}px;
    background: rgba(12, 16, 26, 0.93);
    border: 2px solid rgba(255, 255, 255, 0.18);
    border-top: 3px solid {accent_color};
    border-radius: 28px;
    padding: 30px 45px;
    text-align: center;
    box-shadow: 0 16px 36px rgba(0, 0, 0, 0.65);
  }}
  .line1 {{
    color: #FFFFFF;
    font-size: 37px;
    font-weight: 800;
    line-height: 1.45;
    margin-bottom: 12px;
    text-shadow: 0 2px 8px rgba(0, 0, 0, 0.7);
  }}
  .line2 {{
    color: #E2E8F0;
    font-size: 32px;
    font-weight: 600;
    line-height: 1.45;
    text-shadow: 0 2px 8px rgba(0, 0, 0, 0.7);
  }}
</style>
</head>
<body>
  {badge_html}
  {card_html}
</body>
</html>
"""

def get_video_dimensions(video_path):
    cmd = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", str(video_path)]
    dim_str = subprocess.check_output(cmd, text=True, timeout=30).strip()
    return map(int, dim_str.split("x"))

def render_html_overlay(html_path, output_png_path, width, height):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height}, java_script_enabled=False, offline=True)
        page.goto(Path(html_path).resolve().as_uri())
        page.locator("body").wait_for(state="attached")
        page.evaluate("document.fonts.ready")
        page.screenshot(path=output_png_path, omit_background=True)
        browser.close()

def main():
    parser = argparse.ArgumentParser(description="Professional Arabic Video Overlay with Cairo Font, Badges, and Subtitles.")
    parser.add_argument("--video", required=True, help="Input video file path")
    parser.add_argument("--output", required=True, help="Output file path (video or preview image)")
    parser.add_argument("--line1", default="", help="First line of Arabic text")
    parser.add_argument("--line2", default="", help="Second line of Arabic text")
    parser.add_argument("--handle", default="", help="Social handle (e.g. @your_handle)")
    parser.add_argument("--avatar", default="", help="Avatar image file path")
    parser.add_argument("--font", default="Cairo", help="Font family name (default: Cairo)")
    parser.add_argument("--accent-color", default="#E5B869", help="Hex accent color (default: #E5B869 gold)")
    parser.add_argument("--position", choices=["bottom", "top", "center"], default="bottom", help="Card position (bottom, top, center)")
    parser.add_argument("--strip-audio", action="store_true", help="Remove audio track completely from the output video")
    parser.add_argument("--crf", default="18", help="H.264 CRF quality level (default: 18)")
    parser.add_argument("--preview-only", action="store_true", help="Generate a composite PNG preview on a frame instead of full video")

    args = parser.parse_args()
    args.video = str(Path(args.video).resolve(strict=True))
    if not Path(args.video).is_file(): parser.error("input must be a local file")
    output = Path(args.output).resolve()
    if output.exists() or output == Path(args.video): parser.error("output must be a new file")
    if not output.parent.is_dir(): parser.error("output directory must exist")
    args.output = str(output)
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", args.accent_color): parser.error("invalid accent color")
    if not re.fullmatch(r"[A-Za-z0-9 _-]{1,60}", args.font): parser.error("invalid font")
    if not args.crf.isdecimal() or not 0 <= int(args.crf) <= 51: parser.error("invalid CRF")
    width, height = get_video_dimensions(args.video)
    if not (1 <= width <= 7680 and 1 <= height <= 4320): parser.error("unsupported video dimensions")

    # Position styling
    badge_pos = "top: 45px; right: 55px;"
    if args.position == "bottom":
        card_pos = "bottom: 60px; left: 50%; transform: translateX(-50%);"
    elif args.position == "top":
        card_pos = "top: 150px; left: 50%; transform: translateX(-50%);"
    else: # center
        card_pos = "top: 50%; left: 50%; transform: translate(-50%, -50%);"

    badge_html = ""
    if args.handle or args.avatar:
        avatar_tag = ""
        if args.avatar:
            from PIL import Image
            from io import BytesIO
            with Image.open(Path(args.avatar).resolve(strict=True)) as img:
                img.thumbnail((256, 256))
                buf = BytesIO(); img.convert("RGBA").save(buf, format="PNG")
            avatar_tag = '<img class="avatar" src="data:image/png;base64,' + base64.b64encode(buf.getvalue()).decode('ascii') + '">'
        handle_tag = f'<span class="handle">{html.escape(args.handle)}</span>' if args.handle else ""
        badge_html = f'<div class="badge">{avatar_tag}{handle_tag}</div>'

    card_html = ""
    if args.line1 or args.line2:
        line1_div = f'<div class="line1">{html.escape(args.line1)}</div>' if args.line1 else ""
        line2_div = f'<div class="line2">{html.escape(args.line2)}</div>' if args.line2 else ""
        card_html = f'<div class="card">{line1_div}{line2_div}</div>'

    card_width = int(width * 0.85)

    html_content = HTML_TEMPLATE.format(
        width=width,
        height=height,
        card_width=card_width,
        badge_position=badge_pos,
        card_position=card_pos,
        accent_color=args.accent_color,
        font=args.font,
        badge_html=badge_html,
        card_html=card_html
    )

    with tempfile.TemporaryDirectory(prefix="arabic-overlay-") as tmp:
        temp_dir = Path(tmp)
        temp_html = temp_dir / "_overlay_temp.html"
        temp_png = temp_dir / "_overlay_temp.png"

        temp_html.write_text(html_content, encoding="utf-8")
        render_html_overlay(temp_html, temp_png, width, height)

        if args.preview_only:
            # Extract a sample frame and composite overlay
            temp_frame = temp_dir / "_temp_frame.png"
            subprocess.run(["ffmpeg", "-n", "-i", args.video, "-frames:v", "1", str(temp_frame)], check=True, timeout=60)
            from PIL import Image
            base = Image.open(temp_frame).convert("RGBA")
            ov = Image.open(temp_png).convert("RGBA")
            comp = Image.alpha_composite(base, ov)
            with open(args.output, "xb") as dest:
                comp.convert("RGB").save(dest, "PNG")
            if temp_frame.exists(): temp_frame.unlink()
            print(f"Preview image saved: {args.output}")
        else:
            # Full video encoding via FFmpeg
            ffmpeg_cmd = [
                "ffmpeg", "-n",
                "-i", args.video,
                "-i", str(temp_png),
                "-filter_complex", "[0:v][1:v]overlay=0:0",
                "-c:v", "libx264",
                "-crf", args.crf,
                "-preset", "fast",
                "-pix_fmt", "yuv420p"
            ]
            if args.strip_audio:
                ffmpeg_cmd.append("-an")
            else:
                ffmpeg_cmd.extend(["-c:a", "copy"])

            ffmpeg_cmd.append(args.output)
            subprocess.run(ffmpeg_cmd, check=True, timeout=3600)
            print(f"Video rendered successfully: {args.output}")

        if temp_html.exists(): temp_html.unlink()
        if temp_png.exists(): temp_png.unlink()

if __name__ == "__main__":
    main()
