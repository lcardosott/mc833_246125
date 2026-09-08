# Relatório do Projeto 1 - Servidor Web

**Disciplina:** MC833A - Programação em Redes de Computadores

**Aluno:** Lucas Cardoso

**RA:** 246125

## 1. Introdução

O projeto consiste em um servidor Web simples, feito em Python com sockets TCP.
O navegador envia um pedido HTTP GET, e o servidor busca a página HTML na pasta do
projeto. Se encontrar o arquivo, responde com `200 OK` e seu conteúdo. Caso
contrário, responde com `404 Not Found`.

O atendimento usa threads para permitir que mais de um cliente faça pedidos ao
mesmo tempo.

## 2. Descrição geral e casos de uso

O servidor escuta na porta 8080. A thread principal aceita as conexões e cria uma
thread para atender cada cliente. Depois disso, volta a esperar novas conexões.

Os casos de uso são:

- Acessar `/index.html` para abrir a página inicial. O caminho `/` abre a mesma página.
- Acessar `/test1.html` para verificar a leitura de outro arquivo da pasta.
- Acessar `/nao-existe.html` para receber a página de erro definida em `404.html`.
- Fazer pedidos de computadores diferentes e de um smartphone.
- Acessar o servidor com mais de um cliente ao mesmo tempo.

O programa atende GET e fecha a conexão depois de cada resposta.

## 3. Estruturas de dados

A requisição chega pelo socket como uma sequência de bytes. Sua primeira linha é
convertida em texto e separada com `split()`, formando uma lista com o método,
o caminho solicitado e a versão do HTTP.

O conteúdo das páginas e os cabeçalhos da resposta são strings. Antes do envio,
são convertidos em bytes usando UTF-8. O endereço retornado por `accept()` é uma
tupla com o IP e a porta do cliente. Cada conexão tem um socket e uma thread para
seu atendimento.

## 4. Detalhes de implementação

O código usa apenas a biblioteca padrão do Python e está dividido em quatro funções:

- `iniciarServidor()` cria o socket IPv4/TCP, associa a porta com `bind()` e começa
  a escutar com `listen()`. Para cada conexão aceita, inicia uma thread.
- `atenderCliente()` recebe o pedido GET, identifica o arquivo e escolhe a resposta.
- `lerArquivo()` verifica o caminho e lê o HTML como texto em UTF-8.
- `enviarResposta()` monta o cabeçalho HTTP e envia a página com `sendall()`.

Como o TCP pode entregar o pedido em partes, a leitura continua até encontrar uma
linha vazia, representada por `\r\n\r\n`. No HTTP, cada `\r\n` encerra uma linha;
duas dessas sequências seguidas indicam o fim do cabeçalho. O socket tem um tempo
de espera de 10 segundos por operação para não ficar esperando indefinidamente.

A barra inicial do caminho é retirada antes de buscar o arquivo. O caminho local
é montado a partir da pasta de `servidor.py`. As funções `realpath()` e
`commonpath()` verificam se o arquivo continua dentro dessa pasta, impedindo que caminhos com `..` acessem arquivos
externos.

Quando a leitura da página falha, o servidor carrega `404.html` e responde com o
código 404. Por isso, esse arquivo deve ficar junto do código e das demais páginas.
O cabeçalho informa que o conteúdo é HTML, seu tamanho em bytes e que a conexão
será fechada. O bloco `finally` fecha o socket do cliente após o atendimento.

O endereço `0.0.0.0` permite receber conexões de outros dispositivos. As threads
usam `daemon=True` para que o programa possa encerrar com `Ctrl+C` mesmo que um
cliente ainda esteja conectado.

## 5. Testes manuais

As capturas mostram o acesso ao servidor pelo navegador de um computador e de um
smartphone. O endereço utilizado foi `172.20.10.2`, na porta `8080`, pela rede local.
A página inicial foi exibida nos dois dispositivos.

O acesso a `/test1.html` também funcionou, mostrando que o servidor conseguia
buscar outra página além de `index.html`. Ao solicitar `/naoexiste`, o navegador
exibiu a página de erro. Os registros do servidor mostraram respostas `200 OK` para
as páginas existentes e `404 Not Found` para o arquivo ausente.

O terminal registrou pedidos dos endereços `172.20.10.1` e `172.20.10.2` durante a
execução. O atendimento concorrente é realizado por uma thread para cada conexão,
permitindo receber novos pedidos enquanto outros clientes são atendidos.

![Página inicial acessada pelo navegador do computador.](imagens/index.png)

![Acesso ao arquivo test1.html.](imagens/test.png)

![Página de erro ao solicitar /naoexiste.](imagens/erro.png)

![Página inicial acessada pelo smartphone.](imagens/mobile.jpg)

## 6. Conclusão

O servidor implementa o atendimento de pedidos GET, o envio de páginas HTML e as
respostas 200 e 404. A criação de uma thread por conexão permite atender um cliente
enquanto a thread principal continua aceitando novas conexões.

O projeto ajuda a entender como o navegador se comunica com um servidor: o TCP
transporta os dados, e o HTTP define o formato dos pedidos e das respostas.

## 7. Repositório

O código, as páginas HTML e os arquivos do relatório estão disponíveis no
repositório [lcardosott/mc833_246125](https://github.com/lcardosott/mc833_246125).

## Apêndice A — Código Python

Arquivo `servidor.py`, incluído integralmente no pacote de entrega.

```python
from socket import AF_INET, SOCK_STREAM, SOL_SOCKET, SO_REUSEADDR, socket
from threading import Thread
from os import path


# Aceita conexões de outros dispositivos na porta 8080.
HOST = "0.0.0.0"
PORTA = 8080
DIRETORIO_BASE = path.dirname(path.realpath(__file__))


def lerArquivo(nomeArquivo):
    """Lê o conteúdo de uma página da pasta do servidor."""
    caminhoArquivo = path.realpath(path.join(DIRETORIO_BASE, nomeArquivo))

    # Impede que um caminho com ".." acesse arquivos fora desta pasta.
    if path.commonpath([DIRETORIO_BASE, caminhoArquivo]) != DIRETORIO_BASE:
        raise OSError("Caminho fora da pasta do servidor")

    # O with fecha o arquivo após a leitura, inclusive se ocorrer um erro.
    with open(caminhoArquivo, "r", encoding="utf-8") as arquivo:
        return arquivo.read()


def enviarResposta(connectionSocket, status, pagina):
    # O tamanho informado no cabeçalho deve ser o número de bytes enviados.
    conteudo = pagina.encode("utf-8")
    cabecalho = (
        f"HTTP/1.1 {status}\r\n"
        "Content-Type: text/html; charset=utf-8\r\n"
        f"Content-Length: {len(conteudo)}\r\n"
        "Connection: close\r\n"
        "\r\n"
    )

    # A linha vazia acima separa o cabeçalho HTTP do HTML da página.
    connectionSocket.sendall(cabecalho.encode("utf-8") + conteudo)


def atenderCliente(connectionSocket, addr):
    """Recebe um pedido GET e envia a página ou o erro 404."""
    try:
        # Evita esperar indefinidamente por um cliente que parou de enviar dados.
        connectionSocket.settimeout(10)
        requisicao = b""

        # O TCP pode entregar o cabeçalho em partes. Lemos até a linha vazia.
        while b"\r\n\r\n" not in requisicao:
            parte = connectionSocket.recv(4096)
            if not parte:
                return
            requisicao += parte

        # Exemplo da primeira linha: GET /index.html HTTP/1.1
        linha = requisicao.split(b"\r\n", 1)[0].decode("utf-8")
        partes = linha.split()
        if len(partes) != 3 or partes[0] != "GET":
            return

        # Retira a barra inicial; o caminho / abre index.html.
        nomeArquivo = partes[1][1:] or "index.html"
        try:
            pagina = lerArquivo(nomeArquivo)
            status = "200 OK"
        except (OSError, UnicodeError):
            # A página de erro fica em um arquivo HTML separado.
            pagina = lerArquivo("404.html")
            status = "404 Not Found"

        enviarResposta(connectionSocket, status, pagina)
        print(f"{addr[0]}:{addr[1]} - {linha} - {status}", flush=True)

    except (OSError, UnicodeError) as erro:
        print(f"Erro ao atender {addr}: {erro}", flush=True)
    finally:
        # Cada conexão atende um pedido e é fechada ao terminar.
        connectionSocket.close()


def iniciarServidor():
    # AF_INET usa IPv4; SOCK_STREAM usa TCP. O with fecha o socket ao sair.
    with socket(AF_INET, SOCK_STREAM) as serverSocket:
        # Permite reutilizar a porta logo após encerrar o servidor.
        serverSocket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
        serverSocket.bind((HOST, PORTA))
        serverSocket.listen(5)
        print(f"Servidor na porta {PORTA}. Para encerrar, use Ctrl+C.", flush=True)

        try:
            while True:
                connectionSocket, addr = serverSocket.accept()

                # A nova thread atende o cliente, e a principal volta ao accept().
                # daemon=True permite encerrar mesmo com clientes ainda conectados.
                threadCliente = Thread(target=atenderCliente, args=(connectionSocket, addr), daemon=True)
                threadCliente.start()
        except KeyboardInterrupt:
            print("\nServidor encerrado.")


# Inicia o servidor quando este arquivo é executado diretamente.
if __name__ == "__main__":
    iniciarServidor()
```
