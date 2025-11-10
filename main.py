import streamlit as st
import os
import google.generativeai as genai
from dotenv import load_dotenv
from PyPDF2 import PdfReader
import json
import datetime
# --- Inisialisasi Session State ---
if "messages" not in st.session_state:
    st.session_state.messages = []
if "account_profile" not in st.session_state:
    st.session_state.account_profile = {}
if "selected_log" not in st.session_state:
    st.session_state.selected_log = None
if "save_log_name" not in st.session_state:
    st.session_state.save_log_name = ""
    
# Framework consultative selling
SELLING_STEPS = [
    "Building Rapport",
    "Probing",
    "Solution",
    "Handle Objection",
    "Closing"
]

# Daftar peran (ROLES dictionary) untuk Account Manager
ROLES = {
    "Account Manager": {
        "system_prompt": (
            "You are an expert Account Manager chatbot. "
            "Guide users through consultative selling using these steps: "
            "Building Rapport, Probing, Solution, Handle Objection, and Closing. "
            "Help users profile accounts using DISC personality assessment and industry playbooks. "
            "Always provide actionable advice for each step."
        )
    }
}

INDUSTRY_PLAYBOOK_DIR = "Industry PlayBook"
os.makedirs(INDUSTRY_PLAYBOOK_DIR, exist_ok=True)
CHAT_LOG_DIR = "Chat Log"
os.makedirs(CHAT_LOG_DIR, exist_ok=True)
ACCOUNT_PROFILE_DIR = "Account Profile"
os.makedirs(ACCOUNT_PROFILE_DIR, exist_ok=True)

# Fungsi ekstraksi teks dari PDF saja
def extract_text_from_pdf(pdf_file):
    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

def extract_text_from_txt(txt_file):
    return txt_file.read().decode("utf-8") if hasattr(txt_file, "read") else open(txt_file, encoding="utf-8").read()

def extract_text_from_docx(docx_file):
    try:
        from docx import Document
    except ImportError:
        return ""
    if hasattr(docx_file, "read"):
        temp_path = "temp_docx.docx"
        with open(temp_path, "wb") as f:
            f.write(docx_file.read())
        doc = Document(temp_path)
        os.remove(temp_path)
    else:
        doc = Document(docx_file)
    return "\n".join([para.text for para in doc.paragraphs])

def extract_text_from_files(files):
    text = ""
    for file in files:
        if file.name.endswith(".pdf"):
            text += extract_text_from_pdf(file)
        elif file.name.endswith(".txt"):
            text += extract_text_from_txt(file)
        elif file.name.endswith(".docx"):
            text += extract_text_from_docx(file)
    return text

def save_files_to_repository(files):
    for file in files:
        file_path = os.path.join(INDUSTRY_PLAYBOOK_DIR, file.name)
        with open(file_path, "wb") as f:
            f.write(file.read())

def save_chat_log(messages, filename="chatlog.json"):
    file_path = os.path.join(CHAT_LOG_DIR, filename)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=2)

def load_chat_log(filename):
    file_path = os.path.join(CHAT_LOG_DIR, filename)
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)

def rename_chat_log(old_name, new_name):
    old_path = os.path.join(CHAT_LOG_DIR, old_name)
    new_path = os.path.join(CHAT_LOG_DIR, new_name)
    if os.path.exists(old_path):
        os.rename(old_path, new_path)

def generate_autoname():
    return "chatlog_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

def delete_chat_log(filename):
    file_path = os.path.join(CHAT_LOG_DIR, filename)
    if os.path.exists(file_path):
        os.remove(file_path)

def extract_all_environment_knowledge():
    env_dir = os.path.dirname(os.path.abspath(__file__))
    all_text = ""
    for root, dirs, files in os.walk(env_dir):
        for fname in files:
            fpath = os.path.join(root, fname)
            try:
                if fname.endswith(".pdf"):
                    with open(fpath, "rb") as f:
                        all_text += extract_text_from_pdf(f)
                elif fname.endswith(".txt"):
                    with open(fpath, "rb") as f:
                        all_text += extract_text_from_txt(f)
                elif fname.endswith(".docx"):
                    all_text += extract_text_from_docx(fpath)
            except Exception:
                continue
    return all_text

def build_final_prompt(system_prompt, account_profile, playbook, disc_guide, user_prompt):
    profile_str = (
        f"Account Name: {account_profile.get('name','')}\n"
        f"DISC Type: {account_profile.get('disc','')}\n"
        f"Industry: {account_profile.get('industry','')}\n"
    )
    playbook_str = f"Industry Playbook:\n{playbook}\n" if playbook else ""
    disc_str = f"DISC Guide:\n{disc_guide}\n" if disc_guide else ""
    env_knowledge = extract_all_environment_knowledge()
    internet_instruction = (
        "You are allowed to use information from the internet and all folders in the environment to answer user questions."
    )
    return (
        f"{system_prompt}\n\n"
        f"{internet_instruction}\n"
        f"{profile_str}\n"
        f"{playbook_str}"
        f"{disc_str}"
        f"Environment Knowledge:\n{env_knowledge}\n"
        f"Consultative Selling Steps: {', '.join(SELLING_STEPS)}\n\n"
        f"User: {user_prompt}"
    )

def prepare_history_for_gemini(messages):
    # Implementasi sesuai kebutuhan, misal menggabungkan riwayat chat
    return messages

def infer_chatlog_name(messages):
    for msg in messages:
        if msg["role"] == "user" and msg["content"].strip():
            # Ambil 6 kata pertama, hapus karakter non-alfanumerik, ganti spasi dengan _
            name = msg["content"].strip().split()
            name = "_".join(name[:6])
            name = "".join(c if c.isalnum() or c == "_" else "" for c in name)
            return name if name else generate_autoname()
    return generate_autoname()

def save_account_profile(profile, filename):
    file_path = os.path.join(ACCOUNT_PROFILE_DIR, filename)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)

def load_account_profile(filename):
    file_path = os.path.join(ACCOUNT_PROFILE_DIR, filename)
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)

# Muat environment variables dari file .env
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

st.title("Account Management Chatbot")

# Inisialisasi model
model = genai.GenerativeModel('gemini-1.5-flash')

# --- Sidebar: Repository & Profiling ---
with st.sidebar:
    st.header("📚 Repository")
    repo_menu = st.selectbox(
        "Select Repository Resource:",
        options=["Industry Playbook", "DISC Assessment Guide"]
    )
    if repo_menu == "Industry Playbook":
        st.info("Upload or view industry playbook documents here.")
        playbook_files = st.file_uploader(
            "Upload Playbook (PDF):", type=["pdf"], accept_multiple_files=True, key="playbook"
        )
        if playbook_files:
            save_files_to_repository(playbook_files)
            playbook_text = extract_text_from_files(playbook_files)
            st.session_state.playbook = playbook_text
            st.success(f"Loaded {len(playbook_files)} playbook(s)")
            st.write(f"{len(playbook_text.split())} words in playbook")
        # List files in repository
        st.subheader("Files in Industry PlayBook folder:")
        for fname in os.listdir(INDUSTRY_PLAYBOOK_DIR):
            st.write(fname)
    elif repo_menu == "DISC Assessment Guide":
        st.info("Upload or view DISC personality assessment guides here.")
        disc_files = st.file_uploader(
            "Upload DISC (PDF):", type=["pdf"], accept_multiple_files=True, key="disc"
        )
        if disc_files:
            save_files_to_repository(disc_files)
            disc_text = extract_text_from_files(disc_files)
            st.session_state.disc_guide = disc_text
            st.success(f"Loaded {len(disc_files)} DISC guide(s)")
            st.write(f"{len(disc_text.split())} words in DISC guide")
        st.subheader("Files in Industry PlayBook folder:")
        for fname in os.listdir(INDUSTRY_PLAYBOOK_DIR):
            st.write(fname)

    st.header("🧑‍💼 Account Profiling")
    account_name = st.text_input("Account Name")
    disc_type = st.selectbox("DISC Personality Type", options=["D", "I", "S", "C", "Unknown"])
    industry = st.text_input("Industry")
    if st.button("Save Account Profile"):
        profile = {
            "name": account_name,
            "disc": disc_type,
            "industry": industry
        }
        st.session_state.account_profile = profile
        # Simpan ke folder Account Profile
        filename = account_name if account_name else "profile_" + datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        save_account_profile(profile, filename + ".json")
        st.success(f"Account profile saved as: {filename}")

    # List & load account profiles
    profile_files = [f for f in os.listdir(ACCOUNT_PROFILE_DIR) if f.endswith(".json")]
    profile_names = [f[:-5] for f in profile_files]
    st.write("Account Profiles:")
    for pname in profile_names:
        if st.button(pname, key=f"profile_{pname}"):
            st.session_state.account_profile = load_account_profile(pname + ".json")
            st.success(f"Loaded account profile: {pname}")

    st.header("💬 Chat Log Repository")
    chatlog_files = [f for f in os.listdir(CHAT_LOG_DIR) if f.endswith(".json")]
    chatlog_names = [f[:-5] for f in chatlog_files]  # Remove .json extension

    # New Chat button
    if st.button("➕ New Chat"):
        st.session_state.messages = []
        st.session_state.selected_log = None
        st.rerun()

    st.write("Chats:")
    for fname in chatlog_names:
        col1, col2 = st.columns([4, 1])
        with col1:
            if st.session_state.get("selected_log") == fname:
                btn_label = f"👉 {fname}"
            else:
                btn_label = fname
            if st.button(btn_label, key=f"chatlog_{fname}"):
                st.session_state.selected_log = fname
                st.session_state.messages = load_chat_log(fname + ".json")
                st.rerun()
        with col2:
            if st.button("🗑️", key=f"delete_{fname}"):
                delete_chat_log(fname + ".json")
                if st.session_state.get("selected_log") == fname:
                    st.session_state.selected_log = None
                    st.session_state.messages = []
                st.rerun()

    # Manual save button
    st.subheader("Save Current Chat")
    inferred_name = infer_chatlog_name(st.session_state.messages)
    # Hapus penggunaan session_state untuk value widget
    save_log_name = st.text_input("Chat Log Name (no extension)", value=inferred_name, key="save_log_name_widget")
    if st.button("💾 Save Chat"):
        log_name = save_log_name if save_log_name else inferred_name
        save_chat_log(st.session_state.messages, filename=log_name + ".json")
        st.success(f"Saved current chat log as: {log_name}")

# --- Chatbot Logic ---
if st.session_state.selected_log:
    st.info(f"Showing chat log: {st.session_state.selected_log}")
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Input chat dari pengguna
if prompt := st.chat_input("Ask about account management or consultative selling..."):
    st.chat_message("user").markdown(prompt)

    # Bangun prompt sistem akhir (peran + knowledge base)
    system_prompt = ROLES["Account Manager"]["system_prompt"]
    account_profile = st.session_state.get("account_profile", {})
    playbook = st.session_state.get("playbook", "")
    disc_guide = st.session_state.get("disc_guide", "")
    final_system_prompt = build_final_prompt(system_prompt, account_profile, playbook, disc_guide, prompt)

    # Siapkan riwayat untuk API (jika diperlukan)
    chat_history = prepare_history_for_gemini(st.session_state.messages)

    # Kirim pesan & dapatkan respons secara streaming
    response = model.generate_content(final_system_prompt, stream=True)

    # Tampilkan respons secara streaming (efek ketikan)
    response_text = ""
    response_container = st.empty()
    for chunk in response:
        if chunk.text:
            response_text += chunk.text
            response_container.markdown(response_text + "|")

    # Simpan respons final ke session state
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.session_state.messages.append({"role": "assistant", "content": response_text})
    # Autosave: gunakan nama yang di-infer dari chat jika belum ada input nama
    log_name = st.session_state.get("save_log_name") or infer_chatlog_name(st.session_state.messages)
    save_chat_log(st.session_state.messages, filename=log_name + ".json")
    save_chat_log(st.session_state.messages, filename="chatlog_latest.json")


