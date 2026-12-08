import asyncio
from datetime import datetime, timezone
import discord
from discord import app_commands
from discord.ext import commands
import database
from utils.embeds import panel_embed,ticket_embed
from utils.transcript import make_transcript

TYPES={"suporte":"Suporte","compras":"Compras","denuncia":"Denúncia","parceria":"Parceria"}

class TicketTypeSelect(discord.ui.Select):
    def __init__(self):
        super().__init__(placeholder="Selecione o tipo de atendimento...",
                         options=[discord.SelectOption(label=v,value=k,description=f"Abrir ticket de {v.lower()}")
                                  for k,v in TYPES.items()],
                         custom_id="ticket_type_select")
    async def callback(self,interaction):
        await open_ticket(interaction,self.values[0])

class TicketPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketTypeSelect())

async def open_ticket(interaction,ticket_type):
    guild,user=interaction.guild,interaction.user
    cfg=database.get_config(guild.id)
    if database.is_blacklisted(guild.id,user.id):
        return await interaction.response.send_message("Você está impedido de abrir tickets neste servidor.",ephemeral=True)
    opened=database.open_tickets_for_user(guild.id,user.id)
    if len(opened)>=int(cfg["max_open_per_user"] or 1):
        return await interaction.response.send_message(
            f"Você já atingiu o limite de {cfg['max_open_per_user']} ticket(s) aberto(s).",ephemeral=True)

    number=database.next_ticket_number(guild.id)
    category=guild.get_channel(cfg["category_id"]) if cfg["category_id"] else None
    role=guild.get_role(cfg["support_role_id"]) if cfg["support_role_id"] else None
    overwrites={
        guild.default_role:discord.PermissionOverwrite(view_channel=False),
        user:discord.PermissionOverwrite(view_channel=True,send_messages=True,read_message_history=True),
        guild.me:discord.PermissionOverwrite(view_channel=True,send_messages=True,manage_channels=True,manage_messages=True)
    }
    if role:
        overwrites[role]=discord.PermissionOverwrite(view_channel=True,send_messages=True,
            read_message_history=True,manage_messages=True)
    safe_name="".join(c for c in user.name.lower().replace(" ","-") if c.isalnum() or c=="-")[:15]
    channel=await guild.create_text_channel(f"ticket-{number:04d}-{safe_name}",category=category,
                                             overwrites=overwrites,reason=f"Ticket #{number:04d}")
    database.create_ticket(guild.id,channel.id,user.id,number,TYPES[ticket_type],
                           datetime.now(timezone.utc).isoformat())
    mention=f"{user.mention} {role.mention}" if role else user.mention
    await channel.send(content=mention,
        embed=ticket_embed(user,number,TYPES[ticket_type],"Normal",cfg["welcome_message"]),
        view=TicketControlView())
    await interaction.response.send_message(f"Ticket criado: {channel.mention}",ephemeral=True)

class CloseModal(discord.ui.Modal,title="Fechar ticket"):
    reason=discord.ui.TextInput(label="Motivo",placeholder="Motivo do fechamento...",required=False,max_length=300)
    async def on_submit(self,interaction):
        await close_ticket(interaction,self.reason.value or "Sem motivo informado")

class RenameModal(discord.ui.Modal,title="Renomear ticket"):
    name=discord.ui.TextInput(label="Novo nome",placeholder="atendimento-cliente",max_length=90)
    async def on_submit(self,interaction):
        if not database.get_ticket(interaction.channel.id):
            return await interaction.response.send_message("Este canal não é um ticket.",ephemeral=True)
        await interaction.channel.edit(name=self.name.value.lower().replace(" ","-"))
        await interaction.response.send_message("Ticket renomeado.",ephemeral=True)

class AddMemberModal(discord.ui.Modal,title="Adicionar membro"):
    user_id=discord.ui.TextInput(label="ID do usuário",placeholder="ID do membro",max_length=25)
    async def on_submit(self,interaction):
        try: member=interaction.guild.get_member(int(self.user_id.value))
        except ValueError: member=None
        if not member:
            return await interaction.response.send_message("Usuário não encontrado.",ephemeral=True)
        await interaction.channel.set_permissions(member,view_channel=True,send_messages=True,read_message_history=True)
        await interaction.response.send_message(f"{member.mention} foi adicionado ao ticket.",ephemeral=True)

class TicketControlView(discord.ui.View):
    def __init__(self): super().__init__(timeout=None)

    @discord.ui.button(label="Assumir",style=discord.ButtonStyle.primary,custom_id="ticket_claim")
    async def claim(self,interaction,button):
        if not database.get_ticket(interaction.channel.id):
            return await interaction.response.send_message("Ticket inválido.",ephemeral=True)
        database.update_ticket(interaction.channel.id,claimed_by=interaction.user.id)
        await interaction.response.send_message(f"Ticket assumido por {interaction.user.mention}.")

    @discord.ui.button(label="Adicionar",style=discord.ButtonStyle.secondary,custom_id="ticket_add")
    async def add(self,interaction,button): await interaction.response.send_modal(AddMemberModal())

    @discord.ui.button(label="Prioridade",style=discord.ButtonStyle.secondary,custom_id="ticket_priority")
    async def priority(self,interaction,button):
        t=database.get_ticket(interaction.channel.id)
        if not t: return await interaction.response.send_message("Ticket inválido.",ephemeral=True)
        new={"Baixa":"Média","Média":"Alta","Alta":"Baixa"}.get(t["priority"],"Média")
        database.update_ticket(interaction.channel.id,priority=new)
        await interaction.response.send_message(f"Prioridade alterada para **{new}**.")

    @discord.ui.button(label="Renomear",style=discord.ButtonStyle.secondary,custom_id="ticket_rename")
    async def rename(self,interaction,button): await interaction.response.send_modal(RenameModal())

    @discord.ui.button(label="Fechar",style=discord.ButtonStyle.danger,custom_id="ticket_close")
    async def close(self,interaction,button): await interaction.response.send_modal(CloseModal())

async def close_ticket(interaction,reason):
    channel=interaction.channel
    ticket=database.get_ticket(channel.id)
    if not ticket:
        return await interaction.response.send_message("Este canal não é um ticket.",ephemeral=True)
    await interaction.response.defer()
    path=await make_transcript(channel,ticket["ticket_number"])
    database.update_ticket(channel.id,status="closed",
        closed_at=datetime.now(timezone.utc).isoformat(),closed_by=interaction.user.id,close_reason=reason)
    cfg=database.get_config(interaction.guild.id)
    closed_cat=interaction.guild.get_channel(cfg["closed_category_id"]) if cfg["closed_category_id"] else None
    if closed_cat: await channel.edit(category=closed_cat,name=f"fechado-{channel.name}",sync_permissions=False)
    await channel.send(embed=discord.Embed(title="Ticket fechado",
        description=f"Fechado por {interaction.user.mention}\n**Motivo:** {reason}"))
    if cfg["transcript_channel_id"]:
        log=interaction.guild.get_channel(cfg["transcript_channel_id"])
        if log:
            try: await log.send(content=f"Transcript do ticket #{ticket['ticket_number']:04d}",
                                file=discord.File(path))
            except Exception: pass
    await asyncio.sleep(2)
    await channel.delete(reason="Ticket fechado")

class Ticket(commands.GroupCog,group_name="ticket",group_description="Sistema de tickets"):
    def __init__(self,bot): self.bot=bot; super().__init__()

    @app_commands.command(name="painel",description="Publica o painel de tickets")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def painel(self,interaction):
        await interaction.channel.send(embed=panel_embed(),view=TicketPanelView())
        database.set_config(interaction.guild.id,"panel_channel_id",interaction.channel.id)
        await interaction.response.send_message("Painel publicado.",ephemeral=True)

    @app_commands.command(name="setup",description="Cria categorias básicas")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def setup(self,interaction):
        guild=interaction.guild; cfg=database.get_config(guild.id)
        op=guild.get_channel(cfg["category_id"]) if cfg["category_id"] else None
        cl=guild.get_channel(cfg["closed_category_id"]) if cfg["closed_category_id"] else None
        if not op:
            op=await guild.create_category("ATENDIMENTO"); database.set_config(guild.id,"category_id",op.id)
        if not cl:
            cl=await guild.create_category("TICKETS FECHADOS"); database.set_config(guild.id,"closed_category_id",cl.id)
        await interaction.response.send_message(f"Setup concluído. {op.mention} / {cl.mention}",ephemeral=True)

    @app_commands.command(name="fechar",description="Fecha o ticket atual")
    async def fechar(self,interaction): await interaction.response.send_modal(CloseModal())

    @app_commands.command(name="assumir",description="Assume o ticket atual")
    async def assumir(self,interaction):
        if not database.get_ticket(interaction.channel.id):
            return await interaction.response.send_message("Este canal não é um ticket.",ephemeral=True)
        database.update_ticket(interaction.channel.id,claimed_by=interaction.user.id)
        await interaction.response.send_message(f"Ticket assumido por {interaction.user.mention}.")

    @app_commands.command(name="renomear",description="Renomeia o ticket")
    async def renomear(self,interaction,nome:str):
        if not database.get_ticket(interaction.channel.id):
            return await interaction.response.send_message("Este canal não é um ticket.",ephemeral=True)
        await interaction.channel.edit(name=nome.lower().replace(" ","-"))
        await interaction.response.send_message("Ticket renomeado.")

    @app_commands.command(name="adicionar",description="Adiciona um membro ao ticket")
    async def adicionar(self,interaction,membro:discord.Member):
        if not database.get_ticket(interaction.channel.id):
            return await interaction.response.send_message("Este canal não é um ticket.",ephemeral=True)
        await interaction.channel.set_permissions(membro,view_channel=True,send_messages=True,read_message_history=True)
        await interaction.response.send_message(f"{membro.mention} foi adicionado.")

    @app_commands.command(name="remover",description="Remove um membro do ticket")
    async def remover(self,interaction,membro:discord.Member):
        if not database.get_ticket(interaction.channel.id):
            return await interaction.response.send_message("Este canal não é um ticket.",ephemeral=True)
        await interaction.channel.set_permissions(membro,overwrite=None)
        await interaction.response.send_message(f"{membro.mention} foi removido.")

    @app_commands.command(name="prioridade",description="Altera a prioridade")
    @app_commands.choices(nivel=[
        app_commands.Choice(name="Baixa",value="Baixa"),
        app_commands.Choice(name="Média",value="Média"),
        app_commands.Choice(name="Alta",value="Alta")])
    async def prioridade(self,interaction,nivel:app_commands.Choice[str]):
        if not database.get_ticket(interaction.channel.id):
            return await interaction.response.send_message("Este canal não é um ticket.",ephemeral=True)
        database.update_ticket(interaction.channel.id,priority=nivel.value)
        await interaction.response.send_message(f"Prioridade: **{nivel.value}**.")

async def setup(bot):
    bot.add_view(TicketPanelView()); bot.add_view(TicketControlView())
    await bot.add_cog(Ticket(bot))
