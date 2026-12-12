"""Register the referenced PNG and export its authored tales; never alter image pixels."""
import hashlib
import json
import re
from pathlib import Path
from png_info import inspect_png

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'assets'/'customers'
generation=json.loads((FOLDER/'deivid-generation.json').read_text(encoding='utf-8'))
info=inspect_png(FOLDER/generation['file'])
assert info['color_type']==6 and info['transparent_pixels']>10000,'Portrait must have genuine alpha'
entry={**generation,**info,'key':'deivid','name':'Deivid','reference':'Deivid.jpeg',
       'reference_sha256':hashlib.sha256((ROOT/'Deivid.jpeg').read_bytes()).hexdigest(),
       'note':'Personagem de ficção com causos progressivos; original fornecido preservado.'}
path=FOLDER/'manifest.json';manifest=json.loads(path.read_text(encoding='utf-8'))
existing=next((i for i,a in enumerate(manifest['assets']) if a.get('key')=='deivid'),None)
if existing is None:manifest['assets'].append(entry)
else:manifest['assets'][existing]=entry
manifest['updated']='2026-11-15'
path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
source=(ROOT/'regular-guests.js').read_text(encoding='utf-8')
rows=re.findall(r"\{title:'([^']*)',tease:'([^']*)',story:'([^']*)',proof:'([^']*)',doubt:'([^']*)',next:'([^']*)'\}",source)
assert len(rows)==12,'All twelve authored tales must be exported'
chapters=[dict(zip(['title','tease','story','proof','doubt','next'],r),number=i+1) for i,r in enumerate(rows)]
(FOLDER/'deivid-stories.json').write_text(json.dumps(chapters,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['# Deivid · O cliente que sempre volta','',
       'Personagem de ficção baseado em `Deivid.jpeg`. O retrato foi criado com imagegen integrado em PNG transparente.','',
       'Ele aparece uma vez em cada turno, entre os três primeiros atendimentos, e pode ser sorteado para abrir o bar. O catálogo permite garantir um turno com ele primeiro. O progresso fica salvo no navegador e avança ao encerrar o atendimento; reabrir a conversa, refazer o drink ou recarregar uma visita pendente mantém o mesmo causo.','',
       '## Como conversar','',
       '- **Qual é o causo de hoje?** abre a história daquela visita.',
       '- **E a prova dessa aventura?** abre a resposta sobre a prova.',
       '- **Questionar a versão:** a partir da prova, você pode notar a contradição. A pergunta não reduz a afinidade.',
       '- **Essa história merece um brinde.** entra na brincadeira e aumenta a afinidade uma vez.',
       '- **Essa já passou dos limites.** dispensa a história e reduz a afinidade uma vez.',
       '- **Ir ao pedido:** aceitar inicia o preparo. O drink continua seguindo a receita da comanda.',
       '- **Já volto:** permite organizar a bancada e retomar a mesma conversa.','',
       'Depois de servir, há respostas de brinde, pedido de provas e retorno. Deivid comenta a entrega e anuncia a próxima aventura. Depois de uma saída por demora, ele lembra disso ao voltar.','']
for c in chapters:
    lines += [f"## {c['number']}. {c['title']}",'',f"**Chegada:** “{c['tease']}”",'',
              f"**Causo:** “{c['story']}”",'',f"**Ao pedir provas:** “{c['proof']}”",'',
              f"**Ao questionar:** “{c['doubt']}”",'',f"**Gancho para o retorno:** “{c['next']}”",'']
lines += ['## Depois do décimo segundo causo','',
          'As aventuras continuam sem reiniciar a sequência. A escala cresce a cada visita: milhares de universos, depois dezenas de milhares, e assim por diante. A missão, a prova e o número do causo variam mantendo o guardanapo e a bailarina como piadas recorrentes.','',
          'O catálogo `deivid.html` permite ouvir as versões sem alterar o progresso do jogo. A fonte das histórias e da memória está em `regular-guests.js`.']
(FOLDER/'deivid-roteiros.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({'portraits':len(manifest['assets']),'authored_tales':len(chapters),'recurring_guest':'deivid'}),flush=True)
