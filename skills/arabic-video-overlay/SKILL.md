---
"name": "arabic-video-overlay"
"description": "Add stylish Arabic subtitles, branding badges, social handles, and avatars to videos using FFmpeg and HTML/Playwright rendering with Cairo font."
"license": "Apache-2.0"
"metadata":
  "author": "Ali Assiri"
  "version": "1.0.1"
  "homepage": "https://github.com/3ssiri/assiri-skills"
  "category": "media"
  "risk": "safe"
  "source": "self"
  "source_type": "self"
  "date_added": "2026-09-04"
  "tags": "video, audio, subtitles, arabic, rtl, ffmpeg, cairo, overlay, branding"
  "tools": "ffmpeg, playwright, python"
---

# Arabic Video Overlay

## Overview

Arabic Video Overlay provides an end-to-end workflow for adding typography-perfect Arabic subtitles, glassmorphic subtitle cards, watermarks, account handles, and circular avatars to video assets. It uses headless browser rendering (Playwright/Chromium) with the Cairo font to ensure flawless Arabic text shaping, full diacritics/tashkeel support, and seamless right-to-left (RTL) composition, composited via FFmpeg.

## When to Use

- When an agent or user needs to add Arabic subtitles, captions, or descriptive cards to a video.
- When branding videos with an account handle (e.g., `@your_handle`) and a circular profile avatar/logo.
- When background audio needs to be stripped or muted from a video while applying visual annotations.
- When generating quick single-frame visual previews before full video encoding.
- **Do not use** when only plain LTR (English) burned-in subtitles are requested with standard `.srt` files and no visual styling.

## Inputs & Prerequisites

- Use a new output filename; existing files are never intentionally overwritten.
- **Required**:
  - Input video file (e.g., `.mp4`, `.mov`).
  - Python 3.10+ with `playwright` and `pillow`, Chromium installed and Cairo font available locally.
  - `ffmpeg` installed and in PATH.
- **Optional**:
  - Primary text (`--line1`) and secondary text (`--line2`).
  - Social handle (`--handle`) and avatar image path (`--avatar`).
  - Accent color hex (default: `#E5B869` gold).
  - Position: `bottom` (default), `top`, or `center`.
  - Audio flag: `--strip-audio` to mute/remove audio track.
  - Preview flag: `--preview-only` to output a single-frame PNG preview.

## Procedure

<div dir="rtl" align="right">

### آلية العمل وخطوات التنفيذ

1. **التحضير وقياس أبعاد الفيديو:**
   يتم فحص أبعاد الفيديو بدقة عبر `ffprobe` لضبط مساحة العرض (Viewport) ومطابقتها.
2. **تصيير القالب البصري الشفاف (Playwright + Cairo):**
   توليد طبقة HTML5 بترميز `dir="rtl"` واستدعاء خط `Cairo` مع عناصر الـ Glassmorphism ثم تصويرها كملف PNG شفاف (`omit_background=True`).
3. **تطبيق التراكب والترميز (FFmpeg):**
   دمج طبقة التصميم فوق الفيديو بمعدل جودة H.264 عالي (`CRF 18`).

</div>

### Quick Execution via Helper Script

```bash
python skills/arabic-video-overlay/scripts/apply_overlay.py \
  --video "path/to/video.mp4" \
  --output "path/to/output.mp4" \
  --line1 "مثال على عنوان عربي واضح." \
  --line2 "مثال على سطر توضيحي." \
  --handle "@your_handle" \
  --avatar "path/to/avatar.jpg" \
  --font "Cairo" \
  --strip-audio \
  --crf 18
```

### Instant Single-Frame Preview

```bash
python skills/arabic-video-overlay/scripts/apply_overlay.py \
  --video "path/to/video.mp4" \
  --output "path/to/preview.png" \
  --line1 "معاينة تجريبية سريعة" \
  --handle "@your_handle" \
  --preview-only
```

## Output Contract

- An H.264 `.mp4` video at the input resolution; verify frame rate and output metadata.
- Arabic text must be correctly connected with correct ligatures and diacritics.
- No audio track if `--strip-audio` is supplied; original audio preserved via `-c:a copy` otherwise.
- Intermediate rendering files (temporary render files) are cleanly unlinked after execution.

## Pitfalls

- **Broken Arabic Glyphs**: Never rely on raw PIL `draw.text()` without Raqm or complex font shaping for modern OpenType fonts like Cairo. Always use the Playwright/Chromium engine for Arabic shaping.
- **Offline Environments**: Install the Cairo font locally before rendering. The browser is offline; no external fonts or resources are fetched.
- **High Resolution Encoding**: When handling 2K/4K videos, CRF 18 provides visual transparency; adjust preset to `fast` or `veryfast` to maintain swift processing speeds.

## Verification

1. Run `python scripts/validate_skills.py` to ensure schema conformance.
2. Inspect the output video or `--preview-only` image to verify Arabic ligature connection and contrast.
3. Verify video stream properties via `ffprobe` (confirm stream 0:0 video and audio presence/absence).

## References

- Script implementation: [scripts/apply_overlay.py](scripts/apply_overlay.py)
- Cairo Google Fonts: `https://fonts.google.com/specimen/Cairo`
- FFmpeg Filters Documentation: `https://ffmpeg.org/ffmpeg-filters.html#overlay`
