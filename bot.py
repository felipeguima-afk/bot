import discord
from discord.ext import commands
import database
from config import TOKEN

class TicketBot(commands.Bot):
    def __init__(self):
        intents=discord.Intents.default()
        intents.guilds=True
        intents.members=True
        intents.message_content=True
        super().__init__(command_prefix="!",intents=intents,help_command=None)
    async def setup_hook(self):
        database.init_db()
        await self.load_extension("cogs.tickets")
        await self.load_extension("cogs.admin")
        await self.load_extension("cogs.moderation")
        synced=await self.tree.sync()
        print(f"Comandos sincronizados: {len(synced)}")
    async def on_ready(self):
        print(f"Online como {self.user} | Servidores: {len(self.guilds)}")
    async def on_guild_join(self,guild):
        database.ensure_guild(guild.id)

if not TOKEN:
    raise RuntimeError("DISCORD_TOKEN não foi definido no arquivo .env")

bot=TicketBot()
bot.run(TOKEN)
