import discord
from discord import app_commands
from discord.ext import commands
import database

class ConfigModal(discord.ui.Modal,title="Configuração do sistema"):
    max_open=discord.ui.TextInput(label="Máximo de tickets por usuário",default="1",max_length=3)
    cooldown=discord.ui.TextInput(label="Cooldown para abertura (segundos)",default="30",max_length=5)
    auto_close=discord.ui.TextInput(label="Auto fechamento em horas (0 = desativado)",default="0",max_length=5)
    welcome=discord.ui.TextInput(label="Mensagem de boas-vindas",default="Explique sua solicitação.",max_length=500,style=discord.TextStyle.paragraph)
    async def on_submit(self,interaction):
        try:
            a=max(1,int(self.max_open.value)); b=max(0,int(self.cooldown.value)); c=max(0,int(self.auto_close.value))
        except ValueError:
            return await interaction.response.send_message("Use números nos campos numéricos.",ephemeral=True)
        for f,v in [("max_open_per_user",a),("cooldown_seconds",b),("auto_close_hours",c),("welcome_message",self.welcome.value)]:
            database.set_config(interaction.guild.id,f,v)
        await interaction.response.send_message("Configurações salvas.",ephemeral=True)

class RoleSelect(discord.ui.RoleSelect):
    def __init__(self): super().__init__(placeholder="Selecione o cargo da equipe...",min_values=1,max_values=1)
    async def callback(self,interaction):
        database.set_config(interaction.guild.id,"support_role_id",self.values[0].id)
        await interaction.response.send_message(f"Cargo definido: {self.values[0].mention}",ephemeral=True)

class ChannelSelect(discord.ui.ChannelSelect):
    def __init__(self,field):
        self.field=field
        super().__init__(placeholder="Selecione o canal...",channel_types=[discord.ChannelType.text],min_values=1,max_values=1)
    async def callback(self,interaction):
        database.set_config(interaction.guild.id,self.field,self.values[0].id)
        await interaction.response.send_message(f"Canal definido: {self.values[0].mention}",ephemeral=True)

def build_embed(guild):
    c=database.get_config(guild.id)
    role=guild.get_role(c["support_role_id"]) if c["support_role_id"] else None
    cat=guild.get_channel(c["category_id"]) if c["category_id"] else None
    closed=guild.get_channel(c["closed_category_id"]) if c["closed_category_id"] else None
    logs=guild.get_channel(c["log_channel_id"]) if c["log_channel_id"] else None
    tr=guild.get_channel(c["transcript_channel_id"]) if c["transcript_channel_id"] else None
    total,op,cl,avg=database.ticket_stats(guild.id)
    e=discord.Embed(title="Painel Administrativo • TicketBot V2",color=0x5865F2)
    e.add_field(name="Equipe",value=role.mention if role else "Não configurada",inline=True)
    e.add_field(name="Categoria",value=cat.name if cat else "Não configurada",inline=True)
    e.add_field(name="Fechados",value=closed.name if closed else "Não configurada",inline=True)
    e.add_field(name="Logs",value=logs.mention if logs else "Não configurado",inline=True)
    e.add_field(name="Transcripts",value=tr.mention if tr else "Não configurado",inline=True)
    e.add_field(name="Limite",value=str(c["max_open_per_user"]),inline=True)
    e.add_field(name="Estatísticas",value=f"Total: **{total}**\nAbertos: **{op}**\nFechados: **{cl}**\nMédia: **{avg:.2f}**" if avg else f"Total: **{total}**\nAbertos: **{op}**\nFechados: **{cl}**\nMédia: sem avaliações",inline=False)
    return e

class AdminView(discord.ui.View):
    def __init__(self): super().__init__(timeout=300)
    @discord.ui.button(label="Configurar",style=discord.ButtonStyle.primary)
    async def config(self,interaction,button): await interaction.response.send_modal(ConfigModal())
    @discord.ui.button(label="Cargo Staff",style=discord.ButtonStyle.secondary)
    async def staff(self,interaction,button):
        v=discord.ui.View(timeout=120); v.add_item(RoleSelect())
        await interaction.response.send_message("Selecione o cargo:",view=v,ephemeral=True)
    @discord.ui.button(label="Canal de Logs",style=discord.ButtonStyle.secondary)
    async def logs(self,interaction,button):
        v=discord.ui.View(timeout=120); v.add_item(ChannelSelect("log_channel_id"))
        await interaction.response.send_message("Selecione o canal:",view=v,ephemeral=True)
    @discord.ui.button(label="Canal de Transcripts",style=discord.ButtonStyle.secondary)
    async def transcripts(self,interaction,button):
        v=discord.ui.View(timeout=120); v.add_item(ChannelSelect("transcript_channel_id"))
        await interaction.response.send_message("Selecione o canal:",view=v,ephemeral=True)
    @discord.ui.button(label="Atualizar",style=discord.ButtonStyle.success)
    async def refresh(self,interaction,button):
        await interaction.response.edit_message(embed=build_embed(interaction.guild),view=self)

class Admin(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="config",description="Abre o painel administrativo")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def config(self,interaction):
        await interaction.response.send_message(embed=build_embed(interaction.guild),view=AdminView(),ephemeral=True)
    @app_commands.command(name="tickets",description="Mostra estatísticas")
    async def tickets(self,interaction):
        await interaction.response.send_message(embed=build_embed(interaction.guild),ephemeral=True)

async def setup(bot): await bot.add_cog(Admin(bot))
