"""Discord-bot met een knop die een build & deploy van production start (Jira RI2627G01-644)."""

import json
import os
import time
import urllib.request

import discord

TOKEN = os.environ["DISCORD_BOT_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])
BRANCH = os.environ["DEV_BRANCH"]
# De Generic Webhook Trigger van Jenkins, dezelfde die GitHub bij een push aanroept
WEBHOOK_URL = os.environ["JENKINS_WEBHOOK_URL"]

# Na een klik is de knop 10 minuten geblokkeerd (een build duurt ~6,5 min), tegen spammen
COOLDOWN_SECONDS = 600
last_build = 0.0


def start_build():
    # We doen alsof GitHub een push op de branch meldt -> Jenkins start de pipeline
    data = json.dumps({"ref": f"refs/heads/{BRANCH}"}).encode()
    request = urllib.request.Request(WEBHOOK_URL, data=data, headers={"Content-Type": "application/json"})
    urllib.request.urlopen(request, timeout=10)


class BuildButtons(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # knop blijft werken, ook na een herstart van de bot

    @discord.ui.button(label="Build & deploy", emoji="🚀", style=discord.ButtonStyle.success, custom_id="build")
    async def build(self, interaction: discord.Interaction, button: discord.ui.Button):
        global last_build

        wait = int(COOLDOWN_SECONDS - (time.time() - last_build))
        if wait > 0:
            await interaction.response.send_message(
                f"⏳ Er is net een build gestart, probeer opnieuw over {wait // 60 + 1} min.", ephemeral=True
            )
            return

        try:
            start_build()
        except Exception:
            await interaction.response.send_message("❌ Jenkins is niet bereikbaar.", ephemeral=True)
            return

        last_build = time.time()
        # ephemeral: enkel wie klikt ziet dit antwoord, zo blijft het kanaal leeg
        await interaction.response.send_message(f"🚀 Build van `{BRANCH}` gestart.", ephemeral=True)


class BuildBot(discord.Client):
    async def setup_hook(self):
        self.add_view(BuildButtons())  # knoppen van oude berichten terug koppelen

    async def on_ready(self):
        channel = await self.fetch_channel(CHANNEL_ID)

        # Staat ons knop-bericht er al? Dan niet opnieuw posten.
        async for message in channel.history(limit=20):
            if message.author == self.user and message.embeds:
                return

        embed = discord.Embed(
            title="🛠️ RISE Buildserver",
            description=f"Klik op de knop om de **`{BRANCH}`**-branch te builden en te deployen.\n"
                        "Het resultaat verschijnt in het meldingenkanaal.",
            color=0x3498DB,
        )
        await channel.send(embed=embed, view=BuildButtons())


BuildBot(intents=discord.Intents.default()).run(TOKEN)
