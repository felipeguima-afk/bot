import html, os
from config import TRANSCRIPT_DIR

async def make_transcript(channel, ticket_number):
    os.makedirs(TRANSCRIPT_DIR, exist_ok=True)
    path=os.path.join(TRANSCRIPT_DIR,f"ticket-{ticket_number:04d}.html")
    rows=[]
    async for msg in channel.history(limit=None,oldest_first=True):
        content=html.escape(msg.content or "")
        attachments="".join(
            f'<div><a href="{html.escape(a.url)}">{html.escape(a.filename)}</a></div>'
            for a in msg.attachments)
        rows.append(f'<article><b>{html.escape(str(msg.author))}</b> '
                    f'<small>{msg.created_at.isoformat()}</small><div>{content}</div>{attachments}</article>')
    doc='''<!doctype html><html><head><meta charset="utf-8"><title>Transcript</title>
<style>body{font-family:Arial;background:#111827;color:#e5e7eb;padding:25px}
article{padding:12px;margin:8px 0;background:#1f2937;border-radius:8px}
small{opacity:.65;margin-left:8px}a{color:#93c5fd}</style></head>
<body><h1>Ticket Transcript</h1>'''+"".join(rows)+"</body></html>"
    with open(path,"w",encoding="utf-8") as f: f.write(doc)
    return path
