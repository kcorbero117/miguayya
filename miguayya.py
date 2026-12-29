import os
import streamlit as st
import base64
from datetime import date, datetime, timedelta, timezone
import html
import json
import requests
from io import BytesIO
from PIL import Image, ImageOps

st.set_page_config(
    page_title="For You 💌",
    page_icon="💌",
    layout="centered"
)

@st.cache_data
def img_to_base64(path, max_size=1200, quality=78):
    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            bg = Image.new("RGB", img.size, (255, 255, 255))
            rgba = img.convert("RGBA")
            bg.paste(rgba, mask=rgba.split()[3])
            img = bg
        elif img.mode != "RGB":
            img = img.convert("RGB")
        img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
        buf = BytesIO()
        img.save(buf, format="JPEG", quality=quality, optimize=True)
        data = base64.b64encode(buf.getvalue()).decode("utf-8")
    return f"data:image/jpeg;base64,{data}"

@st.cache_data
def _build_bg_slideshow_html(photo_tuple, durasi_per_foto=5, fade_detik=1):
    if not photo_tuple:
        return (
            "<style>"
            ".stApp, [data-testid='stAppViewContainer'], [data-testid='stMain'], [data-testid='stHeader'] { background: transparent !important; }"
            ".bg-pastel { position: fixed; inset: 0; z-index: -2; pointer-events: none; background: linear-gradient(135deg, #FFF0F3 0%, #FFF8EB 100%); }"
            "</style>"
            '<div class="bg-pastel"></div>'
        )

    b64_map = {p: img_to_base64(p, max_size=600, quality=60) for p in photo_tuple}

    slot_styles = [
        "top: 5%; left: 3%; --rot: -6deg; align-items: flex-start;",
        "top: 5%; right: 3%; --rot: 6deg; align-items: flex-start;",
        "bottom: 5%; left: 5%; --rot: 5deg; align-items: flex-end;",
        "bottom: 5%; right: 5%; --rot: -5deg; align-items: flex-end;",
    ]

    n = len(photo_tuple)
    slots = [[] for _ in range(4)]
    for idx, photo in enumerate(photo_tuple):
        slots[idx % 4].append(photo)

    if n in (1, 2):
        slot_styles[0] = "top: 50%; left: 4%; transform: translateY(-50%) rotate(-5deg); align-items: center;"
        slot_styles[1] = "top: 50%; right: 4%; transform: translateY(-50%) rotate(5deg); align-items: center;"

    keyframes_css = ""
    counts_seen = set()
    fade_d = min(fade_detik, durasi_per_foto * 0.4)

    def ensure_keyframe(count):
        nonlocal keyframes_css
        if count >= 2 and count not in counts_seen:
            counts_seen.add(count)
            total_dur = count * durasi_per_foto
            fade_pct = (fade_d / total_dur) * 100
            slot_pct = (durasi_per_foto / total_dur) * 100
            keyframes_css += (
                f"@keyframes fadeSlide{count} {{"
                f"0% {{ opacity: 0; }}"
                f"{fade_pct:.2f}% {{ opacity: 1; }}"
                f"{slot_pct:.2f}% {{ opacity: 1; }}"
                f"{slot_pct + fade_pct:.2f}% {{ opacity: 0; }}"
                f"100% {{ opacity: 0; }}"
                f"}}"
            )

    ensure_keyframe(n)
    cards_html = ""
    for idx, photo in enumerate(photo_tuple):
        s_idx = idx % 4
        m = len(slots[s_idx])
        j = idx // 4
        ensure_keyframe(m)

        if m == 1:
            d_vars = "--d-name:none;--d-dur:0s;--d-delay:0s;--d-op:1;"
        else:
            d_dur = m * durasi_per_foto
            d_delay = (j * durasi_per_foto) - fade_d
            d_vars = f"--d-name:fadeSlide{m};--d-dur:{d_dur}s;--d-delay:{d_delay}s;--d-op:0;"

        if n == 1:
            m_vars = "--m-name:none;--m-dur:0s;--m-delay:0s;--m-op:1;"
        else:
            m_dur = n * durasi_per_foto
            m_delay = (idx * durasi_per_foto) - fade_d
            m_vars = f"--m-name:fadeSlide{n};--m-dur:{m_dur}s;--m-delay:{m_delay}s;--m-op:0;"

        cards_html += (
            f'<div class="bg-photo" style="{slot_styles[s_idx]}{d_vars}{m_vars}">'
            f'<div class="polaroid-inner">'
            f'<div class="polaroid-tape"></div>'
            f'<img src="{b64_map[photo]}" decoding="async" alt="">'
            f'</div>'
            f'</div>'
        )

    return (
        "<style>"
        f"{keyframes_css}"
        ".stApp, [data-testid='stAppViewContainer'], [data-testid='stMain'], [data-testid='stHeader'] { background: transparent !important; }"
        ".bg-pastel { position: fixed; inset: 0; z-index: -2; pointer-events: none; background: linear-gradient(135deg, #FFF0F3 0%, #FFF8EB 100%); }"
        ".bg-photo-layer { position: fixed; inset: 0; z-index: -1; pointer-events: none; overflow: hidden; contain: strict; }"
        ".bg-photo { position: absolute; width: 215px; height: 250px; display: flex; justify-content: center; "
        "transform: rotate(var(--rot, 0deg)); opacity: var(--d-op, 0); "
        "animation-name: var(--d-name); animation-duration: var(--d-dur); "
        "animation-timing-function: ease-in-out; animation-delay: var(--d-delay); animation-iteration-count: infinite; }"
        ".polaroid-inner { position: relative; background: #FFFFFF; padding: 10px 10px 28px 10px; border-radius: 4px; "
        "box-shadow: 0 12px 28px rgba(190, 18, 60, 0.14), 0 3px 8px rgba(0, 0, 0, 0.08); }"
        ".polaroid-inner img { display: block; width: auto; height: auto; max-width: 190px; max-height: 200px; border-radius: 2px; object-fit: contain; }"
        ".polaroid-tape { position: absolute; top: -10px; left: 50%; transform: translateX(-50%) rotate(-2deg); width: 58px; height: 18px; "
        "background: rgba(251, 207, 232, 0.72); border-radius: 2px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }"
        ".mobile-bg-overlay { display: none; position: absolute; inset: 0; "
        "background: linear-gradient(135deg, rgba(255, 240, 243, 0.48) 0%, rgba(255, 248, 235, 0.48) 100%); }"
        "@media (max-width: 1050px) { .bg-photo { width: 145px; height: 185px; } .polaroid-inner { padding: 7px 7px 20px 7px; } "
        ".polaroid-inner img { max-width: 130px; max-height: 150px; } .polaroid-tape { width: 42px; height: 13px; top: -7px; } }"
        "@media (max-width: 720px) { "
        ".bg-photo { top: 0 !important; left: 0 !important; right: 0 !important; bottom: 0 !important; "
        "width: 100% !important; height: 100% !important; transform: none !important; display: block !important; "
        "opacity: var(--m-op, 0); animation-name: var(--m-name); "
        "animation-duration: var(--m-dur); animation-delay: var(--m-delay); } "
        ".polaroid-inner { width: 100%; height: 100%; padding: 0 !important; background: transparent !important; "
        "border-radius: 0 !important; box-shadow: none !important; } "
        ".polaroid-tape { display: none !important; } "
        ".polaroid-inner img { width: 100% !important; height: 100% !important; max-width: none !important; max-height: none !important; "
        "object-fit: cover !important; object-position: center 20% !important; border-radius: 0 !important; } "
        ".mobile-bg-overlay { display: block !important; } }"
        "</style>"
        '<div class="bg-pastel"></div>'
        f'<div class="bg-photo-layer">{cards_html}<div class="mobile-bg-overlay"></div></div>'
    )

def set_bg_slideshow(photo_list, durasi_per_foto=5, fade_detik=1):
    valid_photos = tuple(p for p in photo_list if os.path.exists(p))
    st.markdown(_build_bg_slideshow_html(valid_photos, durasi_per_foto, fade_detik), unsafe_allow_html=True)

def add_falling_ornaments():
    items = [
        (6,  "♥", 15, "#FB7185", 12, -2, 0.55, "fallLeft"),
        (19, "✦", 14, "#F59E0B", 15, -7, 0.50, "fallRight"),
        (33, "♡", 17, "#F472B6", 13, -4, 0.58, "fallLeft"),
        (47, "✧", 13, "#FBBF24", 16, -9, 0.50, "fallRight"),
        (61, "♥", 14, "#FDA4AF", 12, -1, 0.55, "fallRight"),
        (74, "✦", 13, "#F43F5E", 14, -5, 0.45, "fallLeft"),
        (85, "♡", 16, "#FB7185", 13, -8, 0.52, "fallLeft"),
        (94, "✧", 14, "#F59E0B", 15, -3, 0.48, "fallRight"),
    ]

    html_items = ""
    for left, icon, size, color, dur, delay, opacity, anim in items:
        html_items += (
            f'<span class="falling-item" style="'
            f'left:{left}%; font-size:{size}px; color:{color}; '
            f'opacity:{opacity}; animation:{anim} {dur}s linear {delay}s infinite;'
            f'">{icon}</span>'
        )

    css = """<style>
.falling-layer {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    z-index: 999;
    pointer-events: none;
    overflow: hidden;
    contain: strict;
}
.falling-item {
    position: absolute;
    top: -10vh;
    user-select: none;
    will-change: transform;
}
@keyframes fallLeft {
    0%   { transform: translate3d(0, -10vh, 0); }
    50%  { transform: translate3d(-14px, 55vh, 0); }
    100% { transform: translate3d(6px, 118vh, 0); }
}
@keyframes fallRight {
    0%   { transform: translate3d(0, -10vh, 0); }
    50%  { transform: translate3d(14px, 55vh, 0); }
    100% { transform: translate3d(-6px, 118vh, 0); }
}
</style>"""

    st.markdown(f'{css}\n<div class="falling-layer">{html_items}</div>', unsafe_allow_html=True)

def set_christmas_bg(photo_path, overlay_opacity=0.18):
    if os.path.exists(photo_path):
        b64 = img_to_base64(photo_path, max_size=900, quality=68)
        bg_layer = (
            f'<div class="xmas-bg" style="background-image: url(\'{b64}\');"></div>'
            f'<div class="xmas-overlay" style="background: rgba(15, 23, 42, {overlay_opacity});"></div>'
        )
    else:
        bg_layer = (
            '<div class="xmas-bg" style="background: linear-gradient(135deg, #1E293B 0%, #7F1D1D 100%);"></div>'
        )
        st.warning(f'File "{photo_path}" belum ketemu di folder yang sama.')

    css = (
        "<style>"
        ".stApp, [data-testid='stAppViewContainer'], [data-testid='stMain'], [data-testid='stHeader'] { background: transparent !important; }"
        ".xmas-bg { position: fixed; inset: 0; z-index: -2; pointer-events: none; transform: translateZ(0); "
        "background-size: cover; background-position: center center; background-repeat: no-repeat; }"
        ".xmas-overlay { position: fixed; inset: 0; z-index: -1; pointer-events: none; }"
        "</style>"
        f"{bg_layer}"
    )
    st.markdown(css, unsafe_allow_html=True)

def add_falling_snow():
    flakes = [
        (5,  "❄", 16, "#FFFFFF", 12, -2, 0.85, "snowLeft"),
        (13, "•", 9,  "#F0F9FF", 10, -6, 0.72, "snowRight"),
        (22, "❄", 19, "#FFFFFF", 14, -4, 0.85, "snowLeft"),
        (31, "•", 8,  "#E0F2FE", 9,  -8, 0.70, "snowRight"),
        (40, "❅", 15, "#FFFFFF", 13, -1, 0.80, "snowLeft"),
        (49, "•", 10, "#F0F9FF", 11, -5, 0.72, "snowRight"),
        (58, "❄", 18, "#FFFFFF", 15, -9, 0.85, "snowRight"),
        (67, "•", 8,  "#FFFFFF", 9,  -3, 0.68, "snowLeft"),
        (75, "❅", 14, "#E0F2FE", 12, -7, 0.80, "snowRight"),
        (83, "•", 9,  "#FFFFFF", 10, -2, 0.72, "snowLeft"),
        (90, "❄", 17, "#FFFFFF", 13, -6, 0.85, "snowRight"),
        (96, "•", 8,  "#F0F9FF", 11, -4, 0.70, "snowLeft"),
    ]

    html_items = ""
    for left, icon, size, color, dur, delay, opacity, anim in flakes:
        html_items += (
            f'<span class="snow-item" style="'
            f'left:{left}%; font-size:{size}px; color:{color}; '
            f'opacity:{opacity}; animation:{anim} {dur}s linear {delay}s infinite;'
            f'">{icon}</span>'
        )

    css = """<style>
.snow-layer {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    z-index: 999;
    pointer-events: none;
    overflow: hidden;
    contain: strict;
}
.snow-item {
    position: absolute;
    top: -10vh;
    user-select: none;
    will-change: transform;
}
@keyframes snowLeft {
    0%   { transform: translate3d(0, -10vh, 0); }
    50%  { transform: translate3d(-14px, 55vh, 0); }
    100% { transform: translate3d(6px, 118vh, 0); }
}
@keyframes snowRight {
    0%   { transform: translate3d(0, -10vh, 0); }
    50%  { transform: translate3d(14px, 55vh, 0); }
    100% { transform: translate3d(-6px, 118vh, 0); }
}
</style>"""

    st.markdown(f'{css}\n<div class="snow-layer">{html_items}</div>', unsafe_allow_html=True)

def _gh_headers():
    return {
        "Authorization": f"Bearer {st.secrets['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
    }

def _gh_url():
    return f"https://api.github.com/repos/{st.secrets['GITHUB_REPO']}/contents/{st.secrets['GITHUB_PATH']}"

def _gh_read():
    r = requests.get(_gh_url(), headers=_gh_headers(), timeout=10)
    if r.status_code == 404:
        return [], None
    r.raise_for_status()
    data = r.json()
    content = base64.b64decode(data["content"]).decode("utf-8")
    return json.loads(content), data["sha"]

def _gh_write(wishes, sha=None):
    encoded = base64.b64encode(
        json.dumps(wishes, ensure_ascii=False, indent=2).encode("utf-8")
    ).decode("utf-8")
    payload = {
        "message": "Update wishes.json",
        "content": encoded,
    }
    if sha:
        payload["sha"] = sha
    r = requests.put(_gh_url(), headers=_gh_headers(), json=payload, timeout=10)
    r.raise_for_status()

def load_wishes():
    try:
        wishes, _ = _gh_read()
        return wishes
    except Exception:
        return []

def save_wish(pesan):
    wishes, sha = _gh_read()
    wib_now = datetime.now(timezone(timedelta(hours=7))).strftime("%d %b %Y, %H:%M WIB")
    wishes.insert(0, {
        "waktu": wib_now,
        "pesan": pesan,
        "done": False,
    })
    _gh_write(wishes, sha)

def toggle_wish(idx, widget_key):
    wishes, sha = _gh_read()
    if 0 <= idx < len(wishes):
        wishes[idx]["done"] = bool(st.session_state.get(widget_key, False))
        _gh_write(wishes, sha)

def delete_wish(idx):
    wishes, sha = _gh_read()
    if 0 <= idx < len(wishes):
        wishes.pop(idx)
        _gh_write(wishes, sha)
    for k in [k for k in st.session_state if k.startswith("wish_chk_")]:
        del st.session_state[k]

# ==========================================
# ATUR PASSWORD & TEKS COVER DI SINI
# ==========================================
COVER_PASSWORD = "Babyping"  
PASSWORD_HINT = "Aku save kamu pake nama apa?"
PARTNER_NAME = "Ayya"

# Custom CSS Layar Lock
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
        div[data-testid="stAudio"],
    .stAudio {
        position: fixed !important;
        bottom: -200px !important;
        left: -200px !important;
        width: 0 !important;
        height: 0 !important;
        opacity: 0 !important;
        overflow: hidden !important;
        pointer-events: none !important;
    }
</style>
""", unsafe_allow_html=True)

if "unlocked" not in st.session_state:
    st.session_state.unlocked = False

# ==========================================
# HALAMAN COVER (LOCKED)
# ==========================================
if not st.session_state.unlocked:
    st.markdown(f"""
    <div class="cover-card">
        <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">💌</div>
        <div class="cover-badge">To the one I love,</div>
        <div class="cover-title">Halo Sayang, Halo {PARTNER_NAME}</div>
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

    # LAGU, BACKGROUND & ORNAMEN
    _, col_audio, _ = st.columns([1, 2.2, 1])
    if st.session_state.selected_date == "25_des_2026":
        with col_audio:
            lagu_natal = "BeepBeep(CarolRemix).mp3"  
            if os.path.exists(lagu_natal):
                st.audio(lagu_natal, format="audio/mpeg", autoplay=True, loop=True)
            else:
                st.warning(f'File "{lagu_natal}" belum ketemu di folder yang sama.')
        set_christmas_bg("UnderTheMistletoe.jpg") 
        add_falling_snow()
    else:
        with col_audio:
            st.audio("Mari Bercerita (feat. Ichamalia).mp3", format="audio/mpeg", autoplay=True, loop=True)
        # WALLPAPER SLIDESHOW
        set_bg_slideshow(["Miguayya1.JPG", "Miguayya2.jpg", "Miguayya3.JPG", "Miguayya4.jpg", "Miguayya5.jpg", "Miguayya6.jpg", "Miguayya7.jpg", "Miguayya8.png", "Miguayya9.jpg", "Miguayya10.jpg", "Miguayya11.jpg", "Miguayya12.jpg", "Miguayya13.jpg"], durasi_per_foto=5)
        # ORNAMEN DAN HIASAN
        add_falling_ornaments()

    # TAMPILAN PILIH TANGGAL
    wib = timezone(timedelta(hours=7))
    hari_ini = datetime.now(wib).date()
    tgl_buka_24 = date(2026, 12, 24)
    unlocked_24 = hari_ini >= tgl_buka_24
    sisa_hari_24 = (tgl_buka_24 - hari_ini).days
    tgl_buka_25 = date(2026, 12, 25)
    unlocked_25 = hari_ini >= tgl_buka_25
    sisa_hari_25 = (tgl_buka_25 - hari_ini).days
    
    if st.session_state.selected_date is None:
        st.markdown('<div class="pick-header">PICK A DATE</div>', unsafe_allow_html=True)

        _, col_tengah, _ = st.columns([1, 2.2, 1])
        with col_tengah:
            if st.button("24 November 2026", key="btn_nov_2026", use_container_width=True):
                st.session_state.selected_date = "24_nov_2026"
                st.rerun()

            if unlocked_24:
                label_24 = "24 Desember 2026"
            elif sisa_hari_24 == 1:
                label_24 = "🔒 24 Desember 2026"
            else:
                label_24 = f"🔒 24 Desember 2026"
            if st.button(label_24, key="btn_des_2026", disabled=not unlocked_24, use_container_width=True):
                st.session_state.selected_date = "24_des_2026"
                st.rerun()

            if unlocked_25:
                label_25 = "25 Desember 2026"
            elif sisa_hari_25 == 1:
                label_25 = "🔒 25 Desember 2026"
            else:
                label_25 = f"🔒 25 Desember 2026"
            if st.button(label_25, key="btn_xmas_2026", disabled=not unlocked_25, use_container_width=True):
                st.session_state.selected_date = "25_des_2026"
                st.rerun()

            st.button("🔒  Coming Soon", key="btn_coming_soon", disabled=True, use_container_width=True)

    # TAMPILAN ISI TANGGAL 24 NOVEMBER 2026 
    elif st.session_state.selected_date == "24_nov_2026":
        if st.button("← Kembali", key="btn_back"):
            st.session_state.selected_date = None
            st.rerun()

        st.markdown("""
        <div class="story-header">
            <div class="story-date">24 November 2026 • Month 01</div>
            <div class="story-title">10 Things That Made Me Fall For You</div>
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

    # TAMPILAN ISI TANGGAL 24 DESEMBER 2026 
    elif st.session_state.selected_date == "24_des_2026":
        if "wrap_slide" not in st.session_state:
            st.session_state.wrap_slide = 0

        if st.button("← Kembali", key="btn_back_des"):
            st.session_state.wrap_slide = 0
            st.session_state.selected_date = None
            st.rerun()

        # CSS khusus tampilan Wrapped 
        st.markdown(
            "<style>"
            ".wrap-card{background:linear-gradient(155deg,#FFFFFF 0%,#FFF1F2 55%,#FEF3C7 100%);"
            "border:1px solid #FFE4E6;border-radius:24px;padding:22px 24px 30px 24px;"
            "min-height:370px;box-shadow:0 16px 36px rgba(190,18,60,0.12);"
            "text-align:center;display:flex;flex-direction:column;align-items:center;"
            "margin-bottom:14px;}"
            ".wrap-bars{display:flex;gap:6px;width:100%;margin-bottom:14px;}"
            ".wrap-bar{flex:1;height:4px;border-radius:99px;background:rgba(190,18,60,0.16);}"
            ".wrap-bar.active{background:#FB7185;}"
            ".wrap-body{flex:1;display:flex;flex-direction:column;justify-content:center;"
            "align-items:center;width:100%;}"
            ".wrap-kicker{font-size:0.75rem;font-weight:700;letter-spacing:0.14em;"
            "text-transform:uppercase;color:#E11D48;margin-bottom:10px;}"
            ".wrap-title{font-family:Georgia,serif;font-size:1.65rem;font-weight:700;"
            "color:#292524;line-height:1.25;margin-bottom:12px;}"
            ".wrap-big{font-family:Georgia,serif;font-size:2.8rem;font-weight:700;"
            "color:#BE123C;line-height:1.05;margin:6px 0;}"
            ".wrap-sub{font-size:0.95rem;color:#57534E;line-height:1.65;max-width:420px;}"
            ".wrap-pill-row{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin-top:14px;}"
            ".wrap-pill{background:#FFFFFF;border:1px solid #FECDD3;color:#BE123C;"
            "padding:6px 14px;border-radius:999px;font-size:0.88rem;font-weight:600;}"
            ".wrap-timeline{width:100%;max-width:340px;text-align:left;margin-top:10px;}"
            ".wrap-tl-item{background:rgba(255,255,255,0.85);border-left:3px solid #FB7185;"
            "padding:8px 12px;border-radius:0 10px 10px 0;margin-bottom:8px;"
            "font-size:0.9rem;color:#292524;}"
            ".wrap-photo{background:#FFFFFF;padding:8px 8px 20px 8px;border-radius:4px;"
            "box-shadow:0 8px 20px rgba(0,0,0,0.10);transform:rotate(-2deg);margin:10px 0;}"
            ".wrap-photo img{max-width:220px;max-height:220px;border-radius:2px;display:block;object-fit:contain;}"
            ".wrap-photo-empty{border:2px dashed #FECDD3;border-radius:12px;padding:18px 24px;"
            "color:#9F1239;font-size:0.85rem;margin:10px 0;}"
            ".wrap-step{text-align:center;color:#9F1239;font-size:0.82rem;font-weight:600;padding:0;margin:0;line-height:1.2;}"
            ".wrap-ss{background:#FFFFFF;padding:6px;border-radius:14px;"
            "border:1px solid #FECDD3;box-shadow:0 8px 20px rgba(190,18,60,0.10);"
            "margin:10px 0;max-width:100%;}"
            ".wrap-ss img{display:block;max-width:100%;max-height:280px;"
            "width:auto;height:auto;border-radius:10px;object-fit:contain;margin:0 auto;}"
            ".wrap-duo{display:flex;gap:12px;justify-content:center;align-items:stretch;"
            "width:100%;margin:10px 0 12px 0;}"
            ".wrap-duo-card{flex:1;min-width:0;max-width:210px;background:#FFFFFF;"
            "padding:6px 6px 12px 6px;border-radius:10px;border:1px solid #FECDD3;"
            "box-shadow:0 8px 20px rgba(190,18,60,0.10);"
            "display:flex;flex-direction:column;align-items:center;justify-content:space-between;}"
            ".wrap-duo-card.left{transform:rotate(-2deg);}"
            ".wrap-duo-card.right{transform:rotate(2deg);}"
            ".wrap-duo-img{flex:1;width:100%;display:flex;align-items:center;justify-content:center;}"
            ".wrap-duo-card img{max-width:100%;max-height:185px;width:auto;height:auto;"
            "border-radius:6px;object-fit:contain;display:block;}"
            ".wrap-duo-tag{font-size:0.72rem;font-weight:700;letter-spacing:0.06em;"
            "text-transform:uppercase;color:#E11D48;margin-top:8px;line-height:1.25;}"
            ".wrap-duo-note{font-size:0.76rem;color:#57534E;margin-top:3px;line-height:1.3;}"
            # Rapikan posisi vertikal tombol Prev / angka / Next (desktop & HP)
            "[data-testid='stHorizontalBlock']:has(.wrap-step):not(:has(.wrap-card)){"
            "align-items:center !important;}"
            "[data-testid='stHorizontalBlock']:has(.wrap-step):not(:has(.wrap-card)) div.stButton>button{"
            "margin-bottom:0 !important;}"
            "[data-testid='stHorizontalBlock']:has(.wrap-step):not(:has(.wrap-card))>div:has(.wrap-step),"
            "[data-testid='stHorizontalBlock']:has(.wrap-step):not(:has(.wrap-card))>[data-testid='stColumn']:has(.wrap-step){"
            "align-self:center !important;justify-content:center !important;}"
            # Khusus HP: tetap sejajar 1 baris kayak desktop & tombol diperkecil
            "@media (max-width:720px){"
            "[data-testid='stHorizontalBlock']:has(.wrap-step):not(:has(.wrap-card)){"
            "display:flex !important;flex-direction:row !important;flex-wrap:nowrap !important;"
            "justify-content:space-between !important;gap:8px !important;}"
            "[data-testid='stHorizontalBlock']:has(.wrap-step):not(:has(.wrap-card))>div,"
            "[data-testid='stHorizontalBlock']:has(.wrap-step):not(:has(.wrap-card))>[data-testid='stColumn']{"
            "flex:1 1 0% !important;width:auto !important;min-width:0 !important;}"
            "[data-testid='stHorizontalBlock']:has(.wrap-step):not(:has(.wrap-card))>div:has(.wrap-step),"
            "[data-testid='stHorizontalBlock']:has(.wrap-step):not(:has(.wrap-card))>[data-testid='stColumn']:has(.wrap-step){"
            "flex:0 0 54px !important;width:54px !important;min-width:54px !important;}"
            "[data-testid='stHorizontalBlock']:has(.wrap-step):not(:has(.wrap-card)) div.stButton>button{"
            "padding:0.6rem 0.4rem !important;font-size:0.86rem !important;"
            "border-radius:12px !important;white-space:nowrap !important;}"
            ".wrap-step{font-size:0.78rem !important;white-space:nowrap !important;}"
            "}"
            "</style>",
            unsafe_allow_html=True,
        )

        # Foto untuk Slide 5 (FOTO FAVORITE)
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))

        def resolve_photo(filename):
            if os.path.exists(filename):
                return filename
            full = os.path.join(BASE_DIR, filename)
            return full if os.path.exists(full) else None

        def make_fav_html(filename):
            path = resolve_photo(filename)
            if path:
                b64_fav = img_to_base64(path, max_size=600, quality=60)
                return f'<div class="wrap-photo"><img src="{b64_fav}" decoding="async" alt="favorite moment"></div>'
            return '<div class="wrap-photo-empty">Ganti nama file di variabel foto_favorit</div>'

        def make_duo_card(filename, tag, note="", side="left"):
            path = resolve_photo(filename)
            if path:
                b64 = img_to_base64(path, max_size=650, quality=72)
                media = f'<div class="wrap-duo-img"><img src="{b64}" decoding="async" alt="{tag}"></div>'
            else:
                media = f'<div class="wrap-photo-empty">"{filename}" belum ketemu</div>'
            note_html = f'<div class="wrap-duo-note">{note}</div>' if note else ""
            return (
                f'<div class="wrap-duo-card {side}">'
                f'{media}'
                f'<div class="wrap-duo-tag">{tag}</div>'
                f'{note_html}'
                f'</div>'
            )

        def make_duo_slide(kicker, title, left_item, right_item, caption):
            left_html = make_duo_card(*left_item, side="left")
            right_html = make_duo_card(*right_item, side="right")
            return {
                "kicker": kicker,
                "html": (
                    f'<div class="wrap-title">{title}</div>'
                    f'<div class="wrap-duo">{left_html}{right_html}</div>'
                    f'<div class="wrap-sub">{caption}</div>'
                ),
            }

        def make_ss_html(filename, max_h=280):
            path = resolve_photo(filename)
            if path:
                b64 = img_to_base64(path, max_size=800, quality=72)
                return f'<div class="wrap-ss"><img src="{b64}" decoding="async" style="max-height:{max_h}px;" alt="ss"></div>'
            return f'<div class="wrap-photo-empty">File "{filename}" belum ketemu</div>'

        def make_ss_slide(kicker, title, filename, caption, max_h=280):
            return {
                "kicker": kicker,
                "html": (
                    f'<div class="wrap-title">{title}</div>'
                    f'{make_ss_html(filename, max_h)}'
                    f'<div class="wrap-sub">{caption}</div>'
                ),
            }

        # Hitung otomatis pakai waktu WIB (UTC+7)
        wib = timezone(timedelta(hours=7))
        hari_ini = datetime.now(wib).date()

        tgl_jadian = date(2026, 10, 24)
        tgl_kenal = date(2026, 7, 18)

        # Hitungan hari jadian
        tgl_hitung = max(hari_ini, date(2026, 12, 24))
        days_together = (tgl_hitung - tgl_jadian).days

        months_known = (tgl_hitung.year - tgl_kenal.year) * 12 + (tgl_hitung.month - tgl_kenal.month)
        if tgl_hitung.day < tgl_kenal.day:
            months_known -= 1

        slide_builders = [
            lambda: {
                "kicker": "24 December 2026 • Month 02",
                "html": (
                    '<div class="wrap-title">Our 2026 Love-Journey Wrapped</div>'
                    '<div class="wrap-sub">From strangers in July to my favorite person by December. '
                    'Tap <b>Next</b> to rewind the best plot twist of our year, Baby.</div>'
                ),
            },
            lambda: make_ss_slide(
                "Where It All Started",
                "How Our First Chat Goes",
                "ScreenshotAwalKenal.jpg",
                "Who knew saying yes to your humble offer in July would lead to everything we have right now.",
            ),
            lambda: make_duo_slide(
                "How We Kicked Off",
                "First Photos We Sent Each Other",
                ("Ayya1stPhoto.jpg", "Kamu, 19 July", "user reumen bertanya aku ada plan apa hari itu"),
                ("Miguel1stPhoto.jpg", "Aku, 19 July", "user gyulkim menjawab gugup mau mengajak kamu jalan"),
                "Funny how misfit we looked that day, esp looking at how much you fitted my world now.",
            ),
            lambda: make_ss_slide(
                "A Cute Moment of You",
                "First Late-Night Talk",
                "FirstBegadang.jpg",
                "You were so curious about why I was still awake almost everynight, and it's cute looking how you tease me implicitly along the way.",
            ),
            lambda: make_duo_slide(
                "Then vs. Now",
                "Same Us, perhaps Always.",
                ("SSJadian.jpg", "How It Started • Oct", "Ini kita pas baru resmi jadian"),
                ("SSGoing.jpg", "How It's Going • Dec", "Ini kita sekarang udah begini deh"),
                "Same two people, who just way more comfortable, way more clingy, and obviously even more in love.",
            ),
            lambda: {
                "kicker": "The Timeline",
                "html": (
                    '<div class="wrap-title">How We Happened</div>'
                    '<div class="wrap-timeline">'
                    '<div class="wrap-tl-item"><b>July 18</b> — The day we met</div>'
                    '<div class="wrap-tl-item"><b>August 12</b> — Our first manips</div>'
                    '<div class="wrap-tl-item"><b>September 24</b> — Perhaps, the very first thing that we felt real</div>'
                    '<div class="wrap-tl-item"><b>October 9</b> — Maybe our first real "Sayang"</div>'
                    '<div class="wrap-tl-item"><b>October 24</b> — The day we officially becoming Us</div>'
                    '<div class="wrap-tl-item"><b>November 2</b> — The day we first did it</div>'
                    '<div class="wrap-tl-item"><b>November 24</b> — Marked of our first month together</div>'
                    '<div class="wrap-tl-item"><b>November 25</b> — Possibly the day I felt how big your love actually is</div>'
                    '<div class="wrap-tl-item"><b>December 18</b> — Probably the day I realized how I truly meant for you</div>'
                    '<div class="wrap-tl-item"><b>December 24</b> — Marked of our second month together</div>'
                    '</div>'
                ),
            },
            lambda: {
                "kicker": "Our Numbers",
                "html": (
                    '<div class="wrap-title">Officially Together For</div>'
                    f'<div class="wrap-big">{days_together:,} Days</div>'
                    f'<div class="wrap-sub">Plus {months_known}+ unforgettable months of knowing you, '
                    'and honestly, still counting every single laugh and late-night chat.</div>'
                ),
            },
            lambda: {
                "kicker": "Top Phrases of the Year",
                "html": (
                    '<div class="wrap-title">Most Replayed Lines</div>'
                    '<div class="wrap-sub">Your honorary 2026 vocabulary that lives rent-free in my head:</div>'
                    '<div class="wrap-pill-row">'
                    '<span class="wrap-pill">"ihh sayang"</span>'
                    '<span class="wrap-pill">"nomnom/nomnoming"</span>'
                    '<span class="wrap-pill">"apa kek udah gede"</span>'
                    '<span class="wrap-pill">"papiii"</span>'
                    '</div>'
                ),
            },
            lambda: {
                "kicker": "Core Memory",
                "html": (
                    '<div class="wrap-title">Favorite Snapshot</div>'
                    f'{make_fav_html("Miguayya1.JPG")}'
                    '<div class="wrap-sub">One photo can\'t hold the whole story, '
                    'but somehow you make every ordinary day look this warm (love this one cause its from you).</div>'
                ),
            },
            lambda: {
                "kicker": "On Repeat • Our Soundtrack",
                "html": (
                    '<div class="wrap-title">Mari Bercerita</div>'
                    '<div class="wrap-sub">Playing right now in the background. '
                    'Because its your song, and talking about everything nor nothing with you '
                    'is still the easiest and most awaited part of my day.</div>'
                ),
            },
            lambda: {
                "kicker": "So here's the recap",
                "html": (
                    '<div class="wrap-title">Thank you for all the memories, My Love</div>'
                    '<div class="wrap-sub">Being here with you, to love you and to be loved by you, '
                    'made my heavy shoulder feel lighter and so much softer all at once. '
                    'Happy Mensive and cheers for us who still standing strong for these 2 Months, Babyping. Best believe I can\'t wait for every chapter ahead with you.</div>'
                ),
            },
        ]

        @st.fragment
        def render_wrapped():
            total = len(slide_builders)
            idx = min(max(st.session_state.wrap_slide, 0), total - 1)
            st.session_state.wrap_slide = idx

            def go_prev():
                st.session_state.wrap_slide = max(0, st.session_state.wrap_slide - 1)

            def go_next():
                st.session_state.wrap_slide = min(total - 1, st.session_state.wrap_slide + 1)

            bars_html = "".join(
                f'<div class="wrap-bar{" active" if i <= idx else ""}"></div>'
                for i in range(total)
            )

            _, col_wrap, _ = st.columns([1, 2.2, 1])
            with col_wrap:
                current = slide_builders[idx]()
                card_html = (
                    f'<div class="wrap-card">'
                    f'<div class="wrap-bars">{bars_html}</div>'
                    f'<div class="wrap-body">'
                    f'<div class="wrap-kicker">{current["kicker"]}</div>'
                    f'{current["html"]}'
                    f'</div>'
                    f'</div>'
                )
                st.markdown(card_html, unsafe_allow_html=True)

                c_prev, c_mid, c_next = st.columns([1, 1, 1])
                with c_prev:
                    st.button("← Prev", key="wrap_prev", disabled=(idx == 0), use_container_width=True, on_click=go_prev)
                with c_mid:
                    st.markdown(f'<div class="wrap-step">{idx + 1} / {total}</div>', unsafe_allow_html=True)
                with c_next:
                    if idx < total - 1:
                        st.button("Next →", key="wrap_next", use_container_width=True, on_click=go_next)
                    else:
                        if st.button("Now celebrate with me", key="wrap_done", use_container_width=True):
                            st.balloons()

        render_wrapped()
    
    # TAMPILAN ISI TANGGAL 25 DESEMBER 2026
    elif st.session_state.selected_date == "25_des_2026":
        if st.button("← Kembali", key="btn_back_xmas"):
            st.session_state.selected_date = None
            st.rerun()

        # CSS khusus halaman Natal
        st.markdown(
            "<style>"
            ".xmas-card{background:rgba(255,255,255,0.92);border:1px solid #FECDD3;"
            "border-radius:22px;padding:24px 22px;margin:10px 0 18px 0;"
            "box-shadow:0 12px 28px rgba(15,23,42,0.16);}"
            ".xmas-kicker{font-size:0.74rem;font-weight:700;letter-spacing:0.16em;"
            "text-transform:uppercase;color:#BE123C !important;text-align:center;margin-bottom:6px;}"
            ".xmas-title{font-family:'Playfair Display',Georgia,serif;font-size:1.7rem;"
            "font-weight:700;color:#1C1917 !important;text-align:center;line-height:1.25;margin-bottom:14px;}"
            ".xmas-letter{font-size:0.95rem;color:#292524 !important;line-height:1.75;text-align:left;}"
            ".xmas-letter p{margin:0 0 12px 0;color:#292524 !important;}"
            ".xmas-sign{margin-top:16px;font-family:'Playfair Display',Georgia,serif;"
            "font-size:1rem;font-weight:700;color:#9F1239 !important;text-align:right;}"
            ".xmas-box-head{text-align:center;margin-bottom:10px;}"
            ".xmas-box-title{font-family:'Playfair Display',Georgia,serif;font-size:1.3rem;"
            "font-weight:700;color:#1C1917 !important;margin-bottom:4px;}"
            ".xmas-box-sub{font-size:0.86rem;color:#57534E !important;line-height:1.5;}"
            "[data-testid='stForm']{background:rgba(255,255,255,0.92) !important;"
            "border:1px solid #FECDD3 !important;border-radius:22px !important;"
            "padding:20px 18px !important;box-shadow:0 12px 28px rgba(15,23,42,0.16) !important;}"
            "[data-testid='stForm'] label p{color:#292524 !important;font-weight:600 !important;font-size:0.88rem !important;}"
            "[data-testid='stForm'] div.stFormSubmitButton>button p{color:#FFFFFF !important;}"
            ".xmas-wish-list-title{font-family:'Playfair Display',Georgia,serif;font-size:1.2rem;"
            "font-weight:700;color:#FFFFFF !important;text-align:center;margin:20px 0 10px 0;"
            "text-shadow:0 2px 8px rgba(15,23,42,0.45);}"
            ".xmas-wish-card{padding:0;margin:0;text-align:left;background:transparent;}"
            ".xmas-wish-meta{font-size:0.74rem;color:#78716C;margin-bottom:5px;}"
            ".xmas-wish-msg{font-size:0.95rem;color:#292524;line-height:1.55;margin:0;word-break:break-word;}"
            ".xmas-wish-card.done .xmas-wish-msg{text-decoration:line-through;color:#78716C;}"
            ".xmas-wish-badge{display:inline-block;background:#DCFCE7;color:#047857;"
            "font-size:0.68rem;font-weight:700;padding:2px 8px;border-radius:999px;margin-left:6px;}"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card)){"
            "background:rgba(255,255,255,0.92) !important;border-left:4px solid #FB7185 !important;"
            "border-radius:14px !important;padding:12px 14px !important;margin-bottom:10px !important;"
            "box-shadow:0 8px 20px rgba(15,23,42,0.12) !important;"
            "display:flex !important;flex-direction:row !important;flex-wrap:nowrap !important;"
            "align-items:center !important;justify-content:space-between !important;gap:10px !important;}"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card.done):not(:has(.xmas-card)){"
            "border-left-color:#10B981 !important;background:rgba(248,250,252,0.88) !important;}"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card))>div:nth-child(1),"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card))>[data-testid='stColumn']:nth-child(1){"
            "flex:0 0 26px !important;width:26px !important;min-width:26px !important;max-width:26px !important;}"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card))>div:nth-child(2),"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card))>[data-testid='stColumn']:nth-child(2){"
            "flex:1 1 auto !important;width:auto !important;min-width:0 !important;}"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card))>div:nth-child(3),"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card))>[data-testid='stColumn']:nth-child(3){"
            "flex:0 0 34px !important;width:34px !important;min-width:34px !important;max-width:34px !important;"
            "margin-left:auto !important;display:flex !important;justify-content:flex-end !important;}"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card)) [data-testid='stElementContainer'],"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card)) [data-testid='stCheckbox'],"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card)) [data-testid='stCheckbox'] label,"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card)) .stButton{"
            "margin:0 !important;padding:0 !important;min-height:0 !important;}"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card)) div.stButton>button{"
            "width:32px !important;height:32px !important;min-width:32px !important;min-height:32px !important;"
            "padding:0 !important;margin:0 !important;border:none !important;"
            "background:transparent !important;box-shadow:none !important;"
            "border-radius:8px !important;font-size:1rem !important;line-height:1 !important;"
            "display:flex !important;align-items:center !important;justify-content:center !important;}"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card)) div.stButton>button:hover{"
            "background:#FEE2E2 !important;border:none !important;transform:none !important;box-shadow:none !important;}"
            "[data-testid='stHorizontalBlock']:has(.xmas-wish-card):not(:has(.xmas-card)) div.stButton>button p{"
            "margin:0 !important;line-height:1 !important;}"
            ".xmas-wish-empty{background:rgba(255,255,255,0.78);border:1.5px dashed #FECDD3;"
            "border-radius:14px;padding:14px;text-align:center;font-size:0.86rem;color:#57534E;}"
            "</style>",
            unsafe_allow_html=True,
        )

        _, col_xmas, _ = st.columns([1, 2.2, 1])
        with col_xmas:
            # --- 1) LETTER SINGKAT ---
            st.markdown(
                '<div class="xmas-card">'
                '<div class="xmas-kicker">25 December 2026 • Miguel’s Note</div>'
                '<div class="xmas-title">Teruntuk Alaia Romanovna</div>'
                '<div class="xmas-letter">'
                '<p>Sayangku,</p>'
                '<p>Ending this year with you feels like the warmest gift I could ask for. '
                'So I’d like to thank you for bringing so much laughter, maybe even more than you realized. All gombal aside, baby I am lucky to be yours.</p>'
                '<p>Nah jujur, aku nggak tahu hadiah apa yang paling pas buat kamu di hari ini, apalagi ini sebenernya tiba-tiba aku siapin nya, so I made this little corner just for you. '
                'Disini tulis aja apa pun yang lagi kamu pengenin, entah itu hal kecil, date idea, '
                'atau wish kamu buat kita. Nanti pesannya bakal langsung nempel di papan bawah biar bisa aku baca pas aku buka web ini.</p>'
                '<p>Akhir kata mungkin let’s cheers. Here’s to us still holding each other, to our love, and many more quiet, happy moments ahead.</p>'
                '</div>'
                '<div class="xmas-sign">Yours, <br> Miguel Corberó</div>'
                '</div>',
                unsafe_allow_html=True,
            )

            @st.fragment
            def render_wish_section():
                # --- 2) KOTAK WISH ---
                with st.form("xmas_wish_form", clear_on_submit=True):
                    st.markdown(
                        '<div class="xmas-box-head">'
                        '<div class="xmas-box-title">Ayyang\'s Wish Box</div>'
                        '<div class="xmas-box-sub">Tempat pacarku menuliskan wish, request, atau saran apapun buat aku/kita. '
                        'Semua yang kamu tulis bakal nempel di papan bawah ini.</div>'
                        '</div>',
                        unsafe_allow_html=True,
                    )

                    wish_text = st.text_area(
                        "Ketik disini ya",
                        placeholder="Misal: pengen peluk, lagi mau manja, atau ada hal yang pengen kamu ceritain...",
                        height=120,
                    )
                    submitted_wish = st.form_submit_button("Simpan Wish", use_container_width=True)

                    if submitted_wish:
                        if not wish_text.strip():
                            st.warning("Isi dulu wish atau pesannya ya, Sayang.")
                        else:
                            save_wish(wish_text.strip())
                            st.success("Wish kamu sudah tersimpan di bawah, hubungi admin (aku) kalau ga dibaca")
                            st.balloons()

                # --- 3) PAPAN WISH YANG SUDAH MASUK ---
                wishes = load_wishes()
                st.markdown('<div class="xmas-wish-list-title">Ayya\'s Wish Board</div>', unsafe_allow_html=True)
                if not wishes:
                    st.markdown(
                        '<div class="xmas-wish-empty">Belum ada wish yang kamu tulis, sayang. Coba tulis dulu deh diatas.</div>',
                        unsafe_allow_html=True,
                    )
                else:
                    for i, w in enumerate(wishes):
                        is_done = bool(w.get("done", False))
                        chk_key = f"wish_chk_{len(wishes) - 1 - i}"
                        safe_waktu = html.escape(w.get("waktu", ""))
                        safe_msg = html.escape(w.get("pesan", "")).replace("\n", "<br>")
                        done_cls = " done" if is_done else ""
                        badge_html = '<span class="xmas-wish-badge">✓ Done</span>' if is_done else ""

                        c_chk, c_card, c_del = st.columns([1, 8, 1])
                        with c_chk:
                            st.checkbox(
                                "Tandai selesai",
                                value=is_done,
                                key=chk_key,
                                label_visibility="collapsed",
                                on_change=toggle_wish,
                                args=(i, chk_key),
                            )
                        with c_card:
                            st.markdown(
                                f'<div class="xmas-wish-card{done_cls}">'
                                f'<div class="xmas-wish-meta">{safe_waktu}{badge_html}</div>'
                                f'<div class="xmas-wish-msg">{safe_msg}</div>'
                                f'</div>',
                                unsafe_allow_html=True,
                            )
                        with c_del:
                            st.button(
                                "🗑️",
                                key=f"wish_del_{len(wishes) - 1 - i}",
                                help="Hapus wish ini",
                                on_click=delete_wish,
                                args=(i,),
                            )
            render_wish_section()
