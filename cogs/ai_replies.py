import discord
from discord.ext import commands
import aiohttp
import json
import os
import urllib.parse

ZORO_ID = 1500445821483749546
SUPPORT_IDS = [1149713779639205989, 1411319948088705045, 1388840983508287699]

ZORO_OFFLINE_MSG = (
    "⚠️ **Zoro is currently offline!**\n"
    "For queries or support, please contact:\n"
    + " ".join(f"<@{uid}>" for uid in SUPPORT_IDS)
)

POLLINATIONS_URL = "https://text.pollinations.ai/{prompt}"

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*",
    "Referer": "https://pollinations.ai/",
    "Origin": "https://pollinations.ai",
}

DATA = "data/moderation.json"

def load_cfg():
    if os.path.exists(DATA):
        with open(DATA) as f:
            return json.load(f)
    return {}

async def get_ai_reply(prompt: str) -> str:
    system = (
        "You are ZORO MANAGER, a helpful Discord server bot assistant. "
        "Keep replies short, friendly, and helpful. Max 200 words. "
        "Do not use markdown code blocks. Be conversational."
    )
    full_prompt = f"{system}\n\nUser: {prompt}\nZORO MANAGER:"
    encoded = urllib.parse.quote(full_prompt)
    url = POLLINATIONS_URL.format(prompt=encoded)
    try:
        async with aiohttp.ClientSession(headers=BROWSER_HEADERS) as session:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=20)) as resp:
                if resp.status == 200:
                    text = await resp.text()
                    return text.strip()[:1000]
                else:
                    print(f"[AI] HTTP {resp.status}")
    except Exception as e:
        print(f"[AI] Error: {e}")
    return "Sorry, I couldn't process that right now. Try again in a moment!"

class AIReplies(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def is_zoro_online(self, guild: discord.Guild) -> bool:
        member = guild.get_member(ZORO_ID)
        if not member:
            return False
        return member.status != discord.Status.offline

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        content = message.content
        mentions = message.mentions
        lower = content.lower()

        zoro_mentioned = (
            any(m.id == ZORO_ID for m in mentions)
            or "zoro" in lower
        )
        if zoro_mentioned and not self.is_zoro_online(message.guild):
            await message.reply(ZORO_OFFLINE_MSG, mention_author=False)
            return

        if self.bot.user in mentions:
            cfg = load_cfg()
            gid = str(message.guild.id)
            if not cfg.get(gid, {}).get("aireplies", True):
                return

            clean = (
                content
                .replace(f"<@{self.bot.user.id}>", "")
                .replace(f"<@!{self.bot.user.id}>", "")
                .strip()
            )
            if not clean:
                clean = "Hello! Who are you?"

            async with message.channel.typing():
                reply = await get_ai_reply(clean)

            embed = discord.Embed(description=reply, color=discord.Color.green())
            embed.set_author(
                name="ZORO MANAGER AI",
                icon_url=self.bot.user.display_avatar.url
            )
            await message.reply(embed=embed, mention_author=False)

async def setup(bot):
    await bot.add_cog(AIReplies(bot))
