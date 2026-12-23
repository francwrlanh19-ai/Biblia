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
- **Ano:** o calendário com os 365 dias.
- **Lembrete:** notificação diária (primeiro aviso às 07:00, repetindo a cada 3 horas até as 21:00 enquanto a leitura do dia não for marcada; tudo ajustável). Sem servidor, os avisos chegam com certeza com o app aberto ou em segundo plano; com o app fechado, só no Android com o app instalado e quando o sistema deixa (Periodic Background Sync). Para um aviso garantido, a tela oferece as 365 leituras como eventos de agenda (.ics) ou um evento diário no Google Agenda.
