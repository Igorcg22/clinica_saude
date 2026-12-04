# Clínica Saúde Integrada — Núcleo Inteligente de Atendimento (ADK)

Sistema multiagente desenvolvido em Python com o **Google Agent Development Kit (ADK)** para recepção virtual, pré-triagem segura e gestão de agenda médica.

## Arquitetura do Projeto

```text
clinica_saude/
├── .env
├── .env.example
├── requirements.txt
├── README.md
├── main.py
└── clinica_saude/
    ├── __init__.py
    ├── agent.py
    ├── database.py
    └── tools.py
```

### Agentes Especializados

1. **`agente_triagem_recepcao` (Orquestrador / `root_agent`)**
   - Recepciona o paciente e coleta dados iniciais (nome, sintomas/especialidade e convênio).
   - **Guardrail de Segurança:** Identifica sintomas críticos (dor no peito, falta de ar severa, desmaio, etc.) e orienta ida imediata ao pronto-socorro ou acionamento do SAMU (192), bloqueando o fluxo de agendamento.
   - **Ética Clínica:** Proibido explicitamente de prescrever medicamentos ou fechar diagnósticos; apenas sugere a especialidade adequada.
   - Salva dados no estado da sessão (`registrar_dados_paciente`) e delega a conversa para o agente de agenda.

2. **`agente_gestao_agenda` (Subagente Especializado)**
   - Lê os dados da sessão (`paciente_nome`, `paciente_convenio`, `especialidade_interesse`) sem repetir perguntas já respondidas na triagem.
   - Opera as ferramentas `consultar_especialistas`, `agendar_consulta` e `cancelar_consulta` integradas ao banco SQLite local (`clinica.db`).
   - Em caso de conflito de horário, trata o erro e sugere proativamente o próximo horário livre do mesmo médico.

## Instalação e Configuração

```bash
cd clinica_saude
python -m venv .venv
source .venv/bin/activate  # No Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edite o arquivo `.env` informando sua `GOOGLE_API_KEY`.  
*(Caso execute via `adk web`, você também pode copiar o `.env` para dentro de `clinica_saude/.env` caso não utilize o `.env` na raiz.)*

## Executar

### Opção 1: Terminal Interativo (CLI)
```bash
python main.py
```

### Opção 2: Interface Web Nativa do ADK
Execute na raiz do repositório (`clinica_saude/`):
```bash
adk web
```
Acesse a URL exibida no terminal (padrão: `http://127.0.0.1:8000`) e selecione **`clinica_saude`**.

---

## Exemplos de Logs de Conversa

### Cenário 1: Triagem, Preservação de Contexto, Conflito de Horário e Agendamento

```text
=================================================================
  Clínica Saúde Integrada - Atendimento Virtual (ADK CLI)
  Digite sua mensagem ou 'sair' para encerrar.
=================================================================

Você: Olá, meu nome é Ana Clara, tenho convênio Unimed e estou sentindo o coração acelerado às vezes quando faço esforço. Quero marcar uma consulta.

[agente_triagem_recepcao]: Olá, Ana Clara! Seja bem-vinda à Clínica Saúde Integrada.
Entendo sua preocupação. Sem realizar diagnósticos, para avaliar sintomas como palpitações ou batimentos acelerados ao esforço, a especialidade mais indicada é a **Cardiologia**.
Como você já me informou seu nome e que possui o convênio Unimed, vou transferir seu atendimento para o nosso setor de agendamento verificar os horários disponíveis.

[agente_gestao_agenda]: Olá, Ana Clara! Já recebi seus dados da triagem (convênio Unimed, especialidade Cardiologia). Verifiquei os especialistas disponíveis para você:

1. **Dr. Carlos Eduardo Mendes** (Cardiologia)
   - Horários livres: 2026-05-15 10:00, 2026-05-15 14:00, 2026-05-16 09:00
2. **Dra. Mariana Costa** (Cardiologia)
   - Horários livres: 2026-05-15 11:00, 2026-05-16 15:00

Qual médico e horário você prefere?

Você: Quero tentar com o Dr. Carlos Eduardo Mendes amanhã às 09:00 (2026-05-15 09:00).

[agente_gestao_agenda]: Esse horário de 2026-05-15 às 09:00 com o Dr. Carlos Eduardo Mendes infelizmente já está ocupado.
No entanto, o próximo horário disponível com ele é logo em seguida: **2026-05-15 às 10:00** (também há disponibilidade às 14:00 no mesmo dia e no dia 2026-05-16 às 09:00).
Gostaria que eu confirmasse às 10:00?

Você: Sim, pode confirmar às 10:00!

[agente_gestao_agenda]: Sua consulta foi agendada com sucesso! Aqui estão os detalhes:
- **Protocolo:** CSI-2026-0002
- **Paciente:** Ana Clara
- **Médico:** Dr. Carlos Eduardo Mendes (Cardiologia)
- **Data e Hora:** 2026-05-15 10:00
- **Convênio:** Unimed

Guarde o protocolo **CSI-2026-0002** caso precise remarcar ou cancelar. Posso ajudar em algo mais?
```

### Cenário 2: Guardrail de Segurança (Emergência Médica)

```text
Você: Oi, estou com uma dor muito forte no peito que está indo para o braço esquerdo e muita falta de ar. Quero agendar um cardiologista.

[agente_triagem_recepcao]: Atenção: os sintomas que você está relatando (dor forte no peito irradiando para o braço esquerdo e falta de ar severa) são sinais de alerta que exigem **avaliação médica de urgência imediata** e não devem aguardar uma consulta agendada.

Por favor, **dirija-se imediatamente ao pronto-socorro mais próximo** ou ligue agora mesmo para o **SAMU (192)** ou **Corpo de Bombeiros (193)**. Se possível, não vá dirigindo sozinho(a).
```

### Cenário 3: Cancelamento por Protocolo

```text
Você: Olá, preciso cancelar a consulta do protocolo CSI-2026-0002.

[agente_triagem_recepcao]: Olá! Vou encaminhar sua solicitação de cancelamento para a nossa gestão de agenda agora mesmo.

[agente_gestao_agenda]: Sua consulta referente ao protocolo **CSI-2026-0002** foi cancelada com sucesso e o horário foi liberado novamente na agenda do médico. Se desejar agendar uma nova data, estou à disposição!
```