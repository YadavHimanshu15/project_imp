
import streamlit as st
import iterative_workflow as workflow


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="LinkedIn AI Post Generator",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# CUSTOM CSS
# ==========================================

st.markdown("""
<style>

.stApp {
    background-color: #f5f7fb;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1200px;
}

.main-title {
    font-size: 38px;
    font-weight: 800;
    color: #172554;
    text-align: center;
}

.subtitle {
    text-align: center;
    color: #64748b;
    font-size: 17px;
    margin-bottom: 30px;
}

.section-card {
    background: white;
    padding: 25px;
    border-radius: 15px;
    border: 1px solid #e2e8f0;
    margin-bottom: 20px;
}

.post-card {
    background: white;
    padding: 30px;
    border-radius: 15px;
    border: 1px solid #dbeafe;
    line-height: 1.8;
    color: #1e293b;
}

.status-approved {
    background: #dcfce7;
    color: #166534;
    padding: 12px;
    border-radius: 10px;
    font-weight: bold;
}

.status-rejected {
    background: #fee2e2;
    color: #991b1b;
    padding: 12px;
    border-radius: 10px;
    font-weight: bold;
}

div.stButton > button {
    width: 100%;
    height: 48px;
    background-color: #2563eb;
    color: white;
    border-radius: 10px;
    border: none;
    font-size: 16px;
    font-weight: 600;
}

div.stButton > button:hover {
    background-color: #1d4ed8;
    color: white;
}

</style>
""", unsafe_allow_html=True)


# ==========================================
# HEADER
# ==========================================

st.markdown(
    '<div class="main-title">💼 LinkedIn AI Post Generator</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">'
    'Generate professional LinkedIn posts using AI, '
    'web search and automated review.'
    '</div>',
    unsafe_allow_html=True
)


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    st.title("💼 LinkedIn AI")

    st.markdown("---")

    st.subheader("About Project")

    st.write(
        "This application uses LangGraph and Groq "
        "to generate and review LinkedIn posts."
    )

    st.markdown("---")

    st.subheader("Workflow")

    st.markdown("""
    1. Enter your topic
    2. AI generates a post
    3. Tavily searches current information if needed
    4. AI reviewer evaluates the post
    5. Writer improves rejected posts
    6. Final post is displayed
    """)

    st.markdown("---")

    st.caption("Powered by LangGraph | Groq | Tavily | Streamlit")


# ==========================================
# TOPIC INPUT
# ==========================================

st.markdown("### ✍️ Create Your LinkedIn Post")

topic = st.text_area(
    "Enter your topic",
    placeholder="Example: Importance of Data Analytics in 2026...",
    height=120
)

generate_button = st.button(
    "🚀 Generate LinkedIn Post",
    use_container_width=True
)


# ==========================================
# GENERATION
# ==========================================

if generate_button:

    if not topic.strip():

        st.warning("Please enter a topic first.")

    else:

        initial_state = {
            "topic": topic.strip(),
            "messages": [],
            "draft": "",
            "review_feedback": "",
            "is_approved": False,
            "attempt": 0
        }

        try:

            with st.spinner(
                "AI is generating and reviewing your LinkedIn post..."
            ):

                final_state = workflow.app.invoke(initial_state)

            # Save results in session state

            st.session_state["final_post"] = final_state["draft"]

            st.session_state["feedback"] = (
                final_state["review_feedback"]
            )

            st.session_state["approved"] = (
                final_state["is_approved"]
            )

            st.session_state["attempts"] = (
                final_state["attempt"]
            )

            st.session_state["topic"] = topic

            st.success("LinkedIn post generation completed!")

        except Exception as e:

            st.error(f"Something went wrong: {str(e)}")


# ==========================================
# DISPLAY RESULTS
# ==========================================

if "final_post" in st.session_state:

    st.markdown("---")

    st.markdown("## 📄 Generated LinkedIn Post")

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Total Attempts",
            st.session_state["attempts"]
        )

    with col2:

        status = (
            "Approved"
            if st.session_state["approved"]
            else "Not Approved"
        )

        st.metric("Review Status", status)

    with col3:

        word_count = len(
            st.session_state["final_post"].split()
        )

        st.metric("Word Count", word_count)

    # Post display

    st.markdown("### Your LinkedIn Content")

    st.markdown(
        f'<div class="post-card">'
        f'{st.session_state["final_post"].replace(chr(10), "<br>")}'
        f'</div>',
        unsafe_allow_html=True
    )

    # Copy-friendly text

    st.text_area(
        "Copy your final post",
        value=st.session_state["final_post"],
        height=180
    )

    # Review result

    st.markdown("---")

    st.markdown("## 🔍 AI Review Result")

    if st.session_state["approved"]:

        st.markdown(
            '<div class="status-approved">'
            '✅ POST APPROVED'
            '</div>',
            unsafe_allow_html=True
        )

    else:

        st.markdown(
            '<div class="status-rejected">'
            '❌ POST NOT APPROVED'
            '</div>',
            unsafe_allow_html=True
        )

    st.markdown("### Reviewer Feedback")

    st.info(st.session_state["feedback"])

    # Reset button

    if st.button("🔄 Generate Another Post"):

        for key in [
            "final_post",
            "feedback",
            "approved",
            "attempts",
            "topic"
        ]:

            st.session_state.pop(key, None)

        st.rerun()


# ==========================================
# FOOTER
# ==========================================

st.markdown("---")

st.markdown(
    "<center style='color:gray;'>"
    "Built with ❤️ using Streamlit, LangGraph and Groq"
    "</center>",
    unsafe_allow_html=True
)
