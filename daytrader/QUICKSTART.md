# Discord Bot - Quick Start Guide

## ✅ Setup Complete!

Your Discord bot has been successfully created with all necessary files and structure.

## 🚀 Getting Started

### 1. Install Dependencies
```bash
npm install
```

### 2. Configure Environment Variables
Copy the example file and add your credentials:
```bash
cp .env.example .env
```

Edit `.env` and add:
- `DISCORD_TOKEN` - Your bot token from Discord Developer Portal
- `CLIENT_ID` - Your bot's application ID
- `GUILD_ID` - Your test server ID (optional, for development)

### 3. Deploy Commands
```bash
npm run deploy
```

### 4. Start the Bot
```bash
npm start
```

## 📁 Project Structure

```
├── commands/          # Slash commands
│   ├── ping.js
│   ├── server.js
│   └── user.js
├── events/            # Event handlers
│   ├── ready.js
│   └── interactionCreate.js
├── .env.example       # Environment template
├── .gitignore         # Git ignore rules
├── deploy-commands.js # Command deployment script
├── index.js           # Main bot file
├── package.json       # Dependencies and scripts
├── README.md          # Documentation
└── test.js            # Setup verification
```

## 🎮 Available Commands

- `/ping` - Replies with "Pong!" and latency
- `/server` - Shows server information
- `/user` - Shows user information

## 🔧 Available Scripts

- `npm start` - Start the bot
- `npm run deploy` - Deploy slash commands
- `npm run dev` - Start the bot (alias)
- `node test.js` - Verify setup

## 📚 Next Steps

1. **Add more commands** in the `commands/` directory
2. **Add more event handlers** in the `events/` directory
3. **Customize** the bot's functionality
4. **Invite the bot** to your server using the OAuth2 URL

## 🆘 Troubleshooting

- **Bot won't start?** Check your `.env` file has correct token
- **Commands not appearing?** Run `npm run deploy` again
- **Permissions issues?** Ensure bot has `applications.commands` scope

## 📖 Resources

- [Discord.js Guide](https://discordjs.guide/)
- [Discord Developer Portal](https://discord.com/developers/applications)
- [Discord.js Documentation](https://discord.js.org/#/docs)

---

**Happy coding!** 🎉