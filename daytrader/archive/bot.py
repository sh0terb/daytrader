import discord
from discord.ext import commands
import os

# Bot setup
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'Logged in as {bot.user.name} ({bot.user.id})')
    print('------')

@bot.command()
async def ping(ctx):
    """Check if the bot is responsive"""
    await ctx.send(f'Pong! Latency: {round(bot.latency * 1000)}ms')

@bot.command()
async def hello(ctx):
    """Say hello"""
    await ctx.send(f'Hello, {ctx.author.mention}!')

# Run the bot
if __name__ == '__main__':
    token = os.environ.get('DISCORD_TOKEN')
    if token:
        bot.run(token)
    else:
        print('Error: DISCORD_TOKEN environment variable not set')