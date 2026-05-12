import discord
from discord.ext import commands
import os
import asyncio
import json
from keep_alive import keep_alive

DEFAULT_PREFIX = "!"

def get_prefix(bot, message):
    try:
        with open("data/prefixes.json", "r") as f:
            prefixes = json.load(f)
        return prefixes.get(str(message.guild.id), DEFAULT_PREFIX) if message.guild else DEFAULT_PREFIX
    except Exception:
        return DEFAULT_PREFIX

intents = discord.Intents.all()

bot = commands.Bot(command_prefix=get_prefix, intents=intents, help_command=None)

COGS = [
    "cogs.moderation",
    "cogs.admin",
    "cogs.economy",
    "cogs.giveaway",
    "cogs.levels",
    "cogs.tickets",
    "cogs.security",
    "cogs.voice",
    "cogs.voice_announce",
    "cogs.imagine",
    "cogs.welcome",
    "cogs.help",
    "cogs.welcomekit",
    "cogs.ai_replies",
]

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user} (ID: {bot.user.id})")
    await bot.change_presence(
        activity=discord.Activity(type=discord.ActivityType.watching, name="over the server")
    )
    # Sync slash commands to every guild instantly (no 1-hour wait)
    for guild in bot.guilds:
        try:
            bot.tree.copy_global_to(guild=guild)
            synced = await bot.tree.sync(guild=guild)
            print(f"✅ Synced {len(synced)} slash command(s) to {guild.name}")
        except Exception as e:
            print(f"❌ Slash sync error in {guild.name}: {e}")

async def main():
    for folder in ["data", "data/economy", "data/levels", "data/tickets"]:
        os.makedirs(folder, exist_ok=True)

    keep_alive()   # Start HTTP keep-alive server on port 8080

    async with bot:
        for cog in COGS:
            try:
                await bot.load_extension(cog)
                print(f"✅ Loaded {cog}")
            except Exception as e:
                print(f"❌ Failed to load {cog}: {e}")
        token = os.environ.get("DISCORD_TOKEN")
        if not token:
            raise ValueError("DISCORD_TOKEN not set!")
        await bot.start(token)

asyncio.run(main())
