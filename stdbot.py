import streamlit as st
import google.generativeai as genai
import json, hashlib, os, uuid
from datetime import datetime

# ── Page config ───────────────────────────────────────────────
st.set_page_config(
    page_title="PhysicsAI — 12th Grade Assistant",
    page_icon="⚛️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── User DB helpers ───────────────────────────────────────────
USERS_FILE = "users.json"

def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r") as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

def hash_pw(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def register_user(username, password):
    users = load_users()
    if username in users:
        return False, "Username already exists."
    users[username] = {"password": hash_pw(password), "history": [], "bookmarks": []}
    save_users(users)
    return True, "Account created!"

def login_user(username, password):
    users = load_users()
    if username not in users:
        return False, "Username not found."
    if users[username]["password"] != hash_pw(password):
        return False, "Incorrect password."
    
    # Migrate old users
    migrated = False
    if "history" not in users[username]:
        users[username]["history"] = []
        migrated = True
    if "bookmarks" not in users[username]:
        users[username]["bookmarks"] = []
        migrated = True
    if migrated:
        save_users(users)
        
    return True, "Welcome back!"

def save_chat_history():
    if not st.session_state.logged_in or not st.session_state.messages:
        return
    users = load_users()
    uname = st.session_state.username
    chat_id = st.session_state.chat_id
    title = st.session_state.chat_title
    history = users[uname].get("history", [])
    
    found = False
    for chat in history:
        if chat["id"] == chat_id:
            chat["messages"] = st.session_state.messages
            chat["title"] = title
            chat["updated_at"] = datetime.now().isoformat()
            found = True
            break
            
    if not found:
        history.insert(0, {
            "id": chat_id,
            "title": title,
            "messages": st.session_state.messages,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        })
    users[uname]["history"] = history
    save_users(users)

def add_bookmark(role, content):
    users = load_users()
    uname = st.session_state.username
    bookmarks = users[uname].get("bookmarks", [])
    for b in bookmarks:
        if b["content"] == content:
            return
    bookmarks.insert(0, {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "bookmarked_at": datetime.now().isoformat()
    })
    users[uname]["bookmarks"] = bookmarks
    save_users(users)

# ── Session state defaults ────────────────────────────────────
for key, val in {
    "logged_in": False,
    "username": "",
    "messages": [],
    "chat_title": "New Chat",
    "chat_id": str(uuid.uuid4()),
    "auth_mode": "login",
}.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ── Professional CSS ──────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:#0f0f0f;--bg2:#1a1a1a;--bg3:#242424;--card:#1e1e1e;
  --border:#2a2a2a;--bh:#383838;
  --acc:#8ab4f8;--acc-s:rgba(138,180,248,0.12);--acc-h:rgba(138,180,248,0.2);
  --t1:#e3e3e3;--t2:#9e9e9e;--tm:#616161;
  --ub:#2d4a7a;--rad:12px;
}
.stApp{background:var(--bg)!important;font-family:'Inter',system-ui,sans-serif!important;color:var(--t1)!important}
[data-testid="stSidebar"]{background:var(--bg2)!important;border-right:1px solid #2a2a2a!important;width:260px!important}
[data-testid="stSidebarContent"]{padding:1rem!important}
.main .block-container{max-width:760px!important;margin:0 auto!important;padding:2rem 1.5rem 8rem!important}
#MainMenu,footer,.stDeployButton,[data-testid="stToolbar"]{display:none!important}

/* chat messages */
.stChatMessage{background:transparent!important;border:none!important;padding:.5rem 0!important;gap:12px!important}
.stChatMessage[data-testid="stChatMessageUser"]{flex-direction:row-reverse!important}
.stChatMessage[data-testid="stChatMessageUser"] .stMarkdown{
  background:var(--ub)!important;border:1px solid #2d4060!important;
  border-radius:18px 18px 4px 18px!important;padding:.85rem 1.15rem!important;
  max-width:75%!important;color:#e8f0fe!important;font-size:.95rem!important;line-height:1.6!important}
.stChatMessage[data-testid="stChatMessageAssistant"] .stMarkdown{
  background:var(--card)!important;border:1px solid var(--border)!important;
  border-radius:4px 18px 18px 18px!important;padding:.85rem 1.15rem!important;
  max-width:85%!important;font-size:.95rem!important;line-height:1.7!important}

/* chat input */
[data-testid="stChatInput"]{
  position:fixed!important;bottom:0!important;left:260px!important;right:0!important;
  background:var(--bg)!important;border-top:1px solid var(--border)!important;
  padding:1rem 2rem 1.5rem!important;z-index:999!important}
[data-testid="stChatInputTextArea"]{
  background:var(--bg3)!important;border:1px solid var(--border)!important;
  border-radius:24px!important;color:var(--t1)!important;
  font-family:'Inter',sans-serif!important;font-size:.95rem!important;
  padding:.8rem 1.2rem!important;resize:none!important;max-height:160px!important;
  transition:border-color .2s ease!important}
[data-testid="stChatInputTextArea"]:focus{border-color:var(--acc)!important;outline:none!important;box-shadow:0 0 0 3px rgba(138,180,248,.1)!important}
[data-testid="stChatInputSubmitButton"] button{background:var(--acc)!important;border:none!important;border-radius:50%!important;color:#0f0f0f!important;transition:all .2s ease!important}
[data-testid="stChatInputSubmitButton"] button:hover{background:#adc6fd!important;transform:scale(1.05)!important}

/* sidebar buttons */
.stButton>button{
  width:100%!important;background:transparent!important;border:1px solid var(--border)!important;
  color:var(--t2)!important;border-radius:8px!important;font-family:'Inter',sans-serif!important;
  font-size:.88rem!important;font-weight:500!important;padding:.6rem 1rem!important;
  text-align:left!important;transition:all .2s ease!important;cursor:pointer!important}
.stButton>button:hover{background:var(--bg3)!important;border-color:var(--bh)!important;color:var(--t1)!important}

/* feature cards */
.feature-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:1.5rem}
.feature-card{
  background:var(--card);border:1px solid var(--border);border-radius:var(--rad);
  padding:1rem 1.1rem;cursor:pointer;transition:all .2s ease;text-align:left}
.feature-card:hover{background:var(--acc-h);border-color:var(--acc);transform:translateY(-1px)}
.feature-icon{font-size:1.4rem;margin-bottom:.4rem}
.feature-title{font-size:.88rem;font-weight:600;color:var(--t1)}
.feature-desc{font-size:.78rem;color:var(--tm);margin-top:2px}

hr{border:none;border-top:1px solid var(--border)!important;margin:1rem 0}
.stSpinner>div{border-top-color:var(--acc)!important}

/* status badge */
.status-badge{
  display:inline-flex;align-items:center;gap:5px;
  background:rgba(129,201,149,.1);border:1px solid rgba(129,201,149,.25);
  color:#81c995;border-radius:20px;font-size:.72rem;font-weight:500;padding:3px 10px}
.status-dot{width:6px;height:6px;border-radius:50%;background:#81c995;animation:blink 2s ease infinite}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.3}}

/* ── Auth page styles ── */
.auth-wrap{
  max-width:400px;margin:4rem auto;
  background:var(--card);border:1px solid var(--border);
  border-radius:20px;padding:2.5rem 2rem;
  box-shadow:0 8px 40px rgba(0,0,0,.5)}
.auth-logo{
  width:56px;height:56px;border-radius:16px;
  background:linear-gradient(135deg,#4285f4,#34a853);
  display:flex;align-items:center;justify-content:center;
  font-size:1.8rem;margin:0 auto 1.5rem}
.auth-title{font-size:1.5rem;font-weight:700;text-align:center;color:var(--t1);margin-bottom:.4rem}
.auth-sub{font-size:.85rem;color:var(--t2);text-align:center;margin-bottom:2rem}
.auth-tab-row{display:flex;gap:8px;margin-bottom:1.5rem}
.auth-tab{
  flex:1;padding:.55rem;border-radius:8px;border:1px solid #2a2a2a;
  background:transparent;color:var(--t2);font-size:.88rem;font-weight:500;
  cursor:pointer;transition:all .2s ease;font-family:'Inter',sans-serif}
.auth-tab.active{background:var(--acc-s);border-color:var(--acc);color:var(--acc)}

/* inputs */
.stTextInput>div>div>input{
  background:var(--bg3)!important;border:1px solid var(--border)!important;
  border-radius:10px!important;color:var(--t1)!important;
  font-family:'Inter',sans-serif!important;font-size:.93rem!important;
  padding:.7rem 1rem!important;transition:border-color .2s ease!important}
.stTextInput>div>div>input:focus{border-color:var(--acc)!important;box-shadow:0 0 0 3px rgba(138,180,248,.1)!important}
.stTextInput label{font-size:.82rem!important;color:var(--t2)!important;font-weight:500!important}

::-webkit-scrollbar{width:6px}
::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:var(--bg3);border-radius:3px}
code{background:var(--bg3)!important;border-radius:4px!important;padding:.15em .4em!important;font-size:.88em!important}
pre{background:var(--bg3)!important;border:1px solid #2a2a2a!important;border-radius:8px!important;padding:1rem!important}

/* sidebar logo */
.sb-logo{display:flex;align-items:center;gap:10px;padding:.5rem .25rem 1.25rem;border-bottom:1px solid #2a2a2a;margin-bottom:1rem}
.sb-icon{width:32px;height:32px;border-radius:8px;background:linear-gradient(135deg,#4285f4,#34a853);display:flex;align-items:center;justify-content:center;font-size:1rem;flex-shrink:0}
.sb-label{font-size:.7rem;font-weight:600;color:var(--tm);letter-spacing:.8px;text-transform:uppercase;padding:.5rem .25rem .25rem}
.sb-username{font-size:.82rem;color:var(--acc);font-weight:600;padding:.25rem 0 .5rem}
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# AUTH PAGE
# ══════════════════════════════════════════════════════════════
if not st.session_state.logged_in:
    # Center the auth card
    _, col, _ = st.columns([1, 1.6, 1])
    with col:
        st.markdown("""
        <div class="auth-wrap">
            <div class="auth-logo">⚛️</div>
            <div class="auth-title">PhysicsAI</div>
            <div class="auth-sub">Your 12th Grade Physics Tutor powered by Gemini</div>
        </div>
        """, unsafe_allow_html=True)

        # Tab toggle
        tab1, tab2 = st.tabs(["🔑  Login", "✨  Sign Up"])

        with tab1:
            st.markdown("#### Welcome back")
            lu = st.text_input("Username", key="li_user", placeholder="Enter your username")
            lp = st.text_input("Password", key="li_pass", placeholder="Enter your password", type="password")
            if st.button("Login", key="btn_login", use_container_width=True):
                if lu.strip() and lp.strip():
                    ok, msg = login_user(lu.strip(), lp.strip())
                    if ok:
                        st.session_state.logged_in = True
                        st.session_state.username = lu.strip()
                        st.success(f"✅ {msg}")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")
                else:
                    st.warning("Please fill in all fields.")

        with tab2:
            st.markdown("#### Create an account")
            su = st.text_input("Choose a Username", key="su_user", placeholder="e.g. keshav123")
            sp = st.text_input("Create Password", key="su_pass", placeholder="Min. 6 characters", type="password")
            sp2 = st.text_input("Confirm Password", key="su_pass2", placeholder="Repeat password", type="password")
            if st.button("Create Account", key="btn_signup", use_container_width=True):
                if su.strip() and sp.strip() and sp2.strip():
                    if len(sp) < 6:
                        st.error("❌ Password must be at least 6 characters.")
                    elif sp != sp2:
                        st.error("❌ Passwords do not match.")
                    else:
                        ok, msg = register_user(su.strip(), sp.strip())
                        if ok:
                            st.success(f"✅ {msg} Please login.")
                        else:
                            st.error(f"❌ {msg}")
                else:
                    st.warning("Please fill in all fields.")

    st.stop()  # Don't render main app until logged in

# ══════════════════════════════════════════════════════════════
# MAIN APP (only shown when logged in)
# ══════════════════════════════════════════════════════════════

# ── API & Model ───────────────────────────────────────────────
API_KEY = "AIzaSyAiarEIGJ8H_9zthotfg9uRA4I-Rl9svEY"
KB_FILE = "12th_physics.txt"
genai.configure(api_key=API_KEY)

@st.cache_resource
def init_chat():
    try:
        with open(KB_FILE, "r", encoding="utf-8") as f:
            kb = f.read()
    except FileNotFoundError:
        kb = "General 12th Grade Physics."
    prompt = f"""You are PhysicsAI, a professional and friendly Physics assistant for 12th Grade students.
Syllabus context:\n{kb}\n
Guidelines:
- Be clear, concise, and encouraging.
- Use LaTeX for math: $E=mc^2$
- Format with headings and bullets where helpful.
- For unrelated topics, redirect politely to physics."""
    model = genai.GenerativeModel(model_name="gemini-2.5-flash", system_instruction=prompt)
    return model.start_chat(history=[])

chat = init_chat()

# ── Sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"""
    <div class="sb-logo">
        <div class="sb-icon">⚛️</div>
        <div>
            <div style="font-size:.95rem;font-weight:700;color:var(--t1)">PhysicsAI</div>
            <div style="font-size:.7rem;color:var(--tm)">12th Grade Assistant</div>
        </div>
    </div>
    <div style="padding:.25rem .25rem .75rem">
        <span style="font-size:.75rem;color:var(--t2)">Logged in as </span>
        <span class="sb-username">@{st.session_state.username}</span>
    </div>
    """, unsafe_allow_html=True)

    if st.button("✏️  New Chat", key="new_chat"):
        st.session_state.messages = []
        st.session_state.chat_title = "New Chat"
        st.session_state.chat_id = str(uuid.uuid4())
        st.cache_resource.clear()
        st.rerun()

    st.markdown('<div class="sb-label">Quick Topics</div>', unsafe_allow_html=True)

    TOPICS = [
        ("⚡", "Electrostatics",            "What is electric flux and Gauss's law?"),
        ("🔋", "Current Electricity",        "Explain Ohm's law and Kirchhoff's laws."),
        ("🧲", "Magnetism",                  "How do magnetic fields affect moving charges?"),
        ("💡", "Electromagnetic Induction",  "Explain Faraday's law of induction."),
        ("🌊", "Wave Optics",                "What is interference and diffraction of light?"),
        ("⚛️", "Modern Physics",             "Explain the photoelectric effect."),
        ("🔬", "Semiconductors",             "Difference between p-type and n-type semiconductors?"),
    ]
    for icon, label, query in TOPICS:
        if st.button(f"{icon}  {label}", key=f"t_{label}"):
            st.session_state.messages.append({"role": "user", "content": query})
            with st.spinner("Thinking…"):
                r = chat.send_message(query)
                st.session_state.messages.append({"role": "assistant", "content": r.text})
            st.session_state.chat_title = label
            st.rerun()

    st.markdown('<div class="sb-label">Recent Chats</div>', unsafe_allow_html=True)
    users = load_users()
    uname = st.session_state.username
    history = users.get(uname, {}).get("history", [])
    
    if not history:
        st.markdown('<div style="font-size:.8rem;color:var(--tm);padding:0 .25rem">No recent chats</div>', unsafe_allow_html=True)
    else:
        for chat_hist in history[:5]: # Show top 5
            if st.button(f"💬  {chat_hist['title'][:25]}", key=f"hist_{chat_hist['id']}"):
                st.session_state.chat_id = chat_hist["id"]
                st.session_state.chat_title = chat_hist["title"]
                st.session_state.messages = chat_hist["messages"]
                st.rerun()

    st.markdown('<div class="sb-label">Bookmarks</div>', unsafe_allow_html=True)
    bookmarks = users.get(uname, {}).get("bookmarks", [])
    if not bookmarks:
        st.markdown('<div style="font-size:.8rem;color:var(--tm);padding:0 .25rem">No bookmarks yet</div>', unsafe_allow_html=True)
    else:
        for i, b in enumerate(bookmarks[:5]):
            b_text = b["content"][:20].replace('\n', ' ')
            with st.expander(f"🔖 {b_text}..."):
                st.markdown(b["content"])

    st.markdown("<hr>", unsafe_allow_html=True)
    st.markdown("""
    <div style="padding:.25rem">
        <div class="status-badge"><div class="status-dot"></div> Gemini 2.5 Flash Active</div>
        <div style="font-size:.7rem;color:var(--tm);margin-top:.6rem;line-height:1.5">
            CBSE / State Board 12th Grade Physics
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<hr>", unsafe_allow_html=True)
    if st.button("🚪  Logout", key="logout"):
        for k in ["logged_in", "username", "messages", "chat_title"]:
            del st.session_state[k]
        st.rerun()

# ── Main content ──────────────────────────────────────────────
uname = st.session_state.username

if not st.session_state.messages:
    # ── Welcome screen ─────────────────────────────────────
    st.markdown(f"""
    <div style="text-align:center;padding:3rem 1rem 1.5rem">
        <div style="width:64px;height:64px;border-radius:20px;
            background:linear-gradient(135deg,#4285f4 0%,#34a853 50%,#fbbc04 100%);
            display:flex;align-items:center;justify-content:center;
            font-size:2rem;margin:0 auto 1.5rem;
            box-shadow:0 8px 32px rgba(66,133,244,.3)">⚛️</div>
        <div style="font-size:2rem;font-weight:700;color:#e3e3e3;letter-spacing:-.5px;margin-bottom:.4rem">
            Hello, {uname}! 👋
        </div>
        <div style="font-size:1rem;color:#9e9e9e;margin-bottom:1.5rem">
            What would you like to learn today?
        </div>
    </div>

    <div class="feature-grid">
        <div class="feature-card" onclick="sendQ('Explain Coulomb\'s law with examples')">
            <div class="feature-icon">⚡</div>
            <div class="feature-title">Electrostatics</div>
            <div class="feature-desc">Charges, fields &amp; potentials</div>
        </div>
        <div class="feature-card" onclick="sendQ('What is Lenz\'s law and how does it work?')">
            <div class="feature-icon">🔁</div>
            <div class="feature-title">Electromagnetic Induction</div>
            <div class="feature-desc">Faraday, Lenz &amp; AC circuits</div>
        </div>
        <div class="feature-card" onclick="sendQ('Explain the dual nature of light and matter')">
            <div class="feature-icon">🌊</div>
            <div class="feature-title">Wave Optics &amp; Modern Physics</div>
            <div class="feature-desc">Interference, diffraction &amp; quanta</div>
        </div>
        <div class="feature-card" onclick="sendQ('How do transistors and logic gates work?')">
            <div class="feature-icon">🔬</div>
            <div class="feature-title">Semiconductors</div>
            <div class="feature-desc">Diodes, transistors &amp; logic</div>
        </div>
    </div>

    <script>
    function sendQ(text) {{
        const d = window.parent.document;
        const ta = d.querySelector('textarea[data-testid="stChatInputTextArea"]');
        if (ta) {{
            Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(ta, text);
            ta.dispatchEvent(new Event('input',{{bubbles:true}}));
            setTimeout(()=>{{
                const b = d.querySelector('button[data-testid="stChatInputSubmitButton"]');
                if(b) b.click();
            }}, 100);
        }}
    }}
    </script>
    """, unsafe_allow_html=True)

else:
    # ── Chat history ───────────────────────────────────────
    st.markdown(f"""
    <div style="padding:.5rem 0 1.5rem;border-bottom:1px solid rgba(255,255,255,.08);margin-bottom:1.5rem">
        <span style="font-size:.85rem;color:#616161;font-weight:500">⚛️ {st.session_state.chat_title}</span>
    </div>
    """, unsafe_allow_html=True)

    for i, msg in enumerate(st.session_state.messages):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                col1, col2, _ = st.columns([1.2, 1.2, 8])
                with col1:
                    if st.button("🔖 Bookmark", key=f"bm_msg_{i}"):
                        add_bookmark(msg["role"], msg["content"])
                        st.toast("Saved to bookmarks!")
                with col2:
                    if st.button("📝 Quiz", key=f"qz_msg_{i}"):
                        st.session_state[f"show_quiz_{i}"] = True
                
                if st.session_state.get(f"show_quiz_{i}"):
                    if f"quiz_data_{i}" not in st.session_state:
                        with st.spinner("Generating Quiz..."):
                            q_prompt = f"Generate a 3-question multiple-choice quiz based ONLY on the following text. Return ONLY a valid JSON array of objects with keys: 'question', 'options' (array of strings), 'answer' (exact string from options). Text:\n\n{msg['content']}"
                            temp_model = genai.GenerativeModel("gemini-2.5-flash")
                            try:
                                resp = temp_model.generate_content(q_prompt)
                                raw = resp.text.strip()
                                if raw.startswith("```json"): raw = raw[7:]
                                elif raw.startswith("```"): raw = raw[3:]
                                if raw.endswith("```"): raw = raw[:-3]
                                st.session_state[f"quiz_data_{i}"] = json.loads(raw.strip())
                            except Exception as e:
                                st.error("Failed to generate quiz. Try again.")
                                st.session_state[f"show_quiz_{i}"] = False
                    
                    if f"quiz_data_{i}" in st.session_state:
                        st.markdown("<div style='background:var(--bg3);padding:1rem;border-radius:12px;margin-top:.5rem'>", unsafe_allow_html=True)
                        st.markdown("#### 🧠 Knowledge Check")
                        for q_idx, q in enumerate(st.session_state[f"quiz_data_{i}"]):
                            st.write(f"**Q{q_idx+1}: {q['question']}**")
                            ans = st.radio("Options", q["options"], key=f"q_{i}_{q_idx}", index=None, label_visibility="collapsed")
                            if ans:
                                if ans == q["answer"]:
                                    st.success("Correct! 🎉")
                                else:
                                    st.error(f"Incorrect. The correct answer is: {q['answer']}")
                        st.markdown("</div>", unsafe_allow_html=True)

# ── Voice button ──────────────────────────────────────────────
st.components.v1.html("""
<div style="position:fixed;bottom:90px;right:1.5rem;z-index:1000;text-align:center">
    <button id="micBtn" onclick="toggleMic()" title="Voice Input" style="
        width:44px;height:44px;border-radius:50%;
        background:#1e1e1e;border:1px solid rgba(255,255,255,.1);
        color:#9e9e9e;font-size:1.1rem;cursor:pointer;
        display:flex;align-items:center;justify-content:center;
        transition:all .2s ease;box-shadow:0 4px 16px rgba(0,0,0,.4);
        margin:0 auto">🎙️</button>
    <div id="micLbl" style="font-size:.62rem;color:#616161;margin-top:3px;font-family:'Inter',sans-serif">Voice</div>
</div>
<script>
let recog=null,listening=false;
function toggleMic(){listening?stopMic():startMic();}
function startMic(){
    const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
    if(!SR){alert('Voice not supported.');return;}
    recog=new SR();recog.lang='en-US';recog.interimResults=true;
    const btn=document.getElementById('micBtn'),lbl=document.getElementById('micLbl');
    recog.onstart=()=>{listening=true;btn.style.background='rgba(234,67,53,.15)';btn.style.borderColor='#ea4335';btn.style.color='#ea4335';lbl.textContent='Listening…';};
    recog.onresult=(e)=>{
        let t='';for(let i=e.resultIndex;i<e.results.length;i++)t+=e.results[i][0].transcript;
        if(e.results[e.results.length-1].isFinal){
            const d=window.parent.document,ta=d.querySelector('textarea[data-testid="stChatInputTextArea"]');
            if(ta){Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(ta,t);ta.dispatchEvent(new Event('input',{bubbles:true}));lbl.textContent='Captured!';setTimeout(()=>stopMic(),600);}
        }
    };
    recog.onerror=recog.onend=()=>stopMic();recog.start();
}
function stopMic(){
    listening=false;
    const btn=document.getElementById('micBtn'),lbl=document.getElementById('micLbl');
    btn.style.background='#1e1e1e';btn.style.borderColor='rgba(255,255,255,.1)';btn.style.color='#9e9e9e';lbl.textContent='Voice';
    if(recog)recog.stop();
}
</script>
""", height=80)

# ── Chat input ────────────────────────────────────────────────
if user_input := st.chat_input(f"Ask me anything, {uname}…"):
    if not st.session_state.messages:
        st.session_state.chat_title = user_input[:40] + ("…" if len(user_input) > 40 else "")
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)
    with st.chat_message("assistant"):
        with st.spinner(""):
            response = chat.send_message(user_input)
            answer = response.text
        st.markdown(answer)
    st.session_state.messages.append({"role": "assistant", "content": answer})
    save_chat_history()
    st.rerun()