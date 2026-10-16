# The Best Schedule

Back-end web para **agendamento online em salões de beleza e estética**, feito com Python, Flask, Flask-Login, SQLAlchemy e SQLite.

O objetivo é substituir os agendamentos manuais (WhatsApp e telefone) por um sistema em que o cliente vê serviços, profissionais e áreas do salão, agenda sozinho e recebe confirmação automática. O escopo completo e o planejamento por sprint estão em [docs/ESCOPO.md](docs/ESCOPO.md).

## Estado atual (Sprint 1)

- Página inicial com as áreas do salão e o passo a passo do agendamento.
- Login e logout com Flask-Login (senhas com hash).
- Conta de administrador criada por comando.
- Testes automatizados das páginas e do login.

## Como rodar

Requer Python 3.10 ou mais recente.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app app seed-admin
flask --app app run --debug
```

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app app seed-admin
flask --app app run --debug
```

Abra http://127.0.0.1:5000. As tabelas são criadas automaticamente na primeira execução, e o banco fica em `instance/the_best_schedule.db`.

### Acesso de administrador

O comando `seed-admin` cria a conta:

- e-mail: `admin@thebestschedule.com`
- senha: `admin123`

Para usar outros valores, defina as variáveis `TBS_ADMIN_EMAIL` e `TBS_ADMIN_PASSWORD` antes de rodar o comando.

### Testes

```bash
pytest
```

## Variáveis de ambiente

| Variável | Padrão | Uso |
|---|---|---|
| `TBS_SECRET_KEY` | chave de desenvolvimento | Assinatura da sessão (troque em produção) |
| `TBS_DATABASE_URL` | `sqlite:///the_best_schedule.db` | Conexão com o banco |
| `TBS_ADMIN_EMAIL` | `admin@thebestschedule.com` | E-mail do administrador inicial |
| `TBS_ADMIN_PASSWORD` | `admin123` | Senha do administrador inicial |

## Rotas

| Método | Rota | Descrição |
|---|---|---|
| GET | `/` | Página inicial |
| GET, POST | `/login` | Formulário e autenticação |
| POST | `/logout` | Encerra a sessão |

## Estrutura

```
the-best-schedule/
├── app/
│   ├── __init__.py      # create_app e comandos de terminal
│   ├── config.py        # configurações e variáveis de ambiente
│   ├── extensions.py    # SQLAlchemy e LoginManager
│   ├── models/          # modelos do banco (Conta)
│   ├── site/            # páginas públicas
│   ├── contas/          # login e logout
│   ├── templates/       # HTML (Jinja2)
│   └── static/          # CSS
├── docs/ESCOPO.md
├── tests/
├── requirements.txt
└── run.py
```
