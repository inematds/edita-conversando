# Prompts — editar conversando

Servem no Codex (com ou sem o plugin do CapCut), no Claude Code ou em qualquer agente que mexa em arquivos.
Troque o que está entre `< >`. A regra de ouro é a mesma em todos: **plano com tempo antes do corte, e nada é
cortado sem o seu sim.**

## 1. O pedido (o mais importante)

```text
Edite o vídeo <bruto.mp4>, uma gravação minha falando para a câmera sobre <assunto>.
MANTENHA: a minha voz, a ordem dos <3> pontos e o sentido de tudo o que eu digo.
TIRE: muletas ("ãh", "hum"), frases que eu repeti para dizer melhor e pausas que distraem.
PRESERVE: as pausas naturais que ajudam a entender (depois de uma pergunta, antes de um ponto novo).
PRIMEIRO me mostre um PLANO DE EDIÇÃO com tempo (início–fim, o que muda, por quê) e ESPERE a minha aprovação.
Depois de aprovado: faça um rascunho mais limpo, legenda em português com os termos <termo 1>, <termo 2> destacados,
e me devolva um projeto que eu consiga abrir e mexer no editor.
```

Com o kit, o agente roda: `python3 ferramentas/editar.py plano words.json --video bruto.mp4` e te mostra `plano.md`.

## 2. A aprovação (leia o plano antes)

```text
Aprovo o plano, menos os itens <5, 9>: <motivo, ex.: "um" ali é artigo, não muleta>.
```

→ `python3 ferramentas/editar.py aprovar plano.json --recusar 5,9` e depois `aplicar plano.json --destacar "<termos>"`.

## 3. A revisão pontual (muda UMA decisão)

```text
Devolve a pausa natural logo depois de "<trecho da fala>". Mantém todos os outros cortes aprovados,
a minha voz e os <3> pontos. A legenda acompanha o tempo novo. Me mostra a versão revisada.
```

→ `python3 ferramentas/editar.py revisar plano.json --restaurar-depois "<trecho>"` e `aplicar` de novo.
Não peça "refaz a edição": você perde as decisões boas que já aprovou.

## 4. O projeto editável

```text
Exporta o projeto para eu abrir no <Shotcut | Kdenlive | DaVinci Resolve | Premiere>, com cada corte como uma emenda
que eu possa desfazer, e a legenda em .srt separada.
```

→ `python3 ferramentas/editar.py exportar plano.json` → `projeto.mlt` + `projeto.edl` + `rascunho-vN.srt`.

## 5. Instalar o plugin oficial do CapCut no Codex (se você quiser o caminho deles)

Na página oficial `capcut.com/tools/capcut-x-codex` há um prompt de instalação para colar numa tarefa do app de desktop
do ChatGPT/Codex. Ele manda o agente baixar um arquivo de instruções (SKILL.md) do CapCut e seguir a instalação e o login.
Antes de colar, peça:

```text
Antes de instalar qualquer coisa: baixe e me mostre o SKILL.md que esse prompt pede, resuma o que ele instala,
que permissões pede e para onde o meu vídeo vai. Só siga depois do meu sim.
```

Depois de instalado, use os prompts 1–4 do mesmo jeito: o método é o mesmo, muda só quem corta.
