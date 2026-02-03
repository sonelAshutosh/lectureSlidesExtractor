import cv2
import os
import numpy as np
import argparse
from datetime import timedelta

def extract_slides(video_path, output_dir, major_threshold=7.5, minor_threshold=2.0, persistence=4.0, visualize=True, delay_ms=1):
    """
    Extracts unique slides using a Double Threshold (Hysteresis) approach.
    
    Args:
        video_path (str): Path to the input video.
        output_dir (str): Directory to save extracted images.
        major_threshold (float): % Area Change to trigger an immediate save (New Slide).
        minor_threshold (float): % Area Change to trigger a delayed save (Bullet point/Annotation).
        persistence (float): Seconds a "Minor Change" must be stable before saving.
        visualize (bool): If True, shows visualization window.
        delay_ms (int): Delay in ms for visualization speed.
    """
    
    if not os.path.exists(video_path):
        print(f"Error: Video file not found at {video_path}")
        return

    os.makedirs(output_dir, exist_ok=True)
    
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print("Error: Could not open video.")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / fps
    
    print(f"Video loaded: {total_frames} frames, {fps:.2f} fps, Duration: {timedelta(seconds=duration)}")
    
    # State variables
    prev_frame_gray = None
    last_saved_gray = None
    
    # Stability tracking
    last_motion_time = 0
    min_settle_time = 1.0 # Standard wait time for Major changes
    
    slide_count = 0
    frame_idx = 0
    
    # Process every Nth frame (e.g., 2 checks per second)
    frame_skip = int(fps / 2) 
    
    print("Processing... (Press 'q' to stop early)")

    while True:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        
        if not ret:
            break

        current_time = frame_idx / fps
        
        # Preprocessing
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)

        # 1. Initialization
        if last_saved_gray is None:
            filename = os.path.join(output_dir, f"slide_{slide_count:03d}.jpg")
            cv2.imwrite(filename, frame)
            print(f"\n[{timedelta(seconds=current_time)}] Saved {filename} (Initial)")
            
            last_saved_gray = gray
            prev_frame_gray = gray
            slide_count += 1
            last_motion_time = current_time # Reset stability
            frame_idx += frame_skip
            continue

        # 2. Motion Check (Relative to PREVIOUS frame)
        # Is the screen currently changing/moving?
        diff_rel = cv2.absdiff(gray, prev_frame_gray)
        _, thresh_rel = cv2.threshold(diff_rel, 25, 255, cv2.THRESH_BINARY)
        rel_pixels = cv2.countNonZero(thresh_rel)
        rel_area_pct = (rel_pixels / thresh_rel.size) * 100
        
        # Motion Threshold: 0.5% (Very sensitive to detect any movement)
        is_moving = rel_area_pct > 0.5
        
        if is_moving:
            last_motion_time = current_time
            stability_timer = 0.0
            status = "MOVING"
        else:
            stability_timer = current_time - last_motion_time
            status = "STABLE"

        # 3. Content Check (Absolute vs LAST SAVED frame)
        # How different is this frame from what we already saved?
        diff_abs = cv2.absdiff(gray, last_saved_gray)
        _, thresh_abs = cv2.threshold(diff_abs, 25, 255, cv2.THRESH_BINARY)
        abs_pixels = cv2.countNonZero(thresh_abs)
        abs_area_pct = (abs_pixels / thresh_abs.size) * 100

        # 4. Decision Logic (Double Threshold)
        should_save = False
        save_reason = ""
        
        if status == "STABLE":
            # Case A: Major Update (New Slide)
            if abs_area_pct > major_threshold:
                if stability_timer > min_settle_time:
                    should_save = True
                    save_reason = f"Major Change ({abs_area_pct:.1f}%)"
            
            # Case B: Minor Update (Bullet Point)
            elif abs_area_pct > minor_threshold:
                if stability_timer > persistence:
                    should_save = True
                    save_reason = f"Minor Update ({abs_area_pct:.1f}% persisted {persistence}s)"

        if should_save:
            filename = os.path.join(output_dir, f"slide_{slide_count:03d}.jpg")
            cv2.imwrite(filename, frame)
            print(f"\n[{timedelta(seconds=current_time)}] Saved {filename} | {save_reason}")
            
            last_saved_gray = gray
            # Reset motion time to force a fresh stability count for the next change
            last_motion_time = current_time 
            slide_count += 1

        # Visualization
        if visualize:
            height, width = frame.shape[:2]
            scale = 800 / width if width > 800 else 1.0
            display_w = int(width * scale)
            display_h = int(height * scale)
            
            show_frame = cv2.resize(frame, (display_w, display_h))
            
            # Show the ABSOLUTE difference (what has changed since last save)
            show_diff = cv2.resize(thresh_abs, (display_w, display_h))
            show_diff = cv2.cvtColor(show_diff, cv2.COLOR_GRAY2BGR)
            
            # Overlay info
            color = (0, 0, 255) if is_moving else (0, 255, 0)
            status_text = f"Stabl: {stability_timer:.1f}s | Chg: {abs_area_pct:.1f}%"
            cv2.putText(show_frame, status_text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            # Visualize Thresholds
            # Draw a simple bar to show where the current change is relative to thresholds
            bar_width = 200
            bar_height = 10
            fill = int(min(abs_area_pct, 20) / 20 * bar_width)
            cv2.rectangle(show_frame, (10, 50), (10 + bar_width, 50 + bar_height), (50, 50, 50), -1)
            cv2.rectangle(show_frame, (10, 50), (10 + fill, 50 + bar_height), (0, 255, 255), -1)
            # Threshold markers
            major_x = int(10 + (major_threshold / 20 * bar_width))
            minor_x = int(10 + (minor_threshold / 20 * bar_width))
            cv2.line(show_frame, (major_x, 45), (major_x, 65), (0, 0, 255), 2) # Red line for Major
            cv2.line(show_frame, (minor_x, 45), (minor_x, 65), (255, 0, 0), 2) # Blue line for Minor
            
            cv2.imshow("Original Stream", show_frame)
            cv2.imshow("Difference vs Last Slide", show_diff)
            
            if cv2.waitKey(delay_ms) & 0xFF == ord('q'):
                break
            
        prev_frame_gray = gray
        frame_idx += frame_skip
        
        if frame_idx % (frame_skip) == 0: 
            progress = (frame_idx / total_frames) * 100
            # Cleaner one-line status
            print(f"\r{progress:.1f}% | Chg: {abs_area_pct:.1f}% | Stable: {stability_timer:.1f}s | {status}   ", end="")

    cap.release()
    if visualize:
        cv2.destroyAllWindows()
    print(f"\nDone! Extracted {slide_count} slides.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract slides from a lecture video.")
    parser.add_argument("video_path", help="Path to the video file")
    parser.add_argument("--output", default="extracted_slides", help="Output directory")
    parser.add_argument("--major", type=float, default=7.5, help="Major Threshold % (New Slide)")
    parser.add_argument("--minor", type=float, default=2.0, help="Minor Threshold % (Bullet Points)")
    parser.add_argument("--persistence", type=float, default=4.0, help="Seconds a minor change must persist")
    parser.add_argument("--no-show", action="store_true", help="Disable the visualization window")
    parser.add_argument("--delay", type=int, default=1, help="Delay in ms (Speed)")
    
    args = parser.parse_args()
    
    extract_slides(args.video_path, args.output, 
                   major_threshold=args.major, 
                   minor_threshold=args.minor, 
                   persistence=args.persistence,
                   visualize=not args.no_show,
                   delay_ms=args.delay)
