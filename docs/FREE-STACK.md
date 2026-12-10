# Free / BYOK setup for the remaining gaps

Everything here uses free tiers, a local Docker service, or credentials you supply. No paid plan is required.

## 1. GitHub App + check runs (free)

1. GitHub → Settings → Developer settings → **GitHub Apps** → New GitHub App.
2. Homepage: your deployment URL. Webhook: `https://<domain>/api/v1/webhooks/pr` (optional for comments).
3. Permissions: **Checks: Read & write**, **Pull requests: Read & write**, **Contents: Read-only**.
4. Create the app, generate a **private key** (`.pem`), note the **App ID**.
5. Install the app on the repository(s) you want audited.
6. Add to `.env` (newlines in the PEM can be literal `\n`):

```ini
GITHUB_APP_ID=123456
GITHUB_APP_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----\n...\n-----END RSA PRIVATE KEY-----"
GITHUB_WEBHOOK_SECRET=...
PUBLIC_BASE_URL=https://<domain>
```

7. Send PR audits with `repo` and `head_sha` (the included webhook payload accepts `head_sha`). On completion Zentriq exchanges the App JWT for an installation token and posts a **check run** (success/failure) alongside the PR comment.

No GitHub App? The existing `GITHUB_TOKEN` comment path still works.

## 2. Stripe test-mode checkout (free)

1. Stripe dashboard → **Test mode** → Developers → API keys → copy `sk_test_...`.
2. Create three one-time prices (Starter/Pro/Agency) and copy their `price_...` ids.
3. Add:

```ini
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PRICE_STARTER=price_...
STRIPE_PRICE_PRO=price_...
STRIPE_PRICE_AGENCY=price_...
STRIPE_WEBHOOK_SECRET=whsec_...
PUBLIC_BASE_URL=https://<domain>
```

4. Local webhook forwarding:

```bash
stripe listen --forward-to localhost:8000/api/v1/webhooks/billing/stripe
```

5. Billing tab → Upgrade → Stripe Checkout (test card `4242 4242 4242 4242`). The webhook updates plan + quota. The UI shows **Stripe test mode**.

## 3. Razorpay test-mode checkout (free)

1. Razorpay dashboard → **Test mode** → API keys → `rzp_test_...` + secret.
2. Add:

```ini
RAZORPAY_KEY_ID=rzp_test_...
RAZORPAY_KEY_SECRET=...
RAZORPAY_WEBHOOK_SECRET=...
```

3. Webhook URL: `https://<domain>/api/v1/webhooks/billing/razorpay` (events `payment.captured`, `order.paid`).
4. Billing → Upgrade opens Razorpay Checkout in test mode; the webhook applies the plan.

Stripe takes precedence if both are configured.

## 4. Verified domains (free, no provider)

Settings → Authentication → add `company.com` → publish the shown TXT record:

```
company.com  TXT  "zentriq-verify=<token>"
```

Click **verify**. Verification uses DNS over the system resolver (`dnspython`), no external API.

## 5. Local email inbox with Mailpit (free, self-hosted)

Add to `docker-compose.yml`:

```yaml
  mailpit:
    image: axllent/mailpit
    ports:
      - "8025:8025"   # web UI
      - "1025:1025"   # SMTP
```

Point your app/test mailer at `mailpit:1025`, open `http://localhost:8025`, or poll
`http://mailpit:8025/api/v2/messages` to extract OTPs and magic links.

## 6. Voice audio without telephony (free)

```bash
uv pip install edge-tts faster-whisper
```

- TTS: `edge-tts --text "reset my password" --write-media utterance.mp3`
- STT: Faster-Whisper (local CPU) or Groq/Deepgram free credits.
- Send the audio to your voice endpoint, transcribe the reply, then assert intent/keywords. Telephony itself still needs Twilio (free trial) or similar.

## 7. Native apps without a device farm (free/BYOK)

- Add an **Appium remote URL + credentials** panel and an Appium WebDriver adapter.
- Locally: Android SDK command-line tools + `adb` + Appium server; launch an emulator, install the APK, dump `uiautomator` XML, drive taps.
- iOS needs macOS/Xcode or a BrowserStack/Sauce free trial key.

## 8. SSO with a free IdP (free)

Run Keycloak locally:

```bash
docker run -p 8080:8080 -e KEYCLOAK_ADMIN=admin -e KEYCLOAK_ADMIN_PASSWORD=admin quay.io/keycloak/keycloak:latest start-dev
```

Create a realm/client, then configure OIDC (`authlib`) with client id/secret + issuer URL. Domain verification (section 4) is the prerequisite for enterprise routing.

## What is already wired

- GitHub App JWT + installation token + check runs (`src/zentriq/github_app.py`)
- Stripe Checkout + Razorpay Orders + signed webhooks (`src/zentriq/billing.py`)
- DNS TXT domain verification
- BYOK env configuration and plan/quota updates
