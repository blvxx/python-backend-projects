# NovaSkill Telegram email collector — setup guide

The workbook and Google Apps Script receive email submissions on the `Задача 2` tab. Two Telegram transports are available:

- `python -m src.email_capture_bot` — aiogram using the HTTPS Telegram Bot API. Use this when Windows can reach `api.telegram.org:443`.
- `python -m src.email_capture_mtproto_bot` — Telethon using an MTProto proxy. Use this when Telegram Desktop works through an MTProto proxy but direct Bot API HTTPS access from Windows fails.

The MTProto entrypoint still uses the BotFather bot token. It additionally requires Telegram API credentials and the MTProxy server details. It does not require the user's personal Telegram account to run as the bot.

## 1. Prepare the workbook

1. Import `NovaSkill_tasks_1_2_Google_Sheets_template.xlsx` into Google Sheets (File → Import → Upload).
2. Keep the two sheets named exactly `Задача 1` and `Задача 2`.
3. Open Extensions → Apps Script from this spreadsheet. Use the script in [`integrations/google-sheets/Code.gs`](../integrations/google-sheets/Code.gs).
4. In Project Settings → Script Properties, set:
   - `SHEET_ID` — the spreadsheet ID from its URL (`/spreadsheets/d/<ID>/edit`).
   - `WEBHOOK_SECRET` — a random secret of at least 32 characters. Do not reuse a password.
5. Save, select `setup` and run it once. Grant the requested spreadsheet permission.
6. Deploy → New deployment → Web app. Execute as **Me**. Set access to **Anyone** if the task requires an unauthenticated webhook call. Deploy and copy the URL ending in `/exec`.

The Web App endpoint is publicly reachable, but write access is gated by the secret in the JSON body. Anyone with the secret can submit rows; keep it private and rotate it if exposed. Some managed Google Workspace accounts may restrict anonymous web-app access.

## 2. Configure Google Sheets and the bot

From `telegram-business-assistant/`, copy `.env.example` to `.env` if you have not already created it. Preserve any existing values and set:

```dotenv
BOT_TOKEN=your_token_from_BotFather
GOOGLE_APPS_SCRIPT_URL=https://script.google.com/macros/s/your_deployment_id/exec
GOOGLE_APPS_SCRIPT_SECRET=the_same_random_secret_from_script_properties
```

The script secret must be 32–256 ASCII characters. Never commit `.env`.

## 3. Use the MTProto transport (for a Telegram MTProto proxy)

### Get Telegram API credentials

1. Open [my.telegram.org](https://my.telegram.org/) and sign in with the phone number associated with your Telegram account.
2. Open **API development tools**.
3. Create an application if you do not already have one.
4. Copy its `api_id` and `api_hash` into your local `.env` as `TELEGRAM_API_ID` and `TELEGRAM_API_HASH`.

These are app credentials, not the BotFather token. Keep `api_hash` private.

### Copy the proxy details from Telegram Desktop

Open Telegram Desktop → Settings → Advanced → Connection type → the configured MTProto proxy. Copy its server/host, port and secret into the local `.env`:

```dotenv
TELEGRAM_API_ID=your_api_id
TELEGRAM_API_HASH=your_api_hash
MTPROXY_HOST=proxy_host_or_ip
MTPROXY_PORT=proxy_port
MTPROXY_SECRET=proxy_secret
```

Do not send the proxy secret, BotFather token, API hash or Google Apps Script secret in chat. Do not publish them in GitHub.

Install dependencies and start the MTProto version:

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m src.email_capture_mtproto_bot
```

The MTProto client session is stored under `data/novaskill-mtproxy-bot.session`. It contains authentication material and is excluded from Git. Keep the computer and local project folder protected.

## 4. Test the flow

1. Open the bot created with `@BotFather` and send `/start`.
2. Send a test address such as `qa-demo@example.com` as a standalone message.
3. Confirm that one row appears in `Задача 2`.
4. A retry of the same Telegram message is deduplicated by its chat/message key. A newly sent message has a new message ID and is a separate submission.
5. Run `pytest -q` inside the project directory.

The MTProto client receives Telegram messages via the configured proxy. The Google Apps Script write remains an HTTPS request from this computer, so access to Google Apps Script must also be available.

## Privacy and operational boundary

- A standalone email is personal data. A spreadsheet shared as “Anyone with the link” exposes the email column to anyone who obtains the link. Prefer restricted sharing and synthetic test addresses; use public sharing only if required by the assignment.
- Set a retention period and delete test data after evaluation. Do not store passwords, authentication codes or payment details.
- The Apps Script uses a script lock and a Telegram message key to prevent duplicate rows for the same update. Access to the spreadsheet itself remains controlled by its Google sharing settings.
- Both bot entrypoints are single-process polling clients for evaluation. This does not constitute a hosted production deployment.
