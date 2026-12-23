
import requests
import streamlit as st
from style import apply_styles

API_URL = "http://127.0.0.1:8000"
USER_AVATAR = ":material/person:"
ASSISTANT_AVATAR = ":material/account_tree:"

st.set_page_config(
    page_title="Chatbot | OpenSource Finder",
    layout="wide"
)

apply_styles()

# Initialize conversation history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Page heading
col1, col2 = st.columns([5, 1])

with col1:
    st.title("Chatbot")
    st.caption("Discover open-source repositories through conversation.")

with col2:
    if st.button("New Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

st.divider()

# Display previous messages
for message in st.session_state.messages:
    avatar = (
        USER_AVATAR
        if message["role"] == "user"
        else ASSISTANT_AVATAR
    )

    with st.chat_message(message["role"], avatar=avatar):
        st.markdown(message["content"])

# User message input
prompt = st.chat_input(
    "Ask about an open-source project..."
)

if prompt:

    # Display user message
    with st.chat_message("user", avatar=USER_AVATAR):
        st.markdown(prompt)

    # Send previous conversation to backend
    history = st.session_state.messages.copy()

    try:
        with st.chat_message("assistant", avatar=ASSISTANT_AVATAR):
            with st.spinner("Searching repositories..."):

                response = requests.post(
                    f"{API_URL}/chat",
                    json={
                        "message": prompt,
                        "history": history
                    },
                    timeout=120
                )

                response.raise_for_status()
                data = response.json()

            answer = data["answer"]
            st.markdown(answer)

        # Save conversation temporarily
        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        st.session_state.messages.append({
            "role": "assistant",
            "content": answer
        })

    except requests.exceptions.ConnectionError:
        st.error("Cannot connect to the backend. Please check FastAPI.")

    except requests.exceptions.Timeout:
        st.error("The request timed out. Please try again.")

    except requests.exceptions.RequestException as error:
        st.error(f"Request failed: {error}")
