from datetime import datetime,timezone
import discord
from discord import app_commands
from discord.ext import commands
import database

class Blacklist(commands.GroupCog,group_name="blacklist",group_description="Gerencia usuários impedidos de abrir tickets"):
    def __init__(self,bot): self.bot=bot; super().__init__()
    @app_commands.command(name="adicionar",description="Bloqueia um usuário")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def adicionar(self,interaction,usuario:discord.Member,motivo:str="Sem motivo informado"):
        database.blacklist_add(interaction.guild.id,usuario.id,motivo,datetime.now(timezone.utc).isoformat())
        await interaction.response.send_message(f"{usuario.mention} foi colocado na blacklist.")
    @app_commands.command(name="remover",description="Desbloqueia um usuário")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def remover(self,interaction,usuario:discord.Member):
        database.blacklist_remove(interaction.guild.id,usuario.id)
        await interaction.response.send_message(f"{usuario.mention} foi removido da blacklist.")
    @app_commands.command(name="lista",description="Lista bloqueados")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def lista(self,interaction):
        rows=database.blacklist_list(interaction.guild.id)
        if not rows: return await interaction.response.send_message("Blacklist vazia.",ephemeral=True)
        text="\n".join(f"<@{r['user_id']}> — {r['reason']}" for r in rows[:30])
        await interaction.response.send_message(f"**Blacklist**\n{text}",ephemeral=True)

async def setup(bot): await bot.add_cog(Blacklist(bot))
