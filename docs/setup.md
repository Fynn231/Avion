# Setup guide

Plan on about 30 minutes. You need a Mac or Linux computer, an AI account Hermes supports, and a folder of Markdown notes (an Obsidian vault works).

## 1. Install Hermes

Follow the [official Hermes instructions](https://github.com/NousResearch/hermes-agent#quick-install), then run `hermes` and make sure it answers you.

## 2. Download Avion and add its skills

```bash
git clone https://github.com/Fynn231/Avion.git
cd Avion
mkdir -p ~/.hermes/skills
cp -R skills/avion-core skills/avion-mission-control ~/.hermes/skills/
```

Start a new Hermes chat and tell it where your notes folder is. You can stop here if you don't want phone access.

## 3. Add phone access (optional)

Do these in order, so the limits are in place before the bot goes live.

**Install the notes connection:**

```bash
mkdir -p ~/.hermes/local-mcp/avion-phone
cp scripts/avion_phone_mcp.py ~/.hermes/local-mcp/avion-phone/
```

**Add the limits.** Back up `~/.hermes/config.yaml`, then copy in the settings from `config/telegram.example.yaml`:

- If a section such as `platform_toolsets:` or `mcp_servers:` already exists, add the lines inside it. Never create a second section with the same name.
- Replace `<install-dir>` and `<vault>` with full paths. `~` does not work there.

**Check them:**

```bash
hermes mcp test avion_phone
hermes tools list --platform telegram
```

The first should find 3 tools. In the second, `clarify` should be the only built-in or plugin toolset marked enabled. The list of MCP servers below it may show your others too; the `platform_toolsets` line is what keeps them out of Telegram. If anything else is enabled, stop and fix it before continuing.

**Create your own bot.** In Telegram, open [@BotFather](https://t.me/BotFather), send `/newbot` and follow the steps. The token it gives you is a password: never share it or put it in a chat, screenshot or repository.

**Connect it:**

```bash
hermes gateway setup
```

Choose Telegram, then **Manual**, and paste the token. Leave allowed users blank and do not turn on open access. Restart with `hermes gateway restart`.

**Approve yourself.** Message your bot. It replies with a pairing code:

```bash
hermes pairing approve telegram YOUR_CODE
hermes pairing list
```

Only your account should be listed. Anyone you approve can read every note in that folder.

**Try it.** Send `Save this: my first note`, then ask about something in your notes.

## Good to know

- Your computer must be awake for the bot to answer.
- Telegram bot chats are not end-to-end encrypted.
- New phone notes land in `Inbox/Avion/Captures` inside your notes folder.
- To remove phone access: `hermes pairing revoke telegram USER_ID`, or send `/revoke` to BotFather to cancel the token.
