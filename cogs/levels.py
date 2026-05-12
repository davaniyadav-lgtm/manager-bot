import discord
from discord.ext import commands
import json, os, random
from datetime import datetime, timezone, timedelta

DATA = "data/levels.json"
ROLES = "data/levelroles.json"

def load(path, default={}):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default

def save(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

def xp_for_level(level):
    return 5 * (level ** 2) + 50 * level + 100

def get_user(data, gid, uid):
    gid, uid = str(gid), str(uid)
    if gid not in data:
        data[gid] = {}
    if uid not in data[gid]:
        data[gid][uid] = {"xp": 0, "level": 0, "last_xp": None}
    return data[gid][uid]

class Levels(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not message.guild:
            return
        data = load(DATA)
        user = get_user(data, message.guild.id, message.author.id)
        now = datetime.now(timezone.utc)
        last = user.get("last_xp")
        if last:
            last_dt = datetime.fromisoformat(last)
            if (now - last_dt) < timedelta(seconds=60):
                return
        xp_gain = random.randint(15, 25)
        user["xp"] += xp_gain
        user["last_xp"] = now.isoformat()
        level = user["level"]
        while user["xp"] >= xp_for_level(level):
            user["xp"] -= xp_for_level(level)
            level += 1
            user["level"] = level
            save(DATA, data)
            await self.level_up(message, level)
            return
        save(DATA, data)

    async def level_up(self, message, new_level):
        embed = discord.Embed(
            title="🎉 Level Up!",
            description=f"{message.author.mention} reached **Level {new_level}**!",
            color=discord.Color.gold()
        )
        await message.channel.send(embed=embed)
        # Check level roles
        roles_data = load(ROLES)
        gid = str(message.guild.id)
        role_id = roles_data.get(gid, {}).get(str(new_level))
        if role_id:
            role = message.guild.get_role(int(role_id))
            if role:
                try:
                    await message.author.add_roles(role, reason=f"Reached level {new_level}")
                except Exception:
                    pass

    @commands.command()
    async def rank(self, ctx, member: discord.Member = None):
        member = member or ctx.author
        data = load(DATA)
        user = get_user(data, ctx.guild.id, member.id)
        level = user["level"]
        xp = user["xp"]
        needed = xp_for_level(level)
        embed = discord.Embed(title=f"⭐ {member.display_name}'s Rank", color=discord.Color.blurple())
        embed.add_field(name="Level", value=str(level))
        embed.add_field(name="XP", value=f"{xp}/{needed}")
        bar_filled = int((xp / needed) * 10)
        bar = "█" * bar_filled + "░" * (10 - bar_filled)
        embed.add_field(name="Progress", value=f"`[{bar}]`", inline=False)
        await ctx.send(embed=embed)

    @commands.command()
    async def leaderboard(self, ctx):
        data = load(DATA)
        gid = str(ctx.guild.id)
        guild_data = data.get(gid, {})
        sorted_users = sorted(guild_data.items(), key=lambda x: (x[1].get("level", 0), x[1].get("xp", 0)), reverse=True)[:10]
        embed = discord.Embed(title="🏆 Level Leaderboard", color=discord.Color.gold())
        for i, (uid, udata) in enumerate(sorted_users, 1):
            member = ctx.guild.get_member(int(uid))
            name = member.display_name if member else f"Unknown"
            embed.add_field(name=f"#{i} {name}", value=f"Level {udata.get('level', 0)} | {udata.get('xp', 0)} XP", inline=False)
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setlevelrole(self, ctx, level: int, role: discord.Role):
        roles_data = load(ROLES)
        gid = str(ctx.guild.id)
        if gid not in roles_data:
            roles_data[gid] = {}
        roles_data[gid][str(level)] = str(role.id)
        save(ROLES, roles_data)
        await ctx.send(f"✅ Level {level} reward set to {role.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def removelevelrole(self, ctx, level: int):
        roles_data = load(ROLES)
        gid = str(ctx.guild.id)
        if str(level) in roles_data.get(gid, {}):
            del roles_data[gid][str(level)]
            save(ROLES, roles_data)
            await ctx.send(f"✅ Level {level} reward removed.")
        else:
            await ctx.send(f"No role set for level {level}.")

    @commands.command()
    async def levelrewards(self, ctx):
        roles_data = load(ROLES)
        gid = str(ctx.guild.id)
        rewards = roles_data.get(gid, {})
        if not rewards:
            return await ctx.send("No level rewards set.")
        embed = discord.Embed(title="🎁 Level Rewards", color=discord.Color.green())
        for lvl, rid in sorted(rewards.items(), key=lambda x: int(x[0])):
            role = ctx.guild.get_role(int(rid))
            embed.add_field(name=f"Level {lvl}", value=role.mention if role else "Deleted role", inline=False)
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Levels(bot))
