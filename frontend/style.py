
import streamlit as st


def apply_styles():
    st.markdown(
        """
        <style>
        /* Main application */
        .stApp {
            background-color: #FFFFFF;
            color: #171717;
        }

        /* Sidebar */
        section[data-testid="stSidebar"] {
            background-color: #171717;
        }

        section[data-testid="stSidebar"] * {
            color: #FFFFFF;
        }

        /* Sidebar navigation */
        section[data-testid="stSidebar"] [data-testid="stSidebarNav"] {
            background-color: #171717;
        }

        /* Main headings */
        h1, h2, h3 {
            color: #171717;
            font-weight: 600;
        }

        /* Buttons */
        .stButton button {
            background-color: #171717;
            color: #FFFFFF;
            border: 1px solid #171717;
            border-radius: 5px;
        }

        .stButton button:hover {
            background-color: #333333;
            color: #FFFFFF;
            border-color: #333333;
        }

        /* Input fields */
        .stTextInput input,
        .stTextArea textarea {
            background-color: #FFFFFF;
            color: #171717;
            border: 1px solid #CCCCCC;
            border-radius: 5px;
        }

        /* Dividers */
        hr {
            border-color: #DDDDDD;
        }
        </style>
        """,
        unsafe_allow_html=True
    )
