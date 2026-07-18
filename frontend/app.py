import streamlit as st
import requests

st.set_page_config(
    page_title="Enterprise AI Knowledge Platform",
    page_icon="🧠",
    layout="wide"
)

API_URL = "http://backend:8000"

# ── Session State ───────────────────────────────────────────
if "token" not in st.session_state:
    st.session_state.token = None
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "username" not in st.session_state:
    st.session_state.username = None


# ── API Helpers ─────────────────────────────────────────────
def api_get(endpoint, params=None):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    return requests.get(f"{API_URL}{endpoint}", headers=headers, params=params)


def api_post(endpoint, data=None, files=None):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    if files:
        return requests.post(f"{API_URL}{endpoint}", headers=headers, files=files)
    return requests.post(f"{API_URL}{endpoint}", headers=headers, json=data)


def api_delete(endpoint):
    headers = {"Authorization": f"Bearer {st.session_state.token}"}
    return requests.delete(f"{API_URL}{endpoint}", headers=headers)


# ── Login Page ──────────────────────────────────────────────
def login_page():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.title("🧠 Enterprise AI Knowledge Platform")
        st.markdown("#### A production-grade RAG system with Multi-Agent reasoning")
        st.markdown("---")

        tab1, tab2 = st.tabs(["Login", "Register"])

        with tab1:
            with st.form("login_form"):
                email = st.text_input("Email")
                password = st.text_input("Password", type="password")
                submitted = st.form_submit_button("Login", use_container_width=True)

                if submitted:
                    resp = requests.post(f"{API_URL}/auth/login", json={
                        "email": email,
                        "password": password
                    })
                    if resp.status_code == 200:
                        st.session_state.token = resp.json()["access_token"]
                        me = requests.get(f"{API_URL}/auth/me",
                            headers={"Authorization": f"Bearer {st.session_state.token}"})
                        if me.status_code == 200:
                            st.session_state.username = me.json()["username"]
                        st.success("Logged in!")
                        st.rerun()
                    else:
                        st.error("Invalid email or password")

        with tab2:
            with st.form("register_form"):
                reg_email = st.text_input("Email")
                reg_username = st.text_input("Username")
                reg_password = st.text_input("Password", type="password")
                reg_submitted = st.form_submit_button("Register", use_container_width=True)

                if reg_submitted:
                    resp = requests.post(f"{API_URL}/auth/register", json={
                        "email": reg_email,
                        "username": reg_username,
                        "password": reg_password,
                        "role": "user"
                    })
                    if resp.status_code == 201:
                        st.success("Registered! Please login.")
                    else:
                        st.error(resp.json().get("detail", "Registration failed"))


# ── Upload Page ─────────────────────────────────────────────
def upload_page():
    st.title("📄 Document Management")

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("### Upload New Document")
        uploaded_file = st.file_uploader(
            "Choose a file",
            type=["pdf", "docx", "txt"],
            help="Supported formats: PDF, DOCX, TXT (max 50MB)"
        )

        if uploaded_file:
            st.info(f"Selected: **{uploaded_file.name}** ({uploaded_file.size / 1024:.1f} KB)")

            if st.button("🚀 Upload & Process", use_container_width=True):
                progress = st.progress(0)
                status = st.empty()

                # Step 1: Upload
                status.write("📤 Uploading file...")
                progress.progress(20)
                files = {"file": (uploaded_file.name, uploaded_file, uploaded_file.type)}
                resp = api_post("/documents/upload", files=files)

                if resp.status_code == 201:
                    doc = resp.json()
                    doc_id = doc["id"]

                    # Step 2: Process
                    status.write("⚙️ Extracting and chunking text...")
                    progress.progress(40)
                    api_post(f"/documents/{doc_id}/process")

                    # Step 3: Embed
                    status.write("🧠 Generating embeddings...")
                    progress.progress(70)
                    api_post(f"/documents/{doc_id}/embed")

                    # Step 4: Build index
                    status.write("🔍 Building search index...")
                    progress.progress(90)
                    api_post("/search/build-index")

                    progress.progress(100)
                    status.empty()
                    st.success(f"✅ **{uploaded_file.name}** is ready for chat!")
                    st.balloons()
                    st.rerun()
                else:
                    st.error("Upload failed. Please try again.")

    with col2:
        st.markdown("### Your Documents")
        resp = api_get("/documents/")
        if resp.status_code == 200:
            docs = resp.json()["documents"]
            if docs:
                for doc in docs:
                    with st.container():
                        c1, c2, c3 = st.columns([3, 1, 1])
                        c1.markdown(f"**📄 {doc['original_filename']}**")
                        status_color = "🟢" if doc["status"] == "processed" else "🟡"
                        c2.markdown(f"{status_color} {doc['status']}")
                        if c3.button("🗑️", key=f"del_{doc['id']}"):
                            api_delete(f"/documents/{doc['id']}")
                            st.rerun()
                        st.markdown(f"*Size: {doc['file_size']:.1f} KB | Uploaded: {doc['created_at'][:10]}*")
                        st.divider()
            else:
                st.info("No documents yet. Upload one to get started!")


# ── Chat Page ───────────────────────────────────────────────
def chat_page():
    st.title("💬 Chat with Your Documents")

    # Sidebar
    with st.sidebar:
        st.markdown(f"👤 **{st.session_state.username or 'User'}**")
        st.divider()
        st.markdown("### 💬 Chat Sessions")

        if st.button("➕ New Chat", use_container_width=True):
            st.session_state.session_id = None
            st.session_state.messages = []
            st.rerun()

        resp = api_get("/chat/sessions")
        if resp.status_code == 200:
            sessions = resp.json().get("sessions", [])
            for s in sessions:
                label = f"💬 {s['title'][:25]}..." if len(s['title']) > 25 else f"💬 {s['title']}"
                if st.button(label, key=f"s_{s['id']}", use_container_width=True):
                    st.session_state.session_id = s["id"]
                    msg_resp = api_get(f"/chat/sessions/{s['id']}/messages")
                    if msg_resp.status_code == 200:
                        msgs = msg_resp.json().get("messages", [])
                        st.session_state.messages = [
                            {"role": m["role"], "content": m["content"]}
                            for m in msgs
                        ]
                    st.rerun()

        st.divider()
        st.markdown("### ⚙️ Settings")
        top_k = st.slider("Results to retrieve", 1, 10, 5)

    # Chat messages
    chat_container = st.container()
    with chat_container:
        if not st.session_state.messages:
            st.markdown("""
            <div style='text-align: center; padding: 50px; color: #888;'>
                <h3>🧠 Ask anything about your documents</h3>
                <p>Upload documents first, then start chatting!</p>
            </div>
            """, unsafe_allow_html=True)

        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

    # Chat input
    if prompt := st.chat_input("Ask anything about your documents..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                resp = api_post("/chat/", data={
                    "query": prompt,
                    "session_id": st.session_state.session_id,
                    "top_k": top_k,
                })

                if resp.status_code == 200:
                    result = resp.json()
                    answer = result["answer"]
                    st.session_state.session_id = result["session_id"]
                    st.write(answer)

                    if result.get("sources"):
                        with st.expander("📚 View Sources"):
                            for src in result["sources"]:
                                st.markdown(
                                    f"- 📄 Document `{src['document_id']}` | "
                                    f"Page `{src['page_number']}` | "
                                    f"Score: `{round(src['score'], 3)}`"
                                )

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer
                    })
                else:
                    st.error("Failed to get answer. Please try again.")


# ── Evaluation Dashboard ────────────────────────────────────
def evaluation_page():
    st.title("📊 Evaluation Dashboard")

    resp = api_get("/evaluation/summary")
    if resp.status_code == 200:
        data = resp.json()

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Evaluations", data["total_evaluations"])
        col2.metric("Avg Faithfulness", f"{data['avg_faithfulness']:.1%}")
        col3.metric("Grounded Rate", f"{data['grounded_rate']:.1%}")
        col4.metric("Hallucination Rate", f"{data['hallucination_rate']:.1%}")

        st.divider()

        col5, col6 = st.columns(2)
        col5.metric("Avg Relevance", f"{data['avg_relevance']:.1%}")
        col6.metric("Avg Latency", f"{data['avg_latency_ms'] / 1000:.1f}s")

        st.divider()
        st.markdown("### Recent Evaluations")

        recent_resp = api_get("/evaluation/recent", params={"limit": 10})
        if recent_resp.status_code == 200:
            evals = recent_resp.json().get("evaluations", [])
            if evals:
                for e in evals:
                    with st.expander(f"Q: {e['query'][:60]}..."):
                        c1, c2, c3, c4 = st.columns(4)
                        c1.metric("Faithfulness", f"{e['faithfulness_score']:.1%}" if e['faithfulness_score'] else "N/A")
                        c2.metric("Relevance", f"{e['relevance_score']:.1%}" if e['relevance_score'] else "N/A")
                        c3.metric("Grounded", "✅" if e['is_grounded'] else "❌")
                        c4.metric("Latency", f"{e['latency_ms'] / 1000:.1f}s" if e['latency_ms'] else "N/A")
            else:
                st.info("No evaluations yet. Start chatting to generate evaluation data!")


# ── Main App ────────────────────────────────────────────────
if not st.session_state.token:
    login_page()
else:
    with st.sidebar:
        st.image("https://img.icons8.com/fluency/48/brain.png", width=48)
        st.markdown("## AI Knowledge Platform")
        st.divider()

        page = st.radio(
            "Navigate",
            ["💬 Chat", "📄 Documents", "📊 Evaluation"],
            label_visibility="collapsed"
        )

        st.divider()
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.token = None
            st.session_state.session_id = None
            st.session_state.messages = []
            st.session_state.username = None
            st.rerun()

    if page == "💬 Chat":
        chat_page()
    elif page == "📄 Documents":
        upload_page()
    elif page == "📊 Evaluation":
        evaluation_page()