import discord
from discord.ext import commands
from discord import app_commands

class Help(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Show all bot commands")
    async def help_slash(self, interaction: discord.Interaction):
        embed = self.build_help_embed()
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="commands", description="Show all bot commands")
    async def commands_slash(self, interaction: discord.Interaction):
        embed = self.build_help_embed()
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="sync", description="Sync slash commands (Admin only)")
    @app_commands.default_permissions(administrator=True)
    async def sync_slash(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(f"✅ Synced {len(synced)} command(s).", ephemeral=True)

    @commands.command(name="help")
    async def help_prefix(self, ctx):
        embed = self.build_help_embed()
        await ctx.send(embed=embed)

    def build_help_embed(self):
        embed = discord.Embed(
            title="🗡️ ZORO MANAGER - Commands",
            description="Use `!` as the default prefix (changeable with `setprefixcmd`)",
            color=discord.Color.green()
        )
        embed.add_field(name="🛡️ Moderation", value="`warn` `whywarn` `modhistory` `kick` `ban` `unban` `mute` `unmute` `purge` `slowmode` `lock` `unlock`", inline=False)
        embed.add_field(name="⚙️ Admin", value="`ping` `status` `securitystatus` `setlog` `setprefixcmd` `sensitivity` `setmute` `setmaxwarn` `automod` `aireplies` `antiraid` `antinuke` `antilink` `securitylogs` `raidlimit` `raidwindow` `nukelimit` `createlimit` `rolecreatelimit`", inline=False)
        embed.add_field(name="📋 Word/Whitelist", value="`whitelist add/remove/list` `addword` `removeword` `wordlist`", inline=False)
        embed.add_field(name="💰 Economy", value="`balance` `daily` `work` `beg` `give` `shop` `buy` `inventory` `rich`", inline=False)
        embed.add_field(name="🎉 Giveaway", value="`giveaway` `endgiveaway` `reroll`", inline=False)
        embed.add_field(name="⭐ Levels", value="`rank` `leaderboard` `setlevelrole` `removelevelrole` `levelrewards`", inline=False)
        embed.add_field(name="🎫 Tickets", value="`setticketcategory` `setticketlog` `setsupportrole` `ticketsetup` `closeticket`", inline=False)
        embed.add_field(name="🔒 Security", value="`securityselftest` (auto: anti-raid, anti-nuke, anti-link events)")
        embed.add_field(name="🔊 Voice", value="`join` `leave` `247` `stop` `vcstatus` `vcdebug`", inline=False)
        embed.add_field(name="📢 Voice Announce", value="`setvoicelog` `disablevoicelog`", inline=False)
        embed.add_field(name="🎨 Imagine", value="`imagine <prompt>` `imagine2 <style> <prompt>` `styles`", inline=False)
        embed.add_field(name="👋 Welcome", value="`setwelcome` `setgoodbye` `setautorole` `setwelcometext` `setgoodbyetext` `welcomevars` `welcomesetup` `testwelcome`", inline=False)
        embed.add_field(name="🔷 Slash Commands", value="`/help` `/commands` `/sync`", inline=False)
        embed.set_footer(text="ZORO MANAGER | Made with ❤️")
        return embed

async def setup(bot):
    await bot.add_cog(Help(bot))
