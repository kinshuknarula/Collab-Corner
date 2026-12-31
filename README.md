# Collab Corner — application and payment-verification prototype

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Demo admin
`admin@collabcorner.demo` / `Admin123!`

Existing demo creator/business accounts remain available:
- `creator@demo.com` / `Creator123!`
- `creator2@demo.com` / `Creator123!`
- `creator3@demo.com` / `Creator123!`
- `brand@demo.com` / `Brand123!`
- `brand2@demo.com` / `Brand123!`
- `brand3@demo.com` / `Brand123!`

## Registration flow
Applicants submit profile details without choosing a password. They are asked to pay ₹300 and submit a payment reference. The admin reviews the reference and approves the application. On approval, the app creates the account and generates a temporary password.

Both creators and businesses pay ₹300 joining/matching fee. Businesses additionally pay 12% platform commission on each agreed collaboration deal.

## Required Streamlit secrets
```toml
[email]
smtp_host = "smtp.your-email-provider.com"
smtp_port = 587
sender = "your-created-sender@example.com"
password = "YOUR_SMTP_APP_PASSWORD"

[payments]
payment_url = "YOUR_OFFICIAL_PAYMENT_LINK"
```
Use an email provider's SMTP/app password, not your normal mailbox password. Never commit secrets to GitHub. The payment URL must be your own verified payment link. The app does not independently verify bank/UPI payments: the admin checks the payment reference and approves it.

## Important
This is still a prototype using local SQLite storage. For real public signups, hosted database/authentication, durable admin access, payment gateway webhooks, secure password reset, audit logs, email delivery and appropriate legal terms are required. Streamlit Community Cloud local files are not a reliable shared production database. The admin approval screen and emails are workflow scaffolding, not a production-grade payment verification system.
