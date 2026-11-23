import os
import streamlit as st

st.set_page_config(
    page_title="For You 💌",
    page_icon="💌",
    layout="centered"
)

# ==========================================
# ATUR PASSWORD & TEKS COVER DI SINI
# ==========================================
COVER_PASSWORD = "Babyping"  # Ganti dengan tanggal jadian / kode rahasia kalian
PASSWORD_HINT = "Aku save kamu pake nama apa?"
PARTNER_NAME = "Ayya"

# Custom CSS biar tampilannya aesthetic & bersih
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600&display=swap');

    .stApp {
        background: linear-gradient(135deg, #FFE4E6 0%, #FFF1F2 50%, #FEF3C7 100%);
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    .cover-card {
        background: rgba(255, 255, 255, 0.88);
        backdrop-filter: blur(10px);
        padding: 2.5rem 2rem;
        border-radius: 24px;
        border: 1px solid #FECDD3;
        box-shadow: 0 20px 40px rgba(225, 29, 72, 0.08);
        text-align: center;
        margin-top: 2rem;
        margin-bottom: 1.5rem;
    }
    .cover-badge {
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.2em;
        color: #F43F5E;
        text-transform: uppercase;
        margin-bottom: 0.5rem;
    }
    .cover-title {
        font-family: 'Playfair Display', serif;
        font-size: 2.2rem;
        font-weight: 700;
        color: #292524;
        margin-bottom: 0.75rem;
    }
    .cover-desc {
        font-size: 0.95rem;
        color: #78716C;
        line-height: 1.6;
    }
    
    div.stButton > button, div.stFormSubmitButton > button {
        width: 100%;
        background-color: #F43F5E;
        color: white;
        border: none;
        border-radius: 14px;
        padding: 0.7rem 1rem;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    div.stButton > button:hover, div.stFormSubmitButton > button:hover {
        background-color: #E11D48;
        color: white;
    }
    .hint-pill {
        display: inline-block;
        background: rgba(255, 255, 255, 0.92);
        color: #881337;
        border: 1px solid #FDA4AF;
        padding: 0.4rem 1rem;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 600;
        margin: 0.25rem 0 0.75rem 0;
    }
    /* Tombol Cover (tetap pink) */
    div.stFormSubmitButton > button {
        width: 100%;
        background-color: #F43F5E;
        color: white;
        border: none;
        border-radius: 14px;
        padding: 0.7rem 1rem;
        font-weight: 600;
        transition: all 0.2s ease;
    }
    div.stFormSubmitButton > button:hover {
        background-color: #E11D48;
        color: white;
    }

    /* Judul Section Halaman Utama */
    .pick-header {
        text-align: center;
        font-size: 1.35rem;
        font-weight: 800;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #1C1917;
        margin-top: 2rem;
        margin-bottom: 1.25rem;
    }

    /* Tombol Kartu Tanggal (Aktif) */
    div.stButton > button {
        width: 100%;
        background-color: #FFFFFF;
        color: #292524;
        border: 1.5px solid #E7E5E4;
        border-radius: 16px;
        padding: 1.15rem 1.5rem;
        font-size: 1.05rem;
        font-weight: 600;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.03);
        transition: all 0.2s ease;
        margin-bottom: 0.35rem;
    }
    div.stButton > button:hover {
        border-color: #FDA4AF;
        background-color: #FFF1F2;
        color: #BE123C;
        transform: translateY(-2px);
        box-shadow: 0 10px 22px rgba(225, 29, 72, 0.09);
    }

    /* Tombol Kartu Coming Soon (Disabled) */
    div.stButton > button:disabled {
        background-color: rgba(255, 255, 255, 0.55);
        color: #A8A29E;
        border: 1.5px dashed #D6D3D1;
        box-shadow: none;
        cursor: not-allowed;
        opacity: 1;
    }
    /* Biar semua teks/heading markdown nggak berubah putih di Dark Mode */
    [data-testid="stMarkdownContainer"] h1,
    [data-testid="stMarkdownContainer"] h2,
    [data-testid="stMarkdownContainer"] h3,
    [data-testid="stMarkdownContainer"] p {
        color: #292524 !important;
    }

    /* Kotak Header Judul Bulan */
    .story-header {
        background: rgba(255, 255, 255, 0.88);
        border: 1px solid #FECDD3;
        border-radius: 22px;
        padding: 1.75rem 1.5rem;
        text-align: center;
        margin: 0.75rem 0 1.75rem 0;
        box-shadow: 0 10px 25px rgba(225, 29, 72, 0.06);
    }
    .story-date {
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.18em;
        text-transform: uppercase;
        color: #F43F5E !important;
        margin-bottom: 0.35rem;
    }
    .story-title {
        font-family: 'Playfair Display', serif;
        font-size: 1.85rem;
        font-weight: 700;
        color: #1C1917 !important;
        line-height: 1.3;
    }
    /* Sudut foto melengkung */
    [data-testid="stImage"] img {
        border-radius: 14px;
        margin-bottom: 0.75rem;
    }

    /* Tombol Expandable #1 - #10 */
    [data-testid="stExpander"] {
        background-color: #FFFFFF !important;
        border: 1.5px solid #E7E5E4 !important;
        border-radius: 16px !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.03);
        margin-bottom: 0.65rem;
        overflow: hidden;
        transition: all 0.2s ease;
    }
    [data-testid="stExpander"]:hover {
        border-color: #FDA4AF !important;
    }
    [data-testid="stExpander"] summary {
        padding: 0.95rem 1.25rem !important;
        background-color: #FFFFFF !important;
    }
    [data-testid="stExpander"] summary:hover {
        background-color: #FFF1F2 !important;
    }
    [data-testid="stExpander"] summary p {
        color: #292524 !important;
        font-weight: 700 !important;
        font-size: 1.05rem !important;
    }
    [data-testid="stExpander"] summary:hover p {
        color: #BE123C !important;
    }
    [data-testid="stExpanderDetails"] {
        background-color: #FFFBFB !important;
        border-top: 1px solid #FFE4E6;
        padding: 1.15rem 1.25rem !important;
    }
    [data-testid="stExpanderDetails"] p {
        color: #292524 !important;
        font-size: 0.95rem !important;
        line-height: 1.7 !important;
    }
</style>
""", unsafe_allow_html=True)

if "unlocked" not in st.session_state:
    st.session_state.unlocked = False

# ==========================================
# HALAMAN COVER (TERKUNCI)
# ==========================================
if not st.session_state.unlocked:
    st.markdown(f"""
    <div class="cover-card">
        <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">💌</div>
        <div class="cover-badge">Private Space</div>
        <div class="cover-title">Hai, {PARTNER_NAME}</div>
        <div class="cover-desc">
            Ada sesuatu yang aku siapin khusus buat kamu.<br>
            Masukin kata sandinya dulu ya buat buka.
        </div>
    </div>
    """, unsafe_allow_html=True)

    with st.form("password_form"):
        pwd = st.text_input(
            "Password",
            type="password",
            placeholder="Ketik password di sini...",
            label_visibility="collapsed"
        )
        st.markdown(f'<div style="text-align:center;"><span class="hint-pill">💡 Clue: {PASSWORD_HINT}</span></div>', unsafe_allow_html=True)
        submitted = st.form_submit_button("Buka Halaman ✨")

        if submitted:
            if pwd.strip() == COVER_PASSWORD:
                st.session_state.unlocked = True
                st.rerun()
            else:
                st.error("Passwordnya salah nih, coba inget-inget lagi ayangg")

# ==========================================
# PLACEHOLDER HALAMAN UTAMA
# ==========================================
else:
    if "selected_date" not in st.session_state:
        st.session_state.selected_date = None

    # TAMPILAN PILIH TANGGAL
    if st.session_state.selected_date is None:
        st.markdown('<div class="pick-header">PICK A DATE</div>', unsafe_allow_html=True)

        _, col_tengah, _ = st.columns([1, 2.2, 1])
        with col_tengah:
            if st.button("24 November 2026", key="btn_nov_2026", use_container_width=True):
                st.session_state.selected_date = "24_nov_2026"
                st.rerun()

            st.button("🔒  Coming Soon", key="btn_coming_soon", disabled=True, use_container_width=True)

    # TAMPILAN ISI TANGGAL 24 NOVEMBER 2026 (Lanjut isi 10 foto + caption di step berikutnya)
    elif st.session_state.selected_date == "24_nov_2026":
        if st.button("← Kembali", key="btn_back"):
            st.session_state.selected_date = None
            st.rerun()

        st.markdown("""
        <div class="story-header">
            <div class="story-date">24 November 2026 • Month 01</div>
            <div class="story-title">10 Things That Made Me Fall For Her</div>
        </div>
        """, unsafe_allow_html=True)

        things_list = [
            {"num": "#1 Loving you has became the breathe of my day",  "story": "We clicked instantly since Day1 but our love was never a first sight. However, despite all odds, you still made me acting completely out of character just to be close to you. When your heart at its heaviest, and when you came to me.. well, it become clear that I realized how I wanted to be the person you can always lean on. Through all the smiles and the storms, the good and bad, I love you."},
            {"num": "#2 Coming back to you always feels like coming home",  "story": "I love how endlessly patient you are with me. How you give me the freedom to do my own thing without heavy expectations, yet still stay up late just to spend a few quiet minutes with me after a busy day. Around you, I never have to pretend or hold back as you make me feel completely safe to just be myself. And baby, knowing that I always get to come back to you, makes me fall deeper every single day."},
            {"num": "#3 Every little reaction that makes you, you.",  "story": "I love how effortlessly cute you are without even trying, baby. From that sweet innocent side you have to how boldly you throw pick-up lines and how you drove me insane, I love all of that. Yet, my personal favorite, when I bring up our intimate moments, you get all shy and hit me with that embarrassed 'ihh sayang' that truly yours. In the end, ig watching you go from smooth to completely flustered makes me fall for you all over again every single time."},
            {"num": "#4 How effortlessly you became my favorite part of every day",  "story": "Honestly, I can’t even single out just one favorite memory from this past month because being with you has felt like one continuous highlight. Whether we’re talking for hours about everything and nothing, or simply sharing the same space, time completely disappears when I’m with you. And somehow, I still never get enough of having you around."},
            {"num": "#5 The quiet, selfless ways you show you care.",  "story": "Even when I know you're exhausted after a long day, you still fight off your sleep late at night just to spend a few precious minutes talking to me. And even sweeter, on the nights you know I have a lot on my plate, you purposely tell me you're going to sleep early just so I can focus on what I need to get done. To be loved in those quiet, unselfish ways makes me feel more cared for than words could ever explain. And I'm glad that's its you who did that for me."},
            {"num": "#6 The beautiful chaotic wonders of who you are.",  "story": "After four months of knowing you, I’ve honestly tried to find a single thing I don't like about you, and I still can't. I love how you match my freak, how you can be so sweet and pure for one second and completely playful and amorous the next. You have this crazy ability to make me completely lose my mind, yet you’re also one of the most mindful, thoughtful people I’ve ever known. You hold all these different worlds inside you, baby, and honestly, it is been a wonder to be yours."},
            {"num": "#7 Watching you slowly pick up my eating habits, especially when you're 'nomnom'-ing.",  "story": "Nothing beats watching your whole energy light up whenever you talk about us, or noticing how you’ve started matching my appetite lately. Your adorable 'nomnom'-ing commentary to all the tiny habits we’ve started sharing, every silly little quirk we build together reminds me just how close we've grown. And I'm thankful for every each one."},
            {"num": "#8 How effortlessly you bring me back to life after a long day.",  "story": "You don’t have to do anything grand, baby. Just the simple, domestic magic of you waiting with hugs and kisses, asking how my day went, and letting me dump every bit of stress onto you while you tell me all about yours. Just talking to you, holding you, and sharing the ordinary pieces of our lives instantly puts new energy back into my blood. Being in that quiet, loving routine with you, My Love, they heals me every single time."},
            {"num": "#9 Every single part of you, especially the 'clingy' side you worry about.",  "story": "I know you’ve been overthinking lately, afraid that wanting me close might somehow annoy me or drive me away, so let me promise you right here: you could never be too much for me. I genuinely love your clinginess, I appreciate how deeply you care about how I feel, and I adore even the parts of yourself you think are annoying. I love being yours, I accept all of you completely, and I hope you never feel like you have to hold your heart back from me because being wanted by you is my favorite feeling in the world."},
            {"num": "#10 How deeply I love being yours, today and in every tomorrow", "story": "Reaching our first month is just the beginning, and honestly, simply being by your side and enjoying every moment we share is more than enough for me. Never let a single worry cross your mind about where my heart stands, Ayya, because I am here for you, and only for you. And being yours is my favorite place to be."},
        ]

        _, col_list, _ = st.columns([1, 2.2, 1])
        with col_list:
            for item in things_list:
                with st.expander(item["num"]):
                    st.write(item["story"])