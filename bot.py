import discord
from discord import app_commands
from discord.ext import commands
import os
from database import (
    is_discord_verified,
    is_student_verified,
    add_verification,
    get_by_student_id,
    get_by_discord_id,
    remove_verification,
    total_verified
)
from dotenv import load_dotenv
from verifier import extract_text, parse_details
VERIFY_CHANNEL_NAME = "verify"
LOG_CHANNEL_NAME = "verification-logs"
STAFF_ROLE = "mimosas"
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(
    command_prefix="!",
    intents=intents
)
def is_staff(member: discord.Member):
    return any(role.name == STAFF_ROLE for role in member.roles)

@bot.tree.command(name="ping", description="Check if the bot is alive.")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("🏓 Pong!")

@bot.tree.command(
    name="verify",
    description="Verify yourself using your SRMJCCA Admission Letter."
)
async def verify(
    interaction: discord.Interaction,
    pal: discord.Attachment
):
    if role:
        try:
            await interaction.user.add_roles(role)
        except discord.Forbidden:
            await interaction.followup.send(
            "❌ I don't have permission to assign the Verified role.",
            ephemeral=True
        )
        return

    # Make sure it's a PDF
    if not pal.filename.lower().endswith(".pdf"):
        await interaction.response.send_message(
            "❌ Please upload a PDF.",
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)

    os.makedirs("uploads", exist_ok=True)

    save_path = f"uploads/{interaction.user.id}.pdf"

    try:
        # Save uploaded PDF
        await pal.save(save_path)

        # Read PDF
        text = extract_text(save_path)
        details = parse_details(text)

        print("========== PDF ==========")
        print(details)
        print("=========================")

        # Validate admission letter
        if not details.get("valid_university"):
            await interaction.followup.send(
                "❌ This doesn't appear to be an SRMJCCA admission letter.",
                ephemeral=True
            )
            return

        if not details.get("student_name"):
            await interaction.followup.send(
                "❌ Couldn't find the student name.",
                ephemeral=True
            )
            return

        if not details.get("student_id"):
            await interaction.followup.send(
                "❌ Couldn't find the Student ID.",
                ephemeral=True
            )
            return

        # Duplicate checks
        if is_discord_verified(interaction.user.id):
            await interaction.followup.send(
                "❌ Your Discord account is already verified.",
                ephemeral=True
            )
            return

        if is_student_verified(details["student_id"]):
            await interaction.followup.send(
                "❌ This Student ID has already been verified.",
                ephemeral=True
            )
            return

        # Save to database
        add_verification(
            interaction.user.id,
            str(interaction.user),
            details["student_id"],
            details["student_name"]
        )

        # Give Verified role
        role = discord.utils.get(
            interaction.guild.roles,
            name="Verified"
        )

        if role:
            await interaction.user.add_roles(role)

        # Log verification
        log_channel = discord.utils.get(
            interaction.guild.text_channels,
            name=LOG_CHANNEL_NAME
        )

        if log_channel:
            embed = discord.Embed(
                title="✅ New Verification",
                color=discord.Color.green()
            )

            embed.add_field(
                name="Student",
                value=details["student_name"],
                inline=False
            )

            embed.add_field(
                name="Student ID",
                value=details["student_id"],
                inline=False
            )

            embed.add_field(
                name="Discord",
                value=interaction.user.mention,
                inline=False
            )

            await log_channel.send(embed=embed)

        await interaction.followup.send(
            f"✅ Verification successful!\n"
            f"Welcome, **{details['student_name']}**!",
            ephemeral=True
        )

    except Exception:
        traceback.print_exc()

        await interaction.followup.send(
            "❌ An error occurred while processing your verification.",
            ephemeral=True
        )

    finally:
        if os.path.exists(save_path):
            os.remove(save_path)
@bot.tree.command(
    name="lookup",
    description="Look up a verified student."
)
async def lookup(
    interaction: discord.Interaction,
    student_id: str | None = None,
    member: discord.Member | None = None
):
    if not is_staff(interaction.user):
        await interaction.response.send_message(
            "❌ You don't have permission.",
            ephemeral=True
        )
        return

    if student_id:
        data = get_by_student_id(student_id)

    elif member:
        data = get_by_discord_id(member.id)

    else:
        await interaction.response.send_message(
            "Provide either a Student ID or a Discord member.",
            ephemeral=True
        )
        return

    if data is None:
        await interaction.response.send_message(
            "❌ Student not found.",
            ephemeral=True
        )
        return

    discord_id, username, sid, name, verified = data

    embed = discord.Embed(
        title="Student Lookup",
        color=discord.Color.blurple()
    )

    embed.add_field(name="Student", value=name, inline=False)
    embed.add_field(name="Student ID", value=sid, inline=False)
    embed.add_field(name="Discord", value=f"<@{discord_id}>", inline=False)
    embed.add_field(name="Verified At", value=verified, inline=False)

    await interaction.response.send_message(
        embed=embed,
        ephemeral=True
    )
@bot.tree.command(
    name="unverify",
    description="Remove a user's verification."
)
async def unverify(
    interaction: discord.Interaction,
    member: discord.Member
):
    if role:
        try:
            await member.remove_roles(role)
        except discord.Forbidden:
            await interaction.response.send_message(
            "❌ I don't have permission to remove the Verified role.",
            ephemeral=True
        )
        return

    data = get_by_discord_id(member.id)

    if data is None:
        await interaction.response.send_message(
            "❌ User isn't verified.",
            ephemeral=True
        )
        return

    role = discord.utils.get(
        interaction.guild.roles,
        name="Verified"
    )

    if role:
        await member.remove_roles(role)

    remove_verification(member.id)

    log_channel = discord.utils.get(
        interaction.guild.text_channels,
        name=LOG_CHANNEL_NAME
    )

    if log_channel:
        embed = discord.Embed(
            title="❌ Verification Removed",
            color=discord.Color.red()
        )

        embed.add_field(
            name="Student",
            value=data[3],
            inline=False
        )

        embed.add_field(
            name="Student ID",
            value=data[2],
            inline=False
        )

        embed.add_field(
            name="Removed By",
            value=interaction.user.mention,
            inline=False
        )

        await log_channel.send(embed=embed)

    await interaction.response.send_message(
        f"✅ {member.mention} has been unverified.",
        ephemeral=True
    )

@bot.event
async def on_ready():
    synced = await bot.tree.sync()

    print(f"Logged in as {bot.user}")
    print(f"Synced {len(synced)} slash commands.")

@bot.tree.command(
    name="stats",
    description="Verification statistics."
)
async def stats(interaction: discord.Interaction):
    if not is_staff(interaction.user):
        await interaction.response.send_message(
            "❌ You don't have permission to use this command.",
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        f"📊 Total verified students: **{total_verified()}**",
        ephemeral=True
    )

import traceback

@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: discord.app_commands.AppCommandError
):
    traceback.print_exception(
        type(error),
        error,
        error.__traceback__
    )

    try:
        if interaction.response.is_done():
            await interaction.followup.send(
                "❌ Something went wrong.",
                ephemeral=True
            )
        else:
            await interaction.response.send_message(
                "❌ Something went wrong.",
                ephemeral=True
            )
    except Exception:
        pass

bot.run(TOKEN)
import discord
from discord.ext import commands
import os
from database import (
    is_discord_verified,
    is_student_verified,
    add_verification,
    get_by_student_id,
    get_by_discord_id,
    remove_verification,
    total_verified
)
from dotenv import load_dotenv
from verifier import extract_text, parse_details
VERIFY_CHANNEL_NAME = "verify"
LOG_CHANNEL_NAME = "verification-logs"
STAFF_ROLE = "mimosas"
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(
    command_prefix="!",
    intents=intents
)
def is_staff(member: discord.Member):
    return any(role.name == STAFF_ROLE for role in member.roles)

@bot.tree.command(name="ping", description="Check if the bot is alive.")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("🏓 Pong!")

@bot.tree.command(
    name="verify",
    description="Verify yourself using your SRMJCCA Admission Letter."
)
async def verify(
    interaction: discord.Interaction,
    pal: discord.Attachment
):
    # Restrict to the verification channel
    if interaction.channel.name != VERIFY_CHANNEL_NAME:
        await interaction.response.send_message(
            f"❌ Please use #{VERIFY_CHANNEL_NAME} to verify.",
            ephemeral=True
        )
        return

    # Make sure it's a PDF
    if not pal.filename.lower().endswith(".pdf"):
        await interaction.response.send_message(
            "❌ Please upload a PDF.",
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)

    os.makedirs("uploads", exist_ok=True)

    save_path = f"uploads/{interaction.user.id}.pdf"

    try:
        # Save uploaded PDF
        await pal.save(save_path)

        # Read PDF
        text = extract_text(save_path)
        details = parse_details(text)

        print("========== PDF ==========")
        print(details)
        print("=========================")

        # Validate admission letter
        if not details.get("valid_university"):
            await interaction.followup.send(
                "❌ This doesn't appear to be an SRMJCCA admission letter.",
                ephemeral=True
            )
            return

        if not details.get("student_name"):
            await interaction.followup.send(
                "❌ Couldn't find the student name.",
                ephemeral=True
            )
            return

        if not details.get("student_id"):
            await interaction.followup.send(
                "❌ Couldn't find the Student ID.",
                ephemeral=True
            )
            return

        # Duplicate checks
        if is_discord_verified(interaction.user.id):
            await interaction.followup.send(
                "❌ Your Discord account is already verified.",
                ephemeral=True
            )
            return

        if is_student_verified(details["student_id"]):
            await interaction.followup.send(
                "❌ This Student ID has already been verified.",
                ephemeral=True
            )
            return

        # Save to database
        add_verification(
            interaction.user.id,
            str(interaction.user),
            details["student_id"],
            details["student_name"]
        )

        # Give Verified role
        role = discord.utils.get(
            interaction.guild.roles,
            name="Verified"
        )

        if role:
            await interaction.user.add_roles(role)

        # Log verification
        log_channel = discord.utils.get(
            interaction.guild.text_channels,
            name=LOG_CHANNEL_NAME
        )

        if log_channel:
            embed = discord.Embed(
                title="✅ New Verification",
                color=discord.Color.green()
            )

            embed.add_field(
                name="Student",
                value=details["student_name"],
                inline=False
            )

            embed.add_field(
                name="Student ID",
                value=details["student_id"],
                inline=False
            )

            embed.add_field(
                name="Discord",
                value=interaction.user.mention,
                inline=False
            )

            await log_channel.send(embed=embed)

        await interaction.followup.send(
            f"✅ Verification successful!\n"
            f"Welcome, **{details['student_name']}**!",
            ephemeral=True
        )

    except Exception as e:
        print(e)

        await interaction.followup.send(
            "❌ An error occurred while processing your verification.",
            ephemeral=True
        )

    finally:
        if os.path.exists(save_path):
            os.remove(save_path)
@bot.tree.command(
    name="lookup",
    description="Look up a verified student."
)
@discord.app_commands.default_permissions(administrator=True)
async def lookup(
    interaction: discord.Interaction,
    student_id: str | None = None,
    member: discord.Member | None = None
):
    if not is_staff(interaction.user):
        await interaction.response.send_message(
            "❌ You don't have permission.",
            ephemeral=True
        )
        return   
    return
    if student_id:
        data = get_by_student_id(student_id)

    elif member:
        data = get_by_discord_id(member.id)

    else:
        await interaction.response.send_message(
            "Provide either a Student ID or a Discord member.",
            ephemeral=True
        )
        return

    if data is None:
        await interaction.response.send_message(
            "❌ Student not found.",
            ephemeral=True
        )
        return

    discord_id, username, sid, name, verified = data

    embed = discord.Embed(
        title="Student Lookup",
        color=discord.Color.blurple()
    )

    embed.add_field(name="Student", value=name, inline=False)
    embed.add_field(name="Student ID", value=sid, inline=False)
    embed.add_field(name="Discord", value=f"<@{discord_id}>", inline=False)
    embed.add_field(name="Verified At", value=verified, inline=False)

    await interaction.response.send_message(
        embed=embed,
        ephemeral=True
    )
@bot.tree.command(
    name="unverify",
    description="Remove a user's verification."
)
@discord.app_commands.default_permissions(administrator=True)
async def unverify(
    interaction: discord.Interaction,
    member: discord.Member
):
    if not is_staff(interaction.user):
        await interaction.response.send_message(
        "❌ You don't have permission to use this command.",
        ephemeral=True
    )
    return
    data = get_by_discord_id(member.id)

    if data is None:
        await interaction.response.send_message(
            "❌ User isn't verified.",
            ephemeral=True
        )
        return

    role = discord.utils.get(
        interaction.guild.roles,
        name="Verified"
    )

    if role:
        await member.remove_roles(role)

    remove_verification(member.id)

    log_channel = discord.utils.get(
        interaction.guild.text_channels,
        name=LOG_CHANNEL_NAME
    )

    if log_channel:

        embed = discord.Embed(
            title="❌ Verification Removed",
            color=discord.Color.red()
        )

        embed.add_field(
            name="Student",
            value=data[3],
            inline=False
        )

        embed.add_field(
            name="Student ID",
            value=data[2],
            inline=False
        )

        embed.add_field(
            name="Removed By",
            value=interaction.user.mention,
            inline=False
        )

        await log_channel.send(embed=embed)

    await interaction.response.send_message(
        f"✅ {member.mention} has been unverified.",
        ephemeral=True
    )

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Logged in as {bot.user}")
    print("Slash commands synced!")

@bot.tree.command(
    name="stats",
    description="Verification statistics."
)
async def stats(interaction: discord.Interaction):
    if not is_staff(interaction.user):
        await interaction.response.send_message(
        "❌ You don't have permission to use this command.",
        ephemeral=True
    )
    return

    total = total_verified()

    await interaction.response.send_message(
        f"📊 Verified Students: **{total}**"
    )

@bot.tree.error
async def on_app_command_error(
    interaction: discord.Interaction,
    error: discord.app_commands.AppCommandError
):
    print(error)

    if interaction.response.is_done():
        await interaction.followup.send(
            "❌ Something went wrong.",
            ephemeral=True
        )
    else:
        await interaction.response.send_message(
            "❌ Something went wrong.",
            ephemeral=True
        )

bot.run(TOKEN)
