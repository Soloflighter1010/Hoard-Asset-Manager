<!-- Translated from Using-Hoard-on-Other-Devices (English 38a1f5ec1457). When the English page changes: python3 scripts/wiki_translations.py --diff -->
<p><sub><a href="Using-Hoard-on-Other-Devices">English</a> · <a href="ほかのデバイスで使う">日本語</a> · <a href="다른-기기에서-쓰기">한국어</a> · <b>Português (Brasil)</b> · Página traduzida da versão em inglês com a ajuda de IA. Se as duas disserem coisas diferentes, vale a em inglês. Viu uma tradução estranha? Conte em <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?template=translation.yml">correção de tradução</a>.</sub></p>

O Hoard só atende o computador em que roda, a não ser que você peça para compartilhar. Compartilhado, o seu celular, tablet ou outro computador pode ver a sua
biblioteca e os seus downloads. Entrar, recarregar, baixar, sair, mudar tags ou configurações e abrir pastas ainda só funcionam no computador em que o Hoard roda.

## O que é preciso

A sua biblioteca e a chave de acesso do Hoard passariam pela sua rede, então compartilhar precisa de um destes:

- **HTTPS**, com um certificado para o computador em que o Hoard roda. A ferramenta gratuita [mkcert](https://github.com/FiloSottile/mkcert) faz um em que os seus
  aparelhos vão confiar.
- **Uma rede criptografada** que os seus aparelhos já usam para chegar a esse computador, como o [Tailscale](https://tailscale.com/) ou o WireGuard.

## Como abrir o Hoard para outros aparelhos

Com HTTPS:

```
hoard-cli --host 0.0.0.0 --tls-cert cert.pem --tls-key key.pem
```

Pelo Tailscale ou outra rede criptografada:

```
hoard-cli --host 0.0.0.0 --plain-http
```

(Pelo código-fonte, `Hoard.bat` ou `./run.sh` no lugar de `hoard-cli`; veja [Linha de comando](Linha-de-comando).) Acrescente `--port 8765` (ou qualquer porta livre) para manter
sempre a mesma porta, e `--no-open` para não abrir uma página também neste computador. O Windows pode perguntar se deve deixar o Hoard passar pelo firewall: permita em redes
privadas.

O Hoard então mostra dois endereços:

- **Outros aparelhos da sua rede:** `https://<this computer's address>:<port>/#key=...` (`http://` com `--plain-http`). Coloque o nome ou o endereço de rede do computador no lugar de
  `<this computer's address>`, e abra isso no outro aparelho.
- **O Hoard deste computador:** o mesmo endereço em `127.0.0.1`.

## A chave de acesso

Todo pedido da sua biblioteca, de downloads, de imagens ou de uma ação precisa da chave que está nesse endereço, mesmo vindo do computador em que o Hoard roda. Ela é nova cada vez que
o Hoard abre, então, depois de reiniciar, abra o endereço novo. Um aparelho guarda a chave daquele endereço até lá, então salvar a página nos favoritos sem a chave funciona pelo
resto dessa vez.

A chave barra quem não a tem, mas não é criptografia: por isso é preciso HTTPS ou uma rede criptografada. Compartilhe o endereço só com aparelhos em que você confia.

## Como fazer um certificado com o mkcert

1. Instale o [mkcert](https://github.com/FiloSottile/mkcert) no computador em que o Hoard roda, e rode `mkcert -install`.
2. Faça um certificado para os nomes que os seus aparelhos vão usar, por exemplo: `mkcert my-pc my-pc.local 192.168.1.20`. Ele escreve um certificado e um arquivo de chave.
3. Abra o Hoard com `--tls-cert` e `--tls-key` apontando para esses dois arquivos.
4. Em cada outro aparelho, instale o certificado raiz do mkcert e confie nele (`mkcert -CAROOT` mostra onde ele está), para que ele confie no certificado.

A referência da linha de comando também cobre essas opções:
[docs/COMMAND-LINE.md](https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/docs/COMMAND-LINE.md#using-hoard-from-other-devices) (em inglês).
