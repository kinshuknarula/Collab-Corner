# Collab Corner — Streamlit demo

A Streamlit prototype for the Collab Corner creator-brand marketplace.

## Run locally
1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Run:
   ```bash
   pip install -r requirements.txt
   streamlit run app.py
   ```

## Demo accounts
- Creator: `creator@demo.com` / `Creator123!`
- Creator: `creator2@demo.com` / `Creator123!`
- Brand: `brand@demo.com` / `Brand123!`
- Brand: `brand2@demo.com` / `Brand123!`
- Admin: `admin@collabcorner.demo` / `Admin123!`

## Features in this demo
- Creator and brand self-registration and login
- Creator profile editing and campaign discovery
- Brand creator discovery, campaign creation and invitations
- Mutual-interest matching
- Chat after a mutual match
- Basic collaboration terms and demo signing states
- Admin overview

## Important limitations before public launch
This version uses a local SQLite database. On Streamlit Community Cloud, local files are not a reliable shared production database and may reset or be isolated. It is not yet suitable for real users or sensitive data.
- Connect Supabase (or another hosted database) with authentication and row-level security for real multi-user accounts.
- Replace demo chat with persistent realtime messaging and moderation.
- Implement legally reviewed agreement templates and a valid e-signature provider if needed.
- Payment status is a demo field only. No payment is collected and no creator payout is processed. Confirm the 12% commission base, ₹300 fee treatment, GST/invoicing and compliant marketplace payouts with a qualified provider/adviser before enabling real payments.
- Never use the demo passwords in production. Configure secrets and access controls.

## GitHub / Streamlit
Upload `app.py`, `requirements.txt`, `README.md`, and the `assets` folder to the root of your GitHub repository. In Streamlit Community Cloud select:
- Repository: your `collab-corner` repository
- Branch: `main`
- Main file path: `app.py`
