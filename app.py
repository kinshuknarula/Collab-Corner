import streamlit as st
import sqlite3, hashlib, secrets, re
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).parent
DB = ROOT / "collab_corner.db"
LOGO = ROOT / "assets" / "collab-corner-logo.webp"
st.set_page_config(page_title="Collab Corner | Creator Marketplace", page_icon="🤝", layout="wide", initial_sidebar_state="collapsed")

# ---------- Visual system ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Manrope:wght@500;600;700;800&display=swap');
:root{--teal:#073C3B;--deep:#052f2e;--mint:#65E6C0;--ink:#163b38;--muted:#647a75;--paper:#f7faf8;--line:#e2ece8}
html,body,[data-testid="stAppViewContainer"],.stApp{background:var(--paper)!important;color:var(--ink)!important;font-family:'DM Sans',sans-serif!important}
[data-testid="stHeader"]{background:transparent!important}
.block-container{max-width:1220px;padding-top:1.1rem;padding-bottom:3rem}
h1,h2,h3,h4,p,li,label,span,div{font-family:'DM Sans',sans-serif}
h1,h2,h3,h4{color:var(--teal)!important;letter-spacing:-.035em}
p,li,.stMarkdown p{color:var(--ink)!important}
[data-testid="stSidebar"]{background:var(--teal)!important}
[data-testid="stSidebar"] *{color:white!important}
.cc-nav{display:flex;align-items:center;justify-content:space-between;padding:.8rem 0 1.15rem;border-bottom:1px solid var(--line);margin-bottom:1.5rem}
.cc-brand{font-family:'Manrope',sans-serif;font-size:1.45rem;font-weight:800;color:var(--teal);letter-spacing:-.04em}
.cc-brand span{color:#239d80}
.cc-kicker{color:#16866f!important;font-size:.76rem;font-weight:800;letter-spacing:.13em;text-transform:uppercase}
.cc-hero{background:linear-gradient(125deg,#052f2e 0%,#07524b 65%,#0b6658 100%);border-radius:28px;padding:4.1rem 3.5rem;color:white;position:relative;overflow:hidden;margin:1rem 0 1.5rem}
.cc-hero:after{content:"";position:absolute;width:350px;height:350px;border:1px solid rgba(101,230,192,.22);border-radius:50%;right:-90px;top:-120px;box-shadow:0 0 0 35px rgba(101,230,192,.04),0 0 0 75px rgba(101,230,192,.035)}
.cc-hero h1{color:white!important;font-family:'Manrope',sans-serif;font-size:clamp(2.5rem,5vw,4.5rem);line-height:1.05;max-width:760px;margin:.5rem 0 1rem}
.cc-hero p{color:#dcfff3!important;font-size:1.15rem;max-width:650px;line-height:1.7}
.cc-hero .cc-kicker{color:var(--mint)!important}
.cc-section{padding:1.7rem 0}
.cc-card{background:white;border:1px solid var(--line);border-radius:20px;padding:1.35rem 1.4rem;height:100%;box-shadow:0 8px 28px rgba(7,60,59,.045)}
.cc-card h3{margin:.25rem 0 .55rem;font-size:1.2rem}
.cc-card p{color:var(--muted)!important;line-height:1.6}
.cc-number{font-size:2rem;font-weight:800;color:#159879}
.cc-pill{display:inline-block;background:#e5f8f1;color:#075348!important;border-radius:99px;padding:5px 11px;font-size:.78rem;font-weight:700;margin:2px}
.cc-subtle{color:var(--muted)!important}
.cc-footer{border-top:1px solid var(--line);margin-top:3rem;padding:1.5rem 0;color:var(--muted)}
div[data-testid="stForm"]{background:#fff;border:1px solid var(--line);border-radius:18px;padding:1.25rem}
[data-testid="stMetric"]{background:white;border:1px solid var(--line);border-radius:16px;padding:14px}
[data-testid="stMetricLabel"] *,[data-testid="stMetricValue"] *{color:var(--teal)!important}
.stButton>button,[data-testid^="stBaseButton"]{border-radius:12px!important;min-height:2.75rem!important;font-weight:700!important;border:1px solid #c7ded5!important;background:#ffffff!important;color:#073C3B!important}
.stButton>button p,.stButton>button span,.stButton>button div{color:#073C3B!important}
.stButton>button[kind="primary"],[data-testid="stBaseButton-primary"]{background:#073C3B!important;color:#ffffff!important;border-color:#073C3B!important}
.stButton>button[kind="primary"] p,.stButton>button[kind="primary"] span,.stButton>button[kind="primary"] div,[data-testid="stBaseButton-primary"] *{color:#ffffff!important}
.stButton>button:hover{border-color:#159879!important;transform:translateY(-1px)}
input,textarea,[data-baseweb="select"]>div{background:#fff!important;color:#173b37!important;border-radius:10px!important}
input::placeholder,textarea::placeholder{color:#80918c!important}
label,.stMarkdown label{color:#23443f!important;font-weight:600!important}
[data-testid="stTabs"] button{color:#55716a!important;font-weight:700!important}
[data-testid="stTabs"] button[aria-selected="true"]{color:var(--teal)!important;border-bottom-color:var(--mint)!important}
hr{border-color:var(--line)!important}
</style>
""", unsafe_allow_html=True)

def secret_section(name):
    """Read an optional Streamlit Secrets section without crashing when none are configured."""
    try:
        return st.secrets.get(name, {})
    except Exception:
        return {}

# ---------- Data ----------
def conn():
    c=sqlite3.connect(DB,check_same_thread=False); c.row_factory=sqlite3.Row; return c
def init():
    c=conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password TEXT,role TEXT,name TEXT,city TEXT,category TEXT,bio TEXT,instagram TEXT,followers INTEGER,rate INTEGER,interests TEXT);
    CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY AUTOINCREMENT,email TEXT,role TEXT,name TEXT,city TEXT,category TEXT,bio TEXT,instagram TEXT,followers INTEGER,rate INTEGER,interests TEXT,payment_ref TEXT DEFAULT '',status TEXT DEFAULT 'Payment pending',created TEXT);
    CREATE TABLE IF NOT EXISTS campaigns(id INTEGER PRIMARY KEY,brand_id INTEGER,title TEXT,category TEXT,city TEXT,budget INTEGER,deliverables TEXT,description TEXT,status TEXT DEFAULT 'Open');
    CREATE TABLE IF NOT EXISTS likes(id INTEGER PRIMARY KEY,campaign_id INTEGER,creator_id INTEGER,brand_id INTEGER,creator_like INTEGER DEFAULT 0,brand_like INTEGER DEFAULT 0,UNIQUE(campaign_id,creator_id));
    CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,like_id INTEGER,sender_id INTEGER,message TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS deals(id INTEGER PRIMARY KEY,like_id INTEGER,terms TEXT,creator_signed INTEGER DEFAULT 0,brand_signed INTEGER DEFAULT 0,payment_status TEXT DEFAULT 'Not recorded');
    """)
    demos=[
    ("creator@demo.com","Creator123!","creator","Aarav Mehta","Mumbai","Lifestyle, Food","Mumbai lifestyle and food creator. I make short-form reels and local discovery content.","@aaravcreates",8500,500,"Food, Cafes, Lifestyle"),
    ("creator2@demo.com","Creator123!","creator","Riya Kapoor","Mumbai","Beauty, Fashion","Beauty and fashion creator creating reels, stories and product features.","@riyastyle",14200,800,"Beauty, Fashion, Lifestyle"),
    ("creator3@demo.com","Creator123!","creator","Kabir Shah","Mumbai","Fitness, Lifestyle","Fitness creator focused on practical routines and local studios.","@kabirfit",11200,650,"Fitness, Lifestyle"),
    ("brand@demo.com","Brand123!","brand","Harbour Coffee","Mumbai","Cafe, Food","Neighbourhood café looking to reach nearby customers.","@harbourcoffee",0,0,""),
    ("brand2@demo.com","Brand123!","brand","Glow Studio","Mumbai","Beauty","Beauty studio offering skin and hair services.","@glowstudio",0,0,""),
    ("brand3@demo.com","Brand123!","brand","Pulse Fitness","Mumbai","Fitness","Community gym and group training studio.","@pulsefitness",0,0,"")]
    # Create the owner/admin account only from private Streamlit secrets.
    # Never publish an admin password in the public GitHub repository.
    admin_cfg = secret_section("admin")
    admin_email = admin_cfg.get("email", "")
    admin_password = admin_cfg.get("password", "")
    if admin_email and admin_password:
        demos.append((admin_email, admin_password, "admin", "Collab Corner Admin", "Mumbai", "Operations", "Admin account", "", 0, 0, ""))
    for e,p,r,n,city,cat,bio,ig,fol,rate,ints in demos:
        salt=secrets.token_hex(8); h=hashlib.pbkdf2_hmac("sha256",p.encode(),salt.encode(),100000).hex()
        c.execute("INSERT OR IGNORE INTO users(email,password,role,name,city,category,bio,instagram,followers,rate,interests) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(e,salt+"$"+h,r,n,city,cat,bio,ig,fol,rate,ints))
    c.commit()
    if c.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0]==0:
        b1=c.execute("SELECT id FROM users WHERE email='brand@demo.com'").fetchone()[0]
        b2=c.execute("SELECT id FROM users WHERE email='brand2@demo.com'").fetchone()[0]
        b3=c.execute("SELECT id FROM users WHERE email='brand3@demo.com'").fetchone()[0]
        c.executemany("INSERT INTO campaigns(brand_id,title,category,city,budget,deliverables,description) VALUES(?,?,?,?,?,?,?)",[
        (b1,"Your New Favourite Coffee Spot","Food, Cafes","Mumbai",6000,"1 Reel + 3 Stories","Visit our café, feature a signature drink and share your honest experience."),
        (b2,"Glow-Up Studio Visit","Beauty","Mumbai",7500,"1 Reel + 2 Stories","Create a short feature of a selected studio service."),
        (b3,"Train Local, Feel Strong","Fitness","Mumbai",8000,"1 Reel + 2 Stories","Showcase a group class and introduce our neighbourhood fitness community.")])
    c.commit(); c.close()
init()

def q(sql,args=()):
    c=conn(); x=c.execute(sql,args).fetchall(); c.close(); return x
def run(sql,args=()):
    c=conn(); cur=c.execute(sql,args); c.commit(); i=cur.lastrowid; c.close(); return i
def hashpw(p):
    salt=secrets.token_hex(8); return salt+"$"+hashlib.pbkdf2_hmac("sha256",p.encode(),salt.encode(),100000).hex()
def checkpw(p,s):
    try:
        salt,h=s.split("$",1); return hashlib.pbkdf2_hmac("sha256",p.encode(),salt.encode(),100000).hex()==h
    except: return False
def user(uid):
    z=q("SELECT * FROM users WHERE id=?",(uid,)); return z[0] if z else None
def rupees(x): return "₹"+format(int(x or 0),",")
def nav():
    c1,c2=st.columns([1,1])
    with c1:
        if LOGO.exists(): st.image(str(LOGO),width=185)
        else: st.markdown('<div class="cc-brand">Collab <span>Corner</span></div>',unsafe_allow_html=True)
    with c2:
        st.markdown("<div style='text-align:right;padding-top:14px;color:#607a72;font-weight:700'>DISCOVER · CONNECT · COLLABORATE</div>",unsafe_allow_html=True)
    st.divider()
def hero(kicker,title,desc):
    st.markdown(f'<section class="cc-hero"><div class="cc-kicker">{kicker}</div><h1>{title}</h1><p>{desc}</p></section>',unsafe_allow_html=True)
def card(kicker,title,desc):
    st.markdown(f'<div class="cc-card"><div class="cc-kicker">{kicker}</div><h3>{title}</h3><p>{desc}</p></div>',unsafe_allow_html=True)
def go(page,role=None):
    st.session_state.page=page
    if role: st.session_state.join_role=role
    st.rerun()


def send_email(to_addr, subject, body):
    """Send an email using the private Gmail SMTP settings in Streamlit Secrets."""
    try:
        import smtplib
        from email.message import EmailMessage
        cfg=secret_section("email")
        host=cfg.get("smtp_host", "smtp.gmail.com")
        port=int(cfg.get("smtp_port", 587))
        sender=cfg.get("sender", "")
        password=str(cfg.get("password", "")).replace(" ", "")
        if not all([host, sender, password, to_addr]):
            return False
        msg=EmailMessage()
        msg["Subject"]=subject
        msg["From"]=f"Collab Corner <{sender}>"
        msg["To"]=to_addr
        msg.set_content(body)
        with smtplib.SMTP(host, port, timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender, password)
            server.send_message(msg)
        return True
    except Exception as exc:
        # Keep the app running; expose only a safe diagnostic in the admin UI.
        st.session_state["last_email_error"] = str(exc)[:240]
        return False

def send_admin_notification(subject, body):
    """Send operational alerts to the private admin inbox."""
    admin_email=secret_section("admin").get("email", "")
    if not admin_email:
        return False
    return send_email(admin_email, subject, body)

# ---------- Public pages ----------
def home():
    nav()
    hero("THE LOCAL CREATOR MARKETPLACE","Good collaborations start around the corner.","A simpler way for local creators and growing businesses to find each other, plan campaigns and make great things together.")
    a,b=st.columns(2,gap="large")
    with a:
        st.markdown("### Are you a creator?")
        st.write("Turn your content, community and creativity into local brand collaborations.")
        if st.button("Join as a Creator  →",key="home_creator_join",type="primary",use_container_width=True): go("creator_info")
        if st.button("Explore creator benefits",key="home_creator_explore",use_container_width=True): go("creator_info")
    with b:
        st.markdown("### Are you a business?")
        st.write("Meet creators who understand your neighbourhood, your audience and your brand.")
        if st.button("Join as a Business  →",key="home_business_join",type="primary",use_container_width=True): go("business_info")
        if st.button("Explore business benefits",key="home_business_explore",use_container_width=True): go("business_info")
    st.markdown('<div class="cc-section"><div class="cc-kicker">HOW IT WORKS</div><h2>From discovery to collaboration.</h2></div>',unsafe_allow_html=True)
    cols=st.columns(4)
    for col,(n,t,d) in zip(cols,[("01","Create a profile","Share your niche, location, audience and collaboration requirements."),("02","Find your fit","Explore creators or campaigns that match your goals."),("03","Match and chat","Start a conversation when both sides are interested."),("04","Agree and create","Confirm deliverables, dates and fees in writing before work begins.")]):
        with col: card(n,t,d)
    st.markdown('<div class="cc-section"><div class="cc-kicker">WHY COLLAB CORNER</div><h2>Local connections. Real potential.</h2></div>',unsafe_allow_html=True)
    a,b,c=st.columns(3)
    with a: card("FOR CREATORS","Find work that fits your voice","Discover nearby businesses and campaigns that suit your content, community and rates.")
    with b: card("FOR BUSINESSES","Reach the right local audience","Compare creators by niche, location, followers, content formats and indicative rates.")
    with c: card("FOR BOTH","Keep the collaboration clear","See campaign details, connect after a mutual match and record the terms you agree.")
    st.markdown('<div class="cc-section"><div class="cc-kicker">COMMON QUESTIONS</div><h2>FAQs</h2></div>',unsafe_allow_html=True)
    faqs=[
    ("Who can join Collab Corner?","Local creators and businesses looking to work together can apply by completing the relevant profile form."),
    ("Is there a joining fee?","Yes. Creators and businesses each pay a one-time ₹300 joining/matching fee. Your application is reviewed after payment details are submitted."),
    ("Does the business pay any additional fee?","Yes. The business pays a 12% platform commission on the agreed collaboration deal value. The creator does not pay this commission."),
    ("When will I receive my login?","After you submit your details and payment reference, Collab Corner will verify the payment. Once approved, your login instructions will be emailed to you."),
    ("Can I message a creator or business immediately?","Chat opens after both sides express interest in the same collaboration."),
    ("Who decides the campaign price and deliverables?","The creator and business discuss and agree the rate, deliverables, timelines and content usage terms directly."),
    ("Does Collab Corner guarantee that a campaign will be completed?","No. The parties are responsible for their agreed work and should document the terms. Platform terms and legal wording will be reviewed before public launch."),
    ("Can I update my profile later?","Yes. Once logged in, you can edit your profile details and preferences from your dashboard.")
    ]
    for question,answer in faqs:
        with st.expander(question): st.write(answer)
    st.markdown('<div class="cc-footer">© Collab Corner · Discover. Connect. Collaborate.<br>Built for local creators and local businesses.</div>',unsafe_allow_html=True)

def info_page(role):
    nav()
    creator=role=="creator"
    if creator:
        hero("FOR CREATORS","Your next local collaboration is closer than you think.","Build your profile, show brands what you create and discover campaigns that match your content and community.")
        items=[("Show your creative identity","Add your niche, city, follower count, social handle, content formats and collaboration rates."),("Find brands that fit","Browse local businesses and campaigns by category, location and budget."),("Choose the work you want","Review deliverables, campaign expectations and budgets before expressing interest."),("Chat after a mutual match","When both sides are interested, use the platform conversation to discuss the collaboration.")]
    else:
        hero("FOR BUSINESSES","Find the local voices your customers trust.","Create a campaign, share your budget and discover creators who can bring your business to the right local audience.")
        items=[("Tell creators about your business","Create a business profile with your category, location and brand story."),("Post a clear campaign brief","Set your budget, content requirements, timeline and expectations."),("Discover creators","Compare creator niches, followers, content formats and indicative rates."),("Connect when there's a fit","Express interest and start a conversation after the creator is interested too.")]
    cols=st.columns(2)
    for i,(t,d) in enumerate(items):
        with cols[i%2]: card(f"0{i+1}",t,d)
    st.markdown("### Ready to get started?")
    st.write("Create your free profile and start exploring the marketplace.")
    x,y=st.columns(2)
    with x:
        if st.button("Create my "+("creator" if creator else "business")+" account",type="primary",use_container_width=True): go("signup",role)
    with y:
        if st.button("Already have an account? Log in",use_container_width=True): go("login",role)
    if st.button("← Back to homepage"): go("home")

def signup():
    nav()
    role=st.session_state.get("join_role","creator")
    role_label="Creator" if role=="creator" else "Business"
    hero("APPLICATION FOR "+role_label.upper(),"Let's get you into the corner.","First tell us about yourself. Your login is created only after your ₹300 payment is verified.")
    st.markdown("### 1. Your details")
    with st.form("signup_form"):
        name=st.text_input("Creator name" if role=="creator" else "Business name")
        email=st.text_input("Email address (this will become your login ID)")
        city=st.text_input("City",value="Mumbai")
        category=st.text_input("Your niche / business category",placeholder="e.g. Food, Beauty, Fitness, Cafe")
        bio=st.text_area("A short introduction",placeholder="Tell us about yourself or your business.")
        instagram=st.text_input("Instagram handle",placeholder="@yourhandle")
        if role=="creator":
            followers=st.number_input("Current follower count",min_value=0,step=500)
            rate=st.number_input("Indicative collaboration rate (₹)",min_value=0,step=500)
            interests=st.text_input("What do you create content about?",placeholder="Food, cafes, lifestyle")
        else:
            followers=0; rate=0; interests=st.text_input("What kind of creators or content are you looking for?",placeholder="Food, lifestyle, beauty")
        submit=st.form_submit_button("Continue to payment",type="primary",use_container_width=True)
    if submit:
        if not name.strip() or not email.strip() or not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$",email.strip()):
            st.error("Please enter your name and a valid email address.")
        elif q("SELECT id FROM users WHERE lower(email)=lower(?)",(email.strip(),)) or q("SELECT id FROM applications WHERE lower(email)=lower(?) AND status!='Rejected'",(email.strip(),)):
            st.error("This email already has an account or application. Please use the login or contact support.")
        else:
            aid=run("INSERT INTO applications(email,role,name,city,category,bio,instagram,followers,rate,interests,status,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(email.strip().lower(),role,name.strip(),city.strip(),category.strip(),bio.strip(),instagram.strip(),int(followers),int(rate),interests.strip(),"Payment pending",datetime.now().isoformat()))
            st.session_state.application_id=aid
            # Send an immediate acknowledgement to the applicant and an alert to the admin inbox.
            applicant_body=(
                f"Hello {name.strip()},\n\n"
                "Thank you for registering with Collab Corner. We have received your application. "
                "Our team will review your details and guide you through the next steps. "
                "Your account/login will be activated only after the required checks are completed.\n\n"
                f"Application ID: CC-{aid:05d}\n"
                "Please keep this ID for your records.\n\nCollab Corner"
            )
            applicant_sent=send_email(email.strip().lower(), "Thank you for applying to Collab Corner", applicant_body)
            admin_body=(
                "A new Collab Corner application has been received.\n\n"
                f"Application ID: CC-{aid:05d}\nName: {name.strip()}\nEmail: {email.strip().lower()}\n"
                f"Account type: {role_label}\nCity: {city}\nCategory: {category}\n"
                f"Instagram: {instagram}\n\nPlease open the Collab Corner admin page to review the application."
            )
            admin_sent=send_admin_notification(f"New Collab Corner {role_label} application — CC-{aid:05d}", admin_body)
            st.session_state.registration_email_status=(applicant_sent, admin_sent)
            st.session_state.page="payment"; st.rerun()
    if st.button("Already registered? Log in"): go("login",role)
    if st.button("← Back"): go("creator_info" if role=="creator" else "business_info")

def payment_page():
    nav()
    aid=st.session_state.get("application_id")
    rows=q("SELECT * FROM applications WHERE id=?",(aid,)) if aid else []
    if not rows:
        hero("PAYMENT","Application not found","Please start again from the creator or business page.")
        if st.button("Back to homepage"): go("home")
        return
    app=rows[0]
    hero("APPLICATION FEE","One step left before verification.","Your profile details have been received. Complete the joining/matching fee and submit your payment reference.")
    st.markdown("### Amount due: ₹300")
    st.write(f"**Applicant:** {app['name']}  ·  **Account type:** {app['role'].title()}  ·  **Application ID:** CC-{aid:05d}")
    st.info("Both creators and businesses pay a ₹300 joining/matching fee. Businesses also pay a 12% platform commission on each agreed collaboration deal.")
    payment_url=secret_section("payments").get("payment_url","")
    if payment_url:
        st.link_button("Pay ₹300 securely",payment_url,type="primary",use_container_width=True)
    else:
        st.warning("Payment link / UPI QR has not been configured yet. The site owner must add the official payment link before applicants can pay.")
        st.code("Add [payments] payment_url = 'YOUR_OFFICIAL_PAYMENT_LINK' in Streamlit secrets")
    with st.form("payment_ref_form"):
        ref=st.text_input("Payment reference / UTR number",placeholder="Enter the reference after paying")
        confirm=st.checkbox("I have paid ₹300 and confirm the details above are correct.")
        submit=st.form_submit_button("Submit payment for verification",type="primary",use_container_width=True)
    if submit:
        if not ref.strip() or not confirm:
            st.error("Enter your payment reference and confirm payment.")
        else:
            run("UPDATE applications SET payment_ref=?,status='Verification pending' WHERE id=?",(ref.strip(),aid))
            applicant_sent=send_email(app["email"],"Collab Corner — payment reference received",f"Hello {app['name']},\n\nThank you. We have received your payment reference for your Collab Corner application (CC-{aid:05d}). Your payment is now awaiting manual verification. We will email you again after the review is complete.\n\nPlease do not send your payment details again unless our team asks you to.\n\nCollab Corner")
            admin_sent=send_admin_notification(f"Payment reference submitted — CC-{aid:05d}",f"A payment reference has been submitted for manual verification.\n\nApplication ID: CC-{aid:05d}\nApplicant: {app['name']}\nEmail: {app['email']}\nAccount type: {app['role'].title()}\nPayment reference / UTR: {ref.strip()}\n\nPlease verify the payment independently, then approve or reject the application from the admin page.")
            st.success("Your payment reference has been submitted for manual verification.")
            if applicant_sent: st.caption("A confirmation email has been sent to the applicant.")
            else: st.warning("The applicant confirmation email could not be sent. Check the Gmail SMTP settings in Streamlit Secrets.")
            if not admin_sent: st.warning("The admin notification could not be sent. Check the admin email and Gmail SMTP settings.")
    if st.button("Back to application"): go("signup",app["role"])

def admin_page(u):
    nav()
    hero("ADMINISTRATION","Applications and payment verification.","Review payment references before issuing account access.")
    apps=q("SELECT * FROM applications ORDER BY id DESC")
    if not apps: st.info("No applications received yet.")
    for a in apps:
        with st.expander(f"CC-{a['id']:05d} · {a['name']} · {a['role'].title()} · {a['status']}"):
            st.write(f"**Email:** {a['email']}  \n**City:** {a['city']}  \n**Category:** {a['category']}  \n**Instagram:** {a['instagram']}  \n**Payment reference:** {a['payment_ref'] or 'Not submitted'}")
            if a["role"]=="creator": st.write(f"**Followers:** {a['followers']:,}  \n**Rate:** ₹{a['rate']:,}  \n**Interests:** {a['interests']}")
            st.write(a["bio"])
            if a["status"]=="Verification pending":
                if st.button("Approve payment and create login",key=f"approve_{a['id']}",type="primary"):
                    temp=secrets.token_urlsafe(9)
                    run("INSERT INTO users(email,password,role,name,city,category,bio,instagram,followers,rate,interests) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(a["email"],hashpw(temp),a["role"],a["name"],a["city"],a["category"],a["bio"],a["instagram"],a["followers"],a["rate"],a["interests"]))
                    run("UPDATE applications SET status='Approved' WHERE id=?",(a["id"],))
                    sent=send_email(a["email"],"Welcome to Collab Corner — your login is ready",f"Hello {a['name']},\n\nYour ₹300 payment has been verified and your Collab Corner account is active.\n\nLogin ID: {a['email']}\nTemporary password: {temp}\n\nCollab Corner")
                    st.success("Account created. "+("Login details emailed." if sent else "Email was not sent because SMTP is not configured. Temporary password: "+temp))
                    st.rerun()
                if st.button("Reject application",key=f"reject_{a['id']}"):
                    run("UPDATE applications SET status='Rejected' WHERE id=?",(a["id"],))
                    send_email(a["email"],"Update on your Collab Corner application",f"Hello {a['name']},\n\nThank you for applying to Collab Corner. We are unable to approve this application at this time. If you believe this is an error, please contact the Collab Corner team.\n\nCollab Corner")
                    st.rerun()

def login():
    nav()
    hero("WELCOME BACK","Good to see you again.","Log in to continue to your Collab Corner dashboard.")
    with st.form("login_form"):
        email=st.text_input("Email / login ID")
        password=st.text_input("Password",type="password")
        submit=st.form_submit_button("Log in",type="primary",use_container_width=True)
    if submit:
        z=q("SELECT * FROM users WHERE lower(email)=lower(?)",(email.strip().lower(),))
        if z and checkpw(password,z[0]["password"]):
            st.session_state.uid=z[0]["id"]; go("admin" if z[0]["role"]=="admin" else "dashboard")
        else: st.error("That email or password doesn't match. Please try again.")
    st.caption("New to Collab Corner?")
    a,b=st.columns(2)
    with a:
        if st.button("Join as Creator",use_container_width=True): go("signup","creator")
    with b:
        if st.button("Join as Business",use_container_width=True): go("signup","brand")
    with st.expander("Demo accounts for testing"):
        st.code("Creator: creator@demo.com / Creator123!\nCreator: creator2@demo.com / Creator123!\nBusiness: brand@demo.com / Brand123!\nBusiness: brand2@demo.com / Brand123!\nBusiness: brand3@demo.com / Brand123!")

# ---------- Logged-in experience ----------
def profile_form(u):
    with st.form("profile_form"):
        name=st.text_input("Name / business",u["name"]); city=st.text_input("City",u["city"])
        category=st.text_input("Niche / category",u["category"]); bio=st.text_area("About",u["bio"])
        instagram=st.text_input("Instagram",u["instagram"])
        if u["role"]=="creator":
            followers=st.number_input("Followers",min_value=0,value=int(u["followers"]),step=500)
            rate=st.number_input("Indicative collaboration rate (₹)",min_value=0,value=int(u["rate"]),step=500)
            interests=st.text_input("Content interests",u["interests"])
        else: followers=rate=0; interests=""
        save=st.form_submit_button("Save profile",type="primary")
    if save:
        run("UPDATE users SET name=?,city=?,category=?,bio=?,instagram=?,followers=?,rate=?,interests=? WHERE id=?",(name,city,category,bio,instagram,int(followers),int(rate),interests,u["id"]))
        st.success("Profile saved."); st.rerun()

def creator_view(u):
    hero("CREATOR DASHBOARD",f"Hello, {u['name'].split()[0]}.","Discover local brands and campaigns that match your interests.")
    campaigns=q("SELECT campaigns.*,users.name brand_name,users.category brand_cat FROM campaigns JOIN users ON users.id=campaigns.brand_id WHERE campaigns.status='Open' ORDER BY campaigns.id DESC")
    a,b,c=st.columns(3); a.metric("Your followers",f"{u['followers']:,}"); b.metric("Your indicative rate",rupees(u["rate"])); c.metric("Open campaigns",len(campaigns))
    t1,t2,t3=st.tabs(["Discover brands","My matches & messages","My creator profile"])
    with t1:
        search=st.text_input("Search campaigns by brand, niche or location")
        for cp in campaigns:
            text=(cp["title"]+" "+cp["brand_name"]+" "+cp["category"]+" "+cp["city"]).lower()
            if search and search.lower() not in text: continue
            with st.container(border=True):
                st.markdown(f"### {cp['title']}")
                st.markdown(f"<span class='cc-pill'>{cp['brand_name']}</span><span class='cc-pill'>{cp['category']}</span><span class='cc-pill'>📍 {cp['city']}</span>",unsafe_allow_html=True)
                st.write(cp["description"])
                x,y=st.columns(2); x.write("**Budget:** "+rupees(cp["budget"])); y.write("**Deliverables:** "+cp["deliverables"])
                existing=q("SELECT * FROM likes WHERE campaign_id=? AND creator_id=?",(cp["id"],u["id"]))
                if existing:
                    st.success("Mutual match — chat unlocked." if existing[0]["creator_like"] and existing[0]["brand_like"] else "Interest sent. Waiting for the business to respond.")
                elif st.button("Express interest",key=f"creator_like_{cp['id']}",type="primary"):
                    old=q("SELECT * FROM likes WHERE campaign_id=? AND creator_id=?",(cp["id"],u["id"]))
                    if old: run("UPDATE likes SET creator_like=1 WHERE id=?",(old[0]["id"],))
                    else: run("INSERT INTO likes(campaign_id,creator_id,brand_id,creator_like) VALUES(?,?,?,1)",(cp["id"],u["id"],cp["brand_id"]))
                    st.rerun()
    with t2:
        rows=q("SELECT likes.*,campaigns.title,users.name brand_name FROM likes JOIN campaigns ON campaigns.id=likes.campaign_id JOIN users ON users.id=likes.brand_id WHERE creator_id=?",(u["id"],))
        if not rows: st.info("Your matches and conversations will appear here.")
        for r in rows:
            with st.expander(f"{r['brand_name']} · {r['title']} · {'MATCHED' if r['creator_like'] and r['brand_like'] else 'PENDING'}"):
                if r["creator_like"] and r["brand_like"]: conversation(r,u)
                else: st.caption("Messaging unlocks after both sides express interest.")
    with t3: profile_form(u)

def brand_view(u):
    hero("BUSINESS DASHBOARD",f"Welcome, {u['name']}.","Discover local creators or publish a campaign to attract the right talent.")
    creators=q("SELECT * FROM users WHERE role='creator' ORDER BY followers DESC")
    camps=q("SELECT * FROM campaigns WHERE brand_id=? ORDER BY id DESC",(u["id"],))
    a,b,c=st.columns(3); a.metric("Creator profiles",len(creators)); b.metric("Your campaigns",len(camps)); c.metric("Platform fee","₹300 + 12%")
    t1,t2,t3,t4=st.tabs(["Discover creators","Create a campaign","Matches & messages","Business profile"])
    with t1:
        search=st.text_input("Search creators by name, niche or city")
        for cr in creators:
            hay=(cr["name"]+" "+cr["category"]+" "+cr["city"]+" "+cr["interests"]).lower()
            if search and search.lower() not in hay: continue
            with st.container(border=True):
                st.markdown(f"### {cr['name']}")
                st.markdown(f"<span class='cc-pill'>{cr['category']}</span><span class='cc-pill'>📍 {cr['city']}</span>",unsafe_allow_html=True)
                st.write(cr["bio"])
                a,b,c2=st.columns(3); a.write(f"**Followers**  \n{cr['followers']:,}"); b.write(f"**Indicative rate**  \n{rupees(cr['rate'])}"); c2.write(f"**Instagram**  \n{cr['instagram'] or '—'}")
                st.caption("Content interests: "+(cr["interests"] or "Not specified"))
                own=q("SELECT id,title FROM campaigns WHERE brand_id=? AND status='Open'",(u["id"],))
                if own:
                    selected=st.selectbox("Choose your campaign",[(x["id"],x["title"]) for x in own],format_func=lambda x:x[1],key=f"choose_{cr['id']}")
                    old=q("SELECT * FROM likes WHERE campaign_id=? AND creator_id=?",(selected[0],cr["id"]))
                    if old:
                        st.success("Mutual match — chat unlocked." if old[0]["creator_like"] and old[0]["brand_like"] else "Interest already sent.")
                    elif st.button("Express interest in creator",key=f"brand_like_{cr['id']}",type="primary"):
                        run("INSERT INTO likes(campaign_id,creator_id,brand_id,brand_like) VALUES(?,?,?,1)",(selected[0],cr["id"],u["id"])); st.rerun()
                else: st.info("Create an open campaign first to express interest in creators.")
    with t2:
        with st.form("campaign_form"):
            title=st.text_input("Campaign title",placeholder="e.g. New menu launch")
            category=st.text_input("Creator niche",placeholder="Food, lifestyle")
            city=st.text_input("Campaign location",u["city"])
            budget=st.number_input("Creator budget (₹)",min_value=0,step=500)
            deliverables=st.text_input("What are you looking for?",placeholder="1 Reel + 3 Stories")
            description=st.text_area("Campaign brief")
            publish=st.form_submit_button("Publish campaign",type="primary")
        if publish:
            if not title or not category or budget<=0 or not deliverables: st.error("Please complete the title, category, budget and deliverables.")
            else:
                run("INSERT INTO campaigns(brand_id,title,category,city,budget,deliverables,description) VALUES(?,?,?,?,?,?,?)",(u["id"],title,category,city,int(budget),deliverables,description)); st.success("Campaign published."); st.rerun()
        st.markdown("### Your campaigns")
        for cp in camps:
            with st.container(border=True):
                st.markdown(f"**{cp['title']}** · {rupees(cp['budget'])} · {cp['status']}")
                st.write(cp["deliverables"])
                if cp["status"]=="Open" and st.button("Close campaign",key=f"close_{cp['id']}"):
                    run("UPDATE campaigns SET status='Closed' WHERE id=?",(cp["id"],)); st.rerun()
    with t3:
        rows=q("SELECT likes.*,campaigns.title,users.name creator_name FROM likes JOIN campaigns ON campaigns.id=likes.campaign_id JOIN users ON users.id=likes.creator_id WHERE likes.brand_id=?",(u["id"],))
        if not rows: st.info("Your matches and conversations will appear here.")
        for r in rows:
            with st.expander(f"{r['creator_name']} · {r['title']} · {'MATCHED' if r['creator_like'] and r['brand_like'] else 'PENDING'}"):
                if r["creator_like"] and r["brand_like"]: conversation(r,u)
                else: st.caption("Messaging unlocks after both sides express interest.")
    with t4: profile_form(u)

def conversation(r,u):
    st.success("Mutual interest confirmed. You can now message each other.")
    msgs=q("SELECT messages.*,users.name FROM messages JOIN users ON users.id=messages.sender_id WHERE like_id=? ORDER BY messages.id",(r["id"],))
    for m in msgs:
        st.markdown(f"**{m['name']}** · <span class='cc-subtle'>{m['created'][:16]}</span><br>{m['message']}",unsafe_allow_html=True)
    with st.form(f"msgform_{r['id']}"):
        msg=st.text_input("Write a message")
        send=st.form_submit_button("Send message",type="primary")
    if send and msg.strip():
        # Basic guardrail; real moderation requires backend enforcement.
        if re.search(r'(\+?\d[\d\s-]{8,}\d)|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',msg):
            st.warning("For this demo, please keep phone numbers and email addresses out of first-contact messages.")
        else:
            run("INSERT INTO messages(like_id,sender_id,message,created) VALUES(?,?,?,?)",(r["id"],u["id"],msg.strip(),datetime.now().isoformat())); st.rerun()
    st.divider()
    st.markdown("**Collaboration terms**")
    deals=q("SELECT * FROM deals WHERE like_id=?",(r["id"],))
    if not deals:
        if st.button("Create agreement draft",key=f"deal_{r['id']}"):
            run("INSERT INTO deals(like_id,terms) VALUES(?,?)",(r["id"],"Deliverables, timelines, payment, revisions, content usage rights and cancellation terms to be agreed by both parties.")); st.rerun()
    else:
        d=deals[0]
        terms=st.text_area("Agreed deliverables, deadlines, fee and usage terms",d["terms"],key=f"terms_{r['id']}",height=120)
        if st.button("Save agreement terms",key=f"save_{r['id']}"):
            run("UPDATE deals SET terms=? WHERE id=?",(terms,d["id"])); st.rerun()
        a,b=st.columns(2); a.write("Creator: "+("Acknowledged" if d["creator_signed"] else "Pending")); b.write("Business: "+("Acknowledged" if d["brand_signed"] else "Pending"))
        col="creator_signed" if u["role"]=="creator" else "brand_signed"
        if not d[col] and st.button("I acknowledge these terms",key=f"sign_{r['id']}",type="primary"):
            run(f"UPDATE deals SET {col}=1 WHERE id=?",(d["id"],)); st.rerun()
        st.caption("This is a record of acknowledgement in the demo, not a legally verified electronic signature.")
        st.info("After agreeing terms, the parties coordinate and complete the work directly. Collab Corner does not supervise delivery or guarantee performance. Final platform terms and legal wording must be reviewed before launch.")

# ---------- Router ----------
if "page" not in st.session_state: st.session_state.page="home"
if "uid" not in st.session_state: st.session_state.uid=None
if st.session_state.uid and user(st.session_state.uid):
    u=user(st.session_state.uid)
    with st.sidebar:
        st.markdown("## Collab Corner")
        st.caption(f"{u['name']} · {u['role'].title()}")
        if st.button("Dashboard",use_container_width=True): go("dashboard")
        if st.button("Public homepage",use_container_width=True): st.session_state.uid=None; go("home")
        if st.button("Log out",use_container_width=True): st.session_state.uid=None; go("home")
    if st.session_state.page=="admin" and u["role"]=="admin":
        admin_page(u)
    elif st.session_state.page=="dashboard":
        creator_view(u) if u["role"]=="creator" else brand_view(u)
else:
    if st.session_state.page=="home": home()
    elif st.session_state.page=="creator_info": info_page("creator")
    elif st.session_state.page=="business_info": info_page("brand")
    elif st.session_state.page=="signup": signup()
    elif st.session_state.page=="login": login()
    elif st.session_state.page=="payment": payment_page()
    else: st.session_state.page="home"; home()
