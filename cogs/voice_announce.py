import discord
from discord.ext import commands
from gtts import gTTS
import json, os, asyncio, tempfile, traceback, shutil

DATA = "data/voicelog.json"
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

def load():
    if os.path.exists(DATA):
        with open(DATA) as f:
            return json.load(f)
    return {}

def save(data):
    with open(DATA, "w") as f:
        json.dump(data, f, indent=2)

DEFAULT_JOIN_MSG  = "{name} joined the channel"
DEFAULT_LEAVE_MSG = "{name} left the channel"
DEFAULT_MOVE_MSG  = "{name} moved to {to}"

def format_msg(template, member, before=None, after=None):
    return template \
        .replace("{name}", member.display_name) \
        .replace("{channel}", (after.name if after else (before.name if before else ""))) \
        .replace("{from}", before.name if before else "") \
        .replace("{to}", after.name if after else "")

def generate_tts(text: str, lang: str = "en") -> str:
    tts = gTTS(text=text, lang=lang)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    tts.save(tmp.name)
    return tmp.name

class VoiceAnnounce(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._tts_queues = {}    # guild_id -> asyncio.Queue of (text, lang)
        self._workers   = {}    # guild_id -> task
        self._keepers   = {}    # guild_id -> task (stay-connected loop)

    # ── Internal helpers ──────────────────────────────────────

    def _ensure_worker(self, guild_id: int):
        if guild_id not in self._workers or self._workers[guild_id].done():
            self._tts_queues[guild_id] = asyncio.Queue()
            self._workers[guild_id] = asyncio.create_task(self._tts_worker(guild_id))

    def _ensure_keeper(self, guild_id: int, channel: discord.VoiceChannel):
        if guild_id not in self._keepers or self._keepers[guild_id].done():
            self._keepers[guild_id] = asyncio.create_task(self._stay_connected(guild_id, channel))

    async def _stay_connected(self, guild_id: int, channel: discord.VoiceChannel):
        """Keeps bot permanently connected to the configured voice channel."""
        while True:
            try:
                guild = self.bot.get_guild(guild_id)
                if not guild:
                    break
                # Check if config still enabled
                data = load()
                cfg = data.get(str(guild_id), {})
                if not cfg.get("enabled"):
                    break

                vc = guild.voice_client
                if not vc or not vc.is_connected():
                    try:
                        await channel.connect(reconnect=True)
                        print(f"[TTS] ✅ Reconnected to {channel.name}")
                    except discord.ClientException:
                        pass  # already connecting
                    except Exception as e:
                        print(f"[TTS] Reconnect failed: {e}")
                elif vc.channel.id != channel.id:
                    try:
                        await vc.move_to(channel)
                    except Exception as e:
                        print(f"[TTS] Move failed: {e}")
            except Exception:
                pass
            await asyncio.sleep(5)

    async def _tts_worker(self, guild_id: int):
        """Plays queued TTS messages one by one."""
        while True:
            try:
                text, lang = await self._tts_queues[guild_id].get()
            except Exception:
                break
            try:
                await self._play_tts(guild_id, text, lang)
            except Exception:
                print(f"[TTS] Worker error:\n{traceback.format_exc()}")
            finally:
                self._tts_queues[guild_id].task_done()

    async def _play_tts(self, guild_id: int, text: str, lang: str):
        guild = self.bot.get_guild(guild_id)
        if not guild:
            return
        vc = guild.voice_client
        if not vc or not vc.is_connected():
            print(f"[TTS] Not connected, skipping: {text}")
            return

        # Wait if already playing
        for _ in range(40):
            if not vc.is_playing():
                break
            await asyncio.sleep(0.25)

        # Generate audio
        try:
            audio_path = await asyncio.get_event_loop().run_in_executor(
                None, lambda: generate_tts(text, lang)
            )
        except Exception as e:
            print(f"[TTS] Generation error: {e}")
            return

        done = asyncio.Event()
        def after_play(err):
            if err:
                print(f"[TTS] Playback callback error: {err}")
            try:
                os.remove(audio_path)
            except Exception:
                pass
            done.set()

        try:
            # FFmpegOpusAudio encodes opus inside FFmpeg — no libopus needed
            source = await discord.FFmpegOpusAudio.from_probe(
                audio_path,
                executable=FFMPEG,
                method="fallback"
            )
            vc.play(source, after=after_play)
            print(f"[TTS] ▶ Speaking: \"{text}\"")
        except Exception as e:
            print(f"[TTS] Play error: {type(e).__name__}: {e}")
            try:
                os.remove(audio_path)
            except Exception:
                pass
            return

        try:
            await asyncio.wait_for(done.wait(), timeout=30.0)
        except asyncio.TimeoutError:
            print("[TTS] Playback timeout")

    def queue_tts(self, guild_id: int, text: str, lang: str = "en"):
        if guild_id in self._tts_queues:
            self._tts_queues[guild_id].put_nowait((text, lang))

    async def start_for_guild(self, guild_id: int):
        """Connect to the configured VC and start workers."""
        data = load()
        cfg = data.get(str(guild_id), {})
        if not cfg.get("enabled"):
            return
        ch_id = cfg.get("channel_id")
        if not ch_id:
            return
        guild = self.bot.get_guild(guild_id)
        if not guild:
            return
        channel = guild.get_channel(int(ch_id))
        if not channel or not isinstance(channel, discord.VoiceChannel):
            return
        self._ensure_worker(guild_id)
        self._ensure_keeper(guild_id, channel)

    async def stop_for_guild(self, guild_id: int):
        """Disconnect and stop workers."""
        if guild_id in self._keepers:
            self._keepers[guild_id].cancel()
        if guild_id in self._workers:
            self._workers[guild_id].cancel()
        guild = self.bot.get_guild(guild_id)
        if guild and guild.voice_client:
            try:
                await guild.voice_client.disconnect()
            except Exception:
                pass

    # ── Commands ──────────────────────────────────────────────

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setvoicelog(self, ctx, *, channel_input: str = None):
        if not channel_input:
            vc_list = "\n".join(f"• `{c.name}`" for c in ctx.guild.voice_channels[:10])
            return await ctx.send(
                f"❌ Provide a voice channel name.\n\n**Your voice channels:**\n{vc_list}\n\nExample: `!setvoicelog General`"
            )

        inp = channel_input.strip()
        channel = None
        if inp.startswith("<#") and inp.endswith(">"):
            channel = ctx.guild.get_channel(int(inp[2:-1]))
        elif inp.isdigit():
            channel = ctx.guild.get_channel(int(inp))
        else:
            low = inp.lower()
            for ch in ctx.guild.voice_channels:
                if ch.name.lower() == low or low in ch.name.lower():
                    channel = ch
                    break

        if not channel:
            vc_list = "\n".join(f"• `{c.name}`" for c in ctx.guild.voice_channels[:10])
            return await ctx.send(f"❌ Not found.\n\n**Your voice channels:**\n{vc_list}")
        if not isinstance(channel, discord.VoiceChannel):
            return await ctx.send(f"❌ `{channel.name}` is not a voice channel.")

        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["channel_id"] = str(channel.id)
        data[gid]["enabled"] = True
        save(data)

        # Start persistent connection
        msg = await ctx.send(f"🔄 Connecting to **{channel.name}**...")
        await self.start_for_guild(ctx.guild.id)
        await asyncio.sleep(3)
        vc = ctx.guild.voice_client
        if vc and vc.is_connected():
            await msg.edit(content=(
                f"✅ Bot is now **permanently in {channel.name}**!\n\n"
                f"It will announce every join/leave automatically.\n"
                f"Use `!testvc` to test it."
            ))
        else:
            await msg.edit(content=(
                f"⚠️ Saved, but couldn't connect yet. Make sure the bot has **Connect + Speak** permissions in **{channel.name}**.\n"
                f"Then run `!setvoicelog {channel.name}` again."
            ))

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def disablevoicelog(self, ctx):
        data = load()
        gid = str(ctx.guild.id)
        if gid in data:
            data[gid]["enabled"] = False
            save(data)
        await self.stop_for_guild(ctx.guild.id)
        await ctx.send("✅ Voice announcements disabled. Bot disconnected.")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setvclang(self, ctx, lang: str):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["lang"] = lang
        save(data)
        await ctx.send(f"✅ TTS language set to `{lang}`\n`en` English | `hi` Hindi | `ja` Japanese | `es` Spanish | `fr` French | `ar` Arabic")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setjoinmsg(self, ctx, *, message: str):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["join_msg"] = message
        save(data)
        await ctx.send(f"✅ Join message: **{message}**\nVariables: `{{name}}` `{{channel}}`")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setleavemsg(self, ctx, *, message: str):
        data = load()
        gid = str(ctx.guild.id)
        if gid not in data:
            data[gid] = {}
        data[gid]["leave_msg"] = message
        save(data)
        await ctx.send(f"✅ Leave message: **{message}**")

    @commands.command()
    async def voicelogstatus(self, ctx):
        data = load()
        gid = str(ctx.guild.id)
        cfg = data.get(gid, {})
        vc = ctx.guild.voice_client
        embed = discord.Embed(title="🔊 Voice Announce Status", color=discord.Color.blue())
        embed.add_field(name="Status",    value="✅ Enabled" if cfg.get("enabled") else "❌ Disabled", inline=True)
        embed.add_field(name="Connected", value=f"✅ In **{vc.channel.name}**" if (vc and vc.is_connected()) else "❌ Not connected", inline=True)
        ch_id = cfg.get("channel_id")
        ch = ctx.guild.get_channel(int(ch_id)) if ch_id else None
        embed.add_field(name="Target Channel", value=f"**{ch.name}**" if ch else "Not set", inline=False)
        embed.add_field(name="Language",     value=f"`{cfg.get('lang', 'en')}`", inline=True)
        embed.add_field(name="Join Message",  value=f"`{cfg.get('join_msg', DEFAULT_JOIN_MSG)}`", inline=False)
        embed.add_field(name="Leave Message", value=f"`{cfg.get('leave_msg', DEFAULT_LEAVE_MSG)}`", inline=False)
        await ctx.send(embed=embed)

    @commands.command()
    async def testvc(self, ctx):
        data = load()
        gid = str(ctx.guild.id)
        cfg = data.get(gid, {})
        lang = cfg.get("lang", "en")
        vc = ctx.guild.voice_client
        if not vc or not vc.is_connected():
            return await ctx.send("❌ Bot is not in a voice channel. Run `!setvoicelog <channel>` first.")
        self.queue_tts(ctx.guild.id, f"Hello! This is a test from {ctx.author.display_name}.", lang)
        await ctx.send(f"🔊 Speaking in **{vc.channel.name}**...")

    # ── Events ────────────────────────────────────────────────

    @commands.Cog.listener()
    async def on_ready(self):
        """Reconnect to all configured guilds on startup."""
        await asyncio.sleep(3)
        data = load()
        for gid_str, cfg in data.items():
            if cfg.get("enabled"):
                try:
                    await self.start_for_guild(int(gid_str))
                except Exception as e:
                    print(f"[TTS] on_ready start error for {gid_str}: {e}")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if member.bot:
            return
        data = load()
        gid = str(member.guild.id)
        cfg = data.get(gid, {})
        if not cfg.get("enabled"):
            return
        lang = cfg.get("lang", "en")

        if before.channel is None and after.channel is not None:
            text = format_msg(cfg.get("join_msg", DEFAULT_JOIN_MSG), member, after=after.channel)
            self.queue_tts(member.guild.id, text, lang)

        elif before.channel is not None and after.channel is None:
            text = format_msg(cfg.get("leave_msg", DEFAULT_LEAVE_MSG), member, before=before.channel)
            self.queue_tts(member.guild.id, text, lang)

        elif before.channel != after.channel:
            text = format_msg(cfg.get("move_msg", DEFAULT_MOVE_MSG), member, before=before.channel, after=after.channel)
            self.queue_tts(member.guild.id, text, lang)

async def setup(bot):
    await bot.add_cog(VoiceAnnounce(bot))
