from typing import Any
from google.adk.tools import ToolContext
from .database import db


def consultar_especialistas(especialidade: str, convenio: str) -> list:
    """Consulta os médicos disponíveis para uma especialidade e convênio informados.

    Args:
        especialidade: Nome da especialidade médica (ex: 'Cardiologia', 'Dermatologia', 'Ortopedia').
        convenio: Nome do convênio do paciente (ex: 'Unimed', 'Bradesco Saúde', 'Amil', 'SulAmérica' ou 'Particular').

    Returns:
        Lista de dicionários contendo médico, especialidade, convênios aceitos e horários livres.
    """
    return db.consultar_especialistas(especialidade=especialidade, convenio=convenio)


def agendar_consulta(paciente: str, medico: str, data_hora: str, convenio: str) -> dict:
    """Agenda uma consulta validando disponibilidade na agenda e gera um protocolo.

    Args:
        paciente: Nome completo do paciente.
        medico: Nome do médico escolhido.
        data_hora: Data e hora desejada no formato 'YYYY-MM-DD HH:MM'.
        convenio: Convênio informado pelo paciente (ou 'Particular').

    Returns:
        Dicionário com o resultado do agendamento, incluindo o protocolo em caso de sucesso,
        ou erro tratado com sugestão do próximo horário disponível em caso de conflito.
    """
    return db.agendar_consulta(
        paciente=paciente,
        medico=medico,
        data_hora=data_hora,
        convenio=convenio,
    )


def cancelar_consulta(protocolo: str) -> bool:
    """Cancela uma consulta existente a partir do código de protocolo e libera o horário.

    Args:
        protocolo: Código do protocolo da consulta (ex: 'CSI-2026-0001').

    Returns:
        True se a consulta foi localizada e cancelada com sucesso, False caso contrário.
    """
    return db.cancelar_consulta(protocolo=protocolo)


def registrar_dados_paciente(
    nome: str,
    convenio: str,
    especialidade_interesse: str,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Salva os dados coletados na triagem no estado da sessão para evitar perguntas repetidas.

    Args:
        nome: Nome do paciente (informar 'Não informado' caso ainda não tenha sido dito).
        convenio: Convênio do paciente ou 'Particular' (informar 'Não informado' se ausente).
        especialidade_interesse: Especialidade desejada ou sugerida na triagem.
        tool_context: Contexto da sessão injetado automaticamente pelo ADK.

    Returns:
        Dicionário confirmando os dados armazenados na sessão.
    """
    if nome and nome.lower() != "não informado":
        tool_context.state["paciente_nome"] = nome.strip()
    if convenio and convenio.lower() != "não informado":
        tool_context.state["paciente_convenio"] = convenio.strip()
    if especialidade_interesse and especialidade_interesse.lower() != "não informado":
        tool_context.state["especialidade_interesse"] = especialidade_interesse.strip()

    return {
        "status": "contexto_atualizado",
        "paciente_nome": tool_context.state.get("paciente_nome"),
        "paciente_convenio": tool_context.state.get("paciente_convenio"),
        "especialidade_interesse": tool_context.state.get("especialidade_interesse"),
    }