from ultralytics import YOLO
import cv2
import pandas as pd
from tkinter import Tk, filedialog, messagebox
from datetime import datetime
import os
import sys

def process_video(video_source, model, output_excel='emotion_results.xlsx', save_output_video=True):
    """
    Process video and save emotion detection results to Excel
    video_source: 0 for webcam or path to video file
    """
    cap = cv2.VideoCapture(video_source)
    
    if not cap.isOpened():
        print("Error: Could not open video source")
        return
    
    # Get video properties
    fps = cap.get(cv2.CAP_PROP_FPS) if video_source != 0 else 30
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) if video_source != 0 else 0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    # Store detection results
    detection_data = []
    frame_count = 0
    processed_frames = []
    
    # Webcam mode - show live with ESC to stop
    is_webcam = (video_source == 0)
    
    if is_webcam:
        print(f"Processing webcam...")
        print("Press ESC to stop and save results")
    else:
        print(f"Processing video file...")
        print(f"Total frames: {total_frames}")
        print("Processing... Please wait.")
    
    # Setup video writer for uploaded videos
    video_writer = None
    output_video_path = None
    if not is_webcam and save_output_video:
        output_video_path = output_excel.replace('.xlsx', '_processed.mp4')
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        video_writer = cv2.VideoWriter(output_video_path, fourcc, fps, (width, height))
    
    while True:
        ret, frame = cap.read()
        if not ret:
            if not is_webcam:
                print("\n✓ Video processing complete!")
            else:
                print("End of video or failed to grab frame.")
            break  
        
        frame_count += 1
        timestamp = frame_count / fps if fps > 0 else frame_count
        
        # Show progress for uploaded videos
        if not is_webcam and total_frames > 0 and frame_count % 30 == 0:
            progress = (frame_count / total_frames) * 100
            sys.stdout.write(f"\rProgress: {progress:.1f}% ({frame_count}/{total_frames} frames)")
            sys.stdout.flush()
        
        gray_image = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray_image_3d = cv2.merge([gray_image, gray_image, gray_image]) 
        
        results = model(gray_image_3d, verbose=False)
        result = results[0]
        
        # Extract detection information
        if result.boxes is not None and len(result.boxes) > 0:
            for idx, box in enumerate(result.boxes):
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                confidence = float(box.conf[0].cpu().numpy())
                class_id = int(box.cls[0].cpu().numpy())
                
                # Get emotion label
                emotion = result.names[class_id] if hasattr(result, 'names') else f"Class_{class_id}"
                
                detection_data.append({
                    'Frame': frame_count,
                    'Timestamp (seconds)': round(timestamp, 2),
                    'Detection ID': idx + 1,
                    'Emotion': emotion,
                    'Confidence': round(confidence, 4),
                    'BBox_X1': int(x1),
                    'BBox_Y1': int(y1),
                    'BBox_X2': int(x2),
                    'BBox_Y2': int(y2)
                })
        
        try:
            annotated_frame = result.plot()
        except AttributeError:
            print("Error: plot() method not available for results.")
            break
        
        # For webcam: show live feed
        if is_webcam:
            cv2.imshow('YOLO Inference', annotated_frame)
            if cv2.waitKey(1) == 27:  # ESC key
                break
        # For uploaded video: save to file without displaying
        elif video_writer is not None:
            video_writer.write(annotated_frame)
    
    cap.release()
    if video_writer is not None:
        video_writer.release()
    cv2.destroyAllWindows()
    
    # Save to Excel
    if detection_data:
        df = pd.DataFrame(detection_data)
        
        # Create summary statistics
        summary_data = df.groupby('Emotion').agg({
            'Confidence': ['mean', 'max', 'min'],
            'Frame': 'count'
        }).round(4)
        summary_data.columns = ['Avg_Confidence', 'Max_Confidence', 'Min_Confidence', 'Total_Detections']
        summary_data = summary_data.reset_index()
        
        # Write to Excel with multiple sheets
        with pd.ExcelWriter(output_excel, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Detailed Results', index=False)
            summary_data.to_excel(writer, sheet_name='Summary', index=False)
            
            # Add metadata sheet
            metadata = pd.DataFrame({
                'Property': ['Video Source', 'Total Frames', 'Total Detections', 'Processing Date'],
                'Value': [
                    'Webcam' if video_source == 0 else os.path.basename(video_source),
                    frame_count,
                    len(detection_data),
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                ]
            })
            metadata.to_excel(writer, sheet_name='Metadata', index=False)
        
        print(f"\n✓ Results saved to: {output_excel}")
        print(f"  Total frames processed: {frame_count}")
        print(f"  Total detections: {len(detection_data)}")
        print(f"  Unique emotions detected: {df['Emotion'].nunique()}")
        
        if output_video_path and os.path.exists(output_video_path):
            print(f"  Processed video saved to: {output_video_path}")
            
            # Ask user if they want to play the processed video
            if not is_webcam:
                play_choice = messagebox.askyesno(
                    "Processing Complete",
                    f"Video processing complete!\n\n"
                    f"Results saved to:\n{output_excel}\n\n"
                    f"Processed video saved to:\n{output_video_path}\n\n"
                    "Would you like to play the processed video?"
                )
                
                if play_choice:
                    play_processed_video(output_video_path)
        
        return output_excel
    else:
        print("No detections found in the video.")
        return None


def play_processed_video(video_path):
    """Play the processed video with controls"""
    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        print("Error: Could not open processed video")
        return
    
    print("\nPlaying processed video...")
    print("Controls: SPACE=Pause/Resume, ESC=Exit")
    
    paused = False
    
    while True:
        if not paused:
            ret, frame = cap.read()
            if not ret:
                print("Video playback finished.")
                break
            
            cv2.imshow('Processed Video - Press ESC to exit, SPACE to pause', frame)
        
        key = cv2.waitKey(30) & 0xFF
        
        if key == 27:  # ESC key
            break
        elif key == 32:  # SPACE key
            paused = not paused
            if paused:
                print("Paused")
            else:
                print("Resumed")
    
    cap.release()
    cv2.destroyAllWindows()


def main():
    """Main function to choose between webcam or video file"""
    model = YOLO('best.onnx')
    
    # Create GUI for option selection
    root = Tk()
    root.withdraw()  # Hide the main window
    
    choice = messagebox.askyesnocancel(
        "Video Source Selection",
        "Choose video source:\n\n"
        "YES - Upload Video File\n"
        "NO - Use Webcam\n"
        "CANCEL - Exit"
    )
    
    if choice is None:  # Cancel
        print("Application cancelled.")
        return
    
    if choice:  # Yes - Upload video
        video_path = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=[
                ("Video files", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv"),
                ("All files", "*.*")
            ]
        )
        
        if not video_path:
            print("No file selected. Exiting.")
            return
        
        # Ask for output Excel filename
        output_excel = filedialog.asksaveasfilename(
            title="Save Results As",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"emotion_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )
        
        if not output_excel:
            output_excel = f"emotion_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        process_video(video_path, model, output_excel)
        
    else:  # No - Use webcam
        output_excel = f"emotion_results_webcam_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        process_video(0, model, output_excel)
    
    root.destroy()


if __name__ == "__main__":
    main()
