import streamlit as st
import re
from pathlib import Path
from datetime import datetime, timezone
from supabase import create_client

ROOT = Path(__file__).parent
LOGO = ROOT / "assets" / "collab-corner-logo.webp"
st.set_page_config(page_title="Collab Corner | Creator Marketplace", page_icon="🤝", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');
:root{--teal:#073C3B;--mint:#65E6C0;--ink:#163b38;--muted:#647a75;--paper:#f7faf8;--line:#e2ece8}
html,body,[data-testid="stAppViewContainer"],.stApp{background:var(--paper)!important;color:var(--ink)!important;font-family:'DM Sans',sans-serif!important}
[data-testid="stHeader"]{background:transparent!important}.block-container{max-width:1220px;padding-top:1.1rem;padding-bottom:3rem}
h1,h2,h3,h4{color:var(--teal)!important;letter-spacing:-.035em}.cc-brand{font-family:'Manrope',sans-serif;font-size:1.45rem;font-weight:800;color:var(--teal)}.cc-brand span{color:#239d80}
.cc-kicker{color:#16866f!important;font-size:.76rem;font-weight:800;letter-spacing:.13em;text-transform:uppercase}
.cc-hero{background:linear-gradient(125deg,#052f2e,#07524b 65%,#0b6658);border-radius:28px;padding:3.6rem 3rem;color:white;margin:1rem 0 1.5rem}
.cc-hero h1{color:white!important;font-family:'Manrope',sans-serif;font-size:clamp(2.3rem,5vw,4rem);line-height:1.06;margin:.5rem 0 1rem}.cc-hero p{color:#dcfff3!important;font-size:1.1rem;max-width:700px;line-height:1.65}.cc-hero .cc-kicker{color:var(--mint)!important}
.cc-card{background:white;border:1px solid var(--line);border-radius:18px;padding:1.3rem;height:100%;box-shadow:0 8px 28px rgba(7,60,59,.04)}.cc-card p{color:var(--muted)!important;line-height:1.6}.cc-pill{display:inline-block;background:#e5f8f1;color:#075348!important;border-radius:99px;padding:5px 11px;font-size:.78rem;font-weight:700;margin:2px}
.cc-footer{border-top:1px solid var(--line);margin-top:3rem;padding:1.5rem 0;color:var(--muted)}
div[data-testid="stForm"]{background:#fff;border:1px solid var(--line);border-radius:18px;padding:1.25rem}
.stButton>button,[data-testid^="stBaseButton"]{border-radius:12px!important;min-height:2.65rem!important;font-weight:700!important;border:1px solid #c7ded5!important;background:#fff!important;color:#073C3B!important}
.stButton>button[kind="primary"],[data-testid="stBaseButton-primary"]{background:#073C3B!important;color:#fff!important;border-color:#073C3B!important}
.stButton>button[kind="primary"] *,[data-testid="stBaseButton-primary"] *{color:#fff!important}
input,textarea,[data-baseweb="select"]>div{background:#fff!important;color:#173b37!important;border-radius:10px!important}
label{color:#23443f!important;font-weight:600!important}[data-testid="stSidebar"]{background:#073C3B!important}[data-testid="stSidebar"] *{color:white!important}
</style>
""", unsafe_allow_html=True)

# Supabase URL and publishable key are stored privately in Streamlit Secrets.
# Accept top-level secrets (recommended) and a [supabase] section for compatibility.
@st.cache_resource
def get_client():
    try:
        secrets = st.secrets
        supabase_section = secrets.get("supabase", {})
        url = (
            secrets.get("SUPABASE_URL")
            or supabase_section.get("SUPABASE_URL")
            or supabase_section.get("url")
            or ""
        )
        key = (
            secrets.get("SUPABASE_KEY")
            or secrets.get("SUPABASE_PUBLISHABLE_KEY")
            or secrets.get("SUPABASE_ANON_KEY")
            or supabase_section.get("SUPABASE_KEY")
            or supabase_section.get("publishable_key")
            or supabase_section.get("anon_key")
            or ""
        )
    except Exception as exc:
        raise RuntimeError(
            "Streamlit could not read its Secrets configuration. "
            "Open the app's Settings → Secrets, check the TOML format, save, and reboot."
        ) from exc

    url = str(url).strip()
    key = str(key).strip()

    missing = []
    if not url:
        missing.append("SUPABASE_URL")
    if not key:
        missing.append("SUPABASE_KEY (or SUPABASE_PUBLISHABLE_KEY / SUPABASE_ANON_KEY)")
    if missing:
        raise RuntimeError(
            "Streamlit is not seeing: " + ", ".join(missing) +
            ". Add them as top-level entries in this app's Settings → Secrets, then Save and Reboot."
        )

    if not url.startswith(("https://", "http://")):
        raise RuntimeError("SUPABASE_URL must be the full project URL beginning with https://.")
    if not key.startswith(("sb_publishable_", "eyJ")):
        raise RuntimeError(
            "SUPABASE_KEY does not look like a Supabase publishable/anon key. "
            "Use the complete publishable key (sb_publishable_...) or legacy anon JWT."
        )

    return create_client(url, key)

try:
    sb = get_client()
except Exception as exc:
    st.error(f"Supabase connection settings need attention: {exc}")
    st.stop()

# Restore the signed-in Supabase session on each Streamlit rerun.
def restore_session():
    token = st.session_state.get("access_token")
    refresh = st.session_state.get("refresh_token")
    if token and refresh:
        try:
            sb.auth.set_session(token, refresh)
            return True
        except Exception:
            st.session_state.pop("access_token", None)
            st.session_state.pop("refresh_token", None)
    return False

restore_session()

def save_auth(auth):
    if auth and auth.session:
        st.session_state.access_token = auth.session.access_token
        st.session_state.refresh_token = auth.session.refresh_token
        st.session_state.user_id = auth.user.id
        st.session_state.page = "dashboard"
        st.rerun()

def current_profile():
    uid = st.session_state.get("user_id")
    if not uid:
        return None
    try:
        result = sb.table("profiles").select("*").eq("id", uid).single().execute()
        return result.data
    except Exception:
        return None

def nav():
    a,b=st.columns([1,1])
    with a:
        if LOGO.exists(): st.image(str(LOGO),width=185)
        else: st.markdown('<div class="cc-brand">Collab <span>Corner</span></div>',unsafe_allow_html=True)
    with b: st.markdown("<div style='text-align:right;padding-top:14px;color:#607a72;font-weight:700'>DISCOVER · CONNECT · COLLABORATE</div>",unsafe_allow_html=True)
    st.divider()

def hero(kicker,title,desc):
    st.markdown(f'<section class="cc-hero"><div class="cc-kicker">{kicker}</div><h1>{title}</h1><p>{desc}</p></section>',unsafe_allow_html=True)

def card(kicker,title,desc):
    st.markdown(f'<div class="cc-card"><div class="cc-kicker">{kicker}</div><h3>{title}</h3><p>{desc}</p></div>',unsafe_allow_html=True)

def go(page, role=None):
    st.session_state.page=page
    if role: st.session_state.join_role=role
    st.rerun()

def rows(table, **filters):
    query=sb.table(table).select("*")
    for key,value in filters.items(): query=query.eq(key,value)
    return query.execute().data or []

def home():
    nav(); hero("THE LOCAL CREATOR MARKETPLACE","Good collaborations start around the corner.","A simpler way for local creators and growing businesses to find each other, plan campaigns and make great things together.")
    a,b=st.columns(2,gap="large")
    with a:
        st.markdown("### Are you a creator?"); st.write("Turn your content, community and creativity into local brand collaborations.")
        if st.button("Join as a Creator →",key="home_creator",type="primary",use_container_width=True): go("info","creator")
    with b:
        st.markdown("### Are you a business?"); st.write("Meet creators who understand your neighbourhood, your audience and your brand.")
        if st.button("Join as a Business →",key="home_business",type="primary",use_container_width=True): go("info","business")
    st.markdown("### From discovery to collaboration")
    cols=st.columns(4)
    for col,(n,t,d) in zip(cols,[("01","Create a profile","Share your niche, location and interests."),("02","Find your fit","Explore creators or campaigns that match your goals."),("03","Match and chat","Start a conversation when both sides are interested."),("04","Agree and create","Confirm deliverables and timelines together.")]):
        with col: card(n,t,d)
    st.markdown("### Frequently asked questions")
    for q,a in [("Is Collab Corner free?","Yes. Registration, matching and platform use are free. There are no platform fees or commissions."),("Who can join?","Local creators and businesses looking to collaborate."),("When can I message someone?","Chat becomes available after both sides express interest in the same campaign."),("Can I edit my profile?","Yes. You can update your profile from your dashboard.")]:
        with st.expander(q): st.write(a)
    st.markdown("### Built for local communities")
    st.write("Whether you create content or run a local business, Collab Corner helps you discover relevant people nearby and start meaningful collaborations.")
    st.markdown('<div class="cc-footer">© Collab Corner · Discover. Connect. Collaborate. · Free to join</div>',unsafe_allow_html=True)

def info_page():
    nav(); role=st.session_state.get("join_role","creator"); creator=role=="creator"
    if role not in ("creator","business"):
        role="creator"
        st.session_state.join_role=role
    if creator: hero("FOR CREATORS","Your next local collaboration is closer than you think.","Build your profile, show businesses what you create and discover campaigns that match your content and community.")
    else: hero("FOR BUSINESSES","Find the local voices your customers trust.","Create a business profile, share your campaign requirements and discover creators who fit your audience.")
    a,b=st.columns(2)
    with a: card("01","Create your profile","Share your niche, city, social handle and interests."); card("02","Discover opportunities","Find local creators or campaigns that fit.")
    with b: card("03","Connect directly","Express interest and connect after a mutual match."); card("04","Collaborate","Agree on deliverables, timelines and terms together.")
    if st.button("Create my free account",type="primary",use_container_width=True): go("signup",role)
    if st.button("Already have an account? Log in",use_container_width=True): go("login",role)
    if st.button("← Back to homepage"): go("home")

def signup():
    nav(); role=st.session_state.get("join_role","creator"); label="Creator" if role=="creator" else "Business"
    hero("FREE REGISTRATION",f"Create your {label.lower()} account.","Join Collab Corner for free. No joining fee, matching fee or commission.")
    with st.form("signup_form"):
        name=st.text_input("Creator name" if role=="creator" else "Business name")
        email=st.text_input("Email address")
        password=st.text_input("Create password",type="password",help="Use at least 8 characters.")
        confirm=st.text_input("Confirm password",type="password")
        city=st.text_input("City",value="Mumbai")
        category=st.text_input("Niche / business category",placeholder="Food, Beauty, Fitness, Cafe")
        bio=st.text_area("A short introduction")
        instagram=st.text_input("Instagram handle",placeholder="@yourhandle")
        if role=="creator":
            followers=st.number_input("Current follower count",min_value=0,step=500)
            rate=st.number_input("Indicative collaboration rate (₹)",min_value=0,step=500)
            interests=st.text_input("Content interests",placeholder="Food, cafes, lifestyle")
        else:
            followers=0; rate=0; interests=st.text_input("Creators or content you are looking for",placeholder="Food, lifestyle, beauty")
        submit=st.form_submit_button("Create free account",type="primary",use_container_width=True)
    if submit:
        if not name.strip() or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$",email.strip()): st.error("Enter your name and a valid email address.")
        elif len(password)<8: st.error("Password must contain at least 8 characters.")
        elif password!=confirm: st.error("The passwords do not match.")
        else:
            try:
                profile_data={"role":role,"name":name.strip(),"city":city.strip(),"category":category.strip(),
                              "bio":bio.strip(),"instagram":instagram.strip(),"followers":int(followers),
                              "rate":int(rate),"interests":interests.strip()}
                auth=sb.auth.sign_up({"email":email.strip().lower(),"password":password,
                                      "options":{"data":profile_data}})
                if auth.session:
                    st.session_state.access_token=auth.session.access_token
                    st.session_state.refresh_token=auth.session.refresh_token
                    st.session_state.user_id=auth.user.id
                    sb.table("profiles").update(profile_data).eq("id",auth.user.id).execute()
                    go("dashboard")
                else:
                    st.success("Registration created. Confirm your email using the message from Supabase, then log in. Your profile details are attached to your account and will be saved when you sign in.")
                    st.session_state.page="login"
            except Exception as exc:
                st.error("Registration could not be completed. Check whether this email is already registered, and try again. If the problem continues, contact Collab Corner support.")
                st.caption(str(exc))
    if st.button("Already registered? Log in"): go("login",role)
    if st.button("← Back"): go("info",role)

def login():
    nav(); hero("WELCOME BACK","Good to see you again.","Log in to continue to your Collab Corner dashboard.")
    with st.form("login_form"):
        email=st.text_input("Email address"); password=st.text_input("Password",type="password")
        submit=st.form_submit_button("Log in",type="primary",use_container_width=True)
    if submit:
        try:
            auth=sb.auth.sign_in_with_password({"email":email.strip().lower(),"password":password})
            if auth.session:
                st.session_state.access_token=auth.session.access_token; st.session_state.refresh_token=auth.session.refresh_token; st.session_state.user_id=auth.user.id
                # Restore profile fields from Supabase Auth metadata. This also works
                # when email confirmation happens on another device/browser.
                metadata=getattr(auth.user,"user_metadata",None) or {}
                profile_fields={k:metadata[k] for k in
                    ("name","city","category","bio","instagram","followers","rate","interests")
                    if k in metadata}
                if profile_fields:
                    sb.table("profiles").update(profile_fields).eq("id",auth.user.id).execute()
                go("dashboard")
            else: st.error("Login did not return a session. Check your email confirmation status.")
        except Exception: st.error("Email or password is incorrect, or your email has not been confirmed.")
    a,b=st.columns(2)
    with a:
        if st.button("Join as Creator",use_container_width=True): go("signup","creator")
    with b:
        if st.button("Join as Business",use_container_width=True): go("signup","business")
    if st.button("← Back to homepage"): go("home")

def profile_form(u):
    with st.form("profile_form"):
        name=st.text_input("Name / business",u.get("name") or ""); city=st.text_input("City",u.get("city") or "Mumbai")
        category=st.text_input("Niche / category",u.get("category") or ""); bio=st.text_area("About",u.get("bio") or "")
        instagram=st.text_input("Instagram",u.get("instagram") or "")
        if u["role"]=="creator":
            followers=st.number_input("Followers",min_value=0,value=int(u.get("followers") or 0),step=500)
            rate=st.number_input("Indicative collaboration rate (₹)",min_value=0,value=int(u.get("rate") or 0),step=500)
            interests=st.text_input("Content interests",u.get("interests") or "")
        else: followers=rate=0; interests=st.text_input("Creator/content interests",u.get("interests") or "")
        save=st.form_submit_button("Save profile",type="primary")
    if save:
        sb.table("profiles").update({"name":name,"city":city,"category":category,"bio":bio,"instagram":instagram,"followers":int(followers),"rate":int(rate),"interests":interests}).eq("id",u["id"]).execute()
        st.success("Profile saved."); st.rerun()

def creator_view(u):
    hero("CREATOR DASHBOARD",f"Hello, {(u.get('name') or 'Creator').split()[0]}.","Discover local businesses and campaigns that match your interests.")
    campaigns=sb.table("campaigns").select("*").eq("status","Open").order("created_at",desc=True).execute().data or []
    a,b,c=st.columns(3); a.metric("Your followers",f"{int(u.get('followers') or 0):,}"); b.metric("Indicative rate",f"₹{int(u.get('rate') or 0):,}"); c.metric("Open campaigns",len(campaigns))
    t1,t2,t3=st.tabs(["Discover campaigns","My matches & messages","My creator profile"])
    with t1:
        search=st.text_input("Search campaigns by title, niche or city")
        for cp in campaigns:
            brand=sb.table("profiles").select("name,category").eq("id",cp["brand_id"]).maybe_single().execute().data or {}
            hay=(cp.get("title","")+" "+brand.get("name","")+" "+cp.get("category","")+" "+cp.get("city","")).lower()
            if search and search.lower() not in hay: continue
            with st.container(border=True):
                st.markdown(f"### {cp['title']}"); st.markdown(f"<span class='cc-pill'>{brand.get('name','Business')}</span><span class='cc-pill'>{cp.get('category','')}</span><span class='cc-pill'>📍 {cp.get('city','')}</span>",unsafe_allow_html=True)
                st.write(cp.get("description") or ""); x,y=st.columns(2); x.write(f"**Budget:** ₹{int(cp.get('budget') or 0):,}"); y.write(f"**Deliverables:** {cp.get('deliverables','')}")
                old=sb.table("matches").select("*").eq("campaign_id",cp["id"]).eq("creator_id",u["id"]).maybe_single().execute().data
                if old: st.success("Mutual match — chat unlocked." if old["creator_like"] and old["brand_like"] else "Interest sent. Waiting for the business.")
                elif st.button("Express interest",key=f"clike_{cp['id']}",type="primary"):
                    sb.table("matches").insert({"campaign_id":cp["id"],"creator_id":u["id"],"creator_like":True}).execute(); st.rerun()
    with t2:
        matches=sb.table("matches").select("*").eq("creator_id",u["id"]).execute().data or []
        if not matches: st.info("Your matches and conversations will appear here.")
        for m in matches:
            cp=sb.table("campaigns").select("title,brand_id").eq("id",m["campaign_id"]).single().execute().data
            brand=sb.table("profiles").select("name").eq("id",cp["brand_id"]).single().execute().data
            with st.expander(f"{brand['name']} · {cp['title']} · {'MATCHED' if m['creator_like'] and m['brand_like'] else 'PENDING'}"):
                if m["creator_like"] and m["brand_like"]: conversation(m,u,cp)
                else: st.caption("Messaging unlocks after both sides express interest.")
    with t3: profile_form(u)

def business_view(u):
    hero("BUSINESS DASHBOARD",f"Welcome, {u.get('name') or 'Business'}.","Discover local creators or publish a campaign to attract the right talent.")
    creators=sb.table("profiles").select("*").eq("role","creator").order("followers",desc=True).execute().data or []
    camps=sb.table("campaigns").select("*").eq("brand_id",u["id"]).order("created_at",desc=True).execute().data or []
    a,b,c=st.columns(3); a.metric("Creator profiles",len(creators)); b.metric("Your campaigns",len(camps)); c.metric("Platform fees","Free")
    t1,t2,t3,t4=st.tabs(["Discover creators","Create a campaign","Matches & messages","Business profile"])
    with t1:
        search=st.text_input("Search creators by name, niche or city")
        own=[x for x in camps if x["status"]=="Open"]
        for cr in creators:
            hay=(cr.get("name","")+" "+cr.get("category","")+" "+cr.get("city","")+" "+cr.get("interests","")).lower()
            if search and search.lower() not in hay: continue
            with st.container(border=True):
                st.markdown(f"### {cr['name']}"); st.markdown(f"<span class='cc-pill'>{cr.get('category','')}</span><span class='cc-pill'>📍 {cr.get('city','')}</span>",unsafe_allow_html=True); st.write(cr.get("bio") or "")
                x,y,z=st.columns(3); x.write(f"**Followers**  \n{int(cr.get('followers') or 0):,}"); y.write(f"**Indicative rate**  \n₹{int(cr.get('rate') or 0):,}"); z.write(f"**Instagram**  \n{cr.get('instagram') or '—'}")
                if own:
                    selected=st.selectbox("Choose campaign",own,format_func=lambda x:x["title"],key=f"camp_{cr['id']}")
                    old=sb.table("matches").select("id,brand_like,creator_like").eq("campaign_id",selected["id"]).eq("creator_id",cr["id"]).maybe_single().execute().data
                    if old: st.success("Mutual match — chat unlocked." if old["creator_like"] and old["brand_like"] else "Interest already sent.")
                    elif st.button("Express interest in creator",key=f"blike_{cr['id']}",type="primary"):
                        sb.table("matches").insert({"campaign_id":selected["id"],"creator_id":cr["id"],"brand_like":True}).execute(); st.rerun()
                else: st.info("Create an open campaign first to express interest.")
    with t2:
        with st.form("campaign_form"):
            title=st.text_input("Campaign title",placeholder="New menu launch"); category=st.text_input("Creator niche",placeholder="Food, lifestyle"); city=st.text_input("Campaign location",u.get("city") or "Mumbai")
            budget=st.number_input("Creator budget (₹)",min_value=0,step=500); deliverables=st.text_input("What are you looking for?",placeholder="1 Reel + 3 Stories"); description=st.text_area("Campaign brief")
            publish=st.form_submit_button("Publish campaign",type="primary")
        if publish:
            if not title.strip() or not category.strip() or not deliverables.strip(): st.error("Complete the title, category and deliverables.")
            else:
                sb.table("campaigns").insert({"brand_id":u["id"],"title":title,"category":category,"city":city,"budget":int(budget),"deliverables":deliverables,"description":description}).execute(); st.success("Campaign published."); st.rerun()
        st.markdown("### Your campaigns")
        for cp in camps:
            with st.container(border=True):
                st.write(f"**{cp['title']}** · ₹{int(cp.get('budget') or 0):,} · {cp['status']}"); st.write(cp.get("deliverables") or "")
                if cp["status"]=="Open" and st.button("Close campaign",key=f"close_{cp['id']}"):
                    sb.table("campaigns").update({"status":"Closed"}).eq("id",cp["id"]).eq("brand_id",u["id"]).execute(); st.rerun()
    with t3:
        matches=sb.table("matches").select("*").execute().data or []
        for m in matches:
            cp=sb.table("campaigns").select("*").eq("id",m["campaign_id"]).single().execute().data
            if cp["brand_id"]!=u["id"]: continue
            creator=sb.table("profiles").select("name").eq("id",m["creator_id"]).single().execute().data
            with st.expander(f"{creator['name']} · {cp['title']} · {'MATCHED' if m['creator_like'] and m['brand_like'] else 'PENDING'}"):
                if m["creator_like"] and m["brand_like"]: conversation(m,u,cp)
                else: st.caption("Messaging unlocks after both sides express interest.")
    with t4: profile_form(u)

def conversation(m,u,cp):
    st.success("Mutual interest confirmed. You can now message each other.")
    msgs=sb.table("messages").select("*").eq("match_id",m["id"]).order("created_at").execute().data or []
    for msg in msgs:
        sender=sb.table("profiles").select("name").eq("id",msg["sender_id"]).single().execute().data
        st.markdown(f"**{sender['name']}** · {msg.get('created_at','')[:16]}  \n{msg['message']}")
    with st.form(f"msgform_{m['id']}"):
        message=st.text_input("Write a message"); send=st.form_submit_button("Send message",type="primary")
    if send and message.strip():
        if re.search(r'(\+?\d[\d\s-]{8,}\d)|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',message): st.warning("Please keep phone numbers and email addresses out of first-contact messages.")
        else: sb.table("messages").insert({"match_id":m["id"],"sender_id":u["id"],"message":message.strip()}).execute(); st.rerun()
    st.divider(); st.markdown("**Collaboration terms**")
    deal=sb.table("deals").select("*").eq("match_id",m["id"]).maybe_single().execute().data
    if not deal:
        if st.button("Create agreement draft",key=f"deal_{m['id']}"):
            sb.table("deals").insert({"match_id":m["id"],"terms":"Deliverables, timelines, any creator fee agreed directly between the parties, revisions, content usage rights and cancellation terms to be agreed by both parties. Collab Corner does not process payments."}).execute(); st.rerun()
    else:
        terms=st.text_area("Agreed deliverables, deadlines, fee and usage terms",deal.get("terms") or "",key=f"terms_{m['id']}")
        if st.button("Save agreement terms",key=f"save_{m['id']}"):
            sb.table("deals").update({"terms":terms}).eq("id",deal["id"]).execute(); st.rerun()
        left,right=st.columns(2); left.write("Creator: "+("Acknowledged" if deal["creator_signed"] else "Pending")); right.write("Business: "+("Acknowledged" if deal["brand_signed"] else "Pending"))
        col="creator_signed" if u["role"]=="creator" else "brand_signed"
        if not deal[col] and st.button("I acknowledge these terms",key=f"sign_{m['id']}",type="primary"):
            sb.table("deals").update({col:True}).eq("id",deal["id"]).execute(); st.rerun()
        st.caption("This records acknowledgement; it is not a legally verified electronic signature. Any creator fee is agreed and settled directly between the creator and business; Collab Corner does not collect or process payments.")

def logout():
    try: sb.auth.sign_out()
    except Exception: pass
    for k in ("access_token","refresh_token","user_id"): st.session_state.pop(k,None)
    st.session_state.page="home"; st.rerun()

# Router
if "page" not in st.session_state: st.session_state.page="home"
profile=current_profile() if st.session_state.get("user_id") else None
if profile:
    with st.sidebar:
        st.markdown("## Collab Corner"); st.caption(f"{profile.get('name','Member')} · {profile['role'].title()}")
        st.caption("Free to join. No platform fees or commissions.")
        if st.button("Dashboard",use_container_width=True): go("dashboard")
        if st.button("Public homepage",use_container_width=True): go("home")
        if st.button("Log out",use_container_width=True): logout()
    if st.session_state.page=="dashboard":
        if profile["role"]=="creator": creator_view(profile)
        elif profile["role"]=="business": business_view(profile)
        else: st.error("Unknown account type. Contact Collab Corner support.")
    else: home()
else:
    st.session_state.pop("user_id",None)
    page=st.session_state.page
    if page=="home": home()
    elif page=="info": info_page()
    elif page=="signup": signup()
    elif page=="login": login()
    else: st.session_state.page="home"; home()
