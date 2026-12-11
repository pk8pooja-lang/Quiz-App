import json
import os
import streamlit as st
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Google Gemini Free API")

# Get API key from Streamlit Secrets, environment, or sidebar input
default_key = ""
try:
    default_key = st.secrets.get("GEMINI_API_KEY", "")
except Exception:
    default_key = os.getenv("GEMINI_API_KEY", "")

api_key = st.sidebar.text_input(
    "Gemini API Key",
    value=default_key,
    type="password",
    help="Get a free API key from aistudio.google.com/apikey",
)

model_name = st.sidebar.selectbox(
    "Model",
    options=[
        "gemini-2.5-flash",
        "gemini-2.5-flash-lite",
    ],
    index=0,
)

topic = st.text_input("Quiz Topic", placeholder="e.g., Data Structures and Algorithms")
col1, col2 = st.columns(2)
with col1:
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
with col2:
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)


def generate_quiz(client: genai.Client, model: str, topic_str: str, level: str, count: int) -> list[dict]:
    prompt = f"""Create a {level} multiple-choice quiz with {count} questions about "{topic_str}".
Return ONLY valid JSON matching this exact structure:
{{
  "questions": [
    {{
      "question": "Question text?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Option A",
      "explanation": "Brief explanation of why this answer is correct."
    }}
  ]
}}"""

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction="You are a helpful quiz generator that always outputs valid JSON.",
            temperature=0.4,
            response_mime_type="application/json",
        ),
    )
    data = json.loads(response.text or "{}")
    return data.get("questions", [])


if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = []

if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your `GEMINI_API_KEY` in the sidebar or Streamlit Secrets.")
    elif not topic.strip():
        st.warning("Please enter a quiz topic first.")
    else:
        with st.spinner("Generating quiz..."):
            try:
                client = genai.Client(api_key=api_key.strip())
                st.session_state.quiz_data = generate_quiz(
                    client=client,
                    model=model_name,
                    topic_str=topic.strip(),
                    level=difficulty,
                    count=num_questions,
                )
            except Exception as exc:
                st.error(f"Failed to generate quiz: {exc}")

if st.session_state.quiz_data:
    st.divider()
    user_answers = {}

    for idx, item in enumerate(st.session_state.quiz_data):
        q_text = item.get("question", f"Question {idx + 1}")
        options = item.get("options", [])
        st.subheader(f"Q{idx + 1}. {q_text}")
        if options:
            user_answers[idx] = st.radio(
                "Choose an answer:",
                options=options,
                key=f"q_{idx}",
                index=None,
            )

    if st.button("Submit Quiz"):
        score = 0
        total = len(st.session_state.quiz_data)
        st.divider()
        for idx, item in enumerate(st.session_state.quiz_data):
            correct = item.get("answer")
            explanation = item.get("explanation", "")
            picked = user_answers.get(idx)
            if picked == correct:
                score += 1
                st.success(f"Q{idx + 1}: Correct! ({correct})")
            else:
                st.error(f"Q{idx + 1}: Your answer: {picked or 'None'} | Correct answer: {correct}")
            if explanation:
                st.caption(explanation)
        st.info(f"Final Score: {score} / {total}")
