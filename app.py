import hashlib
import hmac
import secrets
import sqlite3
from getpass import getpass
from pathlib import Path

DB_PATH = Path(__file__).with_name("usuarios.db")
ITERACOES_PBKDF2 = 600_000


def inicializar_banco(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            usuario TEXT PRIMARY KEY,
            salt BLOB NOT NULL,
            senha_hash BLOB NOT NULL
        )
        """
    )
    conn.commit()


def cadastrar_usuario(conn, usuario, senha):
    if not usuario.strip() or not senha:
        return False

    salt = secrets.token_bytes(16)
    senha_hash = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), salt, ITERACOES_PBKDF2
    )

    try:
        conn.execute(
            "INSERT INTO usuarios (usuario, salt, senha_hash) VALUES (?, ?, ?)",
            (usuario, salt, senha_hash),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def login(conn, usuario, senha):
    registro = conn.execute(
        "SELECT salt, senha_hash FROM usuarios WHERE usuario = ?",
        (usuario,),
    ).fetchone()

    if registro is None:
        return False

    salt, senha_hash_armazenada = registro
    senha_hash_informada = hashlib.pbkdf2_hmac(
        "sha256", senha.encode("utf-8"), salt, ITERACOES_PBKDF2
    )
    return hmac.compare_digest(senha_hash_informada, senha_hash_armazenada)


def main():
    conn = sqlite3.connect(DB_PATH)
    try:
        inicializar_banco(conn)
        tem_usuarios = conn.execute(
            "SELECT 1 FROM usuarios LIMIT 1"
        ).fetchone() is not None

        if not tem_usuarios:
            print("Primeiro uso: crie uma conta.")
            novo_usuario = input("Usuário: ")
            nova_senha = getpass("Senha: ")
            if not cadastrar_usuario(conn, novo_usuario, nova_senha):
                print("Não foi possível criar a conta.")
                return

        usuario = input("Usuário: ")
        senha = getpass("Senha: ")
        if login(conn, usuario, senha):
            print("Acesso permitido!")
        else:
            print("Acesso negado!")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
