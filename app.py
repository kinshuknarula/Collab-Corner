import streamlit as st
import sqlite3, hashlib, secrets, json
from pathlib import Path
from datetime import datetime, date, timedelta

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "collab_corner_demo.db"
LOGO = APP_DIR / "assets" / "collab-corner-logo.webp"

st.set_page_config(page_title="Collab Corner", page_icon="🤝", layout="wide", initial_sidebar_state="expanded")

TEAL = "#073C3B"
MINT = "#65E6C0"

st.markdown(f"""
<style>
:root {{ --cc-teal:{TEAL}; --cc-mint:{MINT}; }}
.stApp {{ background: #f5f8f7; }}
[data-testid="stSidebar"] {{ background: #073C3B; }}
[data-testid="stSidebar"] * {{ color: #ffffff !important; }}
.cc-hero {{ background:linear-gradient(125deg,#073C3B,#0b5751); color:white; padding:2rem 2.2rem; border-radius:20px; margin-bottom:1.2rem; }}
.cc-hero h1 {{ color:white; font-size:2.4rem; margin:0; }}
.cc-hero p {{ color:#d8fff2; font-size:1.05rem; margin:.4rem 0 0; }}
.cc-card {{ background:white; border:1px solid #e1ece8; border-radius:16px; padding:1.1rem; margin:.35rem 0 .8rem; }}
.cc-tag {{ display:inline-block; background:#e4fbf3; color:#075348; border-radius:20px; padding:4px 10px; font-size:.8rem; margin:2px; }}
.cc-muted {{ color:#627571; font-size:.9rem; }}
h1,h2,h3 {{ color:#073C3B; }}
.stButton>button[kind="primary"] {{ background:#073C3B; border-color:#073C3B; }}
div[data-testid="stMetric"] {{ background:white; border:1px solid #e1ece8; padding:12px; border-radius:12px; }}
</style>
""", unsafe_allow_html=True)

def db():
    c=sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory=sqlite3.Row
    return c

def pw_hash(pw, salt=None):
    salt=salt or secrets.token_hex(16)
    return salt+"$"+hashlib.pbkdf2_hmac("sha256",pw.encode(),salt.encode(),120000).hex()

def verify(pw, stored):
    try:
        salt, h=stored.split("$",1)
        return hashlib.pbkdf2_hmac("sha256",pw.encode(),salt.encode(),120000).hex()==h
    except: return False

def init_db():
    c=db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,email TEXT UNIQUE NOT NULL,password TEXT NOT NULL,role TEXT NOT NULL,name TEXT NOT NULL,city TEXT DEFAULT 'Mumbai',bio TEXT DEFAULT '',category TEXT DEFAULT '',instagram TEXT DEFAULT '',followers INTEGER DEFAULT 0,rate INTEGER DEFAULT 0,created TEXT);
    CREATE TABLE IF NOT EXISTS campaigns(id INTEGER PRIMARY KEY AUTOINCREMENT,brand_id INTEGER,title TEXT,category TEXT,city TEXT,budget INTEGER,deliverables TEXT,description TEXT,status TEXT DEFAULT 'Open',created TEXT);
    CREATE TABLE IF NOT EXISTS interests(id INTEGER PRIMARY KEY AUTOINCREMENT,campaign_id INTEGER,creator_id INTEGER,brand_id INTEGER,creator_likes INTEGER DEFAULT 0,brand_likes INTEGER DEFAULT 0,matched INTEGER DEFAULT 0,UNIQUE(campaign_id,creator_id));
    CREATE TABLE IF NOT EXISTS chats(id INTEGER PRIMARY KEY AUTOINCREMENT,interest_id INTEGER,sender_id INTEGER,message TEXT,created TEXT);
    CREATE TABLE IF NOT EXISTS agreements(id INTEGER PRIMARY KEY AUTOINCREMENT,interest_id INTEGER,creator_terms TEXT,brand_terms TEXT,creator_signed INTEGER DEFAULT 0,brand_signed INTEGER DEFAULT 0,payment_status TEXT DEFAULT 'Pending',created TEXT);
    """)
    # Demo users, password is intentionally documented as demo-only.
    demos=[
      ("creator@demo.com","Creator123!","creator","Aarav Mehta","Mumbai","Lifestyle and food creator sharing local discoveries.","Lifestyle, Food","@aaravcreates",8500,500),
      ("creator2@demo.com","Creator123!","creator","Riya Kapoor","Mumbai","Beauty, fashion and everyday lifestyle content.","Beauty, Fashion","@riyastyle",14200,800),
      ("brand@demo.com","Brand123!","brand","Harbour Coffee","Mumbai","Independent neighbourhood café looking to reach local customers.","Cafe","@harbourcoffee",0,0),
      ("brand2@demo.com","Brand123!","brand","Glow Studio","Mumbai","Beauty studio offering professional skin and hair services.","Beauty","@glowstudio",0,0),
      ("admin@collabcorner.demo","Admin123!","admin","Collab Corner Admin","Mumbai","Demo administrator.","","",0,0)]
    for e,p,r,n,city,bio,cat,ig,fol,rate in demos:
      c.execute("INSERT OR IGNORE INTO users(email,password,role,name,city,bio,category,instagram,followers,rate,created) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(e,pw_hash(p),r,n,city,bio,cat,ig,fol,rate,datetime.now().isoformat()))
    c.commit()
    brand=c.execute("SELECT id FROM users WHERE email='brand@demo.com'").fetchone()["id"]
    brand2=c.execute("SELECT id FROM users WHERE email='brand2@demo.com'").fetchone()["id"]
    if c.execute("SELECT COUNT(*) n FROM campaigns").fetchone()["n"]==0:
      c.execute("INSERT INTO campaigns(brand_id,title,category,city,budget,deliverables,description,created) VALUES(?,?,?,?,?,?,?,?)",(brand,"Weekend Coffee Discovery","Food, Lifestyle","Mumbai",5000,"1 Reel + 3 Stories","Visit our café, feature a signature drink and share your experience.",datetime.now().isoformat()))
      c.execute("INSERT INTO campaigns(brand_id,title,category,city,budget,deliverables,description,created) VALUES(?,?,?,?,?,?,?,?)",(brand2,"Glow Studio Experience","Beauty","Mumbai",7000,"1 Reel + 2 Stories","Showcase a selected studio service and your honest experience.",datetime.now().isoformat()))
    c.commit(); c.close()

init_db()

def query(sql,args=()):
    c=db(); rows=c.execute(sql,args).fetchall(); c.close(); return rows
def execute(sql,args=()):
    c=db(); cur=c.execute(sql,args); c.commit(); out=cur.lastrowid; c.close(); return out
def user_by_id(uid):
    rows=query("SELECT * FROM users WHERE id=?",(uid,))
    return rows[0] if rows else None
def money(v): return f"₹{int(v):,}"

def header(title,sub=""):
    st.markdown(f'<div class="cc-hero"><h1>{title}</h1><p>{sub}</p></div>',unsafe_allow_html=True)

def login_screen():
    header("Collab Corner","Discover. Connect. Collaborate.")
    left,right=st.columns([1.15,1])
    with left:
      st.subheader("Where local creators meet local businesses")
      st.write("A community and marketplace designed to make relevant local collaborations easier.")
      st.markdown("**For creators**")
      st.write("Discover campaigns, connect with local brands and grow your portfolio.")
      st.markdown("**For businesses**")
      st.write("Find creators who fit your audience, location and campaign goals.")
      if LOGO.exists(): st.image(str(LOGO),width=170)
    with right:
      st.markdown('<div class="cc-card">',unsafe_allow_html=True)
      st.subheader("Log in")
      with st.form("login"):
        email=st.text_input("Email",key="login_email")
        password=st.text_input("Password",type="password",key="login_pw")
        go=st.form_submit_button("Log in",type="primary",use_container_width=True)
      if go:
        rows=query("SELECT * FROM users WHERE lower(email)=lower(?)",(email.strip(),))
        if rows and verify(password,rows[0]["password"]):
          st.session_state.user_id=rows[0]["id"]; st.rerun()
        else: st.error("Email or password is incorrect.")
      st.divider()
      st.subheader("Create your account")
      role=st.radio("I am joining as",["Creator","Brand"],horizontal=True)
      with st.form("signup"):
        name=st.text_input("Your name" if role=="Creator" else "Business name")
        email2=st.text_input("Email address")
        pw2=st.text_input("Create password",type="password")
        city=st.text_input("City",value="Mumbai")
        category=st.text_input("Content niche" if role=="Creator" else "Business category")
        bio=st.text_area("Short introduction")
        instagram=st.text_input("Instagram handle (optional)")
        followers=st.number_input("Follower count",min_value=0,step=500) if role=="Creator" else 0
        rate=st.number_input("Typical collaboration rate (₹)",min_value=0,step=500) if role=="Creator" else 0
        submit=st.form_submit_button("Create account",type="primary",use_container_width=True)
      if submit:
        if not all([name.strip(),email2.strip(),pw2]) or len(pw2)<8:
          st.error("Enter your name, email and a password of at least 8 characters.")
        elif query("SELECT id FROM users WHERE lower(email)=lower(?)",(email2.strip(),)):
          st.error("An account with this email already exists.")
        else:
          uid=execute("INSERT INTO users(email,password,role,name,city,bio,category,instagram,followers,rate,created) VALUES(?,?,?,?,?,?,?,?,?,?,?)",(email2.strip(),pw_hash(pw2),"creator" if role=="Creator" else "brand",name.strip(),city.strip(),bio.strip(),category.strip(),instagram.strip(),int(followers),int(rate),datetime.now().isoformat()))
          st.session_state.user_id=uid; st.success("Account created."); st.rerun()
      st.markdown('</div>',unsafe_allow_html=True)
    with st.expander("Demo login details"):
      st.code("Creator: creator@demo.com / Creator123!\nCreator: creator2@demo.com / Creator123!\nBrand: brand@demo.com / Brand123!\nBrand: brand2@demo.com / Brand123!\nAdmin: admin@collabcorner.demo / Admin123!")
      st.caption("Demo accounts are for testing only. Change passwords before any real deployment.")

def creator_dashboard(u):
    header(f"Welcome, {u['name']} 👋","Your creator space")
    a,b,c=st.columns(3)
    a.metric("Your followers",f"{u['followers']:,}")
    b.metric("Your rate",money(u["rate"]))
    b.caption("Indicative rate")
    mymatches=query("SELECT COUNT(*) n FROM interests WHERE creator_id=? AND matched=1",(u["id"],))[0]["n"]
    c.metric("Matches",mymatches)
    tabs=st.tabs(["Discover campaigns","My collaborations","My profile"])
    with tabs[0]:
      st.subheader("Campaigns for you")
      campaigns=query("""SELECT campaigns.*,users.name brand_name,users.category brand_category FROM campaigns JOIN users ON users.id=campaigns.brand_id WHERE campaigns.status='Open' ORDER BY campaigns.id DESC""")
      for camp in campaigns:
        with st.container(border=True):
          st.markdown(f"### {camp['title']}")
          st.markdown(f"<span class='cc-tag'>{camp['category']}</span> <span class='cc-tag'>📍 {camp['city']}</span>",unsafe_allow_html=True)
          st.write(f"**Brand:** {camp['brand_name']}  ·  **Budget:** {money(camp['budget'])}")
          st.write(f"**Deliverables:** {camp['deliverables']}")
          st.write(camp["description"])
          existing=query("SELECT * FROM interests WHERE campaign_id=? AND creator_id=?",(camp["id"],u["id"]))
          if existing:
            st.info("You have expressed interest in this campaign." if not existing[0]["matched"] else "You're matched with this brand! Open My collaborations.")
          elif st.button("I'm interested",key=f"like_{camp['id']}",type="primary"):
            prior=query("SELECT id,brand_likes FROM interests WHERE campaign_id=? AND creator_id=?",(camp["id"],u["id"]))
            if prior:
              execute("UPDATE interests SET creator_likes=1,matched=CASE WHEN brand_likes=1 THEN 1 ELSE 0 END WHERE id=?",(prior[0]["id"],))
            else:
              execute("INSERT INTO interests(campaign_id,creator_id,brand_id,creator_likes) VALUES(?,?,?,1)",(camp["id"],u["id"],camp["brand_id"]))
            st.success("Interest sent. If the brand has also invited you, your match and chat will unlock.")
            st.rerun()
    with tabs[1]:
      st.subheader("Your matches and chats")
      rows=query("""SELECT interests.*,campaigns.title,campaigns.budget,users.name brand_name FROM interests JOIN campaigns ON campaigns.id=interests.campaign_id JOIN users ON users.id=interests.brand_id WHERE creator_id=? ORDER BY interests.id DESC""",(u["id"],))
      if not rows: st.info("Your collaborations will appear here when you express interest in a campaign.")
      for r in rows:
        with st.expander(f"{r['title']} · {r['brand_name']} · {'Matched' if r['matched'] else 'Waiting for brand'}"):
          if r["matched"]: chat_and_agreement(r,u)
          else: st.caption("Your interest has been sent. Chat opens when the brand also likes your profile.")
    with tabs[2]: profile_editor(u)

def brand_dashboard(u):
    header(f"Welcome, {u['name']} 👋","Your business space")
    campaigns=query("SELECT * FROM campaigns WHERE brand_id=? ORDER BY id DESC",(u["id"],))
    matches=query("SELECT COUNT(*) n FROM interests WHERE brand_id=? AND matched=1",(u["id"],))[0]["n"]
    a,b,c=st.columns(3); a.metric("Campaigns",len(campaigns)); b.metric("Matches",matches); c.metric("Creator fee","₹300 + 12%")
    tabs=st.tabs(["Creator discovery","My campaigns","My collaborations","Business profile"])
    with tabs[0]:
      st.subheader("Discover creators")
      creators=query("SELECT * FROM users WHERE role='creator' ORDER BY name")
      search=st.text_input("Search by creator, niche or city",key="creator_search").lower()
      for cr in creators:
        if search and search not in " ".join([cr["name"],cr["category"],cr["city"],cr["bio"]]).lower(): continue
        with st.container(border=True):
          st.markdown(f"### {cr['name']}")
          st.markdown(f"<span class='cc-tag'>{cr['category'] or 'Creator'}</span> <span class='cc-tag'>📍 {cr['city']}</span>",unsafe_allow_html=True)
          st.write(cr["bio"])
          st.write(f"**Followers:** {cr['followers']:,}  ·  **Indicative rate:** {money(cr['rate'])}")
          st.caption(f"Instagram: {cr['instagram'] or 'Not provided'}")
          camps=query("SELECT * FROM campaigns WHERE brand_id=? AND status='Open'",(u["id"],))
          if camps:
            selected=st.selectbox("Select your campaign",[(x["id"],x["title"]) for x in camps],format_func=lambda x:x[1],key=f"sel_{cr['id']}")
            old=query("SELECT * FROM interests WHERE campaign_id=? AND creator_id=?",(selected[0],cr["id"]))
            if old:
              st.info("You've already expressed interest." if not old[0]["matched"] else "You are matched.")
            elif st.button("Invite creator",key=f"invite_{cr['id']}",type="primary"):
              prior=query("SELECT id,creator_likes FROM interests WHERE campaign_id=? AND creator_id=?",(selected[0],cr["id"]))
              if prior:
                execute("UPDATE interests SET brand_likes=1,matched=CASE WHEN creator_likes=1 THEN 1 ELSE 0 END WHERE id=?",(prior[0]["id"],))
              else:
                execute("INSERT INTO interests(campaign_id,creator_id,brand_id,brand_likes) VALUES(?,?,?,1)",(selected[0],cr["id"],u["id"]))
              st.success("Invite sent. If the creator has also expressed interest, your match and chat will unlock.")
              st.rerun()
          else: st.warning("Create an open campaign first to invite creators.")
    with tabs[1]:
      st.subheader("Create a campaign")
      with st.form("new_campaign"):
        title=st.text_input("Campaign title")
        cat=st.text_input("Creator niche / category")
        city=st.text_input("Location",value=u["city"])
        budget=st.number_input("Creator budget (₹)",min_value=0,step=500)
        deliverables=st.text_input("Deliverables",placeholder="1 Reel + 3 Stories")
        desc=st.text_area("Campaign brief")
        create=st.form_submit_button("Publish campaign",type="primary")
      if create:
        if not title or not cat or budget<=0 or not deliverables:
          st.error("Please complete the title, category, budget and deliverables.")
        else:
          execute("INSERT INTO campaigns(brand_id,title,category,city,budget,deliverables,description,created) VALUES(?,?,?,?,?,?,?,?)",(u["id"],title,cat,city,int(budget),deliverables,desc,datetime.now().isoformat()))
          st.success("Campaign published."); st.rerun()
      st.divider()
      for cp in campaigns:
        with st.container(border=True):
          st.markdown(f"**{cp['title']}** · {money(cp['budget'])} · {cp['status']}")
          st.write(cp["deliverables"])
          if cp["status"]=="Open" and st.button("Close campaign",key=f"close_{cp['id']}"):
            execute("UPDATE campaigns SET status='Closed' WHERE id=?",(cp["id"],)); st.rerun()
    with tabs[2]:
      st.subheader("Your collaborations")
      rows=query("""SELECT interests.*,campaigns.title,campaigns.budget,users.name creator_name FROM interests JOIN campaigns ON campaigns.id=interests.campaign_id JOIN users ON users.id=interests.creator_id WHERE interests.brand_id=? ORDER BY interests.id DESC""",(u["id"],))
      if not rows: st.info("Invites and matches will appear here.")
      for r in rows:
        with st.expander(f"{r['creator_name']} · {r['title']} · {'Matched' if r['matched'] else 'Awaiting creator'}"):
          if r["matched"]: chat_and_agreement(r,u)
          else: st.caption("The creator must also express interest before chat opens.")
    with tabs[3]: profile_editor(u)

def profile_editor(u):
    st.subheader("Your profile")
    with st.form("profile"):
      name=st.text_input("Name / business",u["name"])
      city=st.text_input("City",u["city"])
      category=st.text_input("Niche / category",u["category"])
      bio=st.text_area("About",u["bio"])
      instagram=st.text_input("Instagram handle",u["instagram"])
      followers=st.number_input("Followers",min_value=0,value=int(u["followers"])) if u["role"]=="creator" else int(u["followers"])
      rate=st.number_input("Typical rate (₹)",min_value=0,value=int(u["rate"]),step=500) if u["role"]=="creator" else int(u["rate"])
      save=st.form_submit_button("Save profile",type="primary")
    if save:
      execute("UPDATE users SET name=?,city=?,category=?,bio=?,instagram=?,followers=?,rate=? WHERE id=?",(name,city,category,bio,instagram,int(followers),int(rate),u["id"]))
      st.success("Profile updated."); st.rerun()

def chat_and_agreement(r,u):
    iid=r["id"]
    st.success("Mutual interest confirmed — chat is unlocked.")
    msgs=query("SELECT chats.*,users.name FROM chats JOIN users ON users.id=chats.sender_id WHERE interest_id=? ORDER BY chats.id",(iid,))
    for m in msgs:
      st.markdown(f"**{m['name']}** · <span class='cc-muted'>{m['created'][:16]}</span><br>{m['message']}",unsafe_allow_html=True)
    with st.form(f"chat_{iid}"):
      msg=st.text_input("Send a message",key=f"msg_{iid}")
      send=st.form_submit_button("Send message")
    if send and msg.strip():
      execute("INSERT INTO chats(interest_id,sender_id,message,created) VALUES(?,?,?,?)",(iid,u["id"],msg.strip(),datetime.now().isoformat()))
      st.rerun()
    ag=query("SELECT * FROM agreements WHERE interest_id=?",(iid,))
    if not ag:
      if st.button("Start collaboration agreement",key=f"start_ag_{iid}"):
        execute("INSERT INTO agreements(interest_id,creator_terms,brand_terms,created) VALUES(?,?,?,?)",(iid,"","",datetime.now().isoformat())); st.rerun()
    else:
      a=ag[0]
      st.divider(); st.markdown("**Collaboration agreement**")
      st.caption("Both parties should agree on deliverables, dates, fees, revisions, content usage rights and cancellation terms.")
      terms=st.text_area("Agreed terms",value=a["creator_terms"] or a["brand_terms"],key=f"terms_{iid}",height=100)
      if st.button("Save terms",key=f"save_terms_{iid}"):
        execute("UPDATE agreements SET creator_terms=?,brand_terms=? WHERE interest_id=?",(terms,terms,iid)); st.rerun()
      st.write(f"Creator signature: {'Signed' if a['creator_signed'] else 'Pending'}")
      st.write(f"Brand signature: {'Signed' if a['brand_signed'] else 'Pending'}")
      role=u["role"]
      signed=a["creator_signed"] if role=="creator" else a["brand_signed"]
      if not signed and st.button("I agree and sign (demo)",key=f"sign_{iid}"):
        col="creator_signed" if role=="creator" else "brand_signed"
        execute(f"UPDATE agreements SET {col}=1 WHERE interest_id=?",(iid,)); st.rerun()
      st.info("Payment status: "+a["payment_status"])
      st.caption("Demo only: this records agreement and payment status; it does not create a legally verified e-signature or move money.")

def admin_dashboard(u):
    header("Admin dashboard","Collab Corner operations")
    users=query("SELECT * FROM users ORDER BY id")
    campaigns=query("SELECT campaigns.*,users.name brand FROM campaigns JOIN users ON users.id=campaigns.brand_id ORDER BY campaigns.id DESC")
    interests=query("SELECT * FROM interests ORDER BY id DESC")
    a,b,c=st.columns(3); a.metric("Users",len(users)); b.metric("Campaigns",len(campaigns)); c.metric("Matches",sum(x["matched"] for x in interests))
    st.subheader("Users")
    st.dataframe([{"Name":x["name"],"Email":x["email"],"Role":x["role"],"City":x["city"],"Niche":x["category"]} for x in users],use_container_width=True)
    st.subheader("Campaigns")
    st.dataframe([{"Campaign":x["title"],"Brand":x["brand"],"Budget":money(x["budget"]),"Status":x["status"]} for x in campaigns],use_container_width=True)
    st.subheader("Interests and matches")
    st.dataframe([{"Campaign ID":x["campaign_id"],"Creator ID":x["creator_id"],"Brand ID":x["brand_id"],"Creator interested":bool(x["creator_likes"]),"Brand interested":bool(x["brand_likes"]),"Matched":bool(x["matched"])} for x in interests],use_container_width=True)
    st.warning("Admin view is a demo control panel. Add production-grade roles and database security before launch.")

if "user_id" not in st.session_state: st.session_state.user_id=None
u=user_by_id(st.session_state.user_id) if st.session_state.user_id else None
if not u:
    login_screen()
else:
    with st.sidebar:
      if LOGO.exists(): st.image(str(LOGO),width=145)
      st.markdown("### Collab Corner")
      st.caption(f"{u['name']} · {u['role'].title()}")
      st.divider()
      if st.button("Log out",use_container_width=True):
        st.session_state.user_id=None; st.rerun()
      st.markdown("---")
      st.caption("Demo build · Local SQLite storage")
    if u["role"]=="creator": creator_dashboard(u)
    elif u["role"]=="brand": brand_dashboard(u)
    else: admin_dashboard(u)
    st.divider()
    st.caption("Collab Corner · Discover. Connect. Collaborate. | Demo build — not yet production-ready.")
