import discord
from discord.ext import commands
import aiohttp
import urllib.parse

POLLINATIONS_IMAGE = "https://image.pollinations.ai/prompt/{prompt}?width=1024&height=1024&nologo=true&seed={seed}"

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Referer": "https://pollinations.ai/",
    "Origin": "https://pollinations.ai",
}

STYLES = {
    "anime":     "anime style, vibrant colors, detailed illustration",
    "realistic": "photorealistic, ultra HD, professional photography, 8k",
    "cartoon":   "cartoon style, colorful, fun, thick outlines",
    "painting":  "oil painting, artistic masterpiece, detailed brushwork",
    "pixel":     "pixel art, retro game style, 16-bit, crisp",
    "cyberpunk": "cyberpunk aesthetic, neon lights, futuristic city, rain",
    "fantasy":   "epic fantasy art, magical atmosphere, detailed, cinematic",
    "sketch":    "pencil sketch, hand drawn, detailed linework, shading",
    "ghibli":    "Studio Ghibli style, soft watercolor, whimsical, beautiful",
    "dark":      "dark art, gothic, dramatic lighting, ominous atmosphere",
}

import random

class Imagine(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def _build_url(self, prompt: str) -> str:
        encoded = urllib.parse.quote(prompt)
        seed = random.randint(1, 999999)
        return POLLINATIONS_IMAGE.format(prompt=encoded, seed=seed)

    @commands.command()
    async def imagine(self, ctx, *, prompt: str):
        msg = await ctx.send("🎨 Generating your image, please wait...")
        url = self._build_url(prompt)
        # Fetch the image so it embeds properly
        try:
            async with aiohttp.ClientSession(headers=BROWSER_HEADERS) as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=40)) as resp:
                    if resp.status != 200:
                        return await msg.edit(content=f"❌ Image generation failed (HTTP {resp.status}). Try again.")
                    image_data = await resp.read()
        except Exception as e:
            return await msg.edit(content=f"❌ Generation timed out. Try a simpler prompt.")

        file = discord.File(
            fp=__import__("io").BytesIO(image_data),
            filename="imagine.png"
        )
        embed = discord.Embed(
            title="🎨 Generated Image",
            description=f"**Prompt:** {prompt[:200]}",
            color=discord.Color.purple()
        )
        embed.set_image(url="attachment://imagine.png")
        embed.set_footer(text="Powered by Pollinations AI • !imagine <prompt>")
        await msg.delete()
        await ctx.send(file=file, embed=embed)

    @commands.command()
    async def imagine2(self, ctx, style: str, *, prompt: str):
        style_lower = style.lower()
        if style_lower not in STYLES:
            styles_list = ", ".join(f"`{s}`" for s in STYLES)
            return await ctx.send(f"❌ Unknown style. Available: {styles_list}")

        full_prompt = f"{prompt}, {STYLES[style_lower]}"
        msg = await ctx.send(f"🎨 Generating **{style}** style image...")
        url = self._build_url(full_prompt)

        try:
            async with aiohttp.ClientSession(headers=BROWSER_HEADERS) as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=40)) as resp:
                    if resp.status != 200:
                        return await msg.edit(content=f"❌ Image generation failed (HTTP {resp.status}).")
                    image_data = await resp.read()
        except Exception as e:
            return await msg.edit(content=f"❌ Generation timed out. Try a simpler prompt.")

        file = discord.File(
            fp=__import__("io").BytesIO(image_data),
            filename="imagine.png"
        )
        embed = discord.Embed(
            title=f"🎨 {style.title()} Style Image",
            description=f"**Prompt:** {prompt[:200]}",
            color=discord.Color.purple()
        )
        embed.set_image(url="attachment://imagine.png")
        embed.set_footer(text=f"Style: {style.title()} • Powered by Pollinations AI")
        await msg.delete()
        await ctx.send(file=file, embed=embed)

    @commands.command()
    async def styles(self, ctx):
        embed = discord.Embed(
            title="🎨 Available Image Styles",
            description="Use `!imagine2 <style> <prompt>` to generate styled images",
            color=discord.Color.purple()
        )
        for style, desc in STYLES.items():
            embed.add_field(name=f"`{style}`", value=desc, inline=False)
        embed.set_footer(text="Example: !imagine2 anime a ninja with a sword")
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Imagine(bot))
