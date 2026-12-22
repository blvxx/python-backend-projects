# NovaSkill Telegram email collector — setup guide

This standalone add-on reuses the existing \`telegram-business-assistant\` Python project, its aiogram 3.x dependency and its environment-based settings. It does not modify the main lead-capture bot. Start the task-specific collector with \`python -m src.email_capture_bot\`.

## Architecture

\`\`\`text
Telegram user
    │ sends one email address
    ▼
standalone aiogram email collector
    │ exact-address validation + HTTPS POST + shared secret + Telegram message key
    ▼
Google Apps Script Web App
    │ checks secret, validates email, locks append and deduplicates
    ▼
Google Sheets → sheet "Задача 2"
\`\`\`

The bot does not need Google OAuth credentials or a service-account key. The Apps Script is bound to the target spreadsheet and runs as its owner. The shared webhook secret is kept in environment variables / Script Properties, not in source control or the URL.

## 1. Prepare the workbook

1. Import \`NovaSkill_tasks_1_2_Google_Sheets_template.xlsx\` into Google Sheets (File → Import → Upload).
2. Keep the two sheets named exactly \`Задача 1\` and \`Задача 2\`. The second sheet contains the expected header row.
3. Open Extensions → Apps Script from this spreadsheet. Replace the editor contents with [\`integrations/google-sheets/Code.gs\`](../integrations/google-sheets/Code.gs).
4. In Project Settings → Script Properties, add:
   - \`SHEET_ID\` — the spreadsheet ID from its URL (\`/spreadsheets/d/<ID>/edit\`).
   - \`WEBHOOK_SECRET\` — a random secret of at least 32 characters. Do not reuse a password.
5. Save, select \`setup\` in the function list and run it once. Grant the requested spreadsheet permission. It creates/formats \`Задача 2\` if needed.
6. Deploy → New deployment → Web app. Execute as **Me**. Set access to **Anyone** so Telegram's server can call the endpoint. Deploy and copy the URL ending in \`/exec\`.

The Web App endpoint is publicly reachable, but write access is gated by the secret in the JSON body. Anyone with the secret can submit rows; keep it private and rotate it if exposed. Some managed Google Workspace accounts may restrict anonymous web-app access; in that case, an administrator must enable the appropriate deployment policy.

## 2. Configure and run the bot

From \`telegram-business-assistant/\`, copy \`.env.example\` to \`.env\`. Set:

\`\`\`dotenv
BOT_TOKEN=your_token_from_BotFather
GOOGLE_APPS_SCRIPT_URL=https://script.google.com/macros/s/your_deployment_id/exec
GOOGLE_APPS_SCRIPT_SECRET=the_same_random_secret_from_script_properties
\`\`\`

The script secret must be 32–256 ASCII characters. Install and start the existing project's dependencies:

\`\`\`powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements-dev.txt
python -m src.email_capture_bot
\`\`\`

Create the bot with \`@BotFather\` and set a username such as \`iloyou123\` only if BotFather confirms it is available. The \`@iloyou###\` name in the assignment is a naming pattern, not a username we can reserve in advance. Never commit \`.env\`.

This task-specific entrypoint is a lightweight single-process polling bot. It does not enable the main app's PostgreSQL/Redis multi-instance architecture, and it is not publicly hosted by this repository.

## 3. Test the flow

1. Open the bot and send \`/start\`.
2. Send a test address such as \`qa-demo@example.com\` as a standalone message.
3. Confirm that one row appears in \`Задача 2\`.
4. A retry of the same Telegram message is deduplicated by its chat/message key. A newly sent message has a new message ID and is a separate submission.
5. Run \`pytest -q\` inside the \`telegram-business-assistant/\` directory. The Google Apps Script itself requires a deployed spreadsheet for a live integration test.

## Privacy and operational boundary

- A standalone email is personal data. A spreadsheet shared as “Anyone with the link” exposes the email column to anyone who obtains the link. Prefer restricted sharing and synthetic test addresses; use public sharing only if required by the assignment and with test data.
- Set a retention period and delete test data after evaluation. Do not store passwords, authentication codes or payment details.
- The Apps Script uses a script lock and a Telegram message key to prevent duplicate rows for the same update. The endpoint is HTTPS; access to the spreadsheet itself remains controlled by its Google sharing settings.
- No live bot username, token, Apps Script deployment or public bot host is included in this repository. Those require the account owner's actions and credentials.
