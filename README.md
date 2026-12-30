# Plano de leitura da Bíblia

Web app para ler a Bíblia inteira em 2027, de Gênesis a Apocalipse (1.189 capítulos em 365 dias), seguindo o plano "Bible in a Year 2027" em ordem canônica.

- Leitura de cada dia, com os capítulos para marcar um a um
- Quadro com os 365 dias para ver o progresso e pular para qualquer data
- Progresso salvo no próprio aparelho (localStorage)

O app mostra só as referências, sem texto bíblico.

Abra `index.html` no navegador.

`plano.json` tem o plano dia a dia: para cada um dos 365 dias, o primeiro e o último capítulo, contando os 1.189 capítulos a partir de 0 (Gênesis 1 = 0, Apocalipse 22 = 1188). O mesmo plano está embutido no `index.html`.

## Instalar no celular

O app pode ser instalado como aplicativo (PWA): `manifest.webmanifest` traz nome, cores e ícones, e `sw.js` guarda os arquivos para abrir sem internet. Na primeira visita aparece um convite em português: no Android o botão instala direto; no iPhone o convite mostra os passos (Compartilhar > Adicionar à Tela de Início). Depois de fechado ou instalado, o convite não volta; o link "Instalar o app" no rodapé abre de novo.

Ao mudar qualquer arquivo do app, aumente a versão em `CACHE` no `sw.js` para os celulares pegarem a versão nova.

## Telas

- **Hoje:** só o cartão com a leitura do dia, os capítulos para marcar e o botão de marcar o dia.
- **Plano:** os 365 dias em lista, com busca por livro; toque no círculo para marcar o dia como lido e no dia para anotar.
- **Notas:** calendário do mês com as anotações de cada dia, a ofensiva (dias seguidos) e os congelamentos (a cada 7 dias seguidos ganha 1, até 2; um dia perdido gasta um e a ofensiva continua), e a lista do que já foi escrito. As notas ficam salvas no aparelho.
- **Lembrete** (sino no topo): notificação diária (primeiro aviso às 07:00, repetindo a cada 3 horas até as 21:00 enquanto a leitura do dia não for marcada; tudo ajustável). Sem servidor, os avisos chegam com certeza com o app aberto ou em segundo plano; com o app fechado, só no Android com o app instalado e quando o sistema deixa (Periodic Background Sync). Para um aviso garantido, a tela oferece as 365 leituras como eventos de agenda (.ics) ou um evento diário no Google Agenda.

O ícone é um desenho feito à mão (holy bible), em `icons/`.

## Texto e áudio

Onde o LibriVox tem o livro gravado por uma pessoa (Gênesis, Rute, Eclesiastes, e outros que o robô achar no archive.org), o robô usa essa leitura humana, de domínio público. Nos outros, os capítulos são lidos com edge-tts (voz masculina `pt-BR-AntonioNeural`, um pouco mais grave e 15% mais lenta, com cada versículo gerado à parte e uma pausa de 0,8 s entre eles; ponto e vírgula e travessão viram pausas), como no app de inglês. A Bíblia inteira daria cerca de 70 horas de áudio, grande demais para o site, então o robô `.github/workflows/gerar-audio.yml` roda todo dia às 3h e mantém em `audio/` só os capítulos de 2 dias antes até 14 dias depois de hoje, apagando os antigos. O texto é a Almeida, edição revista e corrigida de 1911 (Lisboa), em domínio público, do Projeto Gutenberg nº 62383, com a grafia da época. `texto/almeida.json` tem os 1.189 capítulos (31.105 versículos) para o robô; `texto/cap/cNNNN.json` tem um capítulo por arquivo para o app. No cartão Hoje, o botão "Ler e ouvir" abre o texto do dia com o botão Ouvir em cada capítulo que já tem áudio.

## Segundo plano: Antigo e Novo Testamento juntos

Na aba Plano dá para escolher entre "Na ordem da Bíblia" (o plano de 2027 do PDF) e "AT e NT juntos". No segundo, cada dia tem um trecho do Antigo Testamento e, na maioria dos dias, um do Novo, e cada livro do AT vem junto de livros do NT ligados a ele: Gênesis com João, Êxodo e Levítico com Hebreus, Números e Deuteronômio com Romanos e Gálatas, Josué a 2 Samuel com Mateus, Reis e Crônicas com Lucas, Esdras, Neemias e Ester com Atos, Jó com Tiago e 1 Pedro, Salmos com as cartas de Coríntios, Efésios, Filipenses e Colossenses, Provérbios, Eclesiastes e Cantares com Tessalonicenses, Timóteo, Tito e Filemom, Isaías com Marcos, Jeremias e Lamentações com 2 Pedro, as cartas de João e Judas, e Ezequiel, Daniel e os profetas menores com Apocalipse. O NT tem 260 capítulos para 365 dias, então em cerca de um terço dos dias só há leitura do AT. O plano é gerado por `gerar_plano_alternado.py` (os dias são divididos pelo tamanho do texto) e cada plano guarda as suas próprias marcações.
