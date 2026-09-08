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
