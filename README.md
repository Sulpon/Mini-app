# XAU/USD backtest – Telegram Mini App

A results dashboard that opens inside Telegram. It reads every trade from the
XAU/USD backtest database in Notion and updates itself every hour.

Files:
- `index.html` – the Mini App: dashboard, calendar, trade log, reports
- `data.json` – the trades (rewritten by the sync)
- `sync_notion.py` – pulls the trades from Notion
- `.github/workflows/sync.yml` – runs the sync every hour on GitHub

## Setup (about 15 minutes)

### 1. Give Notion an API key
1. Go to https://www.notion.so/profile/integrations, then **New integration**.
   Pick type **Internal** and your workspace. Copy the **secret**.
2. In Notion, open the XAU/USD database page. Click **•••** → **Connections**
   → add your integration. The integration only sees pages you share with it.

### 2. Host it on GitHub Pages (free HTTPS link)
1. Create a new GitHub repository and upload all these files, keeping the
   `.github/workflows` folder.
2. **Settings → Secrets and variables → Actions → New repository secret**:
   name `NOTION_TOKEN`, value the Notion secret.
3. **Settings → Pages**: Source = *Deploy from a branch*, branch `main`, folder `/ (root)`.
   You get a link like `https://<your-name>.github.io/<repo>/`.
4. **Actions** tab → *Sync trades from Notion* → **Run workflow** for a first sync.

GitHub Pages sites are public. Anyone who has the link can see your trades.

### 3. Connect it to a Telegram bot
1. In Telegram, message **@BotFather** → `/newbot` and follow the steps.
2. `/mybots` → your bot → **Bot Settings** → **Configure Mini App** →
   **Enable Mini App** → paste your GitHub Pages link.
   (Or **Menu Button** → set the same link to add a button in the chat.)
3. Open your bot and tap the button. The dashboard opens inside Telegram.

## Notes
- If you rename a column in Notion, rename it in `sync_notion.py` too
  (`val(p, "Column name")`).
- To track another database, set a repository variable `NOTION_DATABASE_ID`.
- Win/loss logic: a trade wins at the chosen target (1R/2R/3R/5R) if Max RR
  reached it, otherwise it counts as -1R. Rows without a time or Max RR are skipped.
- `early_entry.json` holds the "At FVG formation" estimates per trade number.
  New trades have none and count as recorded.
- Review and daily notes are stored on the device that wrote them.
