import discord
from discord.ext import commands
import json, os

DATA = "data/welcome.json"

def load():
    if os.path.exists(DATA):
        with open(DATA) as f:
            return json.load(f)
    return {}

def save(data):
    with open(DATA, "w") as f:
        json.dump(data, f, indent=2)

def format_text(text, member, guild):
    return text.replace("{user}", member.mention) \
               .replace("{username}", member.name) \
               .replace("{server}", guild.name) \
               .replace("{membercount}", str(guild.member_count)) \
               .replace("{tag}", str(member))

DEFAULT_WELCOME = "Welcome {user} to **{server}**! You are member #{membercount}. 🎉"
DEFAULT_GOODBYE = "Goodbye {username}, we'll miss you!"

class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setwelcome(self, ctx, channel: discord.TextChannel):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["welcome_channel"] = str(channel.id)
        save(data)
        await ctx.send(f"✅ Welcome channel set to {channel.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setgoodbye(self, ctx, channel: discord.TextChannel):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["goodbye_channel"] = str(channel.id)
        save(data)
        await ctx.send(f"✅ Goodbye channel set to {channel.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setautorole(self, ctx, role: discord.Role):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["auto_role"] = str(role.id)
        save(data)
        await ctx.send(f"✅ Auto-role set to {role.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setwelcometext(self, ctx, *, text: str):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["welcome_text"] = text
        save(data)
        await ctx.send(f"✅ Welcome message set!")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setgoodbyetext(self, ctx, *, text: str):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["goodbye_text"] = text
        save(data)
        await ctx.send(f"✅ Goodbye message set!")

    @commands.command()
    async def welcomevars(self, ctx):
        embed = discord.Embed(title="📝 Welcome Variables", color=discord.Color.blue())
        embed.add_field(name="{user}", value="Mentions the user", inline=False)
        embed.add_field(name="{username}", value="User's name", inline=False)
        embed.add_field(name="{server}", value="Server name", inline=False)
        embed.add_field(name="{membercount}", value="Member count", inline=False)
        embed.add_field(name="{tag}", value="User's full tag", inline=False)
        await ctx.send(embed=embed)

    @commands.command(name="welcome")
    @commands.has_permissions(administrator=True)
    async def welcome_cmd(self, ctx, member: discord.Member = None):
        member = member or ctx.author
        await self.send_welcome(member)
        await ctx.send("✅ Welcome message sent.")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def goodbye(self, ctx, member: discord.Member = None):
        member = member or ctx.author
        await self.send_goodbye(member)
        await ctx.send("✅ Goodbye message sent.")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def welcomesetup(self, ctx):
        embed = discord.Embed(title="📋 Welcome Setup Guide", color=discord.Color.green())
        embed.add_field(name="1. Set channels", value="`setwelcome #channel` and `setgoodbye #channel`", inline=False)
        embed.add_field(name="2. Set messages", value="`setwelcometext <message>` and `setgoodbyetext <message>`", inline=False)
        embed.add_field(name="3. Set auto-role", value="`setautorole @role`", inline=False)
        embed.add_field(name="4. See variables", value="`welcomevars`", inline=False)
        embed.add_field(name="5. Test", value="`testwelcome`", inline=False)
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def testwelcome(self, ctx):
        await self.send_welcome(ctx.author)
        await self.send_goodbye(ctx.author)
        await ctx.send("✅ Test messages sent!")

    async def send_welcome(self, member):
        data = load()
        gid = str(member.guild.id)
        cfg = data.get(gid, {})
        channel_id = cfg.get("welcome_channel")
        if not channel_id:
            return
        channel = member.guild.get_channel(int(channel_id))
        if not channel:
            return
        text = format_text(cfg.get("welcome_text", DEFAULT_WELCOME), member, member.guild)
        embed = discord.Embed(description=text, color=discord.Color.green())
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_author(name=str(member), icon_url=member.display_avatar.url)
        await channel.send(embed=embed)

    async def send_goodbye(self, member):
        data = load()
        gid = str(member.guild.id)
        cfg = data.get(gid, {})
        channel_id = cfg.get("goodbye_channel")
        if not channel_id:
            return
        channel = member.guild.get_channel(int(channel_id))
        if not channel:
            return
        text = format_text(cfg.get("goodbye_text", DEFAULT_GOODBYE), member, member.guild)
        embed = discord.Embed(description=text, color=discord.Color.red())
        embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_join(self, member):
        data = load()
        gid = str(member.guild.id)
        cfg = data.get(gid, {})
        await self.send_welcome(member)
        auto_role_id = cfg.get("auto_role")
        if auto_role_id:
            role = member.guild.get_role(int(auto_role_id))
            if role:
                try:
                    await member.add_roles(role, reason="Auto-role on join")
                except Exception:
                    pass

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        await self.send_goodbye(member)

async def setup(bot):
    await bot.add_cog(Welcome(bot))
