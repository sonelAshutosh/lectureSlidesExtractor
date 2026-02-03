# SlideX: Automated Lecture Slide Extractor

SlideX is a smart computer vision tool designed to extract high-quality presentation slides from video recordings (like Microsoft Teams, Zoom, or YouTube lectures).

Instead of simple time-based snapshots, SlideX uses a **Double-Threshold Stability** algorithm to detect when a slide has actually changed or been updated with new content (like a bullet point), ensuring you get clear, non-blurry images.

## 🚀 Key Features

- **Double-Threshold Detection (Hysteresis):**
  - **Major Changes:** Instantly detects full slide transitions.
  - **Minor Changes:** Captures incremental updates (bullet points, annotations) by monitoring persistent visual changes.
- **Stability Tracking:** Waits for the video to "settle" before capturing, avoiding blurry transitions or mouse movements.
- **Real-time Visualization:** See exactly what the algorithm sees with a live difference-mask window and a threshold status bar.
- **Speed Control:** Process videos as fast as your CPU allows, or slow them down to review the extraction live.
- **Deduplication:** Automatically prevents saving the same slide multiple times.

## 🛠️ Installation

This project uses `uv` for extremely fast and reliable Python package management.

1. **Install uv** (if you haven't):

   ```powershell
   powershell -c "iwr https://astral.sh/uv/install.ps1 -useb | iex"
   ```

2. **Clone the project** (or navigate to the folder).

3. **Install dependencies:**
   ```powershell
   uv sync
   ```

## 📖 Usage

1. **Place your lecture video** in the `videos/` folder.
2. **Run the script** by providing the path to your video:

```powershell
uv run extract_slides.py "videos/your_lecture.mp4"
```

By default, the extracted slides will be saved in the `extracted_slides/` directory.

### Advanced Options

You can fine-tune the extraction based on the lecture style:

```powershell
uv run extract_slides.py "video.mp4" `
    --major 8.0 `
    --minor 1.5 `
    --persistence 5.0 `
    --output "my_slides" `
    --delay 50
```

| Argument        | Description                                                     | Default            |
| :-------------- | :-------------------------------------------------------------- | :----------------- |
| `video_path`    | Path to the input video file.                                   | (Required)         |
| `--output`      | Directory where slides will be saved.                           | `extracted_slides` |
| `--major`       | % of screen change to trigger a "New Slide" capture.            | `7.5`              |
| `--minor`       | % of screen change to trigger a "Bullet Point" capture.         | `2.0`              |
| `--persistence` | Seconds a minor change must stay static before saving.          | `4.0`              |
| `--delay`       | Delay in milliseconds for the display window (higher = slower). | `1`                |
| `--no-show`     | Run in headless mode (no windows).                              | `False`            |

## 🧠 How It Works

1. **Pre-processing:** Each frame is converted to grayscale and blurred to remove compression noise.
2. **Relative Motion:** The script checks if anything is currently moving. If it is, the "Stability Timer" resets.
3. **Absolute Difference:** The current frame is compared against the **last saved slide**.
4. **The Decision:**
   - **Full Slide:** If >7.5% of the screen changed and it's stable for 1s, it's saved.
   - **Bullet Point:** If >2.0% changed and it stays that way for 4s, it's saved.
5. **Output:** Clean `.jpg` files are numbered sequentially in the output folder.
