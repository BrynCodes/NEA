from pathlib import Path

from PIL import Image

# --- Configuration ---
INPUT_DIR = Path("Assets/guns")
OUTPUT_DIR = Path("Assets/Gun")
SCALE_FACTOR = 2  # Use whole numbers (e.g., 2, 3, 4, 8) for crisp pixel art
SUPPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}


def batch_nearest_upscale():
    if not INPUT_DIR.exists():
        print(f"Error: Input folder '{INPUT_DIR}' does not exist.")
        return

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    count = 0

    for file_path in INPUT_DIR.iterdir():
        if not file_path.is_file() or file_path.suffix.lower() not in SUPPORTED_EXTS:
            continue

        with Image.open(file_path) as img:
            new_width = img.width * SCALE_FACTOR
            new_height = img.height * SCALE_FACTOR

            # Resize using nearest-neighbor to prevent blurring
            upscaled = img.resize(
                (new_width, new_height),
                resample=Image.Resampling.NEAREST,
            )

            # Save as PNG to preserve sharp edges and transparency without compression artifacts
            out_path = OUTPUT_DIR / f"{file_path.stem}_{SCALE_FACTOR}x.png"
            upscaled.save(out_path, format="PNG")
            count += 1
            print(f"Saved: {out_path.name} ({new_width}x{new_height})")

    print(f"\nDone! Upscaled {count} image(s) to '{OUTPUT_DIR}'.")


if __name__ == "__main__":
    batch_nearest_upscale()
