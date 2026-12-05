# Tradutor de Juridiquês — Versão Intermediária (`p0-intermediario`)

Aplicação de linha de comando (CLI) em Python para traduzir trechos complexos de contratos e termos de uso em resumos simples e acessíveis de até três linhas, utilizando um modelo de linguagem (LLM) via API REST do Ollama, com responsabilidades separadas em funções claras e tratamento amigável de erros.

---

## 1. Problema, Público-Alvo e Justificativa do Uso de LLM

- **Problema:** Pessoas comuns frequentemente precisam aceitar contratos ou termos de uso sem compreender claramente os direitos, deveres, cobranças, prazos, multas ou riscos descritos em linguagem jurídica complexa ("juridiquês").
- **Público-alvo:** Consumidores e usuários leigos que desejam uma explicação preliminar e direta de cláusulas contratuais antes de tomar decisões ou buscar análise especializada.
- **Por que usar um LLM:** Textos jurídicos variam amplamente em vocabulário, estrutura frasal e contexto. Regras fixas ou expressões regulares não conseguem interpretar o sentido prático das cláusulas nem parafraseá-las em linguagem natural acessível.

---

## 2. Aviso Ético e de Escopo

> **Importante:** Por envolver direitos, obrigações e contratos, esta aplicação tem papel **exclusivamente informacional e preliminar**. A saída apresentada no terminal **não substitui orientação jurídica profissional** prestada por advogado ou defensoria.

---

## 3. Estrutura do Projeto e Organização do Código

Arquivos versionados na versão intermediária:

```text
trendsia-p0-tradutor-juridico/
├── src/
│   ├── __init__.py   # Inicialização do pacote
│   ├── cli.py        # Captura de entrada e apresentação do card no terminal
│   ├── client.py     # Montagem do payload, chamada REST e tratamento de resposta
│   ├── config.py     # Carregamento e validação das variáveis de ambiente
│   └── exceptions.py # Exceções amigáveis de domínio (sem stack trace cru)
├── .dockerignore     # Exclusões do contexto de build Docker
├── .env.example      # Modelo de variáveis de ambiente (sem dados sensíveis)
├── .gitignore        # Exclusões do Git (.env, .venv/, cache Python, *.tar)
├── Dockerfile        # Imagem Python 3.12.7 com espera de disponibilidade do Ollama
├── main.py           # Ponto de entrada e orquestração do fluxo CLI
├── README.md         # Documentação de instalação, configuração, uso e testes
└── requirements.txt  # Dependências Python com versões fixadas
```

### Separação de responsabilidades entre os módulos

1. **Carregamento da configuração (`src/config.py` — `carregar_configuracao()`):** carrega e valida variáveis do `.env` (`OLLAMA_HOST`, `OLLAMA_MODEL`, `LLM_VERIFY_SSL`, `LLM_REQUIRE_AUTH`, `LLM_API_KEY`) e configura a política SSL.
2. **Captura da entrada (`src/cli.py` — `capturar_entrada()`):** lê texto multilinha pelo terminal (suportando modo interativo e pipe) e bloqueia entradas vazias ou compostas apenas por espaços.
3. **Preparação da solicitação (`src/client.py` — `preparar_solicitacao()`):** monta URL (`/api/chat`), cabeçalhos HTTP (incluindo `Authorization: Bearer` quando `LLM_API_KEY` está definida) e payload JSON.
4. **Chamada ao modelo (`src/client.py` — `chamar_modelo()`):** envia a requisição `POST` com timeout padrão interno e converte falhas de rede, SSL e timeout em mensagens amigáveis.
5. **Tratamento da resposta (`src/client.py` — `tratar_resposta()`):** valida status HTTP (`401`/`403`, `404`, `502`/`503`, `504`), JSON e estrutura `message.content`, normalizando marcações e bloqueando respostas vazias.
6. **Apresentação do resultado (`src/cli.py` — `apresentar_resultado()`):** exibe o card unificado com o trecho analisado, o resumo em 3 linhas rotuladas (`Na prática`, `Condições e custos`, `Ponto de atenção`) e o aviso legal obrigatório.
7. **Exceções e orquestração (`src/exceptions.py` e `main.py`):** centralizam o tratamento controlado dos erros sem exibir stack trace cru.

Tecnologias utilizadas:

- **Python `3.12.7`**
- **Ollama API REST** (`POST /api/chat` sem streaming)
- **`requests==2.32.3`** para requisições HTTP/HTTPS
- **`python-dotenv==1.0.1`** para carregamento de configuração via `.env`

---

## 4. Instalação Passo a Passo

1. **Clonar o repositório e acessar a pasta do projeto:**

   ```bash
   git clone https://github.com/eduardoviana11/trendsia-p0-tradutor-juridico.git
   cd trendsia-p0-tradutor-juridico
   ```

2. **Criar o ambiente virtual Python (`3.12.7`):**

   - **Windows (PowerShell):**
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - **Linux/macOS:**
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Instalar as dependências:**

   ```bash
   pip install -r requirements.txt
   ```

---

## 5. Configuração das Variáveis de Ambiente (`.env`)

1. Copie o arquivo modelo `.env.example` para `.env`:

   - **Windows (PowerShell):**
     ```powershell
     Copy-Item .env.example .env
     ```
   - **Linux/macOS:**
     ```bash
     cp .env.example .env
     ```

2. Ajuste as variáveis no `.env` conforme o servidor Ollama disponível:

   | Variável | Descrição | Exemplo |
   | :--- | :--- | :--- |
   | `OLLAMA_HOST` | URL base obrigatória do servidor Ollama (`http://` ou `https://`). Use `http://localhost:11434` localmente ou `https://llm-internal.softex:9001` na rede interna `llm-network`. | `http://localhost:11434` |
   | `OLLAMA_MODEL` | Tag exata obrigatória do modelo instalado no servidor Ollama em uso. | `qwen3.5:9b-q4_K_M` |
   | `LLM_VERIFY_SSL` | Define se o certificado SSL será validado (`true` ou `false`). Use `false` para o certificado autogerado do ambiente institucional. | `false` |
   | `LLM_REQUIRE_AUTH` | Opcional (`true` ou `false`, padrão `false`). Exige `LLM_API_KEY` localmente antes da chamada ao servidor (o Ollama institucional não exige token). | `false` |
   | `LLM_API_KEY` | Token opcional enviado no cabeçalho `Authorization: Bearer`. Nunca deve ser versionado no Git nem exibido em logs/saídas. | *(vazio)* |

---

## 6. Como Executar e Exemplos (`python main.py`)

Com o ambiente virtual ativado e o `.env` configurado, execute:

```bash
python main.py
```

Cole o trecho contratual no terminal (suporta múltiplas linhas) e pressione **Enter** em uma linha vazia para enviar.

### Exemplo de sucesso (validação real com `qwen3.5:9b-q4_K_M`)

> Nota: O exemplo abaixo utiliza uma cláusula fictícia e apresenta a saída real obtida no container conectado ao servidor institucional (`https://llm-internal.softex:9001`).

**Entrada:**

```text
CLÁUSULA 8ª — DA RESCISÃO ANTECIPADA: O CONTRATANTE poderá resilir unilateralmente o presente instrumento mediante comunicação prévia por escrito com antecedência mínima de 30 (trinta) dias, ficando sujeito à multa compensatória equivalente a 20% (vinte por cento) do saldo remanescente das parcelas vincendas.
```

*(seguido de `Enter` em linha vazia)*

**Saída real em card:**

```text
================================================================
  TRADUTOR DE JURIDIQUÊS — VERSÃO INTERMEDIÁRIA
================================================================
Trecho analisado:
CLÁUSULA 8ª — DA RESCISÃO ANTECIPADA: O CONTRATANTE poderá resilir unilateralmente o presente instrumento mediante comunicação prévia por escrito com antecedência mínima de 30 (trinta) dias, ficando sujeito à multa compensatória equivalente a 20% (vinte por cento) do saldo remanescente das parcelas vincendas.
----------------------------------------------------------------
Resumo simplificado:
• Na prática: Você pode encerrar o contrato enviando um aviso escrito com pelo menos 30 dias de antecedência antes da data final desejada.
• Condições e custos: Para sair, você deve pagar uma multa de 20% sobre todas as parcelas futuras que ainda faltavam para serem pagas no contrato.
• Ponto de atenção: Verifique os valores envolvidos, já que a multa corresponde a uma parte considerável do saldo total que ainda restava por pagar.
----------------------------------------------------------------
Aviso: Esta tradução tem caráter meramente informacional e preliminar e não substitui orientação jurídica profissional.
================================================================
```

### Exemplos de tratamento amigável de erros (sem stack trace cru)

- **Entrada vazia:**
  `Entrada vazia: cole uma cláusula ou trecho contratual antes de enviar.`
- **Configuração ausente ou inválida:**
  `Configuração ausente: defina OLLAMA_HOST no arquivo .env (consulte o modelo em .env.example).`
  `Configuração inválida: OLLAMA_HOST deve ser uma URL HTTP ou HTTPS válida (ex.: http://localhost:11434).`
- **Credencial ausente ou rejeitada (`401`/`403`):**
  `Credencial obrigatória ausente. Configure LLM_API_KEY no arquivo .env.`
  `Falha de autenticação (HTTP 401): credencial ausente, inválida ou sem permissão no servidor LLM. Verifique LLM_API_KEY.`
- **Modelo não encontrado (`404`):**
  `Modelo 'qwen3.5' não encontrado no servidor Ollama (model 'qwen3.5' not found). Confira a tag exata em OLLAMA_MODEL (ex.: qwen3.5:9b-q4_K_M).`
- **Serviço indisponível (`502`/`503`) ou falha de conexão:**
  `Serviço LLM temporariamente indisponível (HTTP 502). No ambiente institucional, o servidor pode levar de 1 a 2 minutos após iniciar o container.`
- **Timeout (`504` ou tempo limite da requisição):**
  `Gateway Timeout (HTTP 504): o servidor LLM demorou além do esperado para responder (comum no carregamento inicial do modelo). Tente novamente em instantes.`
- **Resposta inválida ou vazia:**
  `Resposta inválida do servidor LLM: o retorno não está em formato JSON válido.`
  `O servidor LLM retornou uma resposta vazia. Tente novamente ou revise o trecho enviado.`

### 6.1. Execução via Docker na plataforma institucional (`llm-network`)

Para reduzir falhas `502`/`503`/`504` durante os 1–2 minutos iniciais de aquecimento do servidor institucional, o `Dockerfile` verifica `GET {OLLAMA_HOST}/api/tags` (até 30 tentativas com intervalo de 5 segundos) antes de executar `main.py`.

1. **Gerar a imagem e exportar o arquivo `.tar`:**

   ```bash
   docker build --platform linux/amd64 -t eduardovianasilva11gmailcom:latest .
   docker save --output eduardovianasilva11gmailcom.tar eduardovianasilva11gmailcom:latest
   ```

2. **Configurar no dashboard da plataforma:**
   - **Upload:** envie o arquivo `.tar` gerado (verificando que a imagem está abaixo de `1024MB`).
   - **Portas internas:** informe uma porta (ex.: `8000`) caso o formulário exija preenchimento obrigatório (esta versão é CLI e não abre servidor web).
   - **Variáveis de ambiente** (uma por linha):
     ```env
     OLLAMA_HOST=https://llm-internal.softex:9001
     OLLAMA_MODEL=qwen3.5:9b-q4_K_M
     LLM_VERIFY_SSL=false
     ```
     *(Opcional)* Adicione `TEXTO_JURIDICO=<cláusula fictícia>` para testar outro trecho além da cláusula padrão definida no `Dockerfile`.
   - **Iniciar e Logs:** clique em **Iniciar** (o container será conectado à rede `llm-network`) e acompanhe as tentativas de conexão e a tradução na aba **Logs**.

---

## 7. Testes Reais vs. Testes Simulados

| Tipo de teste | O que valida | Como é executado |
| :--- | :--- | :--- |
| **Testes reais** | Conectividade real na rede `llm-network` (ou Ollama local), verificação SSL (`LLM_VERIFY_SSL=false`), aquecimento do servidor institucional e qualidade da tradução em até 3 linhas com `qwen3.5:9b-q4_K_M`. | Execução real via container na plataforma Softex (`https://llm-internal.softex:9001`) ou `python main.py` com Ollama local ativo. |
| **Testes simulados** | Bloqueio de entrada vazia, validação de `.env` ausente/inválido, credencial ausente/rejeitada (`401`/`403`), modelo ausente (`404`), indisponibilidade (`502`/`503`), timeout (`504` e timeout de cliente), erro de conexão/SSL e resposta JSON malformada ou vazia, sem exibir stack trace cru nem vazar `LLM_API_KEY`. | Execução local contra servidor HTTP temporário simulado (`http.server`) ou porta local fechada, sem chamadas reais ao LLM. |

### Como reproduzir os cenários de erro e testes simulados

> Todos os comandos abaixo validam apenas o comportamento local/simulado (sem chamar o LLM real). Os testes reais continuam sendo feitos contra o servidor Ollama institucional ou local.

1. **Entrada vazia:** execute `python main.py` e pressione `Enter` imediatamente.
   - *Esperado:* encerramento controlado com `Entrada vazia: cole uma cláusula ou trecho contratual antes de enviar.`

2. **Configuração ausente ou inválida (sem editar o `.env`):**
   - **Windows (PowerShell):**
     ```powershell
     $env:OLLAMA_HOST=""; python main.py
     $env:OLLAMA_HOST="localhost:11434"; python main.py
     Remove-Item Env:OLLAMA_HOST
     ```
   - **Linux/macOS:**
     ```bash
     OLLAMA_HOST="" python main.py
     OLLAMA_HOST="localhost:11434" python main.py
     ```

3. **Credencial ausente (simulada):**
   - Como o servidor Ollama institucional não exige autenticação, a aplicação suporta simular exigência de chave via `LLM_REQUIRE_AUTH=true`:
   - **Windows (PowerShell):**
     ```powershell
     $env:LLM_REQUIRE_AUTH="true"; $env:LLM_API_KEY=""; python main.py
     Remove-Item Env:LLM_REQUIRE_AUTH, Env:LLM_API_KEY
     ```
   - **Linux/macOS:**
     ```bash
     LLM_REQUIRE_AUTH=true LLM_API_KEY="" python main.py
     ```
   - *Esperado:* `Credencial obrigatória ausente. Configure LLM_API_KEY no arquivo .env.`

4. **Credencial inválida (`401`), modelo não encontrado (`404`), indisponibilidade (`502`) ou resposta inválida (simulados via HTTP local):**
   Suba um mock HTTP efêmero em um terminal alterando `STATUS` e `BODY` conforme o cenário desejado:
   ```bash
   python -c "import http.server, json; STATUS=401; BODY=json.dumps({'error':'unauthorized'}).encode(); H=type('H',(http.server.BaseHTTPRequestHandler,),{'do_POST':lambda s:(s.send_response(STATUS),s.send_header('Content-Type','application/json'),s.end_headers(),s.wfile.write(BODY))}); http.server.HTTPServer(('127.0.0.1',19999),H).serve_forever()"
   ```
   Em outro terminal, aponte `OLLAMA_HOST=http://127.0.0.1:19999` (e `LLM_API_KEY=chave-ficticia` no teste `401`) e execute `python main.py` com uma cláusula fictícia. Repita trocando `STATUS`/`BODY` para `404` (`{'error':"model 'x' not found"}`), `502` (`b'bad gateway'`) ou `200` com `b'{json-invalido'`.

---

## 8. Limitações Conhecidas da Versão Intermediária

- **Parâmetros do modelo fixos no código:** Temperatura, limite de tokens e o timeout padrão (`180` segundos) ainda não são configuráveis externamente via `.env` (previsto para a Versão Avançada).
- **Sem logs persistentes:** A aplicação exibe apenas mensagens diretas no terminal/stdout, sem registro estruturado de execução.
- **Sem suíte de testes automatizados versionada:** Os testes simulados são executados sob demanda e ainda não integram um pacote de testes automatizados no repositório (previsto para a Versão Avançada).
- **Uso preliminar:** O resumo de até 3 linhas simplifica o texto e pode omitir nuances que exijam leitura completa ou apoio jurídico.

---

## 9. Segurança e Boas Práticas

- **Proteção de configuração:** O arquivo `.env` está listado no `.gitignore` e nunca deve ser versionado no Git. Não coloque senhas, tokens ou endereços privados em arquivos rastreados (`.env.example`, `main.py`, `Dockerfile` ou `README.md`).
- **Privacidade dos dados:** Não insira documentos reais com dados pessoais (CPF, RG, endereço, dados bancários) ou informações sigilosas durante os testes; utilize apenas cláusulas fictícias ou trechos públicos genéricos.
