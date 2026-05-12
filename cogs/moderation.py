import discord
from discord.ext import commands
import json, os, asyncio
from datetime import datetime, timedelta, timezone

DATA = "data/moderation.json"
HISTORY = "data/modhistory.json"

def load(path, default={}):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default

def save(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

class Moderation(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def get_mod_data(self):
        return load(DATA, {})

    def save_mod_data(self, data):
        save(DATA, data)

    def get_history(self):
        return load(HISTORY, {})

    def save_history(self, data):
        save(HISTORY, data)

    def add_history(self, guild_id, user_id, action, reason, mod):
        history = self.get_history()
        gid = str(guild_id)
        uid = str(user_id)
        if gid not in history:
            history[gid] = {}
        if uid not in history[gid]:
            history[gid][uid] = []
        history[gid][uid].append({
            "action": action,
            "reason": reason,
            "mod": str(mod),
            "time": datetime.now(timezone.utc).isoformat()
        })
        self.save_history(history)

    async def send_log(self, guild, embed):
        data = self.get_mod_data()
        gid = str(guild.id)
        log_channel_id = data.get(gid, {}).get("log_channel")
        if log_channel_id:
            ch = guild.get_channel(int(log_channel_id))
            if ch:
                await ch.send(embed=embed)

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild:
            return
        data = self.get_mod_data()
        gid = str(message.guild.id)
        cfg = data.get(gid, {})

        # Automod: banned words
        wordlist = cfg.get("wordlist", [])
        content_lower = message.content.lower()
        for word in wordlist:
            if word.lower() in content_lower:
                try:
                    await message.delete()
                    await message.channel.send(f"{message.author.mention} Watch your language!", delete_after=5)
                except Exception:
                    pass
                return

        # Automod: anti-link
        if cfg.get("antilink", False):
            wl = cfg.get("whitelist", [])
            if any(x in message.content for x in ["http://", "https://", "discord.gg/"]):
                domain_ok = any(w in message.content for w in wl)
                if not domain_ok:
                    try:
                        await message.delete()
                        await message.channel.send(f"{message.author.mention} Links are not allowed here!", delete_after=5)
                    except Exception:
                        pass
                    return

    @commands.command()
    @commands.has_permissions(kick_members=True)
    async def warn(self, ctx, member: discord.Member, *, reason="No reason provided"):
        data = self.get_mod_data()
        gid = str(ctx.guild.id)
        uid = str(member.id)
        if gid not in data:
            data[gid] = {}
        if "warns" not in data[gid]:
            data[gid]["warns"] = {}
        if uid not in data[gid]["warns"]:
            data[gid]["warns"][uid] = []
        data[gid]["warns"][uid].append({"reason": reason, "mod": str(ctx.author), "time": datetime.now(timezone.utc).isoformat()})
        self.save_mod_data(data)
        self.add_history(ctx.guild.id, member.id, "warn", reason, ctx.author)
        max_warns = data[gid].get("maxwarn", 3)
        count = len(data[gid]["warns"][uid])
        embed = discord.Embed(title="⚠️ Member Warned", color=discord.Color.yellow())
        embed.add_field(name="Member", value=member.mention)
        embed.add_field(name="Reason", value=reason)
        embed.add_field(name="Warns", value=f"{count}/{max_warns}")
        embed.add_field(name="Moderator", value=ctx.author.mention)
        await ctx.send(embed=embed)
        await self.send_log(ctx.guild, embed)
        if count >= max_warns:
            mute_role_id = data[gid].get("mute_role")
            if mute_role_id:
                mute_role = ctx.guild.get_role(int(mute_role_id))
                if mute_role:
                    await member.add_roles(mute_role, reason="Max warns reached")
                    await ctx.send(f"{member.mention} has been muted for reaching max warnings.")

    @commands.command()
    @commands.has_permissions(kick_members=True)
    async def whywarn(self, ctx, member: discord.Member):
        data = self.get_mod_data()
        gid = str(ctx.guild.id)
        uid = str(member.id)
        warns = data.get(gid, {}).get("warns", {}).get(uid, [])
        if not warns:
            return await ctx.send(f"{member.mention} has no warnings.")
        embed = discord.Embed(title=f"Warnings for {member}", color=discord.Color.orange())
        for i, w in enumerate(warns, 1):
            embed.add_field(name=f"#{i} - {w['reason']}", value=f"By {w['mod']} at {w['time'][:10]}", inline=False)
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(manage_guild=True)
    async def modhistory(self, ctx, member: discord.Member):
        history = self.get_history()
        gid = str(ctx.guild.id)
        uid = str(member.id)
        entries = history.get(gid, {}).get(uid, [])
        if not entries:
            return await ctx.send(f"No mod history for {member.mention}.")
        embed = discord.Embed(title=f"Mod History: {member}", color=discord.Color.blue())
        for e in entries[-10:]:
            embed.add_field(name=f"{e['action'].upper()} - {e['time'][:10]}", value=f"Reason: {e['reason']}\nBy: {e['mod']}", inline=False)
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(kick_members=True)
    async def kick(self, ctx, member: discord.Member, *, reason="No reason provided"):
        await member.kick(reason=reason)
        self.add_history(ctx.guild.id, member.id, "kick", reason, ctx.author)
        embed = discord.Embed(title="👢 Member Kicked", color=discord.Color.orange())
        embed.add_field(name="Member", value=str(member))
        embed.add_field(name="Reason", value=reason)
        await ctx.send(embed=embed)
        await self.send_log(ctx.guild, embed)

    @commands.command()
    @commands.has_permissions(ban_members=True)
    async def ban(self, ctx, member: discord.Member, *, reason="No reason provided"):
        await member.ban(reason=reason)
        self.add_history(ctx.guild.id, member.id, "ban", reason, ctx.author)
        embed = discord.Embed(title="🔨 Member Banned", color=discord.Color.red())
        embed.add_field(name="Member", value=str(member))
        embed.add_field(name="Reason", value=reason)
        await ctx.send(embed=embed)
        await self.send_log(ctx.guild, embed)

    @commands.command()
    @commands.has_permissions(ban_members=True)
    async def unban(self, ctx, *, user):
        bans = [entry async for entry in ctx.guild.bans()]
        for ban_entry in bans:
            if str(ban_entry.user) == user or str(ban_entry.user.id) == user:
                await ctx.guild.unban(ban_entry.user)
                return await ctx.send(f"✅ Unbanned {ban_entry.user}")
        await ctx.send("User not found in ban list.")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def mute(self, ctx, member: discord.Member, *, reason="No reason provided"):
        data = self.get_mod_data()
        gid = str(ctx.guild.id)
        mute_role_id = data.get(gid, {}).get("mute_role")
        if not mute_role_id:
            return await ctx.send("No mute role set. Use `setmute` first.")
        mute_role = ctx.guild.get_role(int(mute_role_id))
        if not mute_role:
            return await ctx.send("Mute role not found.")
        await member.add_roles(mute_role, reason=reason)
        self.add_history(ctx.guild.id, member.id, "mute", reason, ctx.author)
        await ctx.send(f"🔇 {member.mention} has been muted.")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def unmute(self, ctx, member: discord.Member):
        data = self.get_mod_data()
        gid = str(ctx.guild.id)
        mute_role_id = data.get(gid, {}).get("mute_role")
        if not mute_role_id:
            return await ctx.send("No mute role set.")
        mute_role = ctx.guild.get_role(int(mute_role_id))
        if mute_role in member.roles:
            await member.remove_roles(mute_role)
            await ctx.send(f"🔊 {member.mention} has been unmuted.")
        else:
            await ctx.send(f"{member.mention} is not muted.")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def purge(self, ctx, amount: int):
        await ctx.channel.purge(limit=amount + 1)
        await ctx.send(f"🗑️ Deleted {amount} messages.", delete_after=5)

    @commands.command()
    @commands.has_permissions(manage_channels=True)
    async def slowmode(self, ctx, seconds: int):
        await ctx.channel.edit(slowmode_delay=seconds)
        await ctx.send(f"⏱️ Slowmode set to {seconds}s.")

    @commands.command()
    @commands.has_permissions(manage_channels=True)
    async def lock(self, ctx):
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
        await ctx.send("🔒 Channel locked.")

    @commands.command()
    @commands.has_permissions(manage_channels=True)
    async def unlock(self, ctx):
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=True)
        await ctx.send("🔓 Channel unlocked.")

async def setup(bot):
    await bot.add_cog(Moderation(bot))
