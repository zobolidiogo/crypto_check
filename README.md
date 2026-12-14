# crypto.check: Simulador de Investimentos em Criptomoedas

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white)
![Oracle Database](https://img.shields.io/badge/Oracle_Autonomous_DB_26ai-F80000?style=for-the-badge&logo=oracle&logoColor=white)
![OCI](https://img.shields.io/badge/Oracle_Cloud_(OCI)-F80000?style=for-the-badge&logo=oracle&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Chart.js](https://img.shields.io/badge/Chart.js-FF6384?style=for-the-badge&logo=chartdotjs&logoColor=white)

Plataforma web para simulação de investimentos em criptomoedas com dados de mercado em tempo real, desenvolvida originalmente como projeto final do CS50 (Harvard University) e evoluída para arquitetura cloud de produção.

---

## Evolução da Infraestrutura

O projeto passou por três estágios de amadurecimento de banco de dados e hospedagem:

1. **SQLite (Desenvolvimento Inicial):** Prototipagem local rápida durante o CS50.
2. **PostgreSQL + Supabase / Render (v1 Cloud):** Primeira migração para banco relacional gerenciado em nuvem e deploy PaaS.
3. **Oracle Autonomous Database 26ai + OCI Compute (Arquitetura Atual):** Migração completa para infraestrutura dedicada na **Oracle Cloud Infrastructure (OCI)**, utilizando **Oracle Autonomous Transaction Processing (26ai)** com pool de conexões TLS (`python-oracledb` em Thin Mode), isolamento de schemas e políticas de Row-Level Security (VPD) nativas no banco.

---

## O Desafio

Criar uma aplicação web completa que permitisse aos usuários praticar investimentos em criptomoedas sem risco financeiro, integrando cotações reais de mercado, gerenciamento de portfólio, histórico de transações, verificação de conta por e-mail e visualização de dados através de uma interface intuitiva, responsiva e segura.

---

## A Solução

Aplicação full-stack que simula uma exchange de criptomoedas, utilizando Flask no backend, Oracle Autonomous Database 26ai na OCI, envio transacional de e-mails via Resend e integração com a CoinGecko API para dados de mercado em tempo real — com sistema de cache em memória para otimizar requisições e respeitar rate limits.

Usuários iniciam com $10.000 virtuais e podem negociar 7 criptomoedas principais:

- Bitcoin
- Ethereum
- Tether
- Solana
- Cardano
- XRP
- Dogecoin

---

## Funcionalidades Principais

### Sistema de Autenticação e Verificação

- Registro com validação de nome de usuário, nome de exibição, e-mail e senha
- Login por nome de usuário ou e-mail com hashing seguro via Werkzeug
- Verificação de e-mail com código temporário (validade de 15 minutos e controle de cooldown de reenvio) via Resend API
- Gerenciamento de sessões server-side com Flask-Session
- Proteção de rotas com decorators `@login_required` e `@non_verified_required`

### Validações de Formulário

**Nome de usuário:**
- Entre 3 e 20 caracteres
- Não pode começar com número
- Apenas letras, números e `_`

**Senha:**
- Entre 6 e 20 caracteres
- Obrigatório: pelo menos uma letra e um número

### Gestão de Portfólio

- Dashboard interativo com ativos do usuário
- Cálculo automático do valor total da carteira em tempo real com precisão decimal (`Decimal`)
- Exibição de quantidade, preço unitário e valor total por ativo
- Saldo em dinheiro virtual separado dos ativos

### Sistema de Negociação

- Compra de criptomoedas com validação de saldo
- Venda de ativos com verificação de quantidade disponível
- Transações atômicas com `COMMIT` / `ROLLBACK` via pool de conexões
- Registro completo de todas as operações

### Histórico de Transações

- Listagem completa ordenada por data (mais recente primeiro)
- Exibe tipo (`B` / `S`), quantidade, preço unitário e data de cada operação

### Análise de Mercado

- Lista de criptomoedas disponíveis com preços atuais
- Página individual para cada criptomoeda
- Gráfico histórico de preços dos últimos 30 dias via Chart.js
- Estatísticas de preço máximo e mínimo no período
- Acesso ao mercado disponível mesmo sem login

---

## Arquitetura Técnica & Segurança

### Backend (`app.py` e `helpers.py`)

- Rotas Flask cobrindo autenticação, verificação de e-mail, portfólio, mercado, negociação, histórico e opções
- Pool de conexões persistente com `python-oracledb` (Thin Mode sobre TLS puro, sem necessidade de Wallet)
- Transações atômicas para operações financeiras (`db_execute_many`)
- Wrapper de queries com conversão automática de placeholders e injeção de contexto de sessão

### Defesa em Profundidade no Oracle Autonomous DB 26ai

- **Controle de Acesso de Rede (ACL):** Banco acessível exclusivamente pelo IP autorizado da VM na OCI sobre TLS (`TCPS`).
- **Princípio do Menor Privilégio (Separação de Usuários):**
  - `CRYPTOCHECK_OWNER`: Dono físico das tabelas e pacotes, com login direto bloqueado (`NO AUTHENTICATION`).
  - `CRYPTOCHECK_APP`: Usuário exclusivo da aplicação Flask, com acesso apenas via sinônimos e permissões restritas de DML (`SELECT`, `INSERT`, `UPDATE`, `DELETE`) — sem privilégios de DDL (`DROP`, `ALTER`, `TRUNCATE`).
  - `KEEPALIVE_USER`: Usuário sem acesso a tabelas, dedicado exclusivamente a rotinas de health-check (`SELECT 1 FROM DUAL`).
- **Virtual Private Database (VPD / `DBMS_RLS`):** Política de segurança em nível de linha (Row-Level Security) aplicada diretamente na tabela `T_TRANSACAO` via contexto de sessão (`SYS_CONTEXT`), isolando registros por `id_usuario` na própria camada do SGBD.

### Sistema de Cache em Memória

```python
CACHE_TEMPO = 60  # segundos
```

- Preços em tempo real e históricos são armazenados em dicionários em memória (`cache_precos`, `cache_historico`) com TTL de 60 segundos.
- Requisições em lote via `/simple/price` ordenam os IDs das criptomoedas para maximizar o reaproveitamento do cache e respeitar os rate limits da CoinGecko API.

---

## Modelo de Dados (Oracle Autonomous Database 26ai)

### `T_USUARIO`

| Campo | Tipo | Descrição |
|---|---|---|
| `id_usuario` | `NUMBER GENERATED BY DEFAULT AS IDENTITY PK` | Identificador único |
| `nm_display` | `VARCHAR2(20)` | Nome de exibição |
| `nm_usuario` | `VARCHAR2(20) UNIQUE` | Nome de usuário |
| `ds_email` | `VARCHAR2(255) UNIQUE` | E-mail do usuário |
| `st_email_verificado` | `NUMBER(1)` | Status de verificação (`0` ou `1`) |
| `cd_hash` | `CLOB` | Hash da senha |
| `ds_foto_perfil` | `CLOB` | Caminho/URL da foto de perfil |
| `qt_dinheiro` | `NUMBER(18, 2)` | Saldo virtual (default: `10000`) |
| `dt_criacao` | `TIMESTAMP` | Data de criação da conta |

### `T_TRANSACAO` *(Protegida por RLS / VPD)*

| Campo | Tipo | Descrição |
|---|---|---|
| `id_transacao` | `NUMBER GENERATED BY DEFAULT AS IDENTITY PK` | Identificador único |
| `id_usuario` | `NUMBER FK` | Referência ao usuário |
| `nm_crypto` | `VARCHAR2(100)` | Nome da criptomoeda |
| `qt_crypto` | `NUMBER(24, 8)` | Quantidade (negativa em vendas) |
| `vl_unitario_usd` | `NUMBER(18, 4)` | Preço unitário na transação |
| `tp_transacao` | `CHAR(1)` | Tipo: `'B'` (Buy) ou `'S'` (Sell) |
| `dt_transacao` | `TIMESTAMP` | Data e hora da operação |

### `T_CODIGO_EMAIL`

| Campo | Tipo | Descrição |
|---|---|---|
| `id_codigo` | `NUMBER GENERATED BY DEFAULT AS IDENTITY PK` | Identificador único |
| `id_usuario` | `NUMBER FK` | Referência ao usuário |
| `cd_codigo` | `VARCHAR2(4)` | Código numérico de 4 dígitos |
| `tp_codigo` | `CHAR(1)` | Finalidade (`'E'` verificação, `'P'` senha) |
| `dt_expiracao` | `TIMESTAMP` | Timestamp de expiração |
| `dt_ultimo_envio` | `TIMESTAMP` | Controle de intervalo entre envios |

---

## Estrutura de Arquivos

```txt
crypto_check/
├── app.py
├── helpers.py
├── requirements.txt
├── schema.sql
├── .env.example
├── static/
│   ├── chart.js
│   ├── trade.js
│   ├── styles.css
│   └── favicon.ico
└── templates/
    ├── layout.html
    ├── index.html
    ├── market.html
    ├── crypto.html
    ├── buy.html
    ├── sell.html
    ├── history.html
    ├── login.html
    ├── register.html
    ├── verification.html
    ├── options.html
    ├── about.html
    └── apology.html
```

---

## Como Reproduzir o Projeto

### Pré-requisitos

- Python 3.10+
- Instância Oracle Autonomous Database (ou Oracle Database 21c/23ai/26ai)
- Chaves de API: CoinGecko e Resend

### 1. Clone o repositório

```bash
git clone https://github.com/zobolidiogo/crypto_check.git
cd crypto_check
```

### 2. Configure o Banco de Dados

1. Execute o `schema.sql` no **SQL Worksheet** como `ADMIN` para criar os schemas (`CRYPTOCHECK_OWNER`, `CRYPTOCHECK_APP`), tabelas, sinônimos e políticas VPD/RLS.
2. Libere o IP da máquina cliente na **Access Control List (ACL)** da instância na OCI.

### 3. Crie o arquivo `.env`

Baseado no `.env.example`:

```env
ADB_DSN=(description= (retry_count=20)(retry_delay=3)(address=(protocol=tcps)(port=1521)(host=seu-host.adb.oraclecloud.com))(connect_data=(service_name=seu_service_name_low.adb.oraclecloud.com))(security=(ssl_server_dn_match=yes)))
ADB_APP_USER=cryptocheck_app
ADB_APP_PASS=sua_senha_app

SECRET_KEY=sua_secret_key
COINGECKO_API_KEY=sua_chave_coingecko
RESEND_API_KEY=sua_chave_resend
```

> O arquivo `.env` é ignorado pelo Git e nunca deve ser versionado.

### 4. Instale as dependências e execute

```bash
python -m venv venv
source venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
flask run
```

Acesse `http://127.0.0.1:5000` no navegador.

---

## Tecnologias Utilizadas

- **Backend:** Python, Flask, Flask-Session, Werkzeug, Gunicorn
- **Database:** Oracle Autonomous Database 26ai, `python-oracledb`, PL/SQL (`DBMS_RLS`)
- **Frontend:** HTML5, CSS3, JavaScript, Jinja2, Chart.js
- **APIs Externas:** CoinGecko API, Resend API
- **Infraestrutura:** Oracle Cloud Infrastructure (OCI Compute + Autonomous DB), Nginx, Systemd, GitHub

---

## Contato

**Diogo Zoboli**

- GitHub: https://github.com/zobolidiogo
- LinkedIn: https://linkedin.com/in/zobolidiogo

---

⭐ Se este projeto foi interessante para você, considere dar uma estrela no repositório.

*This was CS50!*