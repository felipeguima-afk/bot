by Diaz bby o 00 da 6 m

Bot de tickets para Discord com painel por botões/select menu, SQLite, transcripts HTML, blacklist, estatísticas, prioridade, assumir, adicionar/remover membros e painel administrativo.

## Requisitos
Python 3.10+.

## Instalação
```bash
python -m pip install -r requirements.txt
```

Copie `.env.example` para `.env` e coloque seu token:
```env
DISCORD_TOKEN=SEU_TOKEN
```

Execute:
```bash
python bot.py
```

No Discord:
- `/ticket setup` cria as categorias.
- `/ticket painel` publica o painel de abertura.
- `/config` abre o painel administrativo.
- `/tickets` mostra estatísticas.
- `/blacklist` gerencia usuários bloqueados.

No Developer Portal, ative os intents necessários e convide o bot com `bot` + `applications.commands`.
