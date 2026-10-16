# The Best Schedule: escopo do projeto

## Problema

O salão agenda clientes manualmente, pelo WhatsApp ou por telefone. Isso causa horários em conflito, retrabalho para confirmar e remarcar e nenhuma visão gerencial da agenda.

## Objetivo

Construir um back-end web em que clientes:

- consultem serviços, profissionais disponíveis e áreas do salão (cabelo, estética facial, manicure, massagens etc.);
- façam agendamentos sozinhos;
- recebam confirmações automáticas.

E em que a administração controle agenda, bloqueios e cancelamentos.

## Competências a demonstrar

- Aplicação web completa com autenticação e controle de acesso.
- Agendamento com regras de disponibilidade.
- Modelagem de banco de dados relacional.
- Regras de negócio: cancelamento, bloqueio de horários e confirmação.
- Código organizado, documentado e versionado.
- Evolução técnica ao longo da residência.

## Stack

Python, Flask, Flask-Login, Flask-SQLAlchemy, SQLite, Jinja2 e pytest. Versionamento com Git.

## Perfis de acesso

| Perfil | Pode |
|---|---|
| Visitante | Ver a página inicial, serviços e profissionais |
| Cliente | Agendar, consultar e cancelar os próprios horários |
| Admin | Gerenciar catálogo, agenda, bloqueios e todos os agendamentos |

## Modelo de dados planejado

| Entidade | Campos principais |
|---|---|
| `contas` | id, nome, email, senha_hash, papel (cliente/admin), criada_em |
| `areas` | id, nome, descricao |
| `servicos` | id, area_id, nome, duracao_min, preco |
| `profissionais` | id, nome, ativo |
| `profissionais_servicos` | profissional_id, servico_id |
| `jornadas` | id, profissional_id, dia_semana, inicio, fim |
| `bloqueios` | id, profissional_id, inicio, fim, motivo |
| `agendamentos` | id, conta_id, profissional_id, servico_id, inicio, fim, situacao, criado_em |
| `historico_situacoes` | id, agendamento_id, de, para, registrado_em |

Situações de um agendamento: `pendente`, `confirmado`, `cancelado`, `concluido`.

## Cronograma

| Mês | Sprint | Foco | Entrega |
|---|---|---|---|
| 1 | S1 | Início do projeto | Entender o problema, levantar requisitos e montar o ambiente. Página inicial e login. |
| 1 | S2 | Funcionalidades básicas | Cadastro de clientes, modelos de áreas, serviços e profissionais, catálogo na página inicial. |
| 2 | S3 | Demais funcionalidades | Jornadas, horários livres, criação e cancelamento de agendamentos, regra de conflito. |
| 2 | S4 | Ampliação e integração | Bloqueios, confirmação automática, histórico de situações, painel do admin. |
| 3 | S5 | Testes | Testes das regras de negócio, revisão de segurança e refatoração. |
| 3 | S6 | Resultados | Documentação final, ajustes e apresentação. |
