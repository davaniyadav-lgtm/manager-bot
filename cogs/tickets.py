import discord
from discord.ext import commands
import json, os

DATA = "data/tickets.json"
CFG = "data/ticketconfig.json"

def load(path, default={}):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default

def save(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

class TicketView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Open Ticket", style=discord.ButtonStyle.green, emoji="🎫", custom_id="open_ticket")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        cfg = load(CFG)
        gid = str(interaction.guild.id)
        gcfg = cfg.get(gid, {})
        category_id = gcfg.get("category")
        support_role_id = gcfg.get("support_role")

        category = interaction.guild.get_channel(int(category_id)) if category_id else None
        existing = discord.utils.get(interaction.guild.text_channels, name=f"ticket-{interaction.user.name.lower()}")
        if existing:
            return await interaction.response.send_message(f"You already have a ticket: {existing.mention}", ephemeral=True)

        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        }
        if support_role_id:
            support_role = interaction.guild.get_role(int(support_role_id))
            if support_role:
                overwrites[support_role] = discord.PermissionOverwrite(read_messages=True, send_messages=True)

        channel = await interaction.guild.create_text_channel(
            f"ticket-{interaction.user.name}",
            category=category,
            overwrites=overwrites
        )
        embed = discord.Embed(
            title="🎫 Support Ticket",
            description=f"Welcome {interaction.user.mention}!\nPlease describe your issue and staff will assist you.\nUse `closeticket` to close this ticket.",
            color=discord.Color.green()
        )
        await channel.send(embed=embed)
        tickets = load(DATA)
        if gid not in tickets:
            tickets[gid] = {}
        tickets[gid][str(channel.id)] = {"user_id": str(interaction.user.id), "open": True}
        save(DATA, tickets)
        await interaction.response.send_message(f"✅ Ticket created: {channel.mention}", ephemeral=True)

        log_channel_id = gcfg.get("log_channel")
        if log_channel_id:
            log_ch = interaction.guild.get_channel(int(log_channel_id))
            if log_ch:
                log_embed = discord.Embed(title="📋 Ticket Opened", color=discord.Color.blue())
                log_embed.add_field(name="User", value=interaction.user.mention)
                log_embed.add_field(name="Channel", value=channel.mention)
                await log_ch.send(embed=log_embed)

class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setticketcategory(self, ctx, category: discord.CategoryChannel):
        cfg = load(CFG)
        gid = str(ctx.guild.id)
        if gid not in cfg:
            cfg[gid] = {}
        cfg[gid]["category"] = str(category.id)
        save(CFG, cfg)
        await ctx.send(f"✅ Ticket category set to **{category.name}**")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setticketlog(self, ctx, channel: discord.TextChannel):
        cfg = load(CFG)
        gid = str(ctx.guild.id)
        if gid not in cfg:
            cfg[gid] = {}
        cfg[gid]["log_channel"] = str(channel.id)
        save(CFG, cfg)
        await ctx.send(f"✅ Ticket log set to {channel.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def setsupportrole(self, ctx, role: discord.Role):
        cfg = load(CFG)
        gid = str(ctx.guild.id)
        if gid not in cfg:
            cfg[gid] = {}
        cfg[gid]["support_role"] = str(role.id)
        save(CFG, cfg)
        await ctx.send(f"✅ Support role set to {role.mention}")

    @commands.command()
    @commands.has_permissions(administrator=True)
    async def ticketsetup(self, ctx, *, title="Open a Support Ticket"):
        embed = discord.Embed(
            title="🎫 Support Tickets",
            description=f"{title}\n\nClick the button below to open a ticket.",
            color=discord.Color.blue()
        )
        await ctx.send(embed=embed, view=TicketView())

    @commands.command()
    @commands.has_permissions(manage_channels=True)
    async def closeticket(self, ctx):
        tickets = load(DATA)
        gid = str(ctx.guild.id)
        cid = str(ctx.channel.id)
        if gid in tickets and cid in tickets[gid]:
            tickets[gid][cid]["open"] = False
            save(DATA, tickets)
            await ctx.send("🔒 Closing ticket in 5 seconds...")
            import asyncio
            await asyncio.sleep(5)
            await ctx.channel.delete()
        else:
            await ctx.send("❌ This is not a ticket channel.")

async def setup(bot):
    bot.add_view(TicketView())
    await bot.add_cog(Tickets(bot))
