# FALHAS

| data | o que quebrou | menor correção | prompt \| infra |
|---|---|---|---|
| 2026-11-27 | o plano marcou o artigo "um" ("um tornado") como muleta: 5 de 21 itens errados na simulação | lista de muletas por língua (`--lingua`), "um" só em inglês + teste | prompt |
| 2026-11-27 | uma pausa aprovada calculada sem a palavra recusada cortou a palavra mesmo assim ("encontra tornado vindo") | item recusado protege o próprio trecho de qualquer outro corte (`_protegidos`) + teste | prompt |
