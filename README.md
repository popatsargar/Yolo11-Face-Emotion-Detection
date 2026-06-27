# 😊 YOLO11 Face Emotion Detection

A **Face Emotion Detection** project built using **YOLO11**, **OpenCV**, and **Flask**. This project provides both a **desktop application** and a **browser-based web application** for detecting facial emotions from live webcam streams and uploaded videos using a custom-trained YOLO11 model.

---

## ✨ Features

* 😊 Real-time face emotion detection
* 🎥 Live webcam emotion recognition
* 📂 Upload and analyze video files
* 🌐 Browser-based web application using Flask
* 💻 Standalone desktop application
* ⚡ Fast inference with a custom YOLO11 model
* 📊 Export detection results
* 💾 Save processed output videos
* 🖥️ Simple and user-friendly interface

---

## 😊 Supported Emotions

The model is trained to detect the following **7 facial emotions**:

* 😄 Happy
* 😢 Sad
* 😠 Angry
* 😨 Fear
* 😲 Surprise
* 😐 Neutral
* 🤢 Disgust

---

## 📚 Dataset

The model was trained using the **AffectNet YOLO Format** dataset available on Kaggle.

**Dataset Link:**

https://www.kaggle.com/datasets/fatihkgg/affectnet-yolo-format

The original dataset contains the following emotion classes:

* Angry
* Contempt
* Disgust
* Fear
* Happy
* Neutral
* Sad
* Surprise

For this project, the **Contempt** class was excluded, and the model was trained to recognize the following **7 emotions**:

* Happy
* Sad
* Angry
* Fear
* Surprise
* Neutral
* Disgust

---

## 📁 Project Structure

```text
Yolo11-Face-Emotion-Detection/
│── app.py                          # Desktop application
│── web_app.py                      # Flask web application
│── requirements.txt                # Python dependencies
│── Face_Emotion_Detection_Yolo_11.ipynb
│── templates/                      # HTML templates
│── static/                         # CSS, JavaScript, Images
│── uploads/                        # Uploaded videos
│── outputs/                        # Processed videos
│── README.md
└── LICENSE
```

---

## ⚠️ Model Files

The trained YOLO11 model files are **not included** in this repository due to GitHub's file size limitations.

After downloading or training the model, place the required model file(s) inside the project directory and update the model path in the source code if necessary.

Example:

```text
face.pt
best.onnx
```

---

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/popatsargar/Yolo11-Face-Emotion-Detection.git
cd Yolo11-Face-Emotion-Detection
```

### 2. Create a Virtual Environment (Optional)

**Windows**

```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/macOS**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Required Packages

```bash
pip install -r requirements.txt
```

---

## ▶️ Running the Project

### 💻 Desktop Application

Run the desktop application using:

```bash
python app.py
```

---

### 🌐 Browser-Based Web Application

Run the Flask web application:

```bash
python web_app.py
```

After the server starts, open your browser and navigate to:

```text
http://127.0.0.1:5000/
```

The web application allows you to:

* Upload videos for emotion detection
* Perform real-time webcam emotion detection
* View annotated detection results in your browser
* Download processed videos (if enabled)

---

## 📦 Requirements

* Python 3.10+
* Ultralytics (YOLO11)
* Flask
* OpenCV
* NumPy
* Pandas
* OpenPyXL

Install all dependencies using:

```bash
pip install -r requirements.txt
```

---

## 📊 Output

The application generates:

* ✅ Face detection with bounding boxes
* ✅ Emotion prediction labels
* ✅ Processed output videos
* ✅ Detection reports (if enabled)

---

## 🎯 Applications

* Human-Computer Interaction (HCI)
* Smart Surveillance Systems
* Driver Monitoring Systems
* Healthcare and Patient Monitoring
* Classroom Attention Analysis
* Customer Experience Analytics
* Affective Computing Research

---

## 🔮 Future Improvements

* Support for image uploads
* Face tracking across video frames
* Emotion analytics dashboard
* REST API integration
* Docker deployment
* Mobile application support
* Improved model accuracy

---

## 🤝 Contributing

Contributions are welcome!

If you'd like to improve this project:

1. Fork the repository.
2. Create a new feature branch.
3. Commit your changes.
4. Push your branch.
5. Open a Pull Request.

---

## 📄 License

This project is licensed under the **MIT License**. See the `LICENSE` file for more details.

---

## 👨‍💻 Author

**Popat Sargar**

GitHub: https://github.com/popatsargar

---

## ⭐ Support

If you found this project useful, please consider giving it a **⭐ Star** on GitHub. It helps others discover the project and supports future development.
