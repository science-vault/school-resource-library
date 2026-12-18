"""Use readable catalogue titles while retaining original assessment filenames."""
import json
import re
from collections import Counter
from pathlib import Path


def title_for(row):
    title = Path(row['filename']).stem
    title = re.sub(r'[_\s]+', ' ', title)
    title = re.sub(r'(?<=[a-z])(?=[A-Z][a-z])', ' ', title)
    title = re.sub(r'\b(?:yr|year)\s*(1[012]|[1-9])\b', r'Year \1', title, flags=re.I)
    title = re.sub(r'\bTask[ -]+(\d+)\b', r'Task \1', title, flags=re.I)
    title = re.sub(r'\bMK\b', 'Marking Key', title, flags=re.I).strip()
    if re.fullmatch(r'(?:test|task|exam|assessment|worksheet|scan|document|file|[a-f0-9]{8,64}|\d+)(?:[ -]+\d+)?', title, re.I):
        subject = row.get('subject')
        year = row.get('yearLevel')
        context = ' '.join(part for part in (f'Year {year}' if year else '', subject or '') if part)
        if context:
            title = f'{context} · {title}'
    return {'title': title[:1].upper() + title[1:], 'titleSource': 'formatted filename and catalogue metadata', 'documentTitle': ''}


def enrich(catalogue, root):
    root = Path(root)
    changed = 0
    for row in catalogue['resources']:
        previous = row['title']
        result = title_for(row)
        path = root / row['path']
        metadata = path.with_name(path.name + '.metadata.json')
        if metadata.exists():
            # Match the catalogue builder's metadata validation and title limits.
            data = json.loads(metadata.read_text(encoding='utf-8'))
            if not isinstance(data, dict):
                raise ValueError(f'Metadata must be an object: {metadata}')
            if data.get('title'):
                result = {'title': previous, 'titleSource': 'manual metadata', 'documentTitle': ''}
        row['originalTitle'] = row['filename']
        row.update(result)
        changed += row['title'] != previous
    return {
        'policy': 'readable titles from file and catalogue metadata; explicit titles take priority',
        'total': len(catalogue['resources']),
        'renamed': changed,
        'sources': dict(Counter(row['titleSource'] for row in catalogue['resources'])),
    }
