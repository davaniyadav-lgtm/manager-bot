import discord
from discord.ext import commands
import json, os, platform
from datetime import datetime, timezone

DATA = "data/moderation.json"
PREFIXES = "data/prefixes.json"

def load(path, default={}):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default

def save(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def get_data(self):
        return load(DATA, {})

    def save_data(self, data):
        save(DATA, data)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def ping(self, ctx):
        latency = round(self.bot.latency * 1000)
        embed = discord.Embed(title="🏓 Pong!", color=discord.Color.green())
        embed.add_field(name="Latency", value=f"{latency}ms")
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def status(self, ctx):
        embed = discord.Embed(title="🤖 Bot Status", color=discord.Color.blurple())
        embed.add_field(name="Servers", value=str(len(self.bot.guilds)), inline=True)
        embed.add_field(name="Users", value=str(len(set(self.bot.users))), inline=True)
        embed.add_field(name="Latency", value=f"{round(self.bot.latency*1000)}ms", inline=True)
        embed.add_field(name="Python", value=platform.python_version(), inline=True)
        embed.add_field(name="discord.py", value=discord.__version__, inline=True)
        embed.set_footer(text=f"Uptime since restart")
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def securitystatus(self, ctx):
        data = self.get_data()
        gid = str(ctx.guild.id)
        cfg = data.get(gid, {})
        embed = discord.Embed(title="🛡️ Security Status", color=discord.Color.blue())
        embed.add_field(name="Anti-Raid", value="✅ ON" if cfg.get("antiraid") else "❌ OFF", inline=True)
        embed.add_field(name="Anti-Nuke", value="✅ ON" if cfg.get("antinuke") else "❌ OFF", inline=True)
        embed.add_field(name="Anti-Link", value="✅ ON" if cfg.get("antilink") else "❌ OFF", inline=True)
        embed.add_field(name="AI Replies", value="✅ ON" if cfg.get("aireplies") else "❌ OFF", inline=True)
        embed.add_field(name="Automod", value="✅ ON" if cfg.get("automod") else "❌ OFF", inline=True)
        embed.add_field(name="Raid Limit", value=str(cfg.get("raidlimit", 5)), inline=True)
        embed.add_field(name="Raid Window", value=f"{cfg.get('raidwindow', 10)}s", inline=True)
        embed.add_field(name="Nuke Limit", value=str(cfg.get("nukelimit", 3)), inline=True)
        embed.add_field(name="Create Limit", value=str(cfg.get("createlimit", 3)), inline=True)
        embed.add_field(name="Role Create Limit", value=str(cfg.get("rolecreatelimit", 3)), inline=True)
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setlog(self, ctx, channel: discord.TextChannel):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["log_channel"] = str(channel.id)
        self.save_data(data)
        await ctx.send(f"✅ Log channel set to {channel.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setprefixcmd(self, ctx, prefix: str):
        prefixes = load(PREFIXES, {})
        prefixes[str(ctx.guild.id)] = prefix
        save(PREFIXES, prefixes)
        await ctx.send(f"✅ Prefix set to `{prefix}`")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def sensitivity(self, ctx, level: int):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["sensitivity"] = level
        self.save_data(data)
        await ctx.send(f"✅ Sensitivity set to {level}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setmute(self, ctx, role: discord.Role):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["mute_role"] = str(role.id)
        self.save_data(data)
        await ctx.send(f"✅ Mute role set to {role.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setmaxwarn(self, ctx, count: int):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["maxwarn"] = count
        self.save_data(data)
        await ctx.send(f"✅ Max warnings set to {count}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def automod(self, ctx, toggle: str):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        state = toggle.lower() in ("on", "true", "enable", "1")
        data[gid]["automod"] = state
        self.save_data(data)
        await ctx.send(f"✅ Automod {'enabled' if state else 'disabled'}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def aireplies(self, ctx, toggle: str):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        state = toggle.lower() in ("on", "true", "enable", "1")
        data[gid]["aireplies"] = state
        self.save_data(data)
        await ctx.send(f"✅ AI replies {'enabled' if state else 'disabled'}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def antiraid(self, ctx, toggle: str):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        state = toggle.lower() in ("on", "true", "enable", "1")
        data[gid]["antiraid"] = state
        self.save_data(data)
        await ctx.send(f"✅ Anti-raid {'enabled' if state else 'disabled'}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def antinuke(self, ctx, toggle: str):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        state = toggle.lower() in ("on", "true", "enable", "1")
        data[gid]["antinuke"] = state
        self.save_data(data)
        await ctx.send(f"✅ Anti-nuke {'enabled' if state else 'disabled'}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def antilink(self, ctx, toggle: str):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        state = toggle.lower() in ("on", "true", "enable", "1")
        data[gid]["antilink"] = state
        self.save_data(data)
        await ctx.send(f"✅ Anti-link {'enabled' if state else 'disabled'}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def securitylogs(self, ctx, channel: discord.TextChannel):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["security_log"] = str(channel.id)
        self.save_data(data)
        await ctx.send(f"✅ Security logs channel set to {channel.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def raidlimit(self, ctx, count: int):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["raidlimit"] = count
        self.save_data(data)
        await ctx.send(f"✅ Raid limit set to {count} joins")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def raidwindow(self, ctx, seconds: int):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["raidwindow"] = seconds
        self.save_data(data)
        await ctx.send(f"✅ Raid window set to {seconds}s")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def nukelimit(self, ctx, count: int):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["nukelimit"] = count
        self.save_data(data)
        await ctx.send(f"✅ Nuke limit set to {count}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def createlimit(self, ctx, count: int):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["createlimit"] = count
        self.save_data(data)
        await ctx.send(f"✅ Channel create limit set to {count}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def rolecreatelimit(self, ctx, count: int):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["rolecreatelimit"] = count
        self.save_data(data)
        await ctx.send(f"✅ Role create limit set to {count}")

    @commands.command(name="whitelist")
    @commands.has_permissions(administrator=True)
    async def whitelist(self, ctx, action: str, *, value: str = None):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        if "whitelist" not in data[gid]:
            data[gid]["whitelist"] = []
        if action.lower() == "add" and value:
            if value not in data[gid]["whitelist"]:
                data[gid]["whitelist"].append(value)
            self.save_data(data)
            await ctx.send(f"✅ `{value}` added to whitelist.")
        elif action.lower() == "remove" and value:
            if value in data[gid]["whitelist"]:
                data[gid]["whitelist"].remove(value)
            self.save_data(data)
            await ctx.send(f"✅ `{value}` removed from whitelist.")
        elif action.lower() == "list":
            wl = data[gid]["whitelist"]
            await ctx.send("**Whitelist:**\n" + ("\n".join(wl) if wl else "Empty"))
        else:
            await ctx.send("Usage: `whitelist add/remove/list [value]`")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def addword(self, ctx, *, word: str):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        if "wordlist" not in data[gid]:
            data[gid]["wordlist"] = []
        if word.lower() not in data[gid]["wordlist"]:
            data[gid]["wordlist"].append(word.lower())
        self.save_data(data)
        await ctx.send(f"✅ `{word}` added to banned words.")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def removeword(self, ctx, *, word: str):
        data = self.get_data()
        gid = str(ctx.guild.id)
        if word.lower() in data.get(gid, {}).get("wordlist", []):
            data[gid]["wordlist"].remove(word.lower())
            self.save_data(data)
            await ctx.send(f"✅ `{word}` removed from banned words.")
        else:
            await ctx.send(f"`{word}` not in banned words list.")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def wordlist(self, ctx):
        data = self.get_data()
        gid = str(ctx.guild.id)
        words = data.get(gid, {}).get("wordlist", [])
        await ctx.send("**Banned Words:**\n" + (", ".join(f"`{w}`" for w in words) if words else "None"))

async def setup(bot):
    await bot.add_cog(Admin(bot))
