# Águas para Viver — POC

Mapeamento e acompanhamento de nascentes em **Pará de Minas/MG**.

O Águas para Viver tem como objetivo contribuir para a identificação, o mapeamento, a preservação e o acompanhamento das nascentes existentes no município de Pará de Minas/MG, por meio de uma plataforma web colaborativa.

A proposta é disponibilizar um ambiente no qual a população possa contribuir ativamente com a identificação de nascentes, realizando seus cadastros e compartilhando informações, imagens e localizações. Essas contribuições passam por um processo de análise e validação realizado por administradores responsáveis, garantindo maior organização e confiabilidade às informações disponibilizadas.

Dessa forma, o projeto busca aproximar a comunidade das iniciativas de preservação dos recursos hídricos locais, facilitando o acesso às informações sobre as nascentes identificadas e oferecendo uma ferramenta de apoio ao monitoramento e à gestão ambiental do município.

Além disso, a plataforma pretende servir como uma base inicial para a construção de um inventário geográfico das nascentes de Pará de Minas, incentivando a conscientização ambiental e a participação da sociedade na proteção dos recursos naturais.

> **Escopo restrito:** o projeto é voltado à realidade do município de Pará de Minas. O mapa é centrado na cidade e a lógica de cadastro/validação foi pensada para esse contexto local.

## Sobre o projeto

Esta seção será complementada manualmente com o contexto institucional, os objetivos gerais, o público-atendido e os critérios de uso da plataforma.

Como base inicial: o Águas para Viver é uma aplicação web para registrar nascentes, visualizá-las em um mapa interativo e permitir que uma equipe responsável analise, valide e acompanhe as informações cadastradas pela comunidade. Cada nascente possui status de validação, histórico de visitas e documentos associados.

## Funcionalidades

- **Mapa interativo:** visualização das nascentes com marcadores coloridos por status, legenda, controles de navegação, localização do usuário e link para abrir o ponto no Google Maps.
- **Cadastro de nascente:** usuário autenticado escolhe a coordenada no mapa e informa endereço, foto e descrição. O registro entra com status `PENDENTE`.
- **Listagem pública:** página inicial com as nascentes cadastradas.
- **Painel administrativo:** listagem de nascentes pendentes e aprovadas, com acesso a detalhes e edição.
- **Validação e edição:** o administrador pode validar uma nascente, atualizar endereço, coordenadas, descrição e imagem, ou excluir o registro.
- **Histórico de visitas:** cada atualização feita pelo administrador registra uma visita com imagem e descrição, permitindo consultar o histórico da nascente.
- **Documentos:** anexar, listar, abrir e excluir arquivos PDF por nascente.
- **Autenticação:** login, cadastro de novos membros, recuperação de senha por e-mail, logout e controle de acesso por sessão.

Os status utilizados são `PENDENTE` e `APROVADA`. Nascentes recusadas são excluídas.

## Divisão de tipos de usuários

| Perfil | Como é obtido | Permissões |
| --- | --- | --- |
| **Visitante** | Acesso sem login | Visualizar a página inicial e o mapa, consultar a legenda e se cadastrar como membro. Não cadastra nascentes nem acessa o painel administrativo. |
| **MEMBRO** | Cadastro público ou usuário padrão | Tudo o que o visitante pode fazer, mais o cadastro de novas nascentes. Não acessa rotas administrativas. |
| **ADMINISTRADOR** | Usuário padrão criado na primeira execução (veja [Usuários padrão](#usuários-padrão)) | Tudo o que o membro pode fazer, mais o painel de nascentes, validação/edição/exclusão, histórico de visitas e gerenciamento de documentos. |

O tipo fica armazenado no campo `tipoUsuario` do model `Usuario`. O visitante é um estado implícito (sem sessão), não um tipo persistido no banco.

## Tecnologias principais

| Camada | Tecnologias |
| --- | --- |
| **Frontend** | HTML, Jinja2 (templates do Flask), CSS e JavaScript puros, MapLibre GL JS `4.7.1` via CDN, imagens de satélite Esri (World Imagery) e Google Fonts (Poppins e Anton). |
| **Backend** | Python 3.12 e Flask (rotas organizadas em Blueprints), gunicorn, Flask-Mail, sessões para autenticação e camada DAO para acesso aos dados. |
| **Banco de dados** | **MySQL 8** (padrão, via Docker Compose). SQLite é opcional, apenas para desenvolvimento sem Docker. Acesso por SQLAlchemy / Flask-SQLAlchemy. |
| **Arquivos enviados** | Pillow (fotos redimensionadas e convertidas para WebP) e PyMuPDF (compressão de PDF). |

As dependências Python estão em `requirements.txt`.

## Como rodar

### Opção A — Docker (recomendada)

Pré-requisito: [Docker Desktop](https://www.docker.com/products/docker-desktop/) instalado e aberto.

1. Abra o terminal **na raiz do projeto** (a pasta que contém o `docker-compose.yml`).
2. Crie o arquivo de configuração e preencha-o (veja a [tabela de variáveis](#variáveis-de-ambiente-env)):

   ```powershell
   copy .env.example .env      # Windows (PowerShell). No Linux/macOS: cp .env.example .env
   notepad .env
   ```

   O mínimo é `SECRET_KEY`, `MYSQL_DATABASE`, `MYSQL_USER` (diferente de `root`), `MYSQL_PASSWORD` e `MYSQL_ROOT_PASSWORD`.
3. Suba tudo: `docker compose up --build -d`
4. Aguarde cerca de 1 minuto (no primeiro início o MySQL leva um tempo para se preparar) e abra **http://localhost:8000**.
5. Entre com um dos [usuários padrão](#usuários-padrão).

Na primeira execução em cada computador, o Docker cria um volume local vazio e o MySQL inicializa o banco com os valores do `.env`. Esse volume não acompanha os arquivos do projeto. Portanto, em uma instalação nova, basta preencher o `.env` e subir a aplicação; não rode `down -v`.

Para apenas parar ou reiniciar a aplicação, use `docker compose down` e depois `docker compose up -d`. Esse comando mantém o banco. Já `docker compose down -v` apaga o volume e todos os dados do banco: use-o somente se quiser recomeçar do zero e puder perder esses dados.

Comandos úteis:

| Comando | Para que serve |
| --- | --- |
| `docker compose ps` | Ver se os serviços estão rodando |
| `docker compose logs --since 3m aguaspviver` | Ver os logs/erros recentes do site |
| `docker compose down` | Parar tudo (o banco é mantido; use `docker compose up -d` para subir novamente) |
| `docker compose down -v` | Parar e **apagar o banco e todos os seus dados** (recomeçar do zero) |
| `docker compose up --build -d` | Aplicar mudanças no código ou no `requirements.txt` (o código é copiado para dentro da imagem; alterar arquivos com o container ligado não tem efeito) |

### Opção B — sem Docker (SQLite, para desenvolvimento)

Pré-requisito: Python 3.12 ou superior. Nesta opção o banco é um arquivo SQLite, então não precisa de MySQL.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env                # Linux/macOS: cp .env.example .env
```

No `.env`, preencha `SECRET_KEY` e acrescente estas duas linhas (as variáveis `MYSQL_*` podem ficar vazias):

```dotenv
DATABASE_URL=sqlite:///dev.db
SESSION_COOKIE_SECURE=false
```

Depois, **de dentro da pasta `app`** (os imports são relativos a ela):

```powershell
cd app
python -m flask --app app run --debug
```

Abra **http://127.0.0.1:5000**. O arquivo do banco fica na pasta `instance` (normalmente `app/instance/dev.db`); apague-o para recomeçar do zero. Não use `DATABASE_URL` junto com o Docker: lá o banco é sempre o MySQL do `docker-compose.yml`.

## Variáveis de ambiente (`.env`)

Todas as configurações ficam no arquivo `.env` da raiz (que **nunca** deve ser versionado). O modelo é o `.env.example`.

| Variável | Obrigatória | Padrão | Descrição |
| --- | --- | --- | --- |
| `SECRET_KEY` | sim | — | Texto longo e aleatório que assina sessões e links de recuperação de senha. Sem ela o site não inicia. Gere com `python -c "import secrets; print(secrets.token_hex(32))"`. |
| `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD` | sim (MySQL) | — | Dados do banco. `MYSQL_USER` não pode ser `root`. |
| `MYSQL_ROOT_PASSWORD` | sim (Docker) | — | Senha do administrador do MySQL (usada pelo container do banco). |
| `MYSQL_HOST`, `MYSQL_PORT` | não | `db`, `3306` | Endereço do MySQL (no Docker o host já é `db`). |
| `DATABASE_URL` | não | vazio | URL completa do banco; tem prioridade sobre `MYSQL_*`. Use `sqlite:///dev.db` para rodar sem Docker. |
| `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USE_TLS`, `MAIL_USE_SSL` | não | `smtp.gmail.com`, `587`, `true`, `false` | Servidor SMTP da recuperação de senha. |
| `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_DEFAULT_SENDER` | para enviar e-mails | — | Conta de envio. `MAIL_DEFAULT_SENDER` pode ser omitido (usa o `MAIL_USERNAME`). |
| `SESSION_COOKIE_SECURE` | não | `true` | O cookie de sessão só trafega em HTTPS. Use `false` apenas se acessar por `http` fora de `localhost`. |
| `CRIAR_USUARIOS_PADRAO` | não | `true` | Cria os [usuários padrão](#usuários-padrão) se eles não existirem. Em produção, use `false`. |
| `MAX_UPLOAD_MB` | não | `25` | Tamanho máximo de cada envio (foto ou PDF), em megabytes. Acima disso o site avisa e recusa o arquivo. |
| `CHAVE_ADMIN_HASH` | não | vazio | Hash da chave que libera a tela de [administradores](#administradores-e-a-chave). Sem ela a tela fica desativada. Valor entre **aspas simples**. |
| `ADMIN_CHAVE_MINUTOS`, `ADMIN_CHAVE_TENTATIVAS`, `ADMIN_CHAVE_JANELA_MIN` | não | `10`, `5`, `15` | Minutos que a tela fica liberada após acertar a chave; quantos erros são permitidos dentro de quantos minutos. |
| `TRUST_PROXY` | não | `0` | Quantidade de proxies confiáveis na frente do site (ex.: `1` com nginx/HTTPS). Faz os links de e-mail saírem com `https://`. |

Regras do `.env`: formato `NOME=valor`, sem espaços em volta do `=` e sem aspas. Valores inválidos (por exemplo `SESSION_COOKIE_SECURE=talvez`) fazem o site avisar o erro ao iniciar.

## Usuários padrão

Na primeira execução (e sempre que algum deles não existir), o `seed.py` cria:

| Perfil | E-mail | Senha |
| --- | --- | --- |
| Administrador | `admin@aguasparaviver.com` | `admin123` |
| Membro | `membro@aguasparaviver.com` | `membro123` |

Na tela de login é preciso marcar o tipo correspondente (Administrador ou Membro). Usuários que **já existem não são alterados**: se a senha for trocada (inclusive pela recuperação de senha), ela não volta ao padrão no próximo reinício. Essas senhas são públicas; fora de testes, defina `CRIAR_USUARIOS_PADRAO=false` ou troque as senhas.

## Administradores e a chave

A tela **Administradores** (ícone de escudo no menu, `/admin/administradores`) cria e exclui administradores. Qualquer administrador logado chega até ela, mas só avança quem souber a **chave de administração**, que só o responsável deve conhecer.

Configurar a chave (uma vez):

1. Gere a linha do `.env` (a chave é digitada sem aparecer na tela e **não fica guardada em texto**):
   ```powershell
   docker compose run --rm aguaspviver python gerarHashChave.py
   ```
2. Copie a linha `CHAVE_ADMIN_HASH='...'` para o `.env`, **com as aspas simples**.
3. `docker compose up --build -d`.

Como funciona: acertar a chave libera a tela por 10 minutos (ou até clicar em "Bloquear agora"). São permitidos 5 erros a cada 15 minutos por administrador. Não é possível excluir a própria conta nem o último administrador. Tentativas, criações e exclusões aparecem no log (`docker compose logs aguaspviver`, linhas `[ADMINISTRADORES]`). Para trocar a chave, gere outro hash e reinicie o site.

## Recuperação de senha por e-mail

O envio de links para redefinição de senha usa as variáveis SMTP do arquivo `.env` (veja `.env.example`).
Configure `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USE_TLS` ou `MAIL_USE_SSL`, `MAIL_USERNAME`,
`MAIL_PASSWORD` e `MAIL_DEFAULT_SENDER`. Para SMTP com STARTTLS, use TLS habilitado e SSL
desabilitado (padrão: porta 587); para SSL direto, habilite SSL e desabilite TLS (geralmente
porta 465). `MAIL_DEFAULT_SENDER` pode ser omitido para usar `MAIL_USERNAME` como remetente.

Como o serviço da aplicação já carrega o arquivo `.env` via `env_file` no Docker Compose, basta
preencher essas variáveis no `.env` antes de iniciar os containers. Não coloque credenciais SMTP
no código ou em arquivos versionados.

Para Gmail: ative a verificação em duas etapas, abra *Senhas de app* na conta (myaccount.google.com), crie uma senha e use-a em `MAIL_PASSWORD` **sem espaços**. Nunca compartilhe essa senha; se ela vazar, remova-a na própria conta e crie outra.

Como testar: cadastre um usuário com o e-mail `seuemail+teste@gmail.com` (o Gmail entrega na sua caixa normal), peça a recuperação em `/recuperar-senha`, clique no link recebido e defina a nova senha. O link expira em 30 minutos e só funciona uma vez. O e-mail é enviado em segundo plano (a página não espera o SMTP) e há limite de pedidos: 5 por IP e 3 por e-mail a cada 15 minutos (acima disso a resposta continua igual, mas nada é enviado). A tela sempre mostra a mesma mensagem, exista ou não o e-mail; quando o envio falha, o motivo aparece apenas no log (`docker compose logs --since 3m aguaspviver`, procure por `Falha ao enviar e-mail`).

## Estrutura do código

```text
docker-compose.yml  Dockerfile  requirements.txt  .env.example
app/
  app.py            cria a aplicação (criarApp) e registra as rotas; o gunicorn carrega app:app
  config.py         lê o .env e monta a configuração
  extensions.py     instâncias compartilhadas (banco e e-mail)
  seed.py           cria os usuários padrão
  rotas/            rotas separadas por assunto (Blueprints)
    publico.py      início e mapa
    autenticacao.py login, logout, cadastro e recuperação de senha
    nascentes.py    cadastro de nascente
    seguranca.py    proteção CSRF de todos os POST
    erros.py        aviso amigável para arquivo grande demais (limite MAX_UPLOAD_MB)
    admin.py        painel, detalhes, edição e histórico (administrador)
    administradores.py  criar/excluir administradores, com chave
    documentos.py   PDFs da nascente (administrador)
    decoradores.py  login_obrigatorio e admin_obrigatorio
  dao/              acesso ao banco (criar/ler/atualizar/excluir) por entidade
  models/           Usuario, Nascente, VisitaNascente e DocumentoNascente
  utils/            compressão de imagens (WebP) e de PDFs, validações, proteção CSRF e limitador de tentativas
  templates/        páginas Jinja2, em pastas por assunto (publico, autenticacao, nascentes, admin);
                    base.html é o layout comum e os arquivos com _ são peças reaproveitadas
                    (_avisos, _icones, _csrf, _nascente: selo, cartão e resumo de nascente)
  static/           css, js, img e uploads (imagens e documentos enviados)
```

### Rotas

| URL | Métodos | Acesso |
| --- | --- | --- |
| `/` e `/mapa` | GET | todos |
| `/login`, `/logout`, `/cadastro` | GET/POST | todos |
| `/recuperar-senha` e `/redefinir-senha/<token>` | GET/POST | todos |
| `/nascentes/nova` | GET/POST | usuário logado |
| `/admin/nascentes` | GET | administrador |
| `/admin/nascentes/<nascente_id>` (+ `/editar`, `/historico`) | GET (+ POST em `/editar`) | administrador |
| `/admin/administradores` (+ `/desbloquear`, `/bloquear`, `/novo`, `/<usuario_id>/excluir`) | GET/POST | administrador (+ chave) |
| `/admin/nascentes/<nascente_id>/documentos` (+ `/<documento_id>`, `/<documento_id>/excluir`, `/adicionar`) | GET/POST | administrador |

### Convenções

- Tudo que é do administrador fica sob `/admin`; o parâmetro da nascente se chama sempre `nascente_id`.
- Nunca escreva caminhos à mão em `redirect`, `href` ou JavaScript: use `url_for('blueprint.funcao')` (por exemplo `url_for('admin.painel')`). No JavaScript, receba a URL do servidor via Jinja, como o `mapa.html` faz.
- **Todo** `<form method="POST">` precisa de `{% include "_csrf.html" %}` (sem ele o envio é recusado). Ações que apagam algo usam `data-confirmar="texto"` no `<form>`: o modal de confirmação do site (`main.js`) abre sozinho.
- Cada arquivo de `rotas/` cria seu Blueprint com `bp = Blueprint("nome", __name__, url_prefix=...)`.

## Problemas comuns

| Sintoma | Causa provável e solução |
| --- | --- |
| `docker` não é reconhecido no terminal | O terminal foi aberto antes da instalação. Feche e abra de novo (ou reinicie o computador). |
| Site em "Restarting" logo após subir | No primeiro início o MySQL ainda está se preparando; costuma passar sozinho em ~1 minuto. Se persistir: `docker compose logs --tail 30 aguaspviver`. |
| `Access denied for user ...` | Se aconteceu após mudar usuário, senha ou nome do banco no `.env`, o volume ainda pode guardar os valores da primeira inicialização. Para aplicar os novos valores, recrie o banco com `docker compose down -v` **somente se puder apagar todos os dados**; caso contrário, restaure os valores anteriores ou faça a migração sem apagar o volume. |
| `Variável de ambiente ... não definida` | O `.env` não existe na raiz, tem outro nome (como `.env.txt`) ou está sem esse valor. |
| Mudei o código e nada mudou | Rode `docker compose up --build -d`. |
| Faço login, mas a página volta deslogada | O cookie é `Secure`. Acesse por `http://localhost:8000` (Chrome/Firefox), use HTTPS ou defina `SESSION_COOKIE_SECURE=false`. Acessar por IP da rede ou usar Safari em `http` perde a sessão. |
| O e-mail de recuperação não chega | Veja o log. `535 ... not accepted`: senha de app errada. `timed out`: porta 587 bloqueada. `SMTPSenderRefused`: `MAIL_DEFAULT_SENDER` diferente do `MAIL_USERNAME`. |
| `Internal Server Error` | Rode `docker compose logs --since 3m aguaspviver` e leia a **última linha** do erro. |
