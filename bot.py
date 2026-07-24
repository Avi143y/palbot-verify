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
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
intents = discord.Intents.default()
intents.members = True
intents.message_content = True
bot = commands.Bot(
    command_prefix="!",
    intents=intents
)

@bot.tree.command(name="ping", description="Check if the bot is alive.")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("🏓 Pong!")

@bot.tree.command(
    name="verify",
    description="Verify yourself using your admission letter."
)
async def verify(interaction: discord.Interaction,
                pal: discord.Attachment):
    if not pal.filename.lower().endswith(".pdf"):
        await interaction.response.send_message(
            "❌ Please upload a PDF.",
            ephemeral=True
        )
        return
    await interaction.response.send_message(
        "Upload your Admission Letter PDF within 60 seconds.",
        ephemeral=True
    )

    def check(message):
        return (
            message.author == interaction.user
            and message.channel == interaction.channel
            and len(message.attachments) > 0
        )

    try:
        message = await bot.wait_for(
            "message",
            timeout=60,
            check=check
        )

        # Get the uploaded attachment
        attachment = message.attachments[0]

        # Make sure it's a PDF
        if not attachment.filename.lower().endswith(".pdf"):
            await interaction.followup.send(
                "❌ That isn't a PDF.",
                ephemeral=True
            )
            return

        # Create uploads folder if it doesn't exist
        os.makedirs("uploads", exist_ok=True)

        # Save the PDF
        save_path = f"uploads/{interaction.user.id}.pdf"

        file_bytes = await attachment.read()

        with open(save_path, "wb") as f:
            f.write(file_bytes)

        # Read the PDF
        text = extract_text(save_path)
        details = parse_details(text)

        print("========== PDF ==========")
        print(details)
        print("=========================")
        # Validate the admission letter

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

        # Check if this Discord account is already verified
        if is_discord_verified(interaction.user.id):
            await interaction.followup.send(
                "❌ Your Discord account is already verified.",
                ephemeral=True
            )
            return

        # Check if this Student ID is already linked
        if is_student_verified(details["student_id"]):
            await interaction.followup.send(
                "❌ This Student ID has already been verified.",
                ephemeral=True
            )
            return

        # Save verification to the database
        add_verification(
            interaction.user.id,
            str(interaction.user),
            details["student_id"],
            details["student_name"]
        )

        # Give the Verified role
        role = discord.utils.get(
            interaction.guild.roles,
            name="Verified"
        )

        if role is not None:
            await interaction.user.add_roles(role)

        # Log successful verification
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

        # Delete the uploaded PDF
        if os.path.exists(save_path):
           await message.delete()
           os.remove(save_path)

        # Success message
        await interaction.followup.send(
            f"✅ Verification successful!\n"
            f"Welcome, **{details['student_name']}**!",
            ephemeral=True
        )

    except TimeoutError:
        await interaction.followup.send(
            "⏰ Verification timed out.",
            ephemeral=True
        )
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

    total = total_verified()

    await interaction.response.send_message(
        f"📊 Verified Students: **{total}**"
    )

bot.run(TOKEN)
