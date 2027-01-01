<!-- Translated from Getting-Started (English fb10d2d39c2d). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Getting-Started">English</a> · <a href="はじめに">日本語</a> · <a href="시작하기">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

Na primeira vez que você abre o Hoard, um assistente de configuração acompanha você em tudo. Leva alguns minutos, e dá para
abri-lo de novo quando quiser em **Configurações**, com **Configurar o Hoard de novo**.

Você não precisa de uma loja para usar o Hoard. Se só tem arquivos seus, não escolha nenhuma loja: o assistente pula as etapas
sobre lojas e, no fim, abre o [Local](Seus-próprios-pacotes), onde você os adiciona.

Na primeira vez, o assistente vai até o fim: não dá para pular nem fechar, e seguir de uma etapa que não foi concluída (nenhuma
loja escolhida, o navegador do Hoard ainda não instalado, nenhum login em loja, nenhuma loja do Payhip) primeiro pergunta, e
diz onde fazer isso depois. Quando você o abre de novo em Configurações, dá para pular ou fechar em qualquer etapa.

## O assistente de configuração, passo a passo

1. **Escolha seu idioma.** **Igual ao do meu computador**, **English** (inglês), **日本語** (japonês), **한국어** (coreano) ou
   **Português (Brasil)**. A pergunta também aparece em cada um deles, para você achar o seu seja qual for o idioma em que o
   Hoard começar. Ao escolher, o resto do assistente, e todo o Hoard, abre nele; mude depois em
   [Configurações](Configurações), em **Aparência**.
2. **Deixe o Hoard mais fácil de usar.** **Tamanho do texto**, **Fonte** (**OpenDyslexic, para dislexia**), **Claro ou
   escuro**, **Cores das lojas** (**Mais fáceis de distinguir (daltonismo)**), **Mais espaço entre letras, palavras e linhas**,
   **Reduzir movimento** e **Pausar imagens animadas**. Cada uma aparece assim que você escolhe, também no resto da
   configuração, e é salva na hora; todas ficam depois em [Configurações](Configurações), em **Aparência** e **Acessibilidade**.
3. **Escolha um estilo.** **Padrão** (quadros com uma imagem de cada produto e a cor da loja embaixo), **Tesouro** (imagens
   grandes, cada uma em uma moldura da cor da loja) ou **Bancada** (listas e tabelas compactas). Cada um aparece assim que você
   escolhe, e é salvo na hora; mude depois em [Configurações](Configurações), em **Aparência**.
4. **Boas-vindas ao Hoard.** O que vai acontecer. O Hoard roda só no seu computador e nunca vê as suas senhas.
5. **Em quais lojas você já comprou?** Booth, Gumroad, Payhip e itch.io (não o Jinxxy, que o Hoard não acessa mais: veja
   [Jinxxy](Lojas#jinxxy)). Marque as que você usa (na primeira vez, só vêm marcadas as lojas de que você já tem itens). O
   Hoard só mostra e lê as lojas que você escolher. Dá para mudar isso depois em [Configurações](Configurações). O Hoard guarda
   cópias dos seus arquivos de todas elas, menos do Payhip, que ele só lista: do Payhip, quem baixa é você.
   Só tem arquivos seus? Deixe todas desmarcadas, escolha **Avançar** e siga sem loja. Dá para escolher uma depois em
   **Lojas**, no **Menu**.

   ![O assistente de configuração perguntando em quais lojas você já comprou](https://hoard.furryup.link/img/docs/setup-stores-pt-BR.webp)

   1. Marque as lojas em que você já comprou.
   2. **Avançar** segue adiante.

6. **O navegador com que o Hoard entra nas lojas** (só se uma loja foi escolhida). O Hoard lê suas lojas por um navegador que
   ele controla, separado do que você usa para navegar: o Microsoft Edge no Windows, e o navegador do próprio Hoard nos outros
   sistemas (ou no Windows sem o Edge). Se ele ainda não estiver instalado, **Instalar o navegador do Hoard** o baixa (cerca de
   150 MB, uma vez só). Se o download falhar, a etapa avisa, com o motivo dado pelo próprio download, e **Tentar de novo**
   começa outra vez.
7. **Suas lojas do Payhip** (só se você escolheu o Payhip). O Payhip guarda suas compras em cada loja em que você comprou, não
   em uma biblioteca só, então adicione o endereço de cada loja, um por linha. Prefere não entrar no Payhip? Deixe vazio, salve
   a página da biblioteca de cada loja no seu navegador de sempre e importe todas depois, em **Lojas**. Veja
   [Lojas](Lojas#payhip).
8. **Entre nas suas lojas** (só se uma loja foi escolhida). Cada loja abre na janela do próprio Hoard. Entre como de costume e
   feche a janela. Você pode entrar na próxima loja, ou seguir adiante, na mesma hora: o que você tem é lido quando você escolhe
   **Concluir**. Se o Hoard estiver ocupado com outra coisa, a janela abre quando ela terminar (veja **Tarefas**).

   ![A etapa do assistente de configuração para entrar nas suas lojas](https://hoard.furryup.link/img/docs/setup-signin-pt-BR.webp)

   1. **Entrar** abre a loja na janela do próprio Hoard.
   2. O itch.io usa uma chave de API: **Adicionar chave de API** (veja [Lojas](Lojas#itchio)).
   3. **Avançar**, depois de entrar. As outras lojas podem esperar.

9. **Para onde vão os downloads?** Uma pasta `Hoard` nos seus Documentos, a menos que você escolha outra. Escolha um disco com
   espaço de sobra: assets do VRChat ocupam bastante. O Hoard guarda os arquivos ali como as lojas os enviaram, então não mexa
   neles ali: para mudar um, faça uma cópia editável (veja
   [Seus downloads](Seus-downloads#como-mudar-um-download-faça-uma-cópia-editável)).
10. **Para que você vai usar o Hoard?** Uma predefinição escolhe as partes do Hoard para você, dizendo o que cada uma liga:
   **Criar avatares** (conjuntos e listas de desejos, com preços, e Projetos), **Criar mundos** (Local, conjuntos e Projetos),
   **Só minha biblioteca** (sua biblioteca e seus downloads, com notificações) ou **Tudo**. Ou ligue e desligue cada parte você
   mesmo. **Mostrar produtos marcados como 18+** é uma escolha separada, que nenhuma predefinição muda. Uma parte desligada some
   dos menus e das páginas, e nada do que ela guarda é apagado. A escolha é salva quando você segue, e é a mesma de
   **Recursos** em [Configurações](Configurações#recursos), onde dá para mudar depois. Com as **Notificações** desligadas, a próxima
   etapa não aparece.
11. **Receba as notícias do Hoard onde você estiver** (onde o Apprise está instalado, como nos aplicativos do Hoard): escolha um
   serviço (Discord, Telegram, ntfy, e-mail e outros), preencha com o que ele fornece e escolha **Adicionar**. **Enviar um
   teste** confere se chega. Marque o que enviar: produtos novos e atualizações que a verificação de rotina encontrar, produtos
   das suas listas de desejos que ficaram mais baratos, e tarefas que terminam ou falham. Agora não? Escolha **Avançar**: nada é
   enviado até você adicionar um endereço. É o mesmo que **Notificações pelo Apprise** em [Configurações](Configurações), onde dá para
   mudar depois.
12. **Quando você fecha a janela do Hoard** (na janela do próprio Hoard): **Manter o Hoard aberto**, minimizado na barra de
   tarefas (o Dock, no Mac), para downloads, sincronizações e a verificação de rotina continuarem, ou **Encerrar o Hoard**. É a
   mesma escolha de **Ao fechar o Hoard** em [Configurações](Configurações), onde dá para mudar depois. O Hoard no seu navegador não
   pergunta: fechar a aba é com o navegador.
13. **O Hoard está pronto.** Quando você escolhe **Concluir**, o Hoard lê o que você tem nas suas lojas. Depois disso,
   **Sincronizar** lê as lojas e baixa o que houver de novo; **Lojas** e **Downloads** têm controles mais finos. Sem loja, o
   Hoard abre o **Local**: escolha **Adicionar os seus** para adicionar os arquivos que você já tem. Veja
   [Seus próprios pacotes](Seus-próprios-pacotes).

## O tour

Depois que o Hoard lê sua biblioteca, a Biblioteca oferece um tour curto: **Fazer o tour** ou **Agora não**. Ele mostra o que o
Hoard faz com as suas próprias coisas, uma parte da página de cada vez, com um cartão ao lado. Algumas etapas pedem que você
experimente algo (buscar uma palavra de um dos seus itens, abri-lo, escolher dois, ver o conteúdo do pacote, dar uma tag), e o
tour segue sozinho quando você faz; **Pular** segue sem fazer. Ele continua da Biblioteca para os Downloads, e passa direto pelo
que você ainda não tem: sem nada baixado, ele diz o que Downloads vai mostrar. De uma etapa para a outra, o anel vai até a
próxima coisa e o cartão chega logo depois, para você ver onde olhar; com **Reduzir movimento**, os dois vão de uma vez.

![Um passo do tour: o mascote do Hoard explica a caixa de busca, com Voltar, Pular e Encerrar o tour](https://hoard.furryup.link/img/docs/tour-pt-BR.webp)

Ele é oferecido uma vez. Faça-o de novo quando quiser pelo **Menu** (ou por **Configurações**), com **Fazer o tour**, e saia dele com
**Encerrar o tour**.

Depois de uma atualização, uma novidade fácil de passar despercebida tem um aviso curto ao lado na primeira vez que você abre o
Hoard. **Entendi** o dispensa de vez. Uma instalação nova não tem nenhum: o tour mostra tudo.

## Como entrar sem as suas senhas salvas

A janela do Hoard é um navegador só dele, então não tem as senhas que o seu navegador de sempre salvou. Copie a sua de lá e cole
na página da loja, na janela do Hoard. Ela vai direto para a loja: o Hoard não a lê nem guarda.

- **Chrome:** digite `chrome://password-manager` na barra de endereço e procure a loja.
- **Edge:** vá para `edge://settings/passwords`.
- **Firefox:** vá para `about:logins`.
- **Safari ou iPhone:** abra o app Senhas.
- **Um gerenciador de senhas**, como o Bitwarden ou o 1Password: abra-o e procure a loja.

Outros jeitos de entrar:

- **Esqueceu a senha?** Use o link "Esqueci a senha" da própria loja na janela do Hoard. A senha nova funciona em todo lugar.
- **Criou a conta com Google, Discord ou X?** Use o mesmo botão na janela do Hoard: é a janela do próprio navegador, que eles
  aceitam. Se algum ainda disser que o navegador não é compatível, defina uma senha para a sua conta da loja no seu navegador de
  sempre e entre aqui com ela.
- **Chaves de acesso** do Windows Hello ou do celular também funcionam na janela do Hoard.
- **Recebeu um link de login ou de confirmação por e-mail?** Em vez de clicar nele, cole-o na caixa do assistente, e o Hoard o
  abre na janela dele, que é onde ele deve abrir.

## Depois da configuração

- **Local** é para os arquivos que você já tem, ou que cria: **Adicionar os seus** lista uma pasta onde ela está, ou a copia.
  Veja [Seus próprios pacotes](Seus-próprios-pacotes).
- **Sincronizar** (no alto à direita, na Biblioteca) lê o que você tem em cada loja e depois baixa o que houver de novo, de uma vez
  só, depois que você escolhe **Começar**. Veja [Seus downloads](Seus-downloads).
- **Biblioteca** mostra tudo o que você tem; **Downloads** mostra o que está no seu computador. Veja
  [Sua biblioteca](Sua-biblioteca).
- **Menu** (no alto à direita) tem **Tags**, **Lojas** (**Verificar pastas** em Downloads), **Configurações** e **Ajuda**, que
  abre esta wiki.
- **Lojas** é onde você entra de novo, recarrega uma loja ou sai dela. Veja [Lojas](Lojas).
- **Tags** organiza as coisas do seu jeito. Veja [Suas tags](Suas-tags).
- Quer seus assets no Unity? Veja [Hoard for Unity](Como-usar-o-Hoard-for-Unity).

![O Menu, aberto no alto à direita da página](https://hoard.furryup.link/img/docs/menu-pt-BR.webp)

1. **Tags**: as suas tags, e as que o Hoard sugere.
2. **Lojas**: entrar, recarregar ou sair.
3. **Configurações**: tudo o que você pode mudar.
