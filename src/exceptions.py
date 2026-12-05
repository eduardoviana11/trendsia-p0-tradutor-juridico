"""Exceções de domínio para tratamento amigável de erros na CLI."""


class ErroAplicacao(Exception):
    """Erro base da aplicação exibido de forma amigável ao usuário."""


class ErroConfiguracao(ErroAplicacao):
    """Configuração obrigatória ausente ou com formato inválido."""


class ErroEntrada(ErroAplicacao):
    """Entrada textual ausente ou inválida informada pelo usuário."""


class ErroAutenticacao(ErroAplicacao):
    """Credencial ausente, inválida ou rejeitada pelo servidor."""


class ErroComunicacao(ErroAplicacao):
    """Falha de rede, SSL, timeout ou indisponibilidade do serviço LLM."""


class ErroRespostaInvalida(ErroAplicacao):
    """Resposta do servidor LLM fora do formato esperado ou vazia."""
