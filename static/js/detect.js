let isLiveDetectionActive = false;

// Start Live Detection
function startLiveDetection() {
  const liveContainer = document.getElementById("liveContainer");
  const videoFeed = document.getElementById("videoFeed");

  // Show live container
  liveContainer.style.display = "block";

  // Scroll to video
  liveContainer.scrollIntoView({ behavior: "smooth" });

  // Start video feed
  fetch("/start_live_detection", {
    method: "POST",
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.status === "started") {
        isLiveDetectionActive = true;
        videoFeed.src = "/video_feed?" + new Date().getTime();
      }
    })
    .catch((error) => {
      console.error("Error starting live detection:", error);
      alert("Failed to start live detection. Please check your webcam.");
    });
}

// Stop Live Detection
function stopLiveDetection() {
  fetch("/stop_live_detection", {
    method: "POST",
  })
    .then((response) => response.json())
    .then((data) => {
      isLiveDetectionActive = false;
      document.getElementById("liveContainer").style.display = "none";
      document.getElementById("videoFeed").src = "";

      // Show save dialog with session stats
      showSaveModal(data);
    })
    .catch((error) => {
      console.error("Error stopping live detection:", error);
      alert("Error stopping live detection.");
    });
}

// Show Save Modal with session stats
function showSaveModal(sessionData) {
  const modal = document.getElementById("saveModal");
  const statsDiv = document.getElementById("modalStats");
  const emotionsDiv = document.getElementById("modalEmotions");

  // Populate stats
  statsDiv.innerHTML = `
    <div style="background:rgba(99,102,241,0.12); border:1px solid var(--primary-color,#6366f1); border-radius:10px; padding:0.75rem;">
      <strong style="font-size:1.4rem; color:var(--primary-color,#6366f1);">${sessionData.total_frames || 0}</strong>
      <p style="color:var(--text-secondary,#aaa); margin:0; font-size:0.85rem;">Frames</p>
    </div>
    <div style="background:rgba(99,102,241,0.12); border:1px solid var(--primary-color,#6366f1); border-radius:10px; padding:0.75rem;">
      <strong style="font-size:1.4rem; color:var(--primary-color,#6366f1);">${sessionData.total_detections || 0}</strong>
      <p style="color:var(--text-secondary,#aaa); margin:0; font-size:0.85rem;">Detections</p>
    </div>
    <div style="background:rgba(99,102,241,0.12); border:1px solid var(--primary-color,#6366f1); border-radius:10px; padding:0.75rem;">
      <strong style="font-size:1.4rem; color:var(--primary-color,#6366f1);">${sessionData.unique_emotions || 0}</strong>
      <p style="color:var(--text-secondary,#aaa); margin:0; font-size:0.85rem;">Emotions</p>
    </div>
  `;

  // Populate emotions breakdown
  const emotions = sessionData.emotions_detected || {};
  if (Object.keys(emotions).length > 0) {
    let html = '<div style="margin-bottom:0.5rem;"><strong style="color:var(--text-primary,#fff);">Emotion Breakdown:</strong></div>';
    html += '<div style="display:flex; flex-wrap:wrap; gap:0.5rem; justify-content:center;">';
    for (const [emotion, count] of Object.entries(emotions)) {
      html += `<span style="background:rgba(99,102,241,0.15); border:1px solid var(--primary-color,#6366f1); border-radius:20px; padding:0.3rem 0.8rem; color:var(--text-primary,#fff); font-size:0.9rem;">
        <strong>${count}</strong> ${emotion}
      </span>`;
    }
    html += '</div>';
    emotionsDiv.innerHTML = html;
  } else {
    emotionsDiv.innerHTML = '<p style="color:var(--text-secondary,#aaa);">No detections recorded in this session.</p>';
  }

  document.getElementById("saveStatus").textContent = "";
  document.getElementById("saveBtn").disabled = false;
  document.getElementById("saveBtn").innerHTML = '<i class="fas fa-file-excel"></i> Yes, Save to Excel';

  modal.style.display = "flex";
}

// Save live results to Excel
function saveLiveResults() {
  const saveBtn = document.getElementById("saveBtn");
  const saveStatus = document.getElementById("saveStatus");

  saveBtn.disabled = true;
  saveBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';
  saveStatus.textContent = "";

  fetch("/save_live_results", {
    method: "POST",
  })
    .then((response) => response.json())
    .then((data) => {
      if (data.status === "saved") {
        saveBtn.innerHTML = '<i class="fas fa-check"></i> Saved!';
        saveStatus.textContent = "Saved to: " + data.output_excel;
        saveStatus.style.color = "#4ade80";
        setTimeout(() => {
          document.getElementById("saveModal").style.display = "none";
        }, 2500);
      } else {
        saveStatus.textContent = "Error: " + (data.error || "Unknown error");
        saveStatus.style.color = "#f87171";
        saveBtn.disabled = false;
        saveBtn.innerHTML = '<i class="fas fa-file-excel"></i> Retry Save';
      }
    })
    .catch((error) => {
      saveStatus.textContent = "Network error: " + error.message;
      saveStatus.style.color = "#f87171";
      saveBtn.disabled = false;
      saveBtn.innerHTML = '<i class="fas fa-file-excel"></i> Retry Save';
    });
}

// Discard live results without saving
function discardLiveResults() {
  document.getElementById("saveModal").style.display = "none";
}

// Handle File Selection
function handleFileSelect(event) {
  const file = event.target.files[0];

  if (!file) {
    return;
  }

  // Validate file type
  const allowedTypes = [
    "video/mp4",
    "video/avi",
    "video/mov",
    "video/mkv",
    "video/flv",
    "video/wmv",
  ];
  if (
    !allowedTypes.includes(file.type) &&
    !file.name.match(/\.(mp4|avi|mov|mkv|flv|wmv)$/i)
  ) {
    alert("Please select a valid video file (MP4, AVI, MOV, MKV, FLV, or WMV)");
    event.target.value = "";
    return;
  }

  // Show file info
  document.getElementById("fileName").textContent = file.name;
  document.getElementById("fileSize").textContent = formatFileSize(file.size);

  // Show upload container
  const uploadContainer = document.getElementById("uploadContainer");
  uploadContainer.style.display = "block";
  uploadContainer.scrollIntoView({ behavior: "smooth" });

  // Upload file
  uploadVideo(file);
}

// Upload Video
function uploadVideo(file) {
  const formData = new FormData();
  formData.append("video", file);

  // Show progress animation
  const progressFill = document.getElementById("progressFill");
  progressFill.style.width = "0%";

  fetch("/upload_video", {
    method: "POST",
    body: formData,
  })
    .then((response) => {
      if (!response.ok) {
        throw new Error("Upload failed");
      }
      return response.json();
    })
    .then((data) => {
      if (data.status === "success") {
        // Hide upload container
        document.getElementById("uploadContainer").style.display = "none";

        // Show results
        displayResults(data.results);
      } else {
        throw new Error(data.error || "Processing failed");
      }
    })
    .catch((error) => {
      console.error("Error:", error);
      alert("Error processing video: " + error.message);
      document.getElementById("uploadContainer").style.display = "none";
    });
}

// Display Results
function displayResults(results) {
  // Populate results
  document.getElementById("totalFrames").textContent =
    results.total_frames || 0;
  document.getElementById("totalDetections").textContent =
    results.total_detections || 0;
  document.getElementById("uniqueEmotions").textContent =
    results.unique_emotions || 0;

  // Display emotions detected
  const emotionsDetected = document.getElementById("emotionsDetected");
  if (
    results.emotions_detected &&
    Object.keys(results.emotions_detected).length > 0
  ) {
    let emotionsHTML =
      '<h4>Emotions Detected:</h4><div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1rem; margin-top: 1rem;">';

    for (const [emotion, count] of Object.entries(results.emotions_detected)) {
      emotionsHTML += `
                <div style="background: rgba(99, 102, 241, 0.1); border: 1px solid var(--primary-color); border-radius: 8px; padding: 1rem; text-align: center;">
                    <strong style="font-size: 1.5rem; color: var(--primary-color);">${count}</strong>
                    <p style="color: var(--text-secondary); margin-top: 0.25rem;">${emotion}</p>
                </div>
            `;
    }

    emotionsHTML += "</div>";
    emotionsDetected.innerHTML = emotionsHTML;
    emotionsDetected.style.display = "block";
  } else {
    emotionsDetected.style.display = "none";
  }

  // Show results container
  const resultsContainer = document.getElementById("resultsContainer");
  resultsContainer.style.display = "block";
  resultsContainer.scrollIntoView({ behavior: "smooth" });
}

// Reset Detection
function resetDetection() {
  // Hide all containers
  document.getElementById("liveContainer").style.display = "none";
  document.getElementById("uploadContainer").style.display = "none";
  document.getElementById("resultsContainer").style.display = "none";

  // Reset file input
  document.getElementById("videoFile").value = "";

  // Scroll to top
  window.scrollTo({ top: 0, behavior: "smooth" });
}

// Format File Size
function formatFileSize(bytes) {
  if (bytes === 0) return "0 Bytes";

  const k = 1024;
  const sizes = ["Bytes", "KB", "MB", "GB"];
  const i = Math.floor(Math.log(bytes) / Math.log(k));

  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + " " + sizes[i];
}

// Get Output Folder
function getOutputFolder() {
  fetch("/get_output_folder")
    .then((response) => response.json())
    .then((data) => {
      console.log("Output folder:", data.folder);
    })
    .catch((error) => {
      console.error("Error getting output folder:", error);
    });
}

// Initialize
document.addEventListener("DOMContentLoaded", () => {
  getOutputFolder();
});
