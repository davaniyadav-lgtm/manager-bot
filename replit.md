# ZORO MANAGER - Discord Bot

## Overview
A full-featured Discord management bot built with discord.py.

## Architecture
- `main.py` — Entry point, loads all cogs, handles prefix per-guild
- `cogs/` — All bot features as individual cog files

## Cogs
| File | Commands |
|------|----------|
| moderation.py | warn, whywarn, modhistory, kick, ban, unban, mute, unmute, purge, slowmode, lock, unlock + automod on_message |
| admin.py | ping, status, securitystatus, setlog, setprefixcmd, sensitivity, setmute, setmaxwarn, automod, aireplies, antiraid, antinuke, antilink, securitylogs, raidlimit, raidwindow, nukelimit, createlimit, rolecreatelimit, whitelist, addword, removeword, wordlist |
| economy.py | balance, daily, work, beg, give, shop, buy, inventory, rich |
| giveaway.py | giveaway, endgiveaway, reroll |
| levels.py | rank, leaderboard, setlevelrole, removelevelrole, levelrewards |
| tickets.py | setticketcategory, setticketlog, setsupportrole, ticketsetup, closeticket |
| security.py | securityselftest + anti-raid/nuke/link events |
| voice.py | join, leave, 247, stop, vcstatus, vcdebug |
| voice_announce.py | setvoicelog, disablevoicelog |
| imagine.py | imagine, imagine2, styles |
| welcome.py | setwelcome, setgoodbye, setautorole, setwelcometext, setgoodbyetext, welcomevars, welcomesetup, testwelcome |
| help.py | /help, /commands, /sync (slash commands) + !help prefix |

## Data Files (auto-created)
- `data/moderation.json` — Mod settings, warns, config per guild
- `data/modhistory.json` — Mod action history
- `data/prefixes.json` — Custom prefixes per guild
- `data/economy.json` — Economy balances and cooldowns
- `data/giveaways.json` — Active/ended giveaways
- `data/levels.json` — XP and levels per user
- `data/levelroles.json` — Level role rewards
- `data/tickets.json` — Ticket data
- `data/ticketconfig.json` — Ticket config per guild
- `data/voice.json` — 24/7 voice channel settings
- `data/voicelog.json` — Voice activity log config
- `data/welcome.json` — Welcome/goodbye config

## Secrets
- `DISCORD_TOKEN` — Bot token (stored in Replit Secrets)

## Workflow
- Name: "ZORO Manager Bot"
- Command: `python main.py`
- Type: console (runs 24/7)

## Default Prefix
`!` — changeable per server with `!setprefixcmd <prefix>`
