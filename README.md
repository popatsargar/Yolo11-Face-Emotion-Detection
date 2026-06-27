# 😊 YOLO11 Face Emotion Detection

A web-based **Face Emotion Detection** application built using **YOLO11**, **Flask**, and **OpenCV**. The application runs in your browser, allowing users to perform real-time emotion detection using a webcam or analyze uploaded videos.

> **Note:** The trained model files (`face.pt` and `best.onnx`) are **not included** in this repository due to their large size. Place the required model files in the project root before running the application.

---

# ✨ Features

* 🌐 Browser-based interface using Flask
* 📷 Real-time emotion detection from webcam
* 📹 Upload videos for emotion analysis
* 😊 Detect multiple facial emotions
* 📊 Export detection results to Excel
* 💾 Save processed videos with predictions
* ⚡ Fast inference using YOLO11

---

# 📁 Project Structure

```text
Yolo11-Face-Emotion-Detection/
│── app.py
│── requirements.txt
│── Face_Emotion_Detection_Yolo_11.ipynb
│── static/
│── templates/
│── pages/
│── LICENSE
└── README.md

# Model files (Not included)
face.pt
best.onnx
```

---

# 🚀 Installation

## 1. Clone the repository

```bash
git clone https://github.com/popatsargar/Yolo11-Face-Emotion-Detection.git
cd Yolo11-Face-Emotion-Detection
```

## 2. Create a virtual environment (Optional)

### Windows

```bash
python -m venv venv
venv\Scripts\activate
```

### Linux/macOS

```bash
python3 -m venv venv
source venv/bin/activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

# 📥 Download the Model

The trained model files are **not included** in this repository.

Download or train the following files separately and place them in the project root:

* `face.pt`
* `best.onnx`

Your project structure should look like:

```text
Yolo11-Face-Emotion-Detection/
│── app.py
│── face.pt
│── best.onnx
│── requirements.txt
```

---

# ▶️ Run the Application

Start the Flask server:

```bash
python app.py
```

Open your browser and navigate to:

```text
http://127.0.0.1:5000
```

The application provides:

* Live webcam emotion detection
* Video upload and processing
* Emotion prediction results
* Downloadable processed videos
* Excel report generation

---

# 🧠 Model

This project uses a custom-trained **YOLO11** model for facial emotion recognition.

Supported emotions may include:

* Happy 😊
* Sad 😢
* Angry 😠
* Surprise 😲
* Fear 😨
* Neutral 😐
* Disgust 🤢

*(Classes depend on the model you trained.)*

---

# 📦 Requirements

* Python 3.10+
* Flask
* OpenCV
* Ultralytics
* NumPy
* Pandas
* OpenPyXL

Install all dependencies with:

```bash
pip install -r requirements.txt
```

---

# 📊 Output

The application can generate:

* Live emotion predictions
* Processed video with annotations
* Excel report of detections

---

# 🌟 Future Improvements

* User authentication
* Cloud deployment
* Mobile-friendly interface
* Real-time analytics dashboard
* Improved tracking across video frames

---

# 🤝 Contributing

Contributions, suggestions, and bug reports are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Commit your changes.
4. Open a Pull Request.

---

# 📄 License

This project is licensed under the MIT License.

---

# 👨‍💻 Author

**Popat Sargar**

GitHub: https://github.com/popatsargar

---

## ⭐ Support

If you found this project helpful, consider giving it a ⭐ on GitHub!
