import sqlite3
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent.parent / "clinica.db"


def normalizar_texto(texto: str) -> str:
    """Remove acentos, espaços extras e converte para minúsculas."""
    texto_limpo = texto.strip().lower()
    return "".join(
        c
        for c in unicodedata.normalize("NFD", texto_limpo)
        if unicodedata.category(c) != "Mn"
    )


def normalizar_data_hora(data_hora: str) -> str:
    """Normaliza formatos comuns de data/hora para 'YYYY-MM-DD HH:MM'."""
    texto = data_hora.strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(texto, fmt).strftime("%Y-%m-%d %H:%M")
        except ValueError:
            continue
    return texto


class ClinicaDatabase:
    """Gerencia médicos, disponibilidade de agenda e consultas em SQLite."""

    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self._inicializar_banco()

    def _conectar(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _inicializar_banco(self) -> None:
        with self._conectar() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS medicos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL UNIQUE,
                    especialidade TEXT NOT NULL,
                    convenios TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS horarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    medico_id INTEGER NOT NULL,
                    data_hora TEXT NOT NULL,
                    disponivel INTEGER NOT NULL DEFAULT 1,
                    UNIQUE(medico_id, data_hora),
                    FOREIGN KEY (medico_id) REFERENCES medicos(id)
                );

                CREATE TABLE IF NOT EXISTS consultas (
                    protocolo TEXT PRIMARY KEY,
                    paciente TEXT NOT NULL,
                    medico_id INTEGER NOT NULL,
                    data_hora TEXT NOT NULL,
                    convenio TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'CONFIRMADA',
                    criada_em TEXT NOT NULL,
                    FOREIGN KEY (medico_id) REFERENCES medicos(id)
                );
                """
            )

            total_medicos = conn.execute("SELECT COUNT(*) FROM medicos").fetchone()[0]
            if total_medicos == 0:
                self._popular_dados_iniciais(conn)

    def _popular_dados_iniciais(self, conn: sqlite3.Connection) -> None:
        amanha = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
        depois_amanha = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%d")

        medicos_seed = [
            (
                "Dr. Carlos Eduardo Mendes",
                "Cardiologia",
                "Unimed,Bradesco Saúde,SulAmérica,Particular",
                [
                    (f"{amanha} 09:00", 0),  # Pré-ocupado para testes de colisão
                    (f"{amanha} 10:00", 1),
                    (f"{amanha} 14:00", 1),
                    (f"{depois_amanha} 09:00", 1),
                ],
            ),
            (
                "Dra. Mariana Costa",
                "Cardiologia",
                "Amil,Unimed,Particular",
                [
                    (f"{amanha} 11:00", 1),
                    (f"{depois_amanha} 15:00", 1),
                ],
            ),
            (
                "Dra. Juliana Almeida",
                "Dermatologia",
                "Bradesco Saúde,Amil,Particular",
                [
                    (f"{amanha} 09:30", 1),
                    (f"{amanha} 16:00", 1),
                    (f"{depois_amanha} 10:30", 1),
                ],
            ),
            (
                "Dr. Roberto Nogueira",
                "Ortopedia",
                "Unimed,SulAmérica,Particular",
                [
                    (f"{amanha} 08:00", 1),
                    (f"{amanha} 13:30", 1),
                    (f"{depois_amanha} 11:00", 1),
                ],
            ),
            (
                "Dra. Fernanda Ribeiro",
                "Clínica Médica",
                "Unimed,Bradesco Saúde,Amil,SulAmérica,Particular",
                [
                    (f"{amanha} 08:30", 1),
                    (f"{amanha} 15:00", 1),
                    (f"{depois_amanha} 09:00", 1),
                ],
            ),
            (
                "Dr. Lucas Ferreira",
                "Pediatria",
                "Unimed,Bradesco Saúde,Particular",
                [
                    (f"{amanha} 10:00", 1),
                    (f"{depois_amanha} 14:00", 1),
                ],
            ),
        ]

        for nome, especialidade, convenios, horarios in medicos_seed:
            cur = conn.execute(
                "INSERT INTO medicos (nome, especialidade, convenios) VALUES (?, ?, ?)",
                (nome, especialidade, convenios),
            )
            medico_id = cur.lastrowid
            for data_hora, disponivel in horarios:
                conn.execute(
                    "INSERT INTO horarios (medico_id, data_hora, disponivel) VALUES (?, ?, ?)",
                    (medico_id, data_hora, disponivel),
                )

            if nome == "Dr. Carlos Eduardo Mendes":
                conn.execute(
                    """
                    INSERT INTO consultas (protocolo, paciente, medico_id, data_hora, convenio, status, criada_em)
                    VALUES (?, ?, ?, ?, ?, 'CONFIRMADA', ?)
                    """,
                    (
                        "CSI-2026-0001",
                        "João Pedro Silva",
                        medico_id,
                        f"{amanha} 09:00",
                        "Unimed",
                        datetime.now().isoformat(),
                    ),
                )

    def consultar_especialistas(self, especialidade: str, convenio: str) -> list[dict[str, Any]]:
        esp_norm = normalizar_texto(especialidade)
        conv_norm = normalizar_texto(convenio)

        resultado: list[dict[str, Any]] = []
        with self._conectar() as conn:
            medicos = conn.execute("SELECT * FROM medicos").fetchall()
            for med in medicos:
                if esp_norm not in normalizar_texto(med["especialidade"]):
                    continue

                convenios_lista = [c.strip() for c in med["convenios"].split(",")]
                convenios_norm = [normalizar_texto(c) for c in convenios_lista]
                if conv_norm not in convenios_norm:
                    continue

                horarios_livres = [
                    row["data_hora"]
                    for row in conn.execute(
                        """
                        SELECT data_hora FROM horarios
                        WHERE medico_id = ? AND disponivel = 1
                        ORDER BY data_hora ASC
                        """,
                        (med["id"],),
                    ).fetchall()
                ]

                resultado.append(
                    {
                        "medico": med["nome"],
                        "especialidade": med["especialidade"],
                        "convenios_aceitos": convenios_lista,
                        "horarios_livres": horarios_livres,
                    }
                )
        return resultado

    def _buscar_medico(self, conn: sqlite3.Connection, medico_nome: str) -> sqlite3.Row | None:
        med_norm = normalizar_texto(medico_nome)
        for row in conn.execute("SELECT * FROM medicos").fetchall():
            nome_row_norm = normalizar_texto(row["nome"])
            if med_norm == nome_row_norm or med_norm in nome_row_norm:
                return row
        return None

    def agendar_consulta(
        self, paciente: str, medico: str, data_hora: str, convenio: str
    ) -> dict[str, Any]:
        data_norm = normalizar_data_hora(data_hora)

        with self._conectar() as conn:
            med = self._buscar_medico(conn, medico)
            if not med:
                return {
                    "sucesso": False,
                    "erro": f"Médico '{medico}' não encontrado no cadastro da clínica.",
                }

            convenios_lista = [c.strip() for c in med["convenios"].split(",")]
            convenio_correspondente = next(
                (
                    c
                    for c in convenios_lista
                    if normalizar_texto(c) == normalizar_texto(convenio)
                ),
                None,
            )
            if not convenio_correspondente:
                return {
                    "sucesso": False,
                    "erro": (
                        f"O(A) {med['nome']} não atende pelo convênio '{convenio}'. "
                        f"Convênios aceitos: {', '.join(convenios_lista)}."
                    ),
                }

            slot = conn.execute(
                "SELECT id, disponivel FROM horarios WHERE medico_id = ? AND data_hora = ?",
                (med["id"], data_norm),
            ).fetchone()

            horarios_livres = [
                r["data_hora"]
                for r in conn.execute(
                    """
                    SELECT data_hora FROM horarios
                    WHERE medico_id = ? AND disponivel = 1
                    ORDER BY data_hora ASC
                    """,
                    (med["id"],),
                ).fetchall()
            ]

            if not slot:
                return {
                    "sucesso": False,
                    "erro": f"O horário '{data_norm}' não faz parte da grade de atendimento de {med['nome']}.",
                    "medico": med["nome"],
                    "proximo_horario_disponivel": horarios_livres[0] if horarios_livres else None,
                    "horarios_livres": horarios_livres,
                }

            if slot["disponivel"] == 0:
                proximos = [h for h in horarios_livres if h > data_norm]
                proximo = proximos[0] if proximos else (horarios_livres[0] if horarios_livres else None)
                return {
                    "sucesso": False,
                    "erro": f"O horário {data_norm} com {med['nome']} já está ocupado.",
                    "medico": med["nome"],
                    "horario_solicitado": data_norm,
                    "proximo_horario_disponivel": proximo,
                    "horarios_livres": horarios_livres,
                }

            conn.execute(
                "UPDATE horarios SET disponivel = 0 WHERE id = ?",
                (slot["id"],),
            )
            seq = conn.execute("SELECT COUNT(*) FROM consultas").fetchone()[0] + 1
            protocolo = f"CSI-{datetime.now().year}-{seq:04d}"

            conn.execute(
                """
                INSERT INTO consultas (protocolo, paciente, medico_id, data_hora, convenio, status, criada_em)
                VALUES (?, ?, ?, ?, ?, 'CONFIRMADA', ?)
                """,
                (
                    protocolo,
                    paciente.strip(),
                    med["id"],
                    data_norm,
                    convenio_correspondente,
                    datetime.now().isoformat(),
                ),
            )

            return {
                "sucesso": True,
                "protocolo": protocolo,
                "paciente": paciente.strip(),
                "medico": med["nome"],
                "especialidade": med["especialidade"],
                "data_hora": data_norm,
                "convenio": convenio_correspondente,
                "mensagem": "Consulta agendada com sucesso.",
            }

    def cancelar_consulta(self, protocolo: str) -> bool:
        prot_norm = protocolo.strip().upper()
        with self._conectar() as conn:
            consulta = conn.execute(
                """
                SELECT protocolo, medico_id, data_hora, status
                FROM consultas
                WHERE UPPER(protocolo) = ?
                """,
                (prot_norm,),
            ).fetchone()

            if not consulta or consulta["status"] == "CANCELADA":
                return False

            conn.execute(
                "UPDATE consultas SET status = 'CANCELADA' WHERE UPPER(protocolo) = ?",
                (prot_norm,),
            )
            conn.execute(
                "UPDATE horarios SET disponivel = 1 WHERE medico_id = ? AND data_hora = ?",
                (consulta["medico_id"], consulta["data_hora"]),
            )
            return True


db = ClinicaDatabase()