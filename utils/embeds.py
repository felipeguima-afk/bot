import discord
from config import BOT_COLOR

def panel_embed():
    e=discord.Embed(title="Central de Atendimento",
        description="Selecione abaixo o tipo de atendimento que você precisa.\n\nCada usuário possui um limite configurável de tickets abertos.",
        color=BOT_COLOR)
    e.set_footer(text="TicketBot V2 • Atendimento")
    return e

def ticket_embed(user,number,ticket_type,priority,welcome=None):
    e=discord.Embed(title=f"Ticket #{number:04d}",
        description=f"Olá {user.mention}. Sua solicitação foi registrada.\n\n"
                    f"**Tipo:** {ticket_type}\n**Prioridade:** {priority}\n\n"
                    f"{welcome or 'Explique sua solicitação com o máximo de contexto possível.'}",
        color=BOT_COLOR)
    e.set_footer(text="TicketBot V2")
    return e
