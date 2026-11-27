# Limites (o que foi e o que não foi testado)

| item | status |
|---|---|
| plano, aprovação, recusa, revisão, legenda, exportação | testado (15 testes + vídeo real de 2:12) |
| plugin oficial do CapCut no Codex | **não testado**: precisa do app de desktop e de conta CapCut; o vídeo vai para o serviço deles |
| abrir `projeto.mlt` no Shotcut/Kdenlive | **não testado nesta máquina** (nenhum editor instalado); o XML é válido e segue o formato MLT |
| abrir `projeto.edl` no DaVinci Resolve/Premiere | **não testado**; EDL CMX3600 padrão, 30 fps por padrão (`--fps`) |
| frase repetida | só compara frases vizinhas; repetição dentro da mesma frase passa (no teste: "destruindo tudo enchente destruindo tudo", item 13 ficou só como pausa) |
| CapCut | o projeto `.mlt`/`.edl` não abre no CapCut; lá, use o `rascunho-vN.mp4` e a legenda `.srt` |
| muletas | lista curta por língua (`--lingua pt|es|en`); "um" é artigo em português e não entra |
| legenda | blocos de até 7 palavras; nomes próprios e termos técnicos podem vir errados do Whisper: revise o `.srt` |
