
import requests
import streamlit as st
from style import apply_styles

API_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="Repository Search | OpenSource Finder",
    layout="wide"
)

apply_styles()

st.title("Repository Search")
st.caption(
    "Discover open-source repositories using different information retrieval methods."
)

st.divider()

# Search controls
st.subheader("Search repositories")

query = st.text_input(
    "Search query",
    placeholder="e.g. beginner-friendly Flutter application using Firebase"
)

search_method = st.selectbox(
    "Retrieval method",
    [
        "Boolean Retrieval",
        "TF-IDF",
        "BM25",
        "Dense Retrieval (E5)",
        "Hybrid Retrieval (RRF)"
    ]
)

search_clicked = st.button("Search", type="primary")

# Search execution
if search_clicked:

    if not query.strip():
        st.warning("Please enter a search query.")

    else:
        try:
            with st.spinner("Searching repositories..."):

                response = requests.post(
                    f"{API_URL}/retrieve",
                    json={
                        "query": query,
                        "method": search_method,
                        "top_k": 10
                    },
                    timeout=120
                )

                response.raise_for_status()
                data = response.json()

            st.session_state.search_results = data
            st.session_state.search_error = None

        except requests.exceptions.ConnectionError:
            st.session_state.search_error = (
                "Cannot connect to the backend. "
                "Please make sure FastAPI is running."
            )

        except requests.exceptions.Timeout:
            st.session_state.search_error = (
                "The search request timed out. Please try again."
            )

        except requests.exceptions.RequestException as error:
            st.session_state.search_error = str(error)


# Display errors
if st.session_state.get("search_error"):
    st.error(st.session_state.search_error)


# Display results
if "search_results" in st.session_state:

    data = st.session_state.search_results

    st.divider()

    st.subheader("Search Results")

    st.caption(
        f"Query: {data['query']} | "
        f"Method: {data['method']} | "
        f"Results: {data['total_results']}"
    )

    if not data["results"]:
        st.info("No matching repositories found.")

    for repo in data["results"]:

        with st.container(border=True):

            col1, col2 = st.columns([5, 1])

            with col1:
                st.markdown(
                    f"**{repo['rank']}. [{repo['full_name']}]"
                    f"({repo['url']})**"
                )

            with col2:
                if repo["score"] is not None:
                    st.caption(f"Score: {repo['score']:.4f}")
                else:
                    st.caption("Boolean match")

            st.write(
                repo.get("description") or "No description available."
            )

            details = []

            if repo.get("language"):
                details.append(f"Language: {repo['language']}")

            if repo.get("stars") is not None:
                details.append(f"Stars: {repo['stars']:,}")

            if details:
                st.caption(" | ".join(details))

            topics = repo.get("topics") or []

            if topics:
                st.caption("Topics: " + ", ".join(topics[:10]))
