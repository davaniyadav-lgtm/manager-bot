import discord
from discord.ext import commands
import asyncio
import json, os

DATA = "data/voice.json"

def load():
    if os.path.exists(DATA):
        with open(DATA) as f:
            return json.load(f)
    return {}

def save(data):
    with open(DATA, "w") as f:
        json.dump(data, f, indent=2)

class Voice(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._247 = {}

    @commands.command()
    async def join(self, ctx):
        if not ctx.author.voice:
            return await ctx.send("❌ You need to **join a voice channel first**, then use `!join`.")

        channel = ctx.author.voice.channel

        # Check permissions
        perms = channel.permissions_for(ctx.guild.me)
        if not perms.connect:
            return await ctx.send(
                f"❌ I don't have **Connect** permission in **{channel.name}**.\n"
                f"Ask an admin to allow me in that channel:\n"
                f"> Right-click **{channel.name}** → Edit Channel → Permissions → Add ZXC MANAGER → ✅ Connect + Speak"
            )
        if not perms.speak:
            return await ctx.send(
                f"❌ I don't have **Speak** permission in **{channel.name}**.\n"
                f"Ask an admin to enable it for the ZXC MANAGER role in that channel."
            )

        try:
            if ctx.voice_client:
                await ctx.voice_client.move_to(channel)
            else:
                await asyncio.wait_for(channel.connect(), timeout=15.0)
            await ctx.send(f"✅ Joined **{channel.name}**")
        except asyncio.TimeoutError:
            await ctx.send(f"❌ Timed out trying to join **{channel.name}**. Check bot permissions.")
        except discord.ClientException as e:
            await ctx.send(f"❌ Already connected somewhere. Use `!leave` first.\n`{e}`")
        except Exception as e:
            await ctx.send(f"❌ Could not join **{channel.name}**.\nError: `{e}`")

    @commands.command()
    async def leave(self, ctx):
        if ctx.voice_client:
            await ctx.voice_client.disconnect()
            await ctx.send("👋 Left voice channel.")
        else:
            await ctx.send("❌ I'm not in any voice channel.")

    @commands.command(name="247")
    @commands.has_permissions(manage_guild=True)
    async def stay_247(self, ctx):
        gid = str(ctx.guild.id)
        if not ctx.author.voice:
            return await ctx.send("❌ You must be in a voice channel to enable 24/7.")
        channel = ctx.author.voice.channel
        if gid in self._247:
            del self._247[gid]
            if ctx.voice_client:
                await ctx.voice_client.disconnect()
            data = load()
            data.pop(gid, None)
            save(data)
            return await ctx.send("✅ 24/7 mode disabled.")
        self._247[gid] = channel.id
        data = load()
        data[gid] = {"channel_id": str(channel.id)}
        save(data)
        if not ctx.voice_client:
            try:
                await asyncio.wait_for(channel.connect(), timeout=15.0)
            except Exception as e:
                return await ctx.send(f"❌ Could not join **{channel.name}**: `{e}`")
        await ctx.send(f"✅ 24/7 mode enabled in **{channel.name}**")

    @commands.command()
    async def stop(self, ctx):
        if ctx.voice_client and ctx.voice_client.is_playing():
            ctx.voice_client.stop()
            await ctx.send("⏹️ Stopped playback.")
        else:
            await ctx.send("❌ Nothing is playing.")

    @commands.command()
    async def vcstatus(self, ctx):
        vc = ctx.voice_client
        if not vc:
            return await ctx.send("❌ Not connected to a voice channel.")
        embed = discord.Embed(title="🔊 Voice Status", color=discord.Color.blue())
        embed.add_field(name="Channel", value=vc.channel.name)
        embed.add_field(name="Playing", value="Yes" if vc.is_playing() else "No")
        embed.add_field(name="Paused", value="Yes" if vc.is_paused() else "No")
        embed.add_field(name="24/7", value="✅" if str(ctx.guild.id) in self._247 else "❌")
        await ctx.send(embed=embed)

    @commands.command()
    async def vccheck(self, ctx):
        """Check bot voice permissions in your current channel"""
        if not ctx.author.voice:
            return await ctx.send("❌ Join a voice channel first, then run `!vccheck`.")
        channel = ctx.author.voice.channel
        perms = channel.permissions_for(ctx.guild.me)
        embed = discord.Embed(
            title=f"🔍 Voice Permission Check — {channel.name}",
            color=discord.Color.green() if (perms.connect and perms.speak) else discord.Color.red()
        )
        embed.add_field(name="Connect", value="✅" if perms.connect else "❌ MISSING", inline=True)
        embed.add_field(name="Speak",   value="✅" if perms.speak   else "❌ MISSING", inline=True)
        embed.add_field(name="Use Voice Activity", value="✅" if perms.use_voice_activation else "❌ MISSING", inline=True)

        if perms.connect and perms.speak:
            embed.set_footer(text="✅ All good! Use !join to connect.")
        else:
            embed.set_footer(text="❌ Fix missing permissions → right-click channel → Edit Channel → Permissions")
        await ctx.send(embed=embed)

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def vcdebug(self, ctx):
        embed = discord.Embed(title="🔧 Voice Debug", color=discord.Color.orange())
        vcs = [(g.name, vc.channel.name) for g in self.bot.guilds for vc in [g.voice_client] if vc]
        embed.description = "\n".join(f"**{g}**: {ch}" for g, ch in vcs) if vcs else "No active voice connections."
        await ctx.send(embed=embed)

    @commands.Cog.listener()
    async def on_ready(self):
        data = load()
        for gid, d in data.items():
            guild = self.bot.get_guild(int(gid))
            if guild:
                channel = guild.get_channel(int(d["channel_id"]))
                if channel and not guild.voice_client:
                    try:
                        await channel.connect()
                        self._247[gid] = int(d["channel_id"])
                    except Exception:
                        pass

async def setup(bot):
    await bot.add_cog(Voice(bot))
