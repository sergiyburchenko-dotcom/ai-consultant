import re
path = '/opt/ai-consultant/.env'
with open(path) as f: c = f.read()
c = re.sub(r'^EMBEDDING_MODEL=.*$', 'EMBEDDING_MODEL=nomic-embed-text', c, flags=re.M)
with open(path, 'w') as f: f.write(c)
print('done')
