import json
import os
import sqlite3

ARQUIVO_DADOS = "dados.jsonl"
PASTA_SAIDA = "carga"
ARQUIVO_DB = os.path.join(PASTA_SAIDA, "rampa_seed.db")
ARQUIVO_SQL = os.path.join(PASTA_SAIDA, "seed_rampa.sql")


def main() -> None:
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    conn = sqlite3.connect(ARQUIVO_DB)
    cur = conn.cursor()

    cur.execute("DROP TABLE IF EXISTS pontos_acessibilidade;")
    cur.execute(
        """
        CREATE TABLE pontos_acessibilidade (
            id TEXT PRIMARY KEY,
            osm_ref TEXT NOT NULL,
            nome TEXT NOT NULL,
            tipo_local TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            tipo_recurso_ou_barreira TEXT NOT NULL,
            confiabilidade TEXT NOT NULL,
            status_moderacao TEXT NOT NULL,
            justificativa TEXT,
            fonte TEXT NOT NULL,
            coletado_em TEXT NOT NULL
        );
        """
    )

    inseridos = 0
    fila_revisao = 0
    linhas_sql = [
        "-- Carga inicial gerada por coleta/carregar.py para o modulo Rampa\n",
        "BEGIN TRANSACTION;\n",
    ]

    with open(ARQUIVO_DADOS, "r", encoding="utf-8") as f:
        for linha in f:
            if not linha.strip():
                continue
            item = json.loads(linha)
            c = item["campos"]
            e = item["enriquecimento"]

            if not e["resolvido"] or e["confiabilidade"] == "baixa":
                status = "pendente_revisao"
                fila_revisao += 1
            else:
                status = "aprovado"

            categoria = e["tipo_recurso_ou_barreira"] or "nao_identificado"
            confianca = e["confiabilidade"] or "baixa"

            cur.execute(
                """
                INSERT INTO pontos_acessibilidade VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["id"],
                    c["osm_ref"],
                    c["nome"],
                    c["tipo_local"],
                    c["latitude"],
                    c["longitude"],
                    categoria,
                    confianca,
                    status,
                    e["justificativa"],
                    item["fonte"],
                    item["coletado_em"],
                ),
            )

            nome_esc = c["nome"].replace("'", "''")
            just_esc = (e["justificativa"] or "").replace("'", "''")
            linhas_sql.append(
                f"INSERT INTO pontos_acessibilidade VALUES ('{item['id']}', '{c['osm_ref']}', '{nome_esc}', "
                f"'{c['tipo_local']}', {c['latitude']}, {c['longitude']}, '{categoria}', '{confianca}', "
                f"'{status}', '{just_esc}', '{item['fonte']}', '{item['coletado_em']}');\n"
            )
            inseridos += 1

    linhas_sql.append("COMMIT;\n")
    conn.commit()
    conn.close()

    with open(ARQUIVO_SQL, "w", encoding="utf-8") as f_sql:
        f_sql.writelines(linhas_sql)

    print(f"[CARREGAR] {inseridos} registros carregados em '{ARQUIVO_DB}' e '{ARQUIVO_SQL}'.")
    print(f"[CARREGAR] Aprovados diretos: {inseridos - fila_revisao} | Fila de revisao: {fila_revisao}")


if __name__ == "__main__":
    main()