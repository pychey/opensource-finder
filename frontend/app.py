
import streamlit as st

st.set_page_config(
    page_title="OpenSource Finder",
    page_icon="O",
    layout="wide",
    initial_sidebar_state="expanded"
)

from style import apply_styles

apply_styles()

pages = [
    st.Page(
        "pages/chatbot.py",
        title="Chatbot",
        url_path="",
        default=True
    ),
    st.Page(
        "pages/repo_search.py",
        title="Repository Search",
        url_path="repo_search"
    ),
    st.Page(
        "pages/evaluation.py",
        title="Evaluation",
        url_path="evaluation"
    )
]

navigation = st.navigation(pages)
navigation.run()
