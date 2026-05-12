import discord
from discord.ext import commands
import json, os, random, asyncio
from datetime import datetime, timezone, timedelta

DATA = "data/giveaways.json"

def load():
    if os.path.exists(DATA):
        with open(DATA) as f:
            return json.load(f)
    return {}

def save(data):
    with open(DATA, "w") as f:
        json.dump(data, f, indent=2)

def parse_duration(s):
    units = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    try:
        return int(s[:-1]) * units[s[-1]]
    except Exception:
        return None

class Giveaway(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.bot.loop.create_task(self.check_giveaways())

    async def check_giveaways(self):
        await self.bot.wait_until_ready()
        while not self.bot.is_closed():
            data = load()
            now = datetime.now(timezone.utc).timestamp()
            to_end = []
            for gid, giveaways in data.items():
                for msg_id, ga in giveaways.items():
                    if not ga.get("ended") and ga.get("end_time", 0) <= now:
                        to_end.append((gid, msg_id, ga))
            for gid, msg_id, ga in to_end:
                await self.end_giveaway_auto(gid, msg_id, ga)
            await asyncio.sleep(10)

    async def end_giveaway_auto(self, gid, msg_id, ga):
        data = load()
        try:
            guild = self.bot.get_guild(int(gid))
            if not guild:
                return
            channel = guild.get_channel(int(ga["channel_id"]))
            if not channel:
                return
            msg = await channel.fetch_message(int(msg_id))
            reaction = discord.utils.get(msg.reactions, emoji="🎉")
            users = [u async for u in reaction.users() if not u.bot] if reaction else []
            data[gid][msg_id]["ended"] = True
            if users:
                winners = random.sample(users, min(ga.get("winners", 1), len(users)))
                winner_mentions = ", ".join(w.mention for w in winners)
                await channel.send(f"🎉 Giveaway ended! Winner(s): {winner_mentions}\nPrize: **{ga['prize']}**")
                data[gid][msg_id]["winner_ids"] = [str(w.id) for w in winners]
            else:
                await channel.send(f"🎉 Giveaway ended with no valid entries. Prize: **{ga['prize']}**")
            save(data)
            embed = msg.embeds[0] if msg.embeds else discord.Embed()
            embed.color = discord.Color.red()
            embed.set_footer(text="Giveaway Ended")
            await msg.edit(embed=embed)
        except Exception as e:
            print(f"Giveaway end error: {e}")

    @commands.command()
    @commands.has_permissions(manage_guild=True)
    async def giveaway(self, ctx, duration: str, winners: int, *, prize: str):
        secs = parse_duration(duration)
        if not secs:
            return await ctx.send("Invalid duration. Use formats like `10s`, `5m`, `1h`, `1d`.")
        end_time = (datetime.now(timezone.utc) + timedelta(seconds=secs)).timestamp()
        embed = discord.Embed(
            title="🎉 GIVEAWAY 🎉",
            description=f"**Prize:** {prize}\n**Winners:** {winners}\nReact with 🎉 to enter!\n**Ends:** <t:{int(end_time)}:R>",
            color=discord.Color.green()
        )
        embed.set_footer(text=f"Hosted by {ctx.author}")
        msg = await ctx.send(embed=embed)
        await msg.add_reaction("🎉")
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid][str(msg.id)] = {
            "prize": prize,
            "winners": winners,
            "end_time": end_time,
            "channel_id": str(ctx.channel.id),
            "host": str(ctx.author.id),
            "ended": False
        }
        save(data)

    @commands.command()
    @commands.has_permissions(manage_guild=True)
    async def endgiveaway(self, ctx, message_id: int):
        data = load()
        gid = str(ctx.guild.id)
        mid = str(message_id)
        if gid not in data or mid not in data[gid]:
            return await ctx.send("Giveaway not found.")
        ga = data[gid][mid]
        if ga.get("ended"):
            return await ctx.send("This giveaway already ended.")
        ga["end_time"] = 0
        save(data)
        await ctx.send("✅ Giveaway will end shortly.")

    @commands.command()
    @commands.has_permissions(manage_guild=True)
    async def reroll(self, ctx, message_id: int):
        data = load()
        gid = str(ctx.guild.id)
        mid = str(message_id)
        if gid not in data or mid not in data[gid]:
            return await ctx.send("Giveaway not found.")
        ga = data[gid][mid]
        try:
            channel = ctx.guild.get_channel(int(ga["channel_id"]))
            msg = await channel.fetch_message(int(mid))
            reaction = discord.utils.get(msg.reactions, emoji="🎉")
            users = [u async for u in reaction.users() if not u.bot] if reaction else []
            if users:
                winners = random.sample(users, min(ga.get("winners", 1), len(users)))
                winner_mentions = ", ".join(w.mention for w in winners)
                await ctx.send(f"🎉 New winner(s): {winner_mentions}! Prize: **{ga['prize']}**")
            else:
                await ctx.send("No valid entries to reroll.")
        except Exception as e:
            await ctx.send(f"Error: {e}")

async def setup(bot):
    await bot.add_cog(Giveaway(bot))
