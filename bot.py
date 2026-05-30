import discord
from discord.ext import commands
from deep_translator import GoogleTranslator
from collections import defaultdict, deque
import datetime

# ===================== SETTINGS =====================

import os
TOKEN = os.environ.get("TOKEN")

MODERATION_LOG_CHANNEL_ID = 1510187130436194355
AUTO_TRANSLATE_CHANNEL_ID  = 1510220084675743804

LANGUAGE_CHANNELS = {
    1510219171424768061: "ar",
    1510219223593517206: "nl",
    1510219366849970347: "es",
    1510219573763244172: "tl",
    1510219061186007181: "he",
    1510219737383174305: "ru",
}

LANG_NAMES = {
    "ar": "Arabic", "nl": "Dutch", "es": "Spanish",
    "tl": "Filipino", "he": "Hebrew", "ru": "Russian"
}

BAD_WORDS = [
    "bitch", "whore", "nigga", "nigger", "faggot",
    "cunt", "slut", "bastard", "asshole",
]

# ===================== STATS STORAGE =====================
# Stores last 5 deleted messages
recent_offenses = deque(maxlen=5)
# Counts offenses per user: { user_id: count }
offense_count = defaultdict(int)

# ===================== BOT SETUP =====================

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ===================== EVENTS =====================

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"✅ Epicenter Bot is online as {bot.user}")

@bot.event
async def on_message(message):
    if message.author.bot:
        return

    # ── FEATURE 1: Bad Word Filter ──────────────────
    content_lower = message.content.lower()
    triggered_word = None

    for word in BAD_WORDS:
        if word in content_lower:
            triggered_word = word
            break

    if triggered_word:
        await message.delete()

        # Save to stats
        offense_count[message.author.id] += 1
        recent_offenses.append({
            "user":    str(message.author),
            "word":    triggered_word,
            "channel": message.channel.name,
            "time":    datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "message": message.content,
        })

        log_channel = bot.get_channel(MODERATION_LOG_CHANNEL_ID)
        if log_channel:
            embed = discord.Embed(
                title="🚫 Forbidden Word Detected",
                color=discord.Color.red()
            )
            embed.add_field(name="User",           value=f"{message.author.mention} (`{message.author}`)", inline=False)
            embed.add_field(name="Channel",        value=message.channel.mention, inline=False)
            embed.add_field(name="Forbidden Word", value=f"`{triggered_word}`", inline=False)
            embed.add_field(name="Message",        value=f"||{message.content}||", inline=False)
            embed.set_footer(text="Epicenter Bot • Auto-Moderation")
            await log_channel.send(embed=embed)

        try:
            await message.author.send(
                f"⚠️ Hey **{message.author.name}**, your message in **Epicenter GunZ** was removed "
                f"because it contained a forbidden word. Please follow the server rules!"
            )
        except discord.Forbidden:
            pass

        return

    # ── FEATURE 2: Auto-Translation ─────────────────
    if message.channel.id in LANGUAGE_CHANNELS:
        src_lang = LANGUAGE_CHANNELS[message.channel.id]
        lang_name = LANG_NAMES.get(src_lang, src_lang.upper())

        try:
            translated = GoogleTranslator(source=src_lang, target="en").translate(message.content)

            if translated and translated.lower() != message.content.lower():
                translate_channel = bot.get_channel(AUTO_TRANSLATE_CHANNEL_ID)
                if translate_channel:
                    embed = discord.Embed(
                        description=f"**{translated}**",
                        color=discord.Color.blue()
                    )
                    embed.set_author(
                        name=message.author.display_name,
                        icon_url=message.author.display_avatar.url
                    )
                    embed.add_field(name="Original", value=message.content, inline=False)
                    embed.add_field(name="Language", value=f"🌐 {lang_name}", inline=True)
                    embed.add_field(name="Channel",  value=message.channel.mention, inline=True)
                    embed.set_footer(text="Epicenter Bot • Auto-Translate")
                    await translate_channel.send(embed=embed)

        except Exception as e:
            print(f"Translation error: {e}")

    await bot.process_commands(message)

# ===================== SLASH COMMAND: /stats =====================

@bot.tree.command(name="stats", description="Show moderation stats: top offenders and recent deleted messages")
async def stats(interaction: discord.Interaction):

    embed = discord.Embed(
        title="📊 Moderation Stats",
        color=discord.Color.orange()
    )

    # ── Top Offenders ──
    if offense_count:
        sorted_offenders = sorted(offense_count.items(), key=lambda x: x[1], reverse=True)[:5]
        offenders_text = ""
        for i, (user_id, count) in enumerate(sorted_offenders, 1):
            user = interaction.guild.get_member(user_id)
            name = user.display_name if user else f"Unknown ({user_id})"
            offenders_text += f"`{i}.` **{name}** — {count} offense{'s' if count > 1 else ''}\n"
        embed.add_field(name="🏴‍☠️ Top Offenders", value=offenders_text, inline=False)
    else:
        embed.add_field(name="🏴‍☠️ Top Offenders", value="No offenses recorded yet.", inline=False)

    # ── Last 5 Deleted Messages ──
    if recent_offenses:
        recent_text = ""
        for offense in reversed(recent_offenses):
            recent_text += (
                f"**{offense['user']}** in `#{offense['channel']}`\n"
                f"Word: `{offense['word']}` • {offense['time']}\n"
                f"Message: ||{offense['message']}||\n\n"
            )
        embed.add_field(name="🗑️ Last 5 Deleted Messages", value=recent_text, inline=False)
    else:
        embed.add_field(name="🗑️ Last 5 Deleted Messages", value="No deleted messages yet.", inline=False)

    embed.set_footer(text="Epicenter Bot • Stats reset on bot restart")
    await interaction.response.send_message(embed=embed, ephemeral=True)

# ===================== RUN =====================
bot.run(TOKEN)