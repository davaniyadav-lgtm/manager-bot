import discord
from discord.ext import commands
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import aiohttp
import io
import os
import json
import asyncio
from datetime import datetime, timezone

DATA = "data/welcomekit.json"
ASSETS = "data/assets"

def load():
    if os.path.exists(DATA):
        with open(DATA) as f:
            return json.load(f)
    return {}

def save(data):
    with open(DATA, "w") as f:
        json.dump(data, f, indent=2)

async def fetch_avatar(url: str) -> Image.Image:
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            data = await resp.read()
    return Image.open(io.BytesIO(data)).convert("RGBA")

def make_circle(image: Image.Image, size: int) -> Image.Image:
    image = image.resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)
    output = ImageOps.fit(image, (size, size))
    output.putalpha(mask)
    return output

def get_font(size: int):
    font_paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/nix/store",
    ]
    for path in font_paths:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()

def generate_welcome_card(
    avatar_img: Image.Image,
    username: str,
    guild_name: str,
    member_count: int,
    bg_color: tuple = (30, 30, 46),
    accent_color: tuple = (137, 180, 250),
    welcome_text: str = "WELCOME",
    sub_text: str = None
) -> io.BytesIO:
    W, H = 900, 320
    card = Image.new("RGBA", (W, H), bg_color)
    draw = ImageDraw.Draw(card)

    # Gradient accent bar on left
    for i in range(H):
        alpha = int(255 * (1 - i / H))
        draw.line([(0, i), (6, i)], fill=(*accent_color, alpha))

    # Subtle glow circle behind avatar
    glow_size = 200
    glow = Image.new("RGBA", (glow_size, glow_size), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    for r in range(glow_size // 2, 0, -1):
        alpha = int(80 * (r / (glow_size // 2)))
        glow_draw.ellipse(
            (glow_size // 2 - r, glow_size // 2 - r, glow_size // 2 + r, glow_size // 2 + r),
            fill=(*accent_color, alpha)
        )
    card.alpha_composite(glow, dest=(30, H // 2 - glow_size // 2))

    # Avatar circle with border
    av_size = 120
    border_size = av_size + 8
    border_img = Image.new("RGBA", (border_size, border_size), (0, 0, 0, 0))
    border_draw = ImageDraw.Draw(border_img)
    border_draw.ellipse((0, 0, border_size, border_size), fill=(*accent_color, 255))
    av_circle = make_circle(avatar_img, av_size)
    border_img.alpha_composite(av_circle, dest=(4, 4))
    av_x = 50
    av_y = H // 2 - border_size // 2
    card.alpha_composite(border_img, dest=(av_x, av_y))

    # Text area
    text_x = av_x + border_size + 30
    font_big = get_font(48)
    font_med = get_font(28)
    font_small = get_font(22)
    font_tag = get_font(18)

    # "WELCOME" title
    draw.text((text_x, 40), welcome_text, font=font_big, fill=accent_color)

    # Divider line
    draw.rectangle([(text_x, 100), (W - 40, 103)], fill=(*accent_color, 100))

    # Username
    name_display = username if len(username) <= 22 else username[:20] + "..."
    draw.text((text_x, 115), name_display, font=font_med, fill=(255, 255, 255))

    # Sub text
    sub = sub_text or f"You are member #{member_count:,} of {guild_name}"
    if len(sub) > 48:
        sub = sub[:46] + "..."
    draw.text((text_x, 160), sub, font=font_small, fill=(180, 180, 200))

    # Member count badge
    badge_text = f"👥 {member_count:,} Members"
    draw.rounded_rectangle([(text_x, 200), (text_x + 220, 235)], radius=12, fill=(50, 50, 70))
    draw.text((text_x + 10, 206), badge_text, font=font_tag, fill=accent_color)

    # Date badge
    date_text = datetime.now(timezone.utc).strftime("📅 %d %b %Y")
    draw.rounded_rectangle([(text_x + 235, 200), (text_x + 440, 235)], radius=12, fill=(50, 50, 70))
    draw.text((text_x + 245, 206), date_text, font=font_tag, fill=(200, 200, 220))

    # Bottom border
    draw.rectangle([(0, H - 4), (W, H)], fill=(*accent_color, 180))

    # Watermark
    wm_font = get_font(14)
    draw.text((W - 160, H - 25), "ZORO MANAGER", font=wm_font, fill=(*accent_color, 120))

    output = io.BytesIO()
    card.convert("RGB").save(output, format="PNG")
    output.seek(0)
    return output

class WelcomeKit(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setwelcomekit(self, ctx, channel: discord.TextChannel):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["kit_channel"] = str(channel.id)
        save(data)
        await ctx.send(f"✅ Welcome kit channel set to {channel.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setkitcolor(self, ctx, *, hex_color: str):
        hex_color = hex_color.strip("#")
        try:
            r = int(hex_color[0:2], 16)
            g = int(hex_color[2:4], 16)
            b = int(hex_color[4:6], 16)
        except Exception:
            return await ctx.send("❌ Invalid hex color. Example: `setkitcolor #89b4fa`")
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["accent_color"] = [r, g, b]
        save(data)
        preview = Image.new("RGB", (60, 20), (r, g, b))
        buf = io.BytesIO()
        preview.save(buf, format="PNG")
        buf.seek(0)
        await ctx.send(f"✅ Accent color set!", file=discord.File(buf, filename="color.png"))

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setkitbg(self, ctx, *, hex_color: str):
        hex_color = hex_color.strip("#")
        try:
            r = int(hex_color[0:2], 16)
            g = int(hex_color[2:4], 16)
            b = int(hex_color[4:6], 16)
        except Exception:
            return await ctx.send("❌ Invalid hex color. Example: `setkitbg #1e1e2e`")
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["bg_color"] = [r, g, b]
        save(data)
        await ctx.send(f"✅ Background color set!")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setkitwelcometext(self, ctx, *, text: str):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["welcome_text"] = text[:20]
        save(data)
        await ctx.send(f"✅ Welcome header text set to: **{text[:20]}**")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setkitsubtext(self, ctx, *, text: str):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["sub_text"] = text[:60]
        save(data)
        await ctx.send(f"✅ Sub-text set!")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setkitdm(self, ctx, toggle: str):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        state = toggle.lower() in ("on", "true", "enable", "1")
        data[gid]["dm_kit"] = state
        save(data)
        await ctx.send(f"✅ DM welcome kit {'enabled' if state else 'disabled'}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setkitdmmsg(self, ctx, *, message: str):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["dm_message"] = message
        save(data)
        await ctx.send("✅ DM welcome message set!")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def kitwelcometest(self, ctx, member: discord.Member = None):
        member = member or ctx.author
        await self.send_welcome_kit(member, ctx.channel)
        await ctx.send("✅ Test welcome kit sent!")

    @commands.command()
    async def kitsetup(self, ctx):
        embed = discord.Embed(title="🎨 Welcome Kit Setup", color=discord.Color.blue())
        embed.add_field(name="1. Set the channel", value="`setwelcomekit #channel`", inline=False)
        embed.add_field(name="2. Set accent color", value="`setkitcolor #89b4fa`", inline=False)
        embed.add_field(name="3. Set background color", value="`setkitbg #1e1e2e`", inline=False)
        embed.add_field(name="4. Set header text", value="`setkitwelcometext WELCOME`", inline=False)
        embed.add_field(name="5. Set sub text", value="`setkitsubtext You are member #{membercount}!`", inline=False)
        embed.add_field(name="6. Enable DM kit", value="`setkitdm on`", inline=False)
        embed.add_field(name="7. Set DM message", value="`setkitdmmsg <your message>`", inline=False)
        embed.add_field(name="8. Test it", value="`kitwelcometest`", inline=False)
        await ctx.send(embed=embed)

    async def send_welcome_kit(self, member: discord.Member, override_channel=None):
        data = load()
        gid = str(member.guild.id)
        cfg = data.get(gid, {})

        channel_id = cfg.get("kit_channel")
        channel = override_channel or (member.guild.get_channel(int(channel_id)) if channel_id else None)
        if not channel:
            return

        accent = tuple(cfg.get("accent_color", [137, 180, 250]))
        bg = tuple(cfg.get("bg_color", [30, 30, 46]))
        welcome_text = cfg.get("welcome_text", "WELCOME")
        sub_text_template = cfg.get("sub_text", None)

        if sub_text_template:
            sub_text = sub_text_template \
                .replace("{user}", member.name) \
                .replace("{server}", member.guild.name) \
                .replace("{membercount}", str(member.guild.member_count))
        else:
            sub_text = None

        avatar_url = member.display_avatar.replace(size=256, format="png").url
        try:
            avatar_img = await fetch_avatar(str(avatar_url))
        except Exception:
            avatar_img = Image.new("RGBA", (256, 256), (100, 100, 120, 255))

        card_buf = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: generate_welcome_card(
                avatar_img,
                str(member.display_name),
                member.guild.name,
                member.guild.member_count,
                bg_color=bg,
                accent_color=accent,
                welcome_text=welcome_text,
                sub_text=sub_text
            )
        )

        embed = discord.Embed(color=discord.Color.from_rgb(*accent))
        embed.set_image(url="attachment://welcome.png")
        embed.set_footer(text=f"{member.guild.name} • {datetime.now(timezone.utc).strftime('%d %b %Y')}")

        await channel.send(
            embed=embed,
            file=discord.File(card_buf, filename="welcome.png")
        )

        # Send DM kit
        if cfg.get("dm_kit"):
            dm_msg = cfg.get("dm_message", f"👋 Welcome to **{member.guild.name}**, {member.display_name}!\nWe're happy to have you here. Check the server for rules and channels.")
            dm_msg = dm_msg \
                .replace("{user}", member.mention) \
                .replace("{username}", member.name) \
                .replace("{server}", member.guild.name) \
                .replace("{membercount}", str(member.guild.member_count))
            try:
                dm_embed = discord.Embed(
                    title=f"👋 Welcome to {member.guild.name}!",
                    description=dm_msg,
                    color=discord.Color.from_rgb(*accent)
                )
                dm_embed.set_thumbnail(url=member.guild.icon.url if member.guild.icon else None)
                await member.send(embed=dm_embed)
            except discord.Forbidden:
                pass

    @commands.Cog.listener()
    async def on_member_join(self, member):
        await self.send_welcome_kit(member)

async def setup(bot):
    await bot.add_cog(WelcomeKit(bot))
