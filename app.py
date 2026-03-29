import streamlit as st
from deepforest import main
import cv2
import PIL.Image as Image
import numpy as np
import os
import pandas as pd
import time
import tempfile
from io import BytesIO

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="DeepForest Tree Detector Pro",
    page_icon="🌲",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM AESTHETICS ---
st.markdown("""
    <style>
    .stApp {
        background: linear-gradient(135deg, #1e3a2a 0%, #172a1d 100%);
        color: white;
    }
    .stTabs [data-baseweb="tab-list"] {
        background-color: rgba(0,0,0,0.2);
        padding: 5px;
        border-radius: 10px;
    }
    .stTabs [data-baseweb="tab"] {
        color: white !important;
        font-weight: bold;
    }
    .stMetric {
        background: rgba(255, 255, 255, 0.05);
        padding: 15px;
        border-radius: 10px;
        border: 1px solid rgba(255, 255, 255, 0.1);
    }
    h1, h2, h3 { color: #f0fdf4 !important; }
    .stButton>button {
        background: linear-gradient(45deg, #4caf50, #2e7d32);
        color: white;
        border: none;
        border-radius: 8px;
        font-weight: bold;
        transition: 0.3s;
    }
    .stButton>button:hover {
        transform: scale(1.02);
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
    }
    </style>
    """, unsafe_allow_html=True)

# --- MODEL LOADING (Shared) ---
@st.cache_resource
def load_deepforest_model():
    model = main.deepforest()
    model.load_model("weecology/deepforest-tree")
    return model

with st.spinner("🌲 Warming up DeepForest ML Engine..."):
    model = load_deepforest_model()

# --- SIDEBAR TOOLS ---
st.sidebar.header("Global Configuration")
confidence_threshold = st.sidebar.slider("Confidence Filter", 0.05, 1.0, 0.35)

st.sidebar.markdown("---")
st.sidebar.subheader("Highlight Aesthetics")
box_thickness = st.sidebar.slider("Line Thickness", 1, 10, 3)
box_color_name = st.sidebar.selectbox("Highlight Color", ["Neon Green", "Cyan", "Yellow", "Hot Pink", "Red"])

COLOR_MAP = {
    "Neon Green": (20, 255, 57), # BGR for CV2
    "Cyan": (255, 255, 0),
    "Yellow": (0, 255, 255),
    "Hot Pink": (180, 105, 255),
    "Red": (0, 0, 255)
}
bgr_color = COLOR_MAP[box_color_name]
rgb_color = (bgr_color[2], bgr_color[1], bgr_color[0])

# --- MAIN APP LAYOUT ---
st.title("🌲 Autonomous Forestry Inspection Dashboard")
tab_img, tab_vid = st.tabs(["🖼️ High-Res Image Analysis", "🎥 Dynamic Video Processing"])

# --- IMAGE MODE ---
with tab_img:
    st.subheader("Still Imagery Detection")
    uploaded_image = st.file_uploader("Upload Drone Photo", type=["jpg", "jpeg", "png"], key="img_up")
    
    if uploaded_image:
        # Process Image
        img_raw = Image.open(uploaded_image)
        img_array = np.array(img_raw)
        if img_array.shape[-1] == 4:
            img_array = cv2.cvtColor(img_array, cv2.COLOR_RGBA2RGB)
            
        col1, col2 = st.columns(2)
        with col1:
            st.image(img_raw, use_container_width=True, caption="Original Feed")
        
        if st.button("🚀 SCAN IMAGE", key="btn_img"):
            with st.spinner("Analyzing pixels..."):
                # Detect
                predictions = model.predict_image(image=img_array)
                if predictions is not None and not predictions.empty:
                    predictions = predictions[predictions.score >= confidence_threshold]
                    tree_count = len(predictions)
                    
                    # Manual Draw for Reliability
                    processed_image = img_array.copy()
                    for _, row in predictions.iterrows():
                        cv2.rectangle(processed_image, 
                                      (int(row["xmin"]), int(row["ymin"])), 
                                      (int(row["xmax"]), int(row["ymax"])), 
                                      bgr_color, box_thickness)
                else:
                    tree_count = 0
                    processed_image = img_array

                with col2:
                    st.image(processed_image, use_container_width=True, caption=f"Detection Blueprint")
                    st.metric("Detected Trees", tree_count)
                    
                    # Exports
                    csv = predictions.to_csv(index=False).encode('utf-8')
                    st.download_button("📊 Export CSV Results", csv, "tree_counts.csv", "text/csv")

# --- VIDEO MODE ---
with tab_vid:
    st.subheader("Dynamic Video Stream Analysis")
    uploaded_video = st.file_uploader("Upload Drone Footage", type=["mp4", "avi", "mov"], key="vid_up")
    
    if uploaded_video:
        # Sidebar Video settings
        st.sidebar.markdown("---")
        st.sidebar.subheader("Video Options")
        frame_skip = st.sidebar.slider("Frame Skip", 1, 30, 5, help="Increase to process video faster. 5 = process 1 every 5 frames.")
        
        # Temporary file save for OpenCV
        tfile = tempfile.NamedTemporaryFile(delete=False)
        tfile.write(uploaded_video.read())
        
        col_v1, col_v2 = st.columns([2, 1])
        st_frame = col_v1.empty()
        st_metric = col_v2.empty()
        st_progress = col_v1.progress(0)
        
        if st.button("🎬 BEGIN VIDEO SCAN", key="btn_vid"):
            cap = cv2.VideoCapture(tfile.name)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            current_frame_idx = 0
            
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Check frame skip
                if current_frame_idx % frame_skip == 0:
                    # Convert to RGB for DeepForest
                    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    
                    # Predict
                    predictions = model.predict_image(image=frame_rgb)
                    
                    if predictions is not None and not predictions.empty:
                        predictions = predictions[predictions.score >= confidence_threshold]
                        tree_count = len(predictions)
                        # Draw highlights
                        for _, row in predictions.iterrows():
                            cv2.rectangle(frame, 
                                          (int(row["xmin"]), int(row["ymin"])), 
                                          (int(row["xmax"]), int(row["ymax"])), 
                                          bgr_color, box_thickness)
                    else:
                        tree_count = 0
                    
                    # Update UI
                    st_frame.image(frame, channels="BGR", use_container_width=True)
                    st_metric.metric("Live Count", tree_count)
                    st_progress.progress(current_frame_idx / total_frames)
                
                current_frame_idx += 1
                
            cap.release()
            st.success("✅ Video Processing Complete!")
            st.balloons()

# --- FOOTER ---
st.markdown("---")
st.caption("DeepForest V2.1 + Streamlit | Proximity Detection for Forestry Aerial Datasets")