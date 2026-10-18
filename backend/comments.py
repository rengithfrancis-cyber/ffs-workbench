"""Comments on saved records (0.83.0, EDR-H20): append-only, threaded, anchored to a report STEP or section; a thread is
resolved by a later comment that references it. Nothing here changes a record or a result."""
from .reports import text


def threads(comments):
    """Top-level comments with their replies and resolution state, in record order."""
    by_id = {c['id']: {**c, 'replies': [], 'resolved_by': None} for c in comments}
    roots = []
    for c in comments:
        node = by_id[c['id']]
        if c.get('resolves') and c['resolves'] in by_id:
            by_id[c['resolves']]['resolved_by'] = node   # the resolving comment belongs to the thread it closes
        elif c.get('parent_id') and c['parent_id'] in by_id:
            by_id[c['parent_id']]['replies'].append(node)
        else:
            roots.append(node)
    return roots


def summary(comments):
    roots = threads(comments)
    return {'count': len(comments), 'threads': len(roots), 'open': sum(1 for r in roots if not r['resolved_by'])}


def anchor_text(c):
    if c.get('anchor_step'):
        return f"STEP {c['anchor_step']}" + (f" · {c['anchor_label']}" if c.get('anchor_label') else '')
    return c.get('anchor_label') or 'General'


def appendix_html(comments, heading='Review Comments'):
    """A printed appendix: every thread with its anchor, author, time, replies and resolution."""
    roots = threads(comments)
    if not roots:
        return ''
    items = []
    for r in roots:
        head = f'<b>{text(anchor_text(r))}</b> · {text(r["author_name"])} ({text(r["author_role"])}) · {text(r["created_at"][:16].replace("T", " "))} UTC'
        body = f'<p class="comment-body">{text(r["body"])}</p>'
        replies = ''.join(f'<p class="comment-reply">↳ {text(x["author_name"])} ({text(x["author_role"])}), {text(x["created_at"][:16].replace("T", " "))} UTC: {text(x["body"])}</p>'
                          for x in r['replies'])
        state = (f'<p class="comment-resolved">Resolved by {text(r["resolved_by"]["author_name"])}, {text(r["resolved_by"]["created_at"][:10])}: {text(r["resolved_by"]["body"])}</p>'
                 if r['resolved_by'] else '<p class="comment-open">Open</p>')
        items.append(f'<li>{head}{body}{replies}{state}</li>')
    s = summary(comments)
    return (f'<section class="comments-appendix"><h2>{heading}</h2><p class="fineprint">{s["threads"]} thread{"s" if s["threads"] != 1 else ""}, '
            f'{s["open"]} open · comments are appended to the record and never alter it.</p><ol>{"".join(items)}</ol></section>')
