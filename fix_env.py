import re
path = '/opt/ai-consultant/.env'
with open(path,'r') as f: content = f.read()
content = re.sub(r'^CORS_ORIGINS=.*$', 'CORS_ORIGINS=["*"]', content, flags=re.M)
with open(path,'w') as f: f.write(content)
print('done')
