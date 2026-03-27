require('dotenv').config();
const { REST, Routes } = require('discord.js');
const fs = require('fs');
const path = require('path');

const token = process.env.DISCORD_TOKEN;
const clientId = process.env.CLIENT_ID;
const guildId = process.env.GUILD_ID;

if (!token) {
  console.error('❌ DISCORD_TOKEN not found in .env file');
  process.exit(1);
}

// Load commands
const commands = [];
const commandsPath = path.join(__dirname, 'commands');
const commandFiles = fs.readdirSync(commandsPath).filter(file => file.endsWith('.js'));

for (const file of commandFiles) {
  const filePath = path.join(commandsPath, file);
  const command = require(filePath);
  commands.push(command.data.toJSON());
}

// Create REST instance
const rest = new REST({ version: '10' }).setToken(token);

// Deploy commands
(async () => {
  try {
    const isGuildDeploy = process.argv.includes('--guild');
    
    if (isGuildDeploy && !guildId) {
      console.log('⚠️  GUILD_ID not set in .env, falling back to global deployment');
    }
    
    const deployTarget = isGuildDeploy && guildId 
      ? `guild ${guildId}` 
      : 'global';
    
    console.log(`🔄 Deploying ${commands.length} commands to ${deployTarget}...`);

    let data;
    if (isGuildDeploy && guildId) {
      // Deploy to specific guild (instant)
      if (!clientId) {
        console.error('❌ CLIENT_ID not found in .env file');
        console.log('   Get it from: Discord Developer Portal > Your Application > Application ID');
        process.exit(1);
      }
      data = await rest.put(
        Routes.applicationGuildCommands(clientId, guildId),
        { body: commands },
      );
    } else {
      // Deploy globally (takes up to 1 hour)
      if (!clientId) {
        console.error('❌ CLIENT_ID not found in .env file');
        console.log('   Get it from: Discord Developer Portal > Your Application > Application ID');
        process.exit(1);
      }
      data = await rest.put(
        Routes.applicationCommands(clientId),
        { body: commands },
      );
    }

    console.log(`✅ Successfully deployed ${data.length} commands`);
    
    if (!isGuildDeploy || !guildId) {
      console.log('⏰ Global commands can take up to 1 hour to appear in all servers');
    }
  } catch (error) {
    console.error('❌ Failed to deploy commands:', error);
    process.exit(1);
  }
})();