import torch

# 1. Add the specific class to the safe list BEFORE importing YOLO
# This addresses the "Unsupported global: ultralytics.nn.tasks.DetectionModel" error
torch.serialization.add_safe_globals(["ultralytics.nn.tasks.DetectionModel"])

# Now import the rest
from ultralytics import YOLO
import cv2

def run_inference():
    try:
        # 2. Load the model - we'll try to force weights_only=False inside the load
        # if your version of Ultralytics supports it, or let the allowlist do the work.
        model = YOLO("face.pt")
        print("Success! Model loaded.")
        
        # 3. Run on your image
        # 'imgsz=640' is standard, but you can go higher (1280) for small faces
        results = model.predict(source="img.png", conf=0.25, imgsz=640)

        # 4. Display results
        for r in results:
            annotated_image = r.plot()
            cv2.imshow("YOLO11 Face Detection", annotated_image)
            print(f"Detected {len(r.boxes)} faces.")
            cv2.waitKey(0)
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        cv2.destroyAllWindows()

if __name__ == "__main__":
    run_inference()