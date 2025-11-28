# app.py

import time
from typing import Optional

import cv2
import numpy as np
from PIL import Image
import streamlit as st

from behavior_analyzer import BehaviorAnalyzer
from face_verifier import FaceVerifier


# ------------- Helpers ------------- #

def init_session_state():
    if "click_timestamps" not in st.session_state:
        st.session_state.click_timestamps = []
    if "captured_image" not in st.session_state:
        st.session_state.captured_image = None
    if "last_verification" not in st.session_state:
        st.session_state.last_verification = None


def log_click():
    """Callback for the click button."""
    t = time.time()
    st.session_state.click_timestamps.append(t)


def capture_webcam_frame() -> Optional[np.ndarray]:
    """Capture a single frame from the webcam using OpenCV."""
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        return None

    ret, frame = cap.read()
    cap.release()

    if not ret:
        return None

    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return frame_rgb


# ------------- UI Layout ------------- #

def main():
    st.set_page_config(
        page_title="Human Verification System",
        page_icon="🧠",
        layout="centered",
    )

    init_session_state()

    st.title("🧠 Human Verification System")
    st.caption(
        "Hybrid system combining **user behavior analysis** "
        "and **facial recognition** to distinguish humans from bots."
    )

    st.sidebar.header("About")
    st.sidebar.markdown(
        """
        **Features**
        - Mouse click behavior analysis  
        - Simple facial analysis using DeepFace  
        - Combined score for human vs. bot decision
        """
    )

    st.sidebar.markdown("---")
    if st.sidebar.button("Reset session"):
        st.session_state.click_timestamps = []
        st.session_state.captured_image = None
        st.session_state.last_verification = None
        st.experimental_rerun()

    tab_behavior, tab_face, tab_result = st.tabs(
        ["1️⃣ Behavior", "2️⃣ Face", "3️⃣ Result"]
    )

    # -------- Behavior Tab -------- #
    with tab_behavior:
        st.subheader("Mouse / Click Behavior")

        st.write(
            "اضغط على الزر ده كذا مرة بسرعة وبشكل طبيعي. "
            "النظام هيقيس الفواصل الزمنية بين الضغطات علشان يحاول يفرّق بين human و bot."
        )

        st.button("Click here repeatedly", on_click=log_click)

        num_clicks = len(st.session_state.click_timestamps)
        st.info(f"Number of recorded clicks: **{num_clicks}**")

        if num_clicks >= 2:
            features = BehaviorAnalyzer.extract_features(
                st.session_state.click_timestamps
            )
            score = BehaviorAnalyzer.compute_score(features)
            summary = BehaviorAnalyzer.describe(features, score)

            st.markdown("**Behavior analysis:**")
            st.json(summary)
        else:
            st.warning("اضغط على الزر على الأقل 5 مرات علشان نحصل على تحليل كويس.")

    # -------- Face Tab -------- #
    with tab_face:
        st.subheader("Facial Verification (DeepFace)")

        st.write("تقدر تلتقط صورة من الكاميرا أو ترفع صورة لك من الجهاز.")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**📷 Capture from webcam**")
            if st.button("Capture webcam frame"):
                frame = capture_webcam_frame()
                if frame is None:
                    st.error(
                        "لم أستطع فتح الكاميرا. "
                        "تأكد إن الكاميرا شغالة والبرنامج شغال على جهازك المحلي."
                    )
                else:
                    st.session_state.captured_image = frame
                    st.success("تم التقاط الصورة من الكاميرا.")

        with col2:
            st.markdown("**📁 Upload an image**")
            uploaded = st.file_uploader(
                "Upload a face image (jpg/png)", type=["jpg", "jpeg", "png"]
            )
            if uploaded is not None:
                img = Image.open(uploaded).convert("RGB")
                st.session_state.captured_image = np.array(img)
                st.success("تم رفع الصورة بنجاح.")

        if st.session_state.captured_image is not None:
            st.markdown("**Preview:**")
            st.image(st.session_state.captured_image, use_column_width=True)

            if st.button("Analyze face with DeepFace"):
                with st.spinner("Analyzing face..."):
                    face_score, info = FaceVerifier.analyze_face(
                        st.session_state.captured_image
                    )

                if "error" in info:
                    st.error(f"Error during DeepFace analysis: {info['error']}")
                else:
                    st.success(
                        f"Face score: **{info['face_score']}** "
                        f"(0 = no face, 1 = strong human face)"
                    )
                    st.markdown("**Raw DeepFace output (simplified):**")
                    st.json(info["raw"])
        else:
            st.info("لسه مفيش صورة. التقط صورة من الكاميرا أو ارفع صورة من جهازك.")

    # -------- Result Tab -------- #
    with tab_result:
        st.subheader("Final Human vs Bot Decision")

        st.write(
            "النظام بيجمع بين سلوك الضغط على الماوس وتحليل الوجه "
            "علشان يطلع score نهائي."
        )

        if st.button("Run full verification"):
            # Behavior part
            behavior_features = BehaviorAnalyzer.extract_features(
                st.session_state.click_timestamps
            )
            behavior_score = BehaviorAnalyzer.compute_score(behavior_features)

            # Face part
            face_score = 0.0
            face_info = None
            if st.session_state.captured_image is not None:
                face_score, face_info = FaceVerifier.analyze_face(
                    st.session_state.captured_image
                )

            # Fusion
            final_score = 0.6 * behavior_score + 0.4 * face_score

            # Simple thresholding
            threshold = 0.6
            label = "Human" if final_score >= threshold else "Bot / Suspicious"

            result = {
                "behavior_score": round(behavior_score, 3),
                "face_score": round(face_score, 3),
                "final_score": round(final_score, 3),
                "decision_threshold": threshold,
                "label": label,
            }

            st.session_state.last_verification = {
                "behavior_features": BehaviorAnalyzer.describe(
                    behavior_features, behavior_score
                ),
                "face_info": face_info,
                "fusion_result": result,
            }

        # Display last result
        if st.session_state.last_verification is not None:
            fusion_result = st.session_state.last_verification["fusion_result"]
            label = fusion_result["label"]

            if label == "Human":
                st.success(
                    f"✅ Final decision: **{label}** "
                    f"(score = {fusion_result['final_score']})"
                )
            else:
                st.error(
                    f"⚠️ Final decision: **{label}** "
                    f"(score = {fusion_result['final_score']})"
                )

            with st.expander("Details: behavior features"):
                st.json(st.session_state.last_verification["behavior_features"])

            if st.session_state.last_verification["face_info"] is not None:
                with st.expander("Details: face analysis (DeepFace)"):
                    st.json(st.session_state.last_verification["face_info"])

        else:
            st.info("اضغط على زر **Run full verification** علشان تشوف النتيجة النهائية.")


if __name__ == "__main__":
    main()
