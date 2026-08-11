import logging
import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
from datetime import datetime, timedelta

# ============================================
# 1. Load Environment Variables
# ============================================
load_dotenv()  # 🔑 IMPORTANT!

# ============================================
# 2. Setup Logging
# ============================================
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("MrRobotBot")

# ============================================
# 3. Setup Intents
# ============================================
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ============================================
# 4. Environment Variables
# ============================================
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
VERIFICATION_CHANNEL_ID = int(os.getenv("VERIFICATION_CHANNEL_ID", "0"))
MEMBER_ROLE_ID = int(os.getenv("MEMBER_ROLE_ID", "0"))
SECRET_KEY = os.getenv("SECRET_KEY", "hello_friend")

# Spam Protection
user_attempts = {}
COOLDOWN_SECONDS = 10


# ============================================
# 5. BOT EVENTS
# ============================================

@bot.event
async def on_ready():
    logger.info(f"🟢 Bot is ONLINE as {bot.user}")


@bot.event
async def on_message(message):
    # Ignore bot messages
    if message.author.bot:
        return

    # Check if message in verification channel
    if message.channel.id == VERIFICATION_CHANNEL_ID:
        user_id = message.author.id
        current_time = datetime.now()

        # 🟡 Check Cooldown (Spam Protection)
        if user_id in user_attempts:
            last_attempt = user_attempts[user_id]
            time_diff = (current_time - last_attempt).total_seconds()
            
            if time_diff < COOLDOWN_SECONDS:
                # User on cooldown - ignore and delete
                await message.delete()
                logger.warning(f"⏱️ Cooldown: {message.author} ({user_id}) tried too fast")
                return

        # Update attempt time
        user_attempts[user_id] = current_time

        # 🟢 PASSWORD CORRECT
        if message.content.strip().lower() == SECRET_KEY.lower():
            try:
                # Get role by ID
                role = message.guild.get_role(MEMBER_ROLE_ID)
                
                if role is None:
                    logger.error(f"❌ Role ID {MEMBER_ROLE_ID} not found!")
                    await message.channel.send(
                        "❌ **Error**: Role not found. Contact admin.",
                        delete_after=5
                    )
                    await message.delete()
                    return

                # Check if bot can assign this role (position check)
                if role.position >= message.guild.me.top_role.position:
                    logger.error(f"❌ Bot role too low to assign {role.name}")
                    await message.channel.send(
                        "❌ **Error**: Bot can't assign this role. Contact admin.",
                        delete_after=5
                    )
                    await message.delete()
                    return

                # Assign role
                await message.author.add_roles(role)
                await message.delete()

                # Success Embed
                embed = discord.Embed(
                    title="🟢 ACCESS GRANTED",
                    description=f"Welcome to the system {message.author.mention}!",
                    color=discord.Color.green(),
                )
                embed.set_footer(text="This message will disappear in 5 seconds")

                await message.channel.send(embed=embed, delete_after=5)
                logger.info(
                    f"✅ {message.author} ({user_id}) verified successfully"
                )

            except discord.Forbidden:
                logger.error(
                    f"❌ Missing permissions to add role for {message.author}"
                )
                await message.channel.send(
                    "❌ Error: Missing permissions to add role.",
                    delete_after=5
                )
                await message.delete()

        else:
            # 🔴 PASSWORD WRONG
            logger.warning(
                f"❌ WRONG password attempt by {message.author} ({user_id})"
            )
            await message.delete()

            # Error Embed
            embed = discord.Embed(
                title="🔴 ACCESS DENIED",
                description="Incorrect passphrase. Try again.",
                color=discord.Color.red(),
            )

            await message.channel.send(embed=embed, delete_after=3)

    await bot.process_commands(message)


# ============================================
# 6. ADMIN COMMANDS
# ============================================

@bot.command(name="verify_reset")
@commands.has_permissions(administrator=True)
async def verify_reset(ctx):
    """Admin command - Reset cooldowns"""
    user_attempts.clear()
    embed = discord.Embed(
        title="✅ Cooldowns Reset",
        description="All verification cooldowns cleared!",
        color=discord.Color.green()
    )
    await ctx.send(embed=embed)
    logger.info(f"Cooldowns reset by {ctx.author}")


@bot.command(name="verify_stats")
@commands.has_permissions(administrator=True)
async def verify_stats(ctx):
    """Admin command - Show verification stats"""
    embed = discord.Embed(
        title="📊 Verification Stats",
        description=f"Active cooldowns: {len(user_attempts)}",
        color=discord.Color.blue(),
    )
    await ctx.send(embed=embed)


# ============================================
# 7. RUN BOT
# ============================================

if __name__ == "__main__":  # ✅ FIXED: Double underscores!
    if not DISCORD_TOKEN:
        logger.error("❌ DISCORD_TOKEN not found in .env file!")
        exit(1)

    if VERIFICATION_CHANNEL_ID == 0:
        logger.error("❌ VERIFICATION_CHANNEL_ID not set in .env file!")
        exit(1)

    if MEMBER_ROLE_ID == 0:
        logger.error("❌ MEMBER_ROLE_ID not set in .env file!")
        exit(1)

    logger.info("🚀 Starting bot...")
    bot.run(DISCORD_TOKEN)
