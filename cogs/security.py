import discord
from discord.ext import commands
import json, os
from datetime import datetime, timezone

DATA = "data/moderation.json"

def load():
    if os.path.exists(DATA):
        with open(DATA) as f:
            return json.load(f)
    return {}

def save(data):
    with open(DATA, "w") as f:
        json.dump(data, f, indent=2)

join_tracker = {}

class Security(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def security_log(self, guild, embed):
        data = load()
        gid = str(guild.id)
        log_id = data.get(gid, {}).get("security_log")
        if log_id:
            ch = guild.get_channel(int(log_id))
            if ch:
                await ch.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_join(self, member):
        data = load()
        gid = str(member.guild.id)
        cfg = data.get(gid, {})

        if not cfg.get("antiraid", False):
            return

        limit = cfg.get("raidlimit", 5)
        window = cfg.get("raidwindow", 10)
        now = datetime.now(timezone.utc).timestamp()

        if gid not in join_tracker:
            join_tracker[gid] = []
        join_tracker[gid] = [t for t in join_tracker[gid] if now - t < window]
        join_tracker[gid].append(now)

        if len(join_tracker[gid]) >= limit:
            embed = discord.Embed(
                title="🚨 RAID DETECTED",
                description=f"{len(join_tracker[gid])} joins in {window}s. Kicking new member.",
                color=discord.Color.red()
            )
            try:
                await member.kick(reason="Anti-Raid: Too many joins")
            except Exception:
                pass
            await self.security_log(member.guild, embed)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        data = load()
        gid = str(channel.guild.id)
        cfg = data.get(gid, {})
        if not cfg.get("antinuke", False):
            return
        embed = discord.Embed(
            title="⚠️ Channel Deleted",
            description=f"Channel `{channel.name}` was deleted.",
            color=discord.Color.orange()
        )
        await self.security_log(channel.guild, embed)

    @commands.Cog.listener()
    async def on_guild_role_create(self, role):
        data = load()
        gid = str(role.guild.id)
        cfg = data.get(gid, {})
        if not cfg.get("antinuke", False):
            return
        embed = discord.Embed(
            title="⚠️ Role Created",
            description=f"Role `{role.name}` was created.",
            color=discord.Color.orange()
        )
        await self.security_log(role.guild, embed)

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        data = load()
        gid = str(role.guild.id)
        cfg = data.get(gid, {})
        if not cfg.get("antinuke", False):
            return
        embed = discord.Embed(
            title="⚠️ Role Deleted",
            description=f"Role `{role.name}` was deleted.",
            color=discord.Color.red()
        )
        await self.security_log(role.guild, embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def securityselftest(self, ctx):
        data = load()
        gid = str(ctx.guild.id)
        cfg = data.get(gid, {})
        embed = discord.Embed(title="🔬 Security Self-Test", color=discord.Color.green())
        embed.add_field(name="Anti-Raid", value="✅" if cfg.get("antiraid") else "❌ Off")
        embed.add_field(name="Anti-Nuke", value="✅" if cfg.get("antinuke") else "❌ Off")
        embed.add_field(name="Anti-Link", value="✅" if cfg.get("antilink") else "❌ Off")
        embed.add_field(name="Security Log", value=f"<#{cfg['security_log']}>" if cfg.get("security_log") else "❌ Not set")
        embed.add_field(name="Raid Limit", value=str(cfg.get("raidlimit", 5)))
        embed.add_field(name="Raid Window", value=f"{cfg.get('raidwindow', 10)}s")
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Security(bot))
