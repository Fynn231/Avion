# Avion

Avion is a personal AI assistant layer built on [Hermes Agent](https://github.com/NousResearch/hermes-agent). It gives Hermes working habits, a shared notes folder, and safe access from your phone.

**This is an early personal project, not a finished app.** There is no installer. You bring your own Hermes, AI account, notes and Telegram bot.

## What you get

- **Skills:** `avion-core` (use your notes, check work before calling it done) and `avion-mission-control` (coordinate bigger jobs).
- **Phone access:** message your assistant on Telegram to search notes, read them, or save new ones. It cannot edit or delete notes.
- **Local notes tool:** `scripts/avion_memory.py` saves notes and finds passages with their source.
- **Conversation demo:** an orb and anime avatar in two themes. See `prototypes/conversation/`.
- **Hermes patches:** optional fixes for developers. Setup does not need them.

## Get started

Follow the [setup guide](docs/setup.md). The notes tools work on macOS and Linux; phone access has been used on macOS only.

## Privacy

Your notes, tokens and Hermes settings stay on your computer and never belong in this repository. Messages go to your AI provider, and phone chats also pass through Telegram. See [security](docs/security.md).

## Development

```bash
python3 scripts/verify_repo.py
python3 -m unittest discover -s tests
```

## License

[MIT](LICENSE). The patches modify Hermes Agent, which is MIT licensed, copyright Nous Research.
