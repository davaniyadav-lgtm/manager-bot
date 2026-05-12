import discord
from discord.ext import commands
import json, os, random
from datetime import datetime, timezone, timedelta

DATA = "data/economy.json"

def load():
    if os.path.exists(DATA):
        with open(DATA) as f:
            return json.load(f)
    return {}

def save(data):
    with open(DATA, "w") as f:
        json.dump(data, f, indent=2)

def get_user(data, gid, uid):
    gid, uid = str(gid), str(uid)
    if gid not in data:
        data[gid] = {}
    if uid not in data[gid]:
        data[gid][uid] = {"balance": 0, "last_daily": None, "last_work": None, "last_beg": None, "inventory": []}
    return data[gid][uid]

SHOP_ITEMS = {
    "fishingrod": {"price": 500, "desc": "Used to fish for coins"},
    "pickaxe": {"price": 800, "desc": "Mine for extra coins"},
    "shield": {"price": 1200, "desc": "Protects your coins"},
    "sword": {"price": 1000, "desc": "Rob other users"},
    "laptop": {"price": 2000, "desc": "Work from home bonus"},
}

class Economy(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    async def balance(self, ctx, member: discord.Member = None):
        member = member or ctx.author
        data = load()
        user = get_user(data, ctx.guild.id, member.id)
        embed = discord.Embed(title=f"💰 {member.display_name}'s Balance", color=discord.Color.gold())
        embed.add_field(name="Coins", value=f"🪙 {user['balance']:,}")
        await ctx.send(embed=embed)

    @commands.command()
    async def daily(self, ctx):
        data = load()
        user = get_user(data, ctx.guild.id, ctx.author.id)
        now = datetime.now(timezone.utc)
        last = user.get("last_daily")
        if last:
            last_dt = datetime.fromisoformat(last)
            if (now - last_dt) < timedelta(hours=24):
                remaining = timedelta(hours=24) - (now - last_dt)
                hrs, rem = divmod(int(remaining.total_seconds()), 3600)
                mins = rem // 60
                return await ctx.send(f"⏳ Daily already claimed! Come back in {hrs}h {mins}m.")
        reward = random.randint(100, 500)
        user["balance"] += reward
        user["last_daily"] = now.isoformat()
        save(data)
        await ctx.send(f"✅ You claimed your daily reward of 🪙 **{reward}** coins!")

    @commands.command()
    async def work(self, ctx):
        data = load()
        user = get_user(data, ctx.guild.id, ctx.author.id)
        now = datetime.now(timezone.utc)
        last = user.get("last_work")
        if last:
            last_dt = datetime.fromisoformat(last)
            if (now - last_dt) < timedelta(hours=1):
                remaining = timedelta(hours=1) - (now - last_dt)
                mins = int(remaining.total_seconds() // 60)
                return await ctx.send(f"⏳ You need to rest! Come back in {mins}m.")
        bonus = 1.5 if "laptop" in user.get("inventory", []) else 1.0
        reward = int(random.randint(50, 200) * bonus)
        user["balance"] += reward
        user["last_work"] = now.isoformat()
        save(data)
        jobs = ["coded a website", "delivered pizza", "fixed some bugs", "drove a taxi", "cleaned offices"]
        await ctx.send(f"💼 You {random.choice(jobs)} and earned 🪙 **{reward}** coins!")

    @commands.command()
    async def beg(self, ctx):
        data = load()
        user = get_user(data, ctx.guild.id, ctx.author.id)
        now = datetime.now(timezone.utc)
        last = user.get("last_beg")
        if last:
            last_dt = datetime.fromisoformat(last)
            if (now - last_dt) < timedelta(minutes=5):
                remaining = timedelta(minutes=5) - (now - last_dt)
                secs = int(remaining.total_seconds())
                return await ctx.send(f"⏳ You begged recently! Wait {secs}s.")
        if random.random() < 0.7:
            reward = random.randint(1, 50)
            user["balance"] += reward
            user["last_beg"] = now.isoformat()
            save(data)
            await ctx.send(f"🙏 Someone took pity on you and gave you 🪙 **{reward}** coins!")
        else:
            user["last_beg"] = now.isoformat()
            save(data)
            await ctx.send("😔 Nobody gave you anything this time.")

    @commands.command()
    async def give(self, ctx, member: discord.Member, amount: int):
        if amount <= 0:
            return await ctx.send("Amount must be positive.")
        data = load()
        giver = get_user(data, ctx.guild.id, ctx.author.id)
        receiver = get_user(data, ctx.guild.id, member.id)
        if giver["balance"] < amount:
            return await ctx.send("❌ You don't have enough coins.")
        giver["balance"] -= amount
        receiver["balance"] += amount
        save(data)
        await ctx.send(f"✅ {ctx.author.mention} gave 🪙 **{amount}** coins to {member.mention}!")

    @commands.command()
    async def shop(self, ctx):
        embed = discord.Embed(title="🛒 Shop", color=discord.Color.green())
        for item, info in SHOP_ITEMS.items():
            embed.add_field(name=f"{item.title()} - 🪙 {info['price']:,}", value=info["desc"], inline=False)
        await ctx.send(embed=embed)

    @commands.command()
    async def buy(self, ctx, *, item: str):
        item = item.lower()
        if item not in SHOP_ITEMS:
            return await ctx.send(f"❌ Item `{item}` not found. Check the `shop`.")
        data = load()
        user = get_user(data, ctx.guild.id, ctx.author.id)
        price = SHOP_ITEMS[item]["price"]
        if user["balance"] < price:
            return await ctx.send(f"❌ You need 🪙 {price:,} coins. You have 🪙 {user['balance']:,}.")
        if item in user.get("inventory", []):
            return await ctx.send(f"❌ You already own a **{item}**.")
        user["balance"] -= price
        user.setdefault("inventory", []).append(item)
        save(data)
        await ctx.send(f"✅ You bought a **{item.title()}** for 🪙 {price:,} coins!")

    @commands.command()
    async def inventory(self, ctx, member: discord.Member = None):
        member = member or ctx.author
        data = load()
        user = get_user(data, ctx.guild.id, member.id)
        inv = user.get("inventory", [])
        embed = discord.Embed(title=f"🎒 {member.display_name}'s Inventory", color=discord.Color.purple())
        embed.description = ", ".join(f"**{i.title()}**" for i in inv) if inv else "Empty"
        await ctx.send(embed=embed)

    @commands.command()
    async def rich(self, ctx):
        data = load()
        gid = str(ctx.guild.id)
        guild_data = data.get(gid, {})
        sorted_users = sorted(guild_data.items(), key=lambda x: x[1].get("balance", 0), reverse=True)[:10]
        embed = discord.Embed(title="💎 Richest Members", color=discord.Color.gold())
        for i, (uid, udata) in enumerate(sorted_users, 1):
            member = ctx.guild.get_member(int(uid))
            name = member.display_name if member else f"Unknown ({uid})"
            embed.add_field(name=f"#{i} {name}", value=f"🪙 {udata.get('balance', 0):,}", inline=False)
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Economy(bot))
