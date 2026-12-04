import asyncio
import uuid
from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

load_dotenv()

from clinica_saude.agent import root_agent  # noqa: E402

APP_NAME = "clinica_saude"
USER_ID = "paciente_cli"


async def executar_cli() -> None:
    session_service = InMemorySessionService()
    session_id = str(uuid.uuid4())

    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
        state={},
    )

    runner = Runner(
        agent=root_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )

    print("=" * 65)
    print("  Clínica Saúde Integrada - Atendimento Virtual (ADK CLI)")
    print("  Digite sua mensagem ou 'sair' para encerrar.")
    print("=" * 65)

    while True:
        try:
            entrada = input("\nVocê: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEncerrando atendimento. Até logo!")
            break

        if not entrada:
            continue
        if entrada.lower() in {"sair", "exit", "quit"}:
            print("Atendimento encerrado. A Clínica Saúde Integrada agradece o contato!")
            break

        conteudo = types.Content(
            role="user",
            parts=[types.Part(text=entrada)],
        )

        resposta_final = ""
        agente_ativo = ""

        async for event in runner.run_async(
            user_id=USER_ID,
            session_id=session_id,
            new_message=conteudo,
        ):
            if event.author:
                agente_ativo = event.author
            if event.is_final_response() and event.content and event.content.parts:
                textos = [p.text for p in event.content.parts if p.text]
                if textos:
                    resposta_final = "\n".join(textos)

        if resposta_final:
            print(f"\n[{agente_ativo}]: {resposta_final}")
        else:
            print("\n[Sistema]: Não foi possível gerar uma resposta. Tente novamente.")


if __name__ == "__main__":
    asyncio.run(executar_cli())